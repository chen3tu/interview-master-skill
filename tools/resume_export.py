#!/usr/bin/env python3
"""Generate an editable DOCX from a selected UTF-8 resume body without overwriting files."""

import argparse
import json
import sys
from pathlib import Path

from toolkit.resume_docx import export_resume


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True, help='Selected .md or .txt resume body')
    parser.add_argument('--output', type=Path, required=True, help='New .docx file; parent directory must exist')
    parser.add_argument('--template', type=Path, help='Optional simple, single-column .docx style reference')
    parser.add_argument('--style', type=Path, help='Optional layout settings JSON')
    parser.add_argument('--fallback', action='store_true', help='Use the standard layout if the template is unsupported')
    args = parser.parse_args(argv)
    try:
        if args.style is not None:
            with args.style.open('rb') as handle:
                raw_style = handle.read(65537)
            if len(raw_style) > 65536:
                raise ValueError('Layout settings exceed 64 KiB')
            style = json.loads(raw_style)
        else:
            style = None
        result = export_resume(args.input, args.output, template=args.template, style=style, fallback=args.fallback)
    except (OSError, ValueError) as exc:
        print(json.dumps({'status': 'error', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
