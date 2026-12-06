"""Versioned evidence records and resumable workflow; no semantic truth inference."""

import copy
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from .claims import fact_locations, is_historical, validate_claim_audit

KINDS = {k: k + 's' for k in ('source', 'project', 'fact', 'capability', 'target', 'artifact', 'observation')}
KINDS['capability'] = 'capabilities'
STAGES = ('inventory', 'direction', 'target', 'resume', 'preparation', 'practice', 'review', 'offer')
GOALS = {'inventory', 'explore', 'resume', 'prepare', 'mock', 'review', 'offer'}
STAGE_STATES = {'pending', 'in_progress', 'waiting_for_user', 'completed', 'skipped'}
FACT_STATES = {'confirmed', 'resume_claim', 'inference', 'hypothetical', 'unknown', 'conflict'}
MAX_STATE_BYTES = 32 * 1024 * 1024


def _choice(value, choices):
    return isinstance(value, str) and value in choices


def _now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def new_state(goal='prepare', target=None, mode='workflow'):
    if goal not in GOALS or mode not in {'standalone', 'workflow'}:
        raise ValueError('Unsupported goal or mode')
    first = {'inventory': 'inventory', 'explore': 'direction' if mode == 'standalone' else 'inventory', 'resume': 'resume', 'mock': 'practice', 'review': 'review', 'offer': 'offer'}.get(goal, 'preparation' if target or mode == 'standalone' else 'inventory')
    state = {'schema_version': 1, 'created_at': _now(), 'updated_at': _now(), 'events': []}
    state.update({v: {} for v in KINDS.values()})
    state['workflow'] = {'goal': goal, 'target': target, 'mode': mode, 'current_stage': first, 'stages': {s: {'status': 'pending', 'reason': ''} for s in STAGES}}
    return state


def _list_refs(record, field, records, errors, label):
    values = record.get(field, [])
    if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
        errors.append(f'{label}: {field} must be a list of ids')
        return []
    for value in values:
        if value not in records:
            errors.append(f'{label}: unknown {field} id {value}')
    return values


def validate_state(state):
    if not isinstance(state, dict) or state.get('schema_version') != 1:
        return ['Unsupported or missing schema_version']
    errors = []
    for field in KINDS.values():
        if not isinstance(state.get(field), dict):
            errors.append(f'{field} must be an id-keyed object')
    if errors:
        return errors
    workflow = state.get('workflow', {})
    if not isinstance(workflow, dict):
        return ['workflow must be an object']
    if not _choice(workflow.get('goal'), GOALS) or not _choice(workflow.get('mode'), {'standalone', 'workflow'}):
        errors.append('Invalid workflow goal or mode')
    if workflow.get('target') is not None and not isinstance(workflow['target'], str):
        errors.append('workflow target must be a string or null')
    if not isinstance(state.get('events'), list) or any(not isinstance(e, dict) for e in state.get('events', [])):
        errors.append('events must be a list of objects')
    if workflow.get('current_stage') not in STAGES:
        errors.append('Invalid current_stage')
    stages = workflow.get('stages', {})
    if not isinstance(stages, dict):
        errors.append('stages must be an object')
    else:
        for stage in STAGES:
            if stage == 'resume' and stage not in stages and workflow.get('current_stage') != stage:
                continue
            r = stages.get(stage)
            if not isinstance(r, dict) or not _choice(r.get('status'), STAGE_STATES):
                errors.append(f'Invalid stage status: {stage}')
            elif 'pending_question' in r and (r['status'] not in {'in_progress', 'waiting_for_user'} or not isinstance(r['pending_question'], str) or not r['pending_question'].strip()):
                errors.append(f'Invalid pending question: {stage}')
    for collection in KINDS.values():
        for ident, record in state[collection].items():
            if not isinstance(ident, str) or not ident or not isinstance(record, dict) or record.get('id') != ident:
                errors.append(f'Invalid record identity in {collection}: {ident}')
    if errors:
        return errors
    # Validate collection shapes before any cross-record semantic checks.
    for collection, fields in {'facts': {'source_ids': 'sources'}, 'capabilities': {'fact_ids': 'facts', 'observation_ids': 'observations'}, 'observations': {'capability_ids': 'capabilities'}, 'artifacts': {'fact_ids': 'facts', 'source_ids': 'sources', 'attributed_fact_ids': 'facts'}}.items():
        for ident, record in state[collection].items():
            for field, target in fields.items():
                _list_refs(record, field, state[target], errors, ident)
            for flag in ('needs_review',):
                if flag in record and not isinstance(record[flag], bool):
                    errors.append(f'{ident}: {flag} must be boolean')
    for collection, history in (('facts', 'revisions'), ('sources', 'versions')):
        for ident, record in state[collection].items():
            if history in record and (not isinstance(record[history], list) or any(not isinstance(v, dict) for v in record[history])):
                errors.append(f'{ident}: {history} must be a list of objects')
    for ident, fact in state['facts'].items():
        if 'locator' in fact and (fact['locator'] is not None and not isinstance(fact['locator'], str)):
            errors.append(f'{ident}: locator must be text')
        if 'evidence_locations' not in fact:
            continue
        locations = fact['evidence_locations']
        if not isinstance(locations, list) or not locations or any(
            not isinstance(loc, dict) or not isinstance(loc.get('source_id'), str)
            or loc['source_id'] not in fact.get('source_ids', [])
            or not isinstance(loc.get('locator'), str) or not loc['locator'].strip()
            for loc in locations
        ):
            errors.append(f'{ident}: evidence_locations need registered source IDs and locators')
    if errors:
        return errors
    for ident, source in state['sources'].items():
        _list_refs(source, 'project_ids', state['projects'], errors, ident)
        if not _choice(source.get('kind'), {'material', 'resume', 'user_statement', 'research', 'jd', 'generated'}):
            errors.append(f'{ident}: invalid source kind')
        digest = source.get('sha256')
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            errors.append(f'{ident}: invalid sha256')
    for ident, fact in state['facts'].items():
        if not _choice(fact.get('status'), FACT_STATES) or not isinstance(fact.get('text'), str) or not fact.get('text', '').strip():
            errors.append(f'{ident}: invalid fact text or status')
        refs = _list_refs(fact, 'source_ids', state['sources'], errors, ident)
        if _choice(fact.get('status'), {'confirmed', 'resume_claim'}):
            if not refs:
                errors.append(f'{ident}: historical fact requires a source')
            elif all(state['sources'].get(r, {}).get('kind') == 'generated' for r in refs):
                errors.append(f'{ident}: generated text cannot confirm history')
        if fact.get('project_id') is not None and (not isinstance(fact['project_id'], str) or fact['project_id'] not in state['projects']):
            errors.append(f'{ident}: unknown project_id')
    for ident, cap in state['capabilities'].items():
        _list_refs(cap, 'fact_ids', state['facts'], errors, ident)
        obs_ids = _list_refs(cap, 'observation_ids', state['observations'], errors, ident)
        if not _choice(cap.get('assessment'), {'provisional', 'observed'}) or not isinstance(cap.get('name'), str) or not cap.get('name', '').strip():
            errors.append(f'{ident}: invalid capability assessment or name')
        if cap.get('assessment') == 'observed' and not any(state['observations'].get(o, {}).get('assistance') == 'independent' and ident in state['observations'].get(o, {}).get('capability_ids', []) for o in obs_ids):
            errors.append(f'{ident}: observed capability requires independent actual observation')
    for ident, obs in state['observations'].items():
        _list_refs(obs, 'capability_ids', state['capabilities'], errors, ident)
        if not _choice(obs.get('assistance'), {'independent', 'prompted', 'demonstrated'}) or not _choice(obs.get('kind'), {'practice', 'mock', 'real_interview'}) or not isinstance(obs.get('excerpt'), str) or not obs.get('excerpt', '').strip():
            errors.append(f'{ident}: invalid observation or missing actual excerpt')
    for ident, artifact in state['artifacts'].items():
        facts = _list_refs(artifact, 'fact_ids', state['facts'], errors, ident)
        _list_refs(artifact, 'source_ids', state['sources'], errors, ident)
        if artifact.get('target_id') is not None and (not isinstance(artifact['target_id'], str) or artifact['target_id'] not in state['targets']):
            errors.append(f'{ident}: unknown target_id')
        path = artifact.get('path', '')
        if not isinstance(path, str) or not path or '\\' in path or PurePosixPath(path).is_absolute() or '..' in PurePosixPath(path).parts or ':' in path:
            errors.append(f'{ident}: artifact path must be workspace-relative without traversal')
        if not _choice(artifact.get('status'), {'draft', 'complete', 'stale'}):
            errors.append(f'{ident}: invalid artifact status')
        final_history = artifact.get('status') == 'complete' and is_historical(artifact)
        if final_history:
            for fid in facts:
                fact = state['facts'].get(fid, {})
                if not _choice(fact.get('status'), {'confirmed', 'resume_claim'}) or fact.get('needs_review'):
                    errors.append(f'{ident}: {fid} cannot enter final historical output')
                if fact.get('status') == 'resume_claim' and fid not in artifact.get('attributed_fact_ids', []):
                    errors.append(f'{ident}: resume_claim {fid} must be attributed')
        errors.extend(f'{ident}: {error}' for error in validate_claim_audit(state, artifact, final=final_history))
    if not errors and 'resume_workspace' in state:
        from .resumes import validate_resume_records

        errors.extend(validate_resume_records(state))
    return errors


def _commit(original, candidate, event):
    errors = validate_state(candidate)
    if errors:
        raise ValueError('; '.join(errors))
    candidate['updated_at'] = _now()
    candidate['events'] = (candidate.get('events', []) + [{'at': _now(), 'action': event}])[-1000:]
    original.clear()
    original.update(candidate)


def _invalidate(state, fact_ids, source_ids=()):
    affected = set(fact_ids)
    for fid, fact in state['facts'].items():
        if set(fact.get('source_ids', [])) & set(source_ids):
            affected.add(fid)
            fact['needs_review'] = True
    for cap in state['capabilities'].values():
        if affected.intersection(cap.get('fact_ids', [])):
            cap['needs_review'] = True
    for artifact in state['artifacts'].values():
        if affected.intersection(artifact.get('fact_ids', [])) or set(source_ids).intersection(artifact.get('source_ids', [])):
            artifact['status'] = 'stale'


def register_source(state, source):
    if not isinstance(source, dict):
        raise ValueError('source must be an object')
    data = copy.deepcopy(source)
    data['id'] = data.get('id') or data.get('source_id')
    candidate = copy.deepcopy(state)
    ident = data.get('id')
    if not isinstance(ident, str) or not ident:
        raise ValueError('source id is required')
    previous = candidate['sources'].get(ident)
    supplied = data
    data = {**(previous or {}), **supplied}
    if data.get('kind') == 'user_statement' and 'sha256' not in supplied and isinstance(data.get('text'), str):
        data['sha256'] = hashlib.sha256(data['text'].encode()).hexdigest()
    if previous and any(previous.get(k) != data.get(k) for k in ('sha256', 'kind', 'path', 'text')):
        data['versions'] = previous.get('versions', []) + [{'sha256': previous.get('sha256'), 'path': previous.get('path'), 'superseded_at': _now()}]
        _invalidate(candidate, (), [ident])
    candidate['sources'][ident] = data
    _commit(state, candidate, 'source:' + ident)


def upsert_record(state, kind, record):
    if kind == 'source':
        return register_source(state, record)
    if kind not in KINDS or not isinstance(record, dict) or not isinstance(record.get('id'), str) or not record.get('id'):
        raise ValueError('Unsupported record kind or missing id')
    candidate = copy.deepcopy(state)
    ident, field = record['id'], KINDS[kind]
    old = candidate[field].get(ident, {})
    updated = {**old, **copy.deepcopy(record)}
    if kind == 'artifact' and updated.get('status') == 'complete' and is_historical(updated):
        changed_scope = any(old.get(key) != updated.get(key)
                            for key in ('kind', 'path', 'fact_ids', 'source_ids', 'attributed_fact_ids'))
        if (old.get('status') != 'complete' or changed_scope) and record.get('claim_audit') is None:
            raise ValueError('Complete historical artifact requires a fresh claim audit')
        updated.pop('legacy_review_required', None)
    if kind == 'fact' and old and updated != old:
        _invalidate(candidate, [ident])
        updated['revisions'] = old.get('revisions', []) + [{k: v for k, v in old.items() if k != 'revisions'}]
    if kind == 'target':
        if 'active' in updated and not isinstance(updated['active'], bool):
            raise ValueError('Target active must be boolean')
        if old and any(old.get(k) != updated.get(k) for k in set(old) | set(updated) if k != 'active'):
            for artifact in candidate['artifacts'].values():
                if artifact.get('target_id') == ident:
                    artifact['status'] = 'stale'
        if record.get('active') is True:
            for target in candidate['targets'].values():
                target['active'] = False
            candidate['workflow']['target'] = ident
    candidate[field][ident] = updated
    _commit(state, candidate, kind + ':' + ident)


def set_stage(state, stage, status, reason='', *, pending_question=None):
    if stage not in STAGES or status not in STAGE_STATES:
        raise ValueError('Unsupported stage or status')
    if status == 'skipped' and not reason:
        raise ValueError('A skipped stage needs a reason')
    candidate = copy.deepcopy(state)
    candidate['workflow']['current_stage'] = stage
    progress = {'status': status, 'reason': reason}
    if pending_question is None and status in {'in_progress', 'waiting_for_user'}:
        pending_question = candidate['workflow']['stages'].get(stage, {}).get('pending_question')
    if pending_question is not None:
        progress['pending_question'] = pending_question
    candidate['workflow']['stages'][stage] = progress
    _commit(state, candidate, f'stage:{stage}:{status}')


def next_action(state):
    errors = validate_state(state)
    if errors:
        raise ValueError('; '.join(errors))
    w = state['workflow']
    current = w['current_stage']
    status = w['stages'][current]['status']
    done = False
    if status in {'completed', 'skipped'}:
        if w['mode'] == 'standalone' or current == 'offer':
            done = True
        else:
            candidates = [
                s for s in STAGES[STAGES.index(current) + 1:]
                if s != 'resume' and not (w.get('target') and s in {'direction', 'target'})
            ]
            current = next((s for s in candidates if w['stages'][s]['status'] not in {'completed', 'skipped'}), current)
            status = w['stages'][current]['status']
    instructions = {'inventory': 'Read selected materials; separate project facts, personal contributions and unknowns.', 'direction': 'Use capability evidence to propose testable directions; verify market assumptions separately.', 'target': 'Check the chosen role, level and consequential unknowns.', 'resume': 'Edit or assemble the requested resume and preserve the chosen version.', 'preparation': 'Deliver a useful role-specific V0 and preserve submitted resume facts.', 'practice': 'Ask one relevant question and wait; do not generate a candidate response.', 'review': 'Use actual responses or attributed recollections; prescribe the next exercise.', 'offer': 'Compare guarantees, variables and user priorities; prepare negotiation without sending.'}
    return {'stage': current, 'status': status, 'done': done, 'needs_user': not done and (status == 'waiting_for_user' or current == 'practice' or (current == 'target' and not w.get('target'))), 'instruction': 'Requested task completed; offer a handoff without starting it.' if done else instructions[current]}


def handoff_summary(state, workspace=None):
    """Project the saved state for read-only resumption and source reconciliation."""
    from .resumes import resume_summary
    from .retests import practice_handoff

    action = next_action(state)
    workflow = state['workflow']
    stage = workflow['stages'][action['stage']]
    scoped_practice = practice_handoff(state)
    pending_question = stage.get('pending_question')
    if scoped_practice['pending_retests']:
        pending_question = scoped_practice['pending_question']
        action = {
            'stage': 'practice', 'status': 'waiting_for_user', 'done': False, 'needs_user': True,
            'instruction': ('Resume the scoped prompt and wait for the candidate answer.' if pending_question
                            else 'Select the requested interview round before presenting a pending prompt.'),
        }
    resume = resume_summary(state, workspace, workflow.get('target')) if workflow.get('target') else None
    review = []
    for fact in state['facts'].values():
        if not fact.get('needs_review') and fact['status'] not in {'unknown', 'conflict'}:
            continue
        locator = fact.get('locator')
        sources = []
        for source_id in fact.get('source_ids', []):
            source = state['sources'][source_id]
            versions = source.get('versions', [])
            evidence = {'id': source_id, 'path': source.get('path'), 'sha256': source['sha256']}
            if versions:
                evidence['previous_sha256'] = versions[-1].get('sha256')
            segments = source.get('segments')
            if locator and isinstance(segments, list):
                match = next((s for s in segments if isinstance(s, dict) and s.get('locator') == locator), None)
                if match and isinstance(match.get('text'), str):
                    evidence['current_segment'] = {'locator': locator, 'text': match['text'][:500], 'truncated': len(match['text']) > 500}
            sources.append(evidence)
        row = {'id': fact['id'], 'text': fact['text'], 'status': fact['status'],
               'needs_review': fact.get('needs_review', False), 'locator': locator, 'sources': sources}
        if 'evidence_locations' in fact:
            row['current_locations'] = [{**item, 'excerpt': item['excerpt'][:500]}
                                        for item in fact_locations(state, fact)]
        review.append(row)
    affected = [
        {key: artifact[key] for key in ('id', 'path', 'kind', 'target_id', 'fact_ids', 'source_ids') if key in artifact}
        for artifact in state['artifacts'].values() if artifact['status'] == 'stale'
    ]
    return {
        'schema_version': state['schema_version'],
        'target': workflow.get('target'),
        'next_action': action,
        'pending_question': pending_question,
        'pending_retests': scoped_practice['pending_retests'],
        'resume': resume,
        'review_facts': review,
        'affected_artifacts': affected,
    }


def inventory_summary(state):
    """Present registered coverage and candidate-declared project associations."""
    projects = {project['id']: {'id': project['id'], 'name': project.get('name', project['id']),
                                'source_ids': [], 'fact_ids': []}
                for project in state['projects'].values()}
    sources = []
    for source in state['sources'].values():
        ids = source.get('project_ids', [])
        for project_id in ids:
            projects[project_id]['source_ids'].append(source['id'])
        sources.append({key: source[key] for key in ('id', 'kind', 'path', 'sha256', 'format', 'status',
                                                    'warnings', 'project_ids', 'versions') if key in source})
    conflicts = []
    for fact in state['facts'].values():
        if fact.get('project_id'):
            projects[fact['project_id']]['fact_ids'].append(fact['id'])
        if fact['status'] == 'conflict':
            conflicts.append({key: fact[key] for key in ('id', 'text', 'project_id', 'source_ids', 'locator') if key in fact})
    return {'projects': list(projects.values()), 'sources': sources, 'conflicts': conflicts,
            'revision_preview': handoff_summary(state)}


def load_state(path):
    p = Path(path)
    if p.is_symlink() or p.stat().st_size > MAX_STATE_BYTES:
        raise ValueError('State must be a bounded regular file, not a symlink')
    with p.open(encoding='utf-8') as handle:
        state = json.load(handle)
    if isinstance(state, dict) and isinstance(state.get('artifacts'), dict):
        for artifact in state['artifacts'].values():
            if isinstance(artifact, dict) and artifact.get('status') == 'complete' and is_historical(artifact) and 'claim_audit' not in artifact:
                artifact['status'] = 'draft'
                artifact['legacy_review_required'] = True
    errors = validate_state(state)
    if errors:
        raise ValueError('; '.join(errors))
    return state


def save_state(path, state):
    errors = validate_state(state)
    if errors:
        raise ValueError('; '.join(errors))
    content = (json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')
    if len(content) > MAX_STATE_BYTES:
        raise ValueError('State exceeds size limit; split material scope or reduce stored extraction detail')
    p = Path(path)
    if p.is_symlink():
        raise ValueError('Refusing to replace a symlink state')
    p.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(mode='wb', dir=p.parent, prefix='.' + p.name, delete=False) as handle:
            temp_name = handle.name
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, p)
    finally:
        if temp_name and Path(temp_name).exists():
            Path(temp_name).unlink()
