"""Read explicitly selected work materials without executing Office content."""

import csv
import hashlib
import io
import posixpath
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_FILE_BYTES = 40 * 1024 * 1024
MAX_XML_BYTES = 10 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 80 * 1024 * 1024
MAX_MEMBERS = 5000
MAX_SEGMENTS = 50000
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
X = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def _xml(bundle, member):
    info = bundle.getinfo(member)
    if info.file_size > MAX_XML_BYTES:
        raise ValueError('XML part exceeds size limit')
    data = bundle.read(member)
    # NUL stripping also detects ASCII declarations in UTF-16/32 XML.
    declarations = data.replace(b'\x00', b'').upper()
    if b'<!DOCTYPE' in declarations or b'<!ENTITY' in declarations:
        raise ValueError('XML entity declarations are not supported')
    return ET.fromstring(data)


def _text(element, namespace):
    return ''.join(node.text or '' for node in element.iter(namespace + 't'))


def _append(out, locator, text, **fields):
    if len(out['segments']) >= MAX_SEGMENTS:
        if not out['metadata'].get('truncated'):
            out['metadata']['truncated'] = True
            out['warnings'].append('Segment limit reached; extraction is partial.')
        return
    out['segments'].append({'locator': locator, 'text': str(text), **fields})


def _docx(bundle, out):
    root = _xml(bundle, 'word/document.xml')
    body = root.find(W + 'body')
    if body is None:
        raise ValueError('Missing Word document body')
    paragraphs = tables = 0
    for element in body:
        if element.tag == W + 'p':
            paragraphs += 1
            text = _text(element, W)
            if text:
                _append(out, f'word/document.xml#paragraph-{paragraphs}', text)
        elif element.tag == W + 'tbl':
            tables += 1
            for row_i, row in enumerate(element.findall(W + 'tr'), 1):
                for cell_i, cell in enumerate(row.findall(W + 'tc'), 1):
                    text = '\n'.join(_text(p, W) for p in cell.findall(W + 'p'))
                    if text:
                        _append(out, f'word/document.xml#table-{tables}/row-{row_i}/cell-{cell_i}', text)
        elif element.tag != W + 'sectPr':
            out['warnings'].append('Unsupported Word body container omitted; review with host tools.')
    if any(e.tag in {W + 'drawing', W + 'pict', W + 'object', W + 'txbxContent'} for e in root.iter()) or any(cell.find(W + 'tbl') is not None for cell in root.iter(W + 'tc')):
        out['warnings'].append('Embedded objects, images or nested tables may contain unread content; review with host tools.')
    omitted = [n for n in bundle.namelist() if n.startswith(('word/header', 'word/footer', 'word/footnotes', 'word/endnotes', 'word/comments'))]
    out['metadata'].update({'scope': 'main document paragraphs and top-level table cells', 'omitted_parts': omitted})
    if omitted:
        out['warnings'].append('Headers, footers, notes and comments are not extracted; review them with host tools.')
    if any(e.tag in {W + 'del', W + 'ins'} for e in root.iter()):
        out['warnings'].append('Tracked changes exist; verify accepted content with host tools.')


def _xlsx(bundle, out):
    workbook = _xml(bundle, 'xl/workbook.xml')
    rels = _xml(bundle, 'xl/_rels/workbook.xml.rels')
    relations = {e.get('Id'): e for e in rels}
    shared = []
    if 'xl/sharedStrings.xml' in bundle.namelist():
        shared = [_text(si, X) for si in _xml(bundle, 'xl/sharedStrings.xml').findall(X + 'si')]
    formats, styles = {}, []
    if 'xl/styles.xml' in bundle.namelist():
        style_root = _xml(bundle, 'xl/styles.xml')
        formats = {n.get('numFmtId'): n.get('formatCode') for n in style_root.iter(X + 'numFmt')}
        xfs = style_root.find(X + 'cellXfs')
        styles = [e.get('numFmtId') for e in xfs] if xfs is not None else []
    props = workbook.find(X + 'workbookPr')
    out['metadata']['date1904'] = props is not None and props.get('date1904') in {'1', 'true'}
    out['metadata']['sheets'] = []
    out['metadata']['formula_policy'] = 'stored formula and cached value only; never recalculated'
    for sheet in workbook.iter(X + 'sheet'):
        name = sheet.get('name', '')
        meta = {'name': name, 'state': sheet.get('state', 'visible'), 'merged_cells': []}
        out['metadata']['sheets'].append(meta)
        rel = relations.get(sheet.get(R + 'id'))
        if rel is None or rel.get('TargetMode') == 'External':
            out['warnings'].append(f'{name}: missing or external worksheet relationship; not followed.')
            continue
        target = rel.get('Target', '')
        part = posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join('xl', target))
        if not part.startswith('xl/') or part not in bundle.namelist():
            out['warnings'].append(f'{name}: worksheet part unavailable; extraction is partial.')
            continue
        root = _xml(bundle, part)
        meta['merged_cells'] = [e.get('ref') for e in root.iter(X + 'mergeCell')]
        for cell in root.iter(X + 'c'):
            address = cell.get('r')
            if not address:
                out['warnings'].append(f'{name}: cell without an address skipped.')
                continue
            kind = cell.get('t', 'n')
            v, f = cell.find(X + 'v'), cell.find(X + 'f')
            raw = v.text if v is not None else None
            value = raw
            if kind == 's' and raw is not None:
                try:
                    index = int(raw)
                    if index < 0:
                        raise ValueError('Negative shared-string index')
                    value = shared[index]
                except (ValueError, IndexError):
                    out['warnings'].append(f'{name}!{address}: shared string unavailable.')
            elif kind == 'inlineStr':
                value = _text(cell, X)
            style = cell.get('s')
            number_format = None
            if style is not None and style.isdigit() and int(style) < len(styles):
                fmt_id = styles[int(style)]
                number_format = formats.get(fmt_id, 'builtin:' + str(fmt_id))
            formula = f.text or '' if f is not None else None
            if f is not None and raw is None:
                out['warnings'].append(f'{name}!{address}: formula has no cached value; not calculated.')
            _append(out, f'xlsx:{name}!{address}', value if value is not None else '', value=value, formula=formula, formula_attributes=dict(f.attrib) if f is not None else {}, cached_value=raw if f is not None else None, cell_type=kind, number_format=number_format)
    if any(n.startswith('xl/externalLinks/') for n in bundle.namelist()):
        out['warnings'].append('External workbook links were not followed.')


def extract_material(path, *, source_id=None):
    p = Path(path).expanduser().absolute()
    out = {'path': str(p), 'source_id': source_id or 'S' + hashlib.sha256(str(p).encode()).hexdigest()[:12], 'sha256': None, 'format': p.suffix.lower().lstrip('.'), 'status': 'error', 'segments': [], 'warnings': [], 'metadata': {}}
    try:
        if not p.is_file():
            raise ValueError('Input is not a readable regular file')
        if p.stat().st_size > MAX_FILE_BYTES:
            raise ValueError('Input exceeds size limit')
        data = p.read_bytes()
        out['sha256'] = hashlib.sha256(data).hexdigest()
        fmt = out['format']
        if fmt not in {'docx', 'xlsx', 'csv', 'tsv', 'md', 'txt'}:
            out['status'] = 'unsupported'
            out['warnings'].append('Use a host reader or export to DOCX/XLSX/CSV/text; no content was parsed.')
            return out
        if fmt in {'docx', 'xlsx'}:
            with zipfile.ZipFile(io.BytesIO(data)) as bundle:
                entries = bundle.infolist()
                if len(entries) > MAX_MEMBERS or sum(i.file_size for i in entries) > MAX_UNCOMPRESSED_BYTES:
                    raise ValueError('Office archive exceeds resource limits')
                if len({i.filename for i in entries}) != len(entries):
                    raise ValueError('Duplicate Office archive members')
                (_docx if fmt == 'docx' else _xlsx)(bundle, out)
        else:
            text = data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
            if fmt in {'csv', 'tsv'}:
                for row_i, row in enumerate(csv.reader(io.StringIO(text), delimiter='\t' if fmt == 'tsv' else ',', strict=True), 1):
                    for col_i, value in enumerate(row, 1):
                        _append(out, f'csv:R{row_i}C{col_i}', value)
            else:
                for i, line in enumerate(text.splitlines(), 1):
                    _append(out, f'line:{i}', line)
        out['status'] = 'read'
        if not out['segments']:
            out['warnings'].append('No text or cell content was extracted; check whether material is empty or requires host tools.')
    except (OSError, ValueError, KeyError, ET.ParseError, zipfile.BadZipFile, RuntimeError, csv.Error) as exc:
        out['status'] = 'error'
        out['warnings'].append(str(exc))
        out['segments'] = []
    return out
