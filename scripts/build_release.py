#!/usr/bin/env python3
"""Build a reproducible, host-neutral Agent Skill ZIP for GitHub Releases."""

from __future__ import annotations

import argparse
import re
import stat
import zipfile
from pathlib import Path

try:
    from .validate_repository import MARKDOWN_LINK_RE, _local_link_target, validate_runtime
except ImportError:  # Direct invocation: python3 scripts/build_release.py
    from validate_repository import MARKDOWN_LINK_RE, _local_link_target, validate_runtime


ARCHIVE_ROOT = Path("interview-master")
FIXED_TIMESTAMP = (2026, 4, 6, 0, 0, 0)


def _payload_files(root: Path) -> list[Path]:
    skill_path = root / "SKILL.md"
    references_path = root / "references"
    if skill_path.is_symlink():
        raise ValueError(f"Symlinks are not allowed in release payload: {skill_path}")
    if not skill_path.is_file():
        raise FileNotFoundError(f"Missing Skill entrypoint: {skill_path}")
    if references_path.is_symlink():
        raise ValueError(
            f"Symlinks are not allowed in release payload: {references_path}"
        )
    if not references_path.is_dir():
        raise FileNotFoundError(f"Missing references directory: {references_path}")

    payload = [skill_path]
    for path in sorted(references_path.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Symlinks are not allowed in release payload: {path}")
        if not path.exists() or not stat.S_ISREG(path.lstat().st_mode):
            continue
        if not path.resolve().is_relative_to(root):
            raise ValueError(f"Release payload escapes repository root: {path}")
        payload.append(path)
    for directory in ('skills', 'tools'):
        base = root / directory
        if base.is_symlink():
            raise ValueError(f'Symlinks are not allowed in release payload: {base}')
        if not base.is_dir():
            continue
        for path in sorted(base.rglob('*')):
            if path.is_symlink():
                raise ValueError(f'Symlinks are not allowed in release payload: {path}')
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            if (directory == 'skills' and path.name == 'SKILL.md') or (directory == 'tools' and path.suffix == '.py'):
                payload.append(path)
    return payload


def build_release(root: Path, version: str, output_dir: Path, module: str | None = None) -> Path:
    """Build and return a deterministic Interview Master release archive."""
    root = root.resolve()
    output_dir = Path(output_dir).resolve()
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?', version):
        raise ValueError('Version must be a safe semantic version')
    if any(output_dir.is_relative_to(root / d) for d in ('references', 'skills', 'tools')):
        raise ValueError('Output directory cannot be inside the runtime payload')
    payload = _payload_files(root)
    runtime_errors = validate_runtime(root)
    if runtime_errors:
        raise ValueError("Invalid runtime references: " + "; ".join(runtime_errors))
    archive_root = ARCHIVE_ROOT
    rewritten_entry = None
    if module is not None:
        if module not in {'experience', 'direction', 'preparation', 'practice', 'review', 'offer'}:
            raise ValueError('Unknown toolkit module')
        entry = root / 'skills' / ('interview-' + module) / 'SKILL.md'
        if entry not in payload:
            raise ValueError('Module entrypoint is missing')
        selected, pending = set(), [entry]
        allowed = set(payload)
        while pending:
            source = pending.pop()
            if source in selected:
                continue
            if source not in allowed:
                raise ValueError('Module dependency is not bundled: ' + str(source))
            if source != entry and source.is_relative_to(root / 'skills'):
                raise ValueError('Standalone module cannot depend on another Skill entrypoint')
            selected.add(source)
            if source.suffix == '.md':
                for raw in MARKDOWN_LINK_RE.findall(source.read_text(encoding='utf-8')):
                    target = _local_link_target(raw)
                    if target is not None:
                        pending.append((source.parent / target).resolve())
        if any(p.is_relative_to(root / 'tools') for p in selected):
            selected.update(p for p in payload if p.is_relative_to(root / 'tools'))
        payload = [p for p in payload if p in selected]
        rewritten_entry = entry
        archive_root = Path('interview-' + module)
    output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = output_dir / f"{archive_root.name}-v{version}.zip"

    with zipfile.ZipFile(
        archive_path,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as bundle:
        for source_path in payload:
            content = source_path.read_bytes()
            relative = source_path.relative_to(root)
            if source_path == rewritten_entry:
                relative = Path('SKILL.md')
                content = content.replace(b'../../references/', b'references/').replace(b'../../tools/', b'tools/')
            archive_name = archive_root / relative
            info = zipfile.ZipInfo(archive_name.as_posix(), FIXED_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(
                info,
                content,
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )

    return archive_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Release version without v prefix")
    parser.add_argument('--module', choices=['experience', 'direction', 'preparation', 'practice', 'review', 'offer'], help='Build a self-contained standalone task Skill')
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("dist"),
        help="Directory for the generated ZIP (default: dist)",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    archive_path = build_release(root, args.version, args.output_dir, module=args.module)
    print(archive_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
