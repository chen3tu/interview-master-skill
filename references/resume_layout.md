# Résumé layout and editable Word export

Use the chosen résumé revision for the content. Capture only layout choices requested or needed to produce the document. A fresh candidate copy keeps the source and prior submitted versions intact.

## Layout

Start with a clear single column if the user has no format preference. Keep the target and most relevant work near the beginning, with a consistent hierarchy for section headers, jobs, dates and project bullets. Use real editable paragraphs, headings, lists and links. Prefer alignment, readable type and spacing over shape-based or image-based text. Adjust line wraps, paragraph spacing and pagination before asking about content cuts to meet a page count.

When the user supplies a template or style, inspect the supported page and paragraph settings and report any visible differences. Keep the original file intact. If the layout depends on unsupported columns, floating objects, template text or unavailable fonts, give the concrete reason, propose the nearest supported style, and use a plain single-column fallback only when appropriate to the request. Template text, comments and tracked changes are not part of the new résumé. If the user only wants style changes, reuse the same body.

## Produce and check the file

Use an available editable Word generator or the package's [local export helper](../tools/resume_export.py). The helper takes a UTF-8 plain text or Markdown body with headings, lists, paragraphs, links and basic Markdown pipe tables with a header divider. Generate a new output path. Representative command:

```sh
python3 /path/to/skill/tools/resume_export.py --input selected.md --output resume.docx
```

An optional simple portrait, single-column, single-section template can be passed with `--template target.docx`. It contributes supported page settings and paragraph styles, while the exporter rebuilds headings, lists, links and body in a new file. Matching basic tables can use the first simple table's column proportions. The source template's sample text, headers, footers, comments and tracked edits are not reused. Report any relevant fidelity gap. Use a new output path in an existing directory. A requested `--fallback` can use the standard layout when the template is unsupported.

Pass requested settings with `--style layout.json`. For example:

```json
{"paper":"A4","margins_in":{"top":0.65,"right":0.7,"bottom":0.65,"left":0.7},"font":"Arial","east_asia_font":"Microsoft YaHei","body_pt":11}
```

Other supported settings include `title_pt`, `heading_pt`, `line_spacing`, `paragraph_after_pt`, `heading_before_pt`, `accent` (six hex digits) and `section_order` (distinct section headings; unlisted sections follow). Check available fonts in the output environment.

Check three things separately:

1. **Content:** compare the source and the generated body in reading order, including project bullets, dates, metrics and links. Inspect for omissions or template residue, private notes, exposed audit IDs and tracked changes.
2. **Layout:** when a real renderer or viewer is available, inspect every page for visible hierarchy, mixed-script glyphs, clipping, cramped text, long links, stranded headings and unexpected pagination. After a repair, render again. Report the renderer and review coverage; without pages, report visual review as pending.
3. **Editability:** use real Word structures and, when an editable viewer is available, change one test item in a copy and reopen it. Separate a successful structure check from an actual editor test.

If file output is unavailable, provide a complete editable text draft and the intended style settings. Tell the user whether a Word file was generated. The readable-text check describes the delivered structure; it does not establish acceptance by a particular recruitment system.
