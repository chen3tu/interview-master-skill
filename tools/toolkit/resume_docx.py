"""Render a bounded resume Markdown document to editable, locally verified OOXML."""

from __future__ import annotations

import hashlib
import io
import math
import os
import re
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from .materials import R, W, _xml

PKG = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
MAX_INPUT = 1024 * 1024
PAPER = {'A4': (11906, 16838), 'Letter': (12240, 15840)}
TWIPS_PER_INCH = 1440

ET.register_namespace('w', W[1:-1])
ET.register_namespace('r', R[1:-1])


@dataclass(frozen=True)
class Run:
    text: str
    url: str | None = None
    bold: bool = False
    italic: bool = False


@dataclass(frozen=True)
class Paragraph:
    kind: str
    runs: tuple[Run, ...]
    list_number: int | None = None


@dataclass(frozen=True)
class Table:
    rows: tuple[tuple[Paragraph, ...], ...]


@dataclass
class Layout:
    page: tuple[int, int] = PAPER['A4']
    margins: dict[str, int] = field(default_factory=lambda: dict.fromkeys(('top', 'right', 'bottom', 'left'), 900))
    font: str = 'Arial'
    east_asia_font: str = 'Microsoft YaHei'
    body_size: int = 22
    title_size: int = 38
    heading_size: int = 27
    line_spacing: int = 264
    paragraph_after: int = 80
    heading_before: int = 180
    accent: str = '212121'
    section_order: list[str] = field(default_factory=list)
    table_widths: tuple[int, ...] = ()


class UnsupportedTemplate(ValueError):
    """The provided DOCX layout is outside the supported subset."""


INLINE = re.compile(r'\[([^\[\]\n]+)\]\(([^()\s]+)\)|\*\*([^*\n]+)\*\*|\*([^*\n]+)\*|`([^`\n]+)`')
HEADING = re.compile(r'^(#{1,6})[ \t]+(.+)$')
BULLET = re.compile(r'^\s*[-*+][ \t]+(.+)$')
NUMBER = re.compile(r'^\s*([1-9]\d{0,2})[.)][ \t]+(.+)$')
TABLE_DIVIDER = re.compile(r'^:?-{3,}:?$')


def _safe_url(url):
    try:
        parsed = urlsplit(url)
        if parsed.scheme.lower() in {'http', 'https'} and parsed.hostname and not parsed.username and not parsed.password:
            return True
        return parsed.scheme.lower() == 'mailto' and '@' in parsed.path and not parsed.query and not parsed.fragment
    except ValueError:
        return False


def _runs(text):
    result = []
    pos = 0
    for match in INLINE.finditer(text):
        if match.start() > pos:
            result.append(Run(text[pos:match.start()]))
        label, url, bold, italic, code = match.groups()
        if label and _safe_url(url):
            result.append(Run(label, url))
        elif label:
            result.append(Run(match.group()))
        elif bold:
            result.append(Run(bold, bold=True))
        elif italic:
            result.append(Run(italic, italic=True))
        else:
            result.append(Run(code))
        pos = match.end()
    if pos < len(text):
        result.append(Run(text[pos:]))
    return tuple(result)


def _plain(paragraph):
    return ''.join(run.text for run in paragraph.runs)


def _table_cells(line):
    if not line.strip().startswith('|') or not line.strip().endswith('|'):
        return []
    return [part.strip() for part in line.strip()[1:-1].split('|')]


def _read_table(lines, start):
    header = _table_cells(lines[start])
    divider = _table_cells(lines[start + 1]) if start + 1 < len(lines) else []
    if len(header) < 2 or len(header) != len(divider) or not all(TABLE_DIVIDER.fullmatch(cell) for cell in divider):
        return None, start
    rows = [header]
    index = start + 2
    while index < len(lines):
        row = _table_cells(lines[index])
        if len(row) != len(header):
            break
        rows.append(row)
        index += 1
    return Table(tuple(tuple(Paragraph('Normal', _runs(cell)) for cell in row) for row in rows)), index


def _paragraphs(blocks):
    for block in blocks:
        if isinstance(block, Table):
            yield from (cell for row in block.rows for cell in row)
        else:
            yield block


def parse_resume(text):
    """Parse the restricted text format, retaining every readable content line."""
    if any((ord(char) < 32 and char not in '\n\r\t') or char in '\ufffe\uffff' for char in text):
        raise ValueError('Resume contains characters unsupported in Word XML')
    paragraphs = []
    title_seen = False
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        table, following = _read_table(lines, index)
        if table is not None:
            paragraphs.append(table)
            index = following
            continue
        line = lines[index].strip()
        index += 1
        if not line:
            continue
        heading = HEADING.match(line)
        bullet = BULLET.match(line)
        numbered = NUMBER.match(line)
        marker = None
        if heading:
            marks, body = heading.groups()
            kind = 'Title' if len(marks) == 1 and not title_seen else f'Heading{max(1, len(marks) - 1)}'
            title_seen |= kind == 'Title'
        elif bullet:
            kind, body = 'ResumeBullet', bullet[1]
        elif numbered:
            kind, body = 'ResumeNumber', numbered[2]
            marker = int(numbered[1])
        else:
            kind, body = 'Normal', line
        paragraphs.append(Paragraph(kind, _runs(body), marker))
    if not paragraphs:
        raise ValueError('Resume body is empty')
    return paragraphs


def _order_sections(paragraphs, order):
    if not order:
        return paragraphs
    preamble = []
    sections = []
    for paragraph in paragraphs:
        if isinstance(paragraph, Paragraph) and paragraph.kind == 'Heading1':
            sections.append([paragraph])
        elif sections:
            sections[-1].append(paragraph)
        else:
            preamble.append(paragraph)
    labels = [_plain(section[0]) for section in sections]
    if len(set(labels)) != len(labels):
        raise ValueError('Use unique top-level section headings when ordering sections')
    unknown = set(order) - set(labels)
    if unknown:
        raise ValueError(f'Unknown section in section_order: {", ".join(sorted(unknown))}')
    keys = order + [label for label in labels if label not in order]
    by_label = dict(zip(labels, sections))
    return preamble + [paragraph for label in keys for paragraph in by_label[label]]


def _value(parent, tag, default=None):
    node = parent.find(W + tag) if parent is not None else None
    return node.get(W + 'val', default) if node is not None else default


def _template_parts(template):
    if template.suffix.lower() != '.docx' or template.stat().st_size > 40 * MAX_INPUT:
        raise UnsupportedTemplate('Template must be a DOCX of at most 40 MiB')
    with zipfile.ZipFile(template) as package:
        document = _xml(package, 'word/document.xml')
        styles = _xml(package, 'word/styles.xml') if 'word/styles.xml' in package.namelist() else ET.Element(W + 'styles')
    return document, styles


def _apply_template(layout, template):
    try:
        document, styles = _template_parts(template)
    except (zipfile.BadZipFile, KeyError, ET.ParseError, ValueError) as exc:
        raise UnsupportedTemplate(f'Could not read template: {exc}') from exc
    body = document.find(W + 'body')
    if body is None:
        raise UnsupportedTemplate('Template has no Word document body')
    sections = list(body.iter(W + 'sectPr'))
    if len(sections) > 1 or any(element.tag in {W + tag for tag in ('drawing', 'pict', 'object', 'txbxContent', 'sdt')} for element in body.iter()):
        raise UnsupportedTemplate('Multiple sections, drawings, text boxes, or content controls are unsupported')
    if any(cell.find(W + 'tbl') is not None for cell in body.iter(W + 'tc')):
        raise UnsupportedTemplate('Nested tables are unsupported')
    section = sections[0] if sections else ET.Element(W + 'sectPr')
    cols = section.find(W + 'cols')
    size = section.find(W + 'pgSz')
    margins = section.find(W + 'pgMar')
    if cols is not None and cols.get(W + 'num', '1') != '1':
        raise UnsupportedTemplate('Only single-column templates are supported')
    if size is not None and size.get(W + 'orient', 'portrait') != 'portrait':
        raise UnsupportedTemplate('Only portrait templates are supported')
    try:
        if size is not None:
            layout.page = tuple(int(size.get(W + d)) for d in ('w', 'h'))
        if margins is not None:
            layout.margins.update({side: int(margins.get(W + side, val)) for side, val in layout.margins.items()})
        table = body.find(W + 'tbl')
        grid = table.find(W + 'tblGrid') if table is not None else None
        if grid is not None:
            layout.table_widths = tuple(int(col.get(W + 'w', '0')) for col in grid.findall(W + 'gridCol'))
        _template_style(layout, styles)
        _validate_layout(layout)
    except (ValueError, TypeError) as exc:
        raise UnsupportedTemplate(f'Template page settings or styles are unsupported: {exc}') from exc
    return ['Template sample content, headers, footers, comments, and revisions were not copied. Applicable page, paragraph, and basic table settings were used.']


def _template_style(layout, styles):
    by_id = {item.get(W + 'styleId'): item for item in styles.findall(W + 'style')}
    for name, field_name in [('Normal', 'body_size'), ('Title', 'title_size'), ('Heading1', 'heading_size')]:
        style = by_id.get(name)
        if style is None:
            continue
        properties = style.find(W + 'rPr')
        size = _value(properties, 'sz')
        if size is not None:
            setattr(layout, field_name, int(size))
        if properties is not None:
            font = properties.find(W + 'rFonts')
            color = _value(properties, 'color')
            if name == 'Normal' and font is not None:
                layout.font = font.get(W + 'ascii', font.get(W + 'hAnsi', layout.font))
                layout.east_asia_font = font.get(W + 'eastAsia', layout.east_asia_font)
            if name == 'Heading1' and color and re.fullmatch('[0-9A-Fa-f]{6}', color):
                layout.accent = color.upper()
        paragraph = style.find(W + 'pPr')
        spacing = paragraph.find(W + 'spacing') if paragraph is not None else None
        if name == 'Normal' and spacing is not None:
            layout.paragraph_after = int(spacing.get(W + 'after', layout.paragraph_after))
            if spacing.get(W + 'lineRule', 'auto') == 'auto':
                layout.line_spacing = int(spacing.get(W + 'line', layout.line_spacing))
        if name == 'Heading1' and spacing is not None:
            layout.heading_before = int(spacing.get(W + 'before', layout.heading_before))


def _finite_number(value, field_name):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or abs(value) > 1000000 or not math.isfinite(value):
        raise ValueError(f'{field_name} must be a finite number')
    return value


def _apply_style(layout, style):
    if not isinstance(style, dict):
        raise ValueError('Style input must be a JSON object')
    fields = {'paper', 'margins_in', 'font', 'east_asia_font', 'body_pt', 'title_pt', 'heading_pt',
              'line_spacing', 'paragraph_after_pt', 'heading_before_pt', 'accent', 'section_order'}
    if style.keys() - fields:
        raise ValueError(f'Unknown style fields: {", ".join(sorted(style.keys() - fields))}')
    if 'paper' in style:
        paper = style['paper']
        if not isinstance(paper, str) or paper not in PAPER:
            raise ValueError('paper must be A4 or Letter')
        layout.page = PAPER[paper]
    if 'margins_in' in style:
        margins = style['margins_in']
        if not isinstance(margins, dict) or margins.keys() - layout.margins.keys():
            raise ValueError('margins_in is an object with top, right, bottom, or left')
        for key, val in margins.items():
            layout.margins[key] = round(_finite_number(val, key) * TWIPS_PER_INCH)
    for key in ('font', 'east_asia_font', 'accent', 'section_order'):
        if key in style:
            setattr(layout, key, style[key])
    for key, attr, unit in [('body_pt', 'body_size', 2), ('title_pt', 'title_size', 2),
                            ('heading_pt', 'heading_size', 2), ('line_spacing', 'line_spacing', 240),
                            ('paragraph_after_pt', 'paragraph_after', 20), ('heading_before_pt', 'heading_before', 20)]:
        if key in style:
            setattr(layout, attr, round(_finite_number(style[key], key) * unit))
    _validate_layout(layout)


def _validate_layout(layout):
    if any(not 7200 <= value <= 20160 for value in layout.page) or layout.page[0] > layout.page[1]:
        raise ValueError('page size must be portrait between 5 and 14 inches')
    if any(not 360 <= value <= 2880 for value in layout.margins.values()):
        raise ValueError('margins must be between 0.25 and 2 inches')
    if not (16 <= layout.body_size <= 32 and 18 <= layout.heading_size <= 54 and 20 <= layout.title_size <= 76):
        raise ValueError('body, heading, or title font size is outside the supported range')
    if not 216 <= layout.line_spacing <= 480 or not all(0 <= value <= 480 for value in (layout.paragraph_after, layout.heading_before)):
        raise ValueError('line or paragraph spacing is outside the supported range')
    for name in (layout.font, layout.east_asia_font):
        if not isinstance(name, str) or not name.strip() or len(name) > 100 or any(ord(char) < 32 for char in name):
            raise ValueError('Use a valid font name')
    if not isinstance(layout.accent, str) or not re.fullmatch('[0-9A-Fa-f]{6}', layout.accent):
        raise ValueError('accent must be six hexadecimal digits')
    if (not isinstance(layout.section_order, list) or
            any(not isinstance(item, str) or not item.strip() for item in layout.section_order) or
            len(set(layout.section_order)) != len(layout.section_order)):
        raise ValueError('section_order must contain unique nonempty section headings')


def _child(parent, tag, **attributes):
    return ET.SubElement(parent, W + tag, {W + name: str(value) for name, value in attributes.items()})


def _spacing(parent, before, after, line):
    _child(parent, 'spacing', before=before, after=after, line=line, lineRule='auto')


def _run_properties(parent, layout, size, *, color='222222', bold=False):
    props = _child(parent, 'rPr')
    _child(props, 'rFonts', ascii=layout.font, hAnsi=layout.font, eastAsia=layout.east_asia_font, cs=layout.font)
    if bold:
        _child(props, 'b')
    _child(props, 'color', val=color)
    _child(props, 'sz', val=size)
    _child(props, 'szCs', val=size)
    return props


def _styles(layout):
    root = ET.Element(W + 'styles')
    for kind in ('Normal', 'Title', *(f'Heading{i}' for i in range(1, 6)), 'ResumeBullet', 'ResumeNumber'):
        attrs = {'type': 'paragraph', 'styleId': kind}
        if kind == 'Normal':
            attrs['default'] = '1'
        style = _child(root, 'style', **attrs)
        label = ('heading ' + kind[7:]) if kind.startswith('Heading') else {
            'ResumeBullet': 'Resume Bullet', 'ResumeNumber': 'Resume Number',
        }.get(kind, kind)
        _child(style, 'name', val=label)
        if kind != 'Normal':
            _child(style, 'basedOn', val='Normal')
            _child(style, 'next', val='Normal')
        _child(style, 'qFormat')
        props = _child(style, 'pPr')
        size, color, bold = layout.body_size, '222222', False
        before, after = 0, layout.paragraph_after
        if kind == 'Title' or kind.startswith('Heading'):
            _child(props, 'keepNext')
            _child(props, 'keepLines')
            size, color, bold = layout.heading_size, layout.accent.upper(), True
            before = layout.heading_before
            if kind == 'Title':
                size, before, after = layout.title_size, 0, layout.paragraph_after + 70
            elif kind != 'Heading1':
                size = max(layout.body_size, size - 3)
        _child(props, 'widowControl')
        _spacing(props, before, after, layout.line_spacing)
        if kind.startswith('Heading'):
            _child(props, 'outlineLvl', val=int(kind[7:]) - 1)
        _run_properties(style, layout, size, color=color, bold=bold)
    return root


def _numbering(layout, lists):
    root = ET.Element(W + 'numbering')
    for index, style in enumerate(('bullet', 'decimal')):
        abstract = _child(root, 'abstractNum', abstractNumId=index)
        _child(abstract, 'multiLevelType', val='singleLevel')
        level = _child(abstract, 'lvl', ilvl=0)
        _child(level, 'start', val=1)
        _child(level, 'numFmt', val=style)
        _child(level, 'lvlText', val='•' if style == 'bullet' else '%1.')
        _child(level, 'lvlJc', val='left')
        props = _child(level, 'pPr')
        _child(_child(props, 'tabs'), 'tab', val='num', pos=340)
        _child(props, 'ind', left=340, hanging=220)
        _run_properties(level, layout, layout.body_size)
    for list_id, (kind, start) in lists.items():
        item = _child(root, 'num', numId=list_id)
        _child(item, 'abstractNumId', val=0 if kind == 'ResumeBullet' else 1)
        if start is not None:
            _child(_child(item, 'lvlOverride', ilvl=0), 'startOverride', val=start)
    return root


def _relationship(parent, ident, relation_type, target, *, external=False):
    attributes = {'Id': ident, 'Type': R[1:-1] + '/' + relation_type, 'Target': target}
    if external:
        attributes['TargetMode'] = 'External'
    ET.SubElement(parent, 'Relationship', attributes)


def _text_run(parent, run):
    element = _child(parent, 'r')
    if run.bold or run.italic or run.url:
        props = _child(element, 'rPr')
        if run.bold:
            _child(props, 'b')
        if run.italic:
            _child(props, 'i')
        if run.url:
            _child(props, 'color', val='174B79')
            _child(props, 'u', val='single')
    for index, fragment in enumerate(run.text.split('\t')):
        if index:
            _child(element, 'tab')
        if fragment:
            _child(element, 't').set(XML_SPACE, 'preserve')
            element[-1].text = fragment


def _document(paragraphs, layout):
    root = ET.Element(W + 'document')
    body = _child(root, 'body')
    rels = ET.Element('Relationships', {'xmlns': PKG})
    _relationship(rels, 'rId1', 'styles', 'styles.xml')
    _relationship(rels, 'rId2', 'numbering', 'numbering.xml')
    known_links = {}
    lists = {}
    previous = None

    def add_paragraph(parent, paragraph):
        nonlocal previous
        element = _child(parent, 'p')
        props = _child(element, 'pPr')
        _child(props, 'pStyle', val=paragraph.kind)
        if paragraph.kind in {'ResumeBullet', 'ResumeNumber'}:
            start = paragraph.list_number
            if (previous is None or paragraph.kind != previous.kind or
                    (start is not None and start != previous.list_number + 1)):
                lists[len(lists) + 1] = (paragraph.kind, start)
            numbering = _child(props, 'numPr')
            _child(numbering, 'ilvl', val=0)
            _child(numbering, 'numId', val=len(lists))
        previous = paragraph
        for run in paragraph.runs:
            if run.url:
                if run.url not in known_links:
                    ident = 'rId' + str(len(known_links) + 3)
                    _relationship(rels, ident, 'hyperlink', run.url, external=True)
                    known_links[run.url] = ident
                link = _child(element, 'hyperlink')
                link.set(R + 'id', known_links[run.url])
                _text_run(link, run)
            else:
                _text_run(element, run)

    for block in paragraphs:
        if isinstance(block, Table):
            table = _child(body, 'tbl')
            properties = _child(table, 'tblPr')
            width = layout.page[0] - layout.margins['left'] - layout.margins['right']
            columns = len(block.rows[0])
            _child(properties, 'tblW', w=width, type='dxa')
            grid = _child(table, 'tblGrid')
            proportions = layout.table_widths
            if len(proportions) != columns or not all(weight > 0 for weight in proportions):
                proportions = [1] * columns
            widths = [width * proportion // sum(proportions) for proportion in proportions]
            widths[-1] += width - sum(widths)
            for column_width in widths:
                _child(grid, 'gridCol', w=column_width)
            for row_index, row in enumerate(block.rows):
                line = _child(table, 'tr')
                if row_index == 0:
                    _child(_child(line, 'trPr'), 'tblHeader')
                for column_width, cell in zip(widths, row):
                    entry = _child(line, 'tc')
                    _child(_child(entry, 'tcPr'), 'tcW', w=column_width, type='dxa')
                    add_paragraph(entry, cell)
        else:
            add_paragraph(body, block)
    section = _child(body, 'sectPr')
    _child(section, 'pgSz', w=layout.page[0], h=layout.page[1])
    _child(section, 'pgMar', **layout.margins, header=360, footer=360, gutter=0)
    _child(section, 'cols', num=1)
    return root, rels, lists


def _archive(paragraphs, layout):
    content_types = ET.Element('Types', {'xmlns': CT})
    for ext, value in [('rels', 'application/vnd.openxmlformats-package.relationships+xml'), ('xml', 'application/xml')]:
        ET.SubElement(content_types, 'Default', Extension=ext, ContentType=value)
    for file_name, part in [('document', 'document.main'), ('styles', 'styles'), ('numbering', 'numbering')]:
        value = 'application/vnd.openxmlformats-officedocument.wordprocessingml.' + part + '+xml'
        ET.SubElement(content_types, 'Override', PartName=f'/word/{file_name}.xml', ContentType=value)
    root_rels = ET.Element('Relationships', {'xmlns': PKG})
    _relationship(root_rels, 'rId1', 'officeDocument', 'word/document.xml')
    document, rels, lists = _document(paragraphs, layout)
    files = {
        '[Content_Types].xml': content_types,
        '_rels/.rels': root_rels,
        'word/document.xml': document,
        'word/_rels/document.xml.rels': rels,
        'word/styles.xml': _styles(layout),
        'word/numbering.xml': _numbering(layout, lists),
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as package:
        for name, element in files.items():
            item = zipfile.ZipInfo(name)
            item.compress_type = zipfile.ZIP_DEFLATED
            package.writestr(item, ET.tostring(element, encoding='utf-8', xml_declaration=True))
    return buffer.getvalue()


def _paragraph_text(paragraph):
    fragments = []
    for node in (element for run in paragraph.iter(W + 'r') for element in run.iter()):
        if node.tag == W + 't':
            fragments.append(node.text or '')
        elif node.tag == W + 'tab':
            fragments.append('\t')
        elif node.tag == W + 'br':
            fragments.append('\n')
    return ''.join(fragments)


def _normalize(text):
    return re.sub(r'[\t\n\r ]+', ' ', text).strip()


def _readback(rendered):
    package_input = io.BytesIO(rendered) if isinstance(rendered, bytes) else rendered
    try:
        with zipfile.ZipFile(package_input) as package:
            root = _xml(package, 'word/document.xml')
            relation_part = 'word/_rels/document.xml.rels'
            relationships = _xml(package, relation_part) if relation_part in package.namelist() else []
            links = {item.attrib['Id']: item.attrib.get('Target', '') for item in relationships
                     if item.attrib.get('Id') and item.attrib.get('Type', '').endswith('/hyperlink')}
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        raise ValueError('Could not read DOCX: ' + str(exc)) from exc
    body = root.find(W + 'body')
    if body is None:
        raise ValueError('DOCX body is missing')
    observed = []
    for paragraph in body.iter(W + 'p'):
        value = _normalize(_paragraph_text(paragraph))
        if not value:
            continue
        observed_links = [(_normalize(_paragraph_text(link)), links.get(link.get(R + 'id')))
                          for link in paragraph.iter(W + 'hyperlink')]
        observed.append((value, observed_links, _value(paragraph.find(W + 'pPr'), 'pStyle', 'Normal')))
    return observed


def verify_docx(rendered, source, *, section_order=None):
    """Compare editable body text, paragraph order, and link targets against the source."""
    paragraphs = _order_sections(parse_resume(source), section_order or [])
    expected = [(_normalize(_plain(paragraph)), [(_normalize(run.text), run.url) for run in paragraph.runs if run.url])
                for paragraph in _paragraphs(paragraphs) if _normalize(_plain(paragraph))]
    actual = _readback(rendered)
    if expected != [(value, links) for value, links, _ in actual]:
        raise ValueError('Word body text, paragraph order, or hyperlink targets differ from the selected resume')
    return {'matches': True, 'paragraphs': len(actual), 'links': sum(len(links) for _, links, _ in actual)}


def _create_output(path, contents):
    """Atomically create a new file without replacing an existing file or link."""
    if path.exists() or path.is_symlink():
        raise ValueError('Output already exists; choose a new DOCX path')
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            temp.write(contents)
            temp.flush()
            os.fsync(temp.fileno())
        try:
            os.link(temp_path, path)
        except FileExistsError as exc:
            raise ValueError('Output already exists; choose a new DOCX path') from exc
    finally:
        if temp_path:
            temp_path.unlink(missing_ok=True)


def export_resume(source, output, *, template=None, style=None, fallback=False):
    """Render an existing UTF-8 Markdown/text file and verify it before publication."""
    source, output = Path(source), Path(output)
    if source.suffix.lower() not in {'.md', '.txt'} or output.suffix.lower() != '.docx':
        raise ValueError('Use UTF-8 .md/.txt input and a new .docx output')
    with source.open('rb') as handle:
        raw = handle.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError('Resume source exceeds 1 MiB')
    body = raw.decode('utf-8-sig')
    layout = Layout()
    warnings = []
    use_template = False
    if template is not None:
        try:
            warnings.extend(_apply_template(layout, Path(template)))
            use_template = True
        except UnsupportedTemplate as exc:
            if not fallback:
                raise
            layout = Layout()
            warnings.append(f'Used the standard layout because the template was unsupported: {exc}')
    _apply_style(layout, style if style is not None else {})
    paragraphs = _order_sections(parse_resume(body), layout.section_order)
    content = _archive(paragraphs, layout)
    check = verify_docx(content, body, section_order=layout.section_order)
    expected_styles = [paragraph.kind for paragraph in _paragraphs(paragraphs) if _normalize(_plain(paragraph))]
    if [item[2] for item in _readback(content)] != expected_styles:
        raise ValueError('Exported Word paragraph styles failed verification')
    _create_output(output, content)
    return {
        'status': 'created', 'path': str(output.resolve()), 'sha256': hashlib.sha256(content).hexdigest(),
        'source_sha256': hashlib.sha256(raw).hexdigest(), 'template_applied': use_template,
        'section_order': layout.section_order, 'structure': check, 'warnings': warnings,
        'visual_review': 'not_run',
    }
