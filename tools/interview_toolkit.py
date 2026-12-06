#!/usr/bin/env python3
"""Optional local toolkit: explicit inputs, versioned records, no network access."""

import argparse
from contextlib import contextmanager, nullcontext
import json
import os
import sys
import tempfile
from pathlib import Path

from toolkit.claims import audit_document, is_historical
from toolkit.materials import extract_material
from toolkit.metrics import validate_metric
from toolkit.resumes import apply_resume, resume_summary
from toolkit.retests import apply_retest, guard_practice_stage, list_retests
from toolkit.state import GOALS, KINDS, STAGES, STAGE_STATES, handoff_summary, inventory_summary, load_state, new_state, next_action, register_source, save_state, set_stage, upsert_record


def _workspace(raw):
    workspace = Path(raw).expanduser().resolve()
    payload = Path(__file__).resolve().parents[1]
    if workspace == payload or workspace.is_relative_to(payload):
        raise ValueError('Keep the candidate workspace outside the installed Skill/repository')
    return workspace


def _safe_output(path, workspace):
    if path.is_symlink() or not path.resolve().is_relative_to(workspace):
        raise ValueError('Output path escapes workspace or is a symlink')


@contextmanager
def _state_lock(workspace):
    """Serialize all toolkit writes, including across separate CLI processes."""
    workspace.mkdir(parents=True, exist_ok=True)
    lock = workspace / ".toolkit-state.lock"
    _safe_output(lock, workspace)
    with lock.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _guard_inputs(paths, outputs):
    for path in paths:
        for output in outputs:
            if path.resolve() == output.resolve() or (path.exists() and output.exists() and os.path.samefile(path, output)):
                raise ValueError('Input and generated output must be different files')


def _write_json(path, data, workspace):
    _safe_output(path, workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as handle:
            temp_name = handle.name
            json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if temp_name and Path(temp_name).exists():
            Path(temp_name).unlink()


def _status(state):
    return {'schema_version': state['schema_version'], 'workflow': state['workflow'], 'counts': {name: len(state[name]) for name in KINDS.values()}, 'needs_review_facts': [k for k, r in state['facts'].items() if r.get('needs_review') or r.get('status') in {'unknown', 'conflict'}], 'stale_artifacts': [k for k, r in state['artifacts'].items() if r.get('status') == 'stale'], 'legacy_review_artifacts': [k for k, r in state['artifacts'].items() if r.get('legacy_review_required')], 'next_action': next_action(state)}


def _ingest(state, args, outputs):
    _guard_inputs(args.paths, outputs)
    if args.project and args.project not in state['projects']:
        raise ValueError('Unknown project; record it before linking materials')
    existing = state['sources'].get(args.replace_source)
    if args.replace_source and (len(args.paths) != 1 or not existing or existing.get('kind') != 'material'):
        raise ValueError('Replacing a material requires an existing source ID and exactly one file')
    paths = {Path(source['path']).resolve(): source for source in state['sources'].values()
             if source.get('kind') == 'material' and isinstance(source.get('path'), str)}
    materials = []
    for path in args.paths:
        registered = paths.get(path.expanduser().resolve())
        if existing and registered and registered['id'] != existing['id']:
            raise ValueError('This path is already registered to a different source')
        previous = existing or registered or {}
        material = extract_material(path, source_id=previous.get('id'))
        if not previous and material['source_id'] in state['sources']:
            raise ValueError('This path was previously registered under another revision; select the current file or explicitly replace the source')
        project_ids = list(previous.get('project_ids', []))
        if args.project and args.project not in project_ids:
            project_ids.append(args.project)
        material['project_ids'] = project_ids
        materials.append(material)
        if material['status'] == 'read':
            register_source(state, {**material, 'id': material['source_id'], 'kind': 'material'})
            paths[path.expanduser().resolve()] = state['sources'][material['source_id']]
    return {'materials': materials, 'complete': all(m['status'] == 'read' and not m['warnings'] for m in materials),
            'scope': 'Extraction coverage only; project links are user-declared, and source support needs human review'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('init', 'ingest', 'record', 'stage', 'status', 'handoff', 'inventory', 'audit', 'retests', 'retest', 'resumes', 'resume', 'validate'):
        p = sub.add_parser(command)
        p.add_argument('--workspace', required=True, help='Candidate data directory, outside the installed Skill')
        if command == 'init':
            p.add_argument('--goal', choices=sorted(GOALS), default='prepare')
            p.add_argument('--mode', choices=['standalone', 'workflow'], default='workflow')
            p.add_argument('--target')
        elif command == 'ingest':
            p.add_argument('paths', nargs='+', type=Path, help='Only explicitly listed files will be read')
            p.add_argument('--project', help='ID of a recorded project to associate with these materials')
            p.add_argument('--replace-source', help='Explicitly revise an existing source using one new file')
        elif command == 'record':
            p.add_argument('--kind', choices=sorted(KINDS), required=True)
            p.add_argument('--input', type=Path, required=True)
        elif command == 'audit':
            p.add_argument('--artifact', required=True)
        elif command in {'retest', 'resume'}:
            p.add_argument('--input', type=Path, required=True)
        elif command == 'resumes':
            p.add_argument('--target', help='Return the resume handoff for one target')
        elif command == 'stage':
            p.add_argument('--stage', choices=STAGES, required=True)
            p.add_argument('--status', choices=sorted(STAGE_STATES), required=True)
            p.add_argument('--reason', default='')
            p.add_argument('--pending-question', help='Actual pending practice prompt to preserve while waiting or in progress')
    p = sub.add_parser('metrics')
    p.add_argument('--input', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'metrics':
            data = json.loads(args.input.read_text(encoding='utf-8'))
            errors = validate_metric(data)
            result = {'valid': not errors, 'errors': errors, 'scope': 'Declared arithmetic only; no fact or causal verification'}
            print(json.dumps(result, ensure_ascii=False))
            return 0 if not errors else 2
        workspace = _workspace(args.workspace)
        state_path = workspace / 'toolkit-state.json'
        manifest_path = workspace / 'materials' / 'manifest.json'
        _safe_output(state_path, workspace)
        writes = {'init', 'ingest', 'record', 'stage', 'retest', 'resume'}
        lock = _state_lock(workspace) if args.command in writes else nullcontext()
        with lock:
            if args.command == 'init':
                if state_path.exists():
                    raise ValueError('Workspace already initialized; use status or record to continue')
                state = new_state(goal=args.goal, target=args.target, mode=args.mode)
                save_state(state_path, state)
                result = _status(state)
            else:
                state = load_state(state_path)
                if args.command == 'ingest':
                    _safe_output(manifest_path, workspace)
                    result = _ingest(state, args, [state_path, manifest_path])
                    save_state(state_path, state)
                    _write_json(manifest_path, result, workspace)
                elif args.command == 'record':
                    _guard_inputs([args.input], [state_path, manifest_path])
                    record = json.loads(args.input.read_text(encoding='utf-8'))
                    if not isinstance(record, dict):
                        raise ValueError('Record input must be an object')
                    if record.get('metric') is not None:
                        errors = validate_metric(record['metric'])
                        if errors:
                            raise ValueError('; '.join(errors))
                    upsert_record(state, args.kind, record)
                    if args.kind == 'artifact':
                        artifact = state['artifacts'][record['id']]
                        if artifact['status'] == 'complete' and is_historical(artifact):
                            audit = audit_document(state, artifact, workspace)
                            if not audit['document_matches']:
                                raise ValueError('; '.join(audit['issues']))
                    save_state(state_path, state)
                    result = _status(state)
                elif args.command == 'stage':
                    guard_practice_stage(state, args.stage, args.status, args.pending_question)
                    set_stage(state, args.stage, args.status, args.reason, pending_question=args.pending_question)
                    save_state(state_path, state)
                    result = _status(state)
                elif args.command == 'handoff':
                    result = handoff_summary(state, workspace)
                elif args.command == 'inventory':
                    result = inventory_summary(state)
                    if manifest_path.is_file():
                        _safe_output(manifest_path, workspace)
                        with manifest_path.open(encoding='utf-8') as handle:
                            manifest = json.load(handle)
                        result['latest_ingest'] = [
                            {key: m[key] for key in ('path', 'status', 'warnings') if key in m}
                            for m in manifest['materials']
                        ]
                elif args.command == 'audit':
                    if args.artifact not in state['artifacts']:
                        raise ValueError('Unknown artifact ID')
                    result = audit_document(state, state['artifacts'][args.artifact], workspace)
                elif args.command == 'retests':
                    result = {'retests': list_retests(state)}
                elif args.command == 'retest':
                    _guard_inputs([args.input], [state_path, manifest_path])
                    request = json.loads(args.input.read_text(encoding='utf-8'))
                    result = apply_retest(state, request)
                    save_state(state_path, state)
                elif args.command == 'resumes':
                    if args.target is not None and args.target not in state['targets']:
                        raise ValueError('Unknown target')
                    result = resume_summary(state, workspace, args.target)
                elif args.command == 'resume':
                    _guard_inputs([args.input], [state_path, manifest_path])
                    request = json.loads(args.input.read_text(encoding='utf-8'))
                    if isinstance(request, dict) and isinstance(request.get('source_file'), str):
                        _guard_inputs([Path(request['source_file']).expanduser()], [state_path, manifest_path])
                    result = apply_resume(state, request, workspace, lambda updated: save_state(state_path, updated))
                elif args.command == 'validate':
                    for artifact in state['artifacts'].values():
                        if artifact['status'] == 'complete' and is_historical(artifact):
                            audit = audit_document(state, artifact, workspace)
                            if not audit['document_matches']:
                                raise ValueError(artifact['id'] + ': ' + '; '.join(audit['issues']))
                    result = {'valid': True, 'scope': 'Declared schema, references and audited text versions; semantic support requires review'}
                else:
                    result = _status(state)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
