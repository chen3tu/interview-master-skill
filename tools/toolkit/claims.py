"""Structural audit of declared historical claims and exact text versions."""

import hashlib


CATEGORIES = {'role', 'scope', 'action', 'result', 'causality'}
VERDICTS = {'supported', 'pending', 'conflict'}
HISTORY_KINDS = {'resume', 'spoken_answer', 'historical_answer'}
SOURCE_HISTORY = {'material', 'resume', 'user_statement'}
MAX_AUDIT_DOCUMENT_BYTES = 1024 * 1024


def is_historical(artifact):
    kind = artifact.get('kind')
    return isinstance(kind, str) and kind in HISTORY_KINDS


def fact_locations(state, fact):
    """Return evidence from the current declared source and locator."""
    result = []
    locations = fact.get('evidence_locations')
    if locations is None:
        locations = [{'source_id': source_id, 'locator': fact.get('locator')}
                     for source_id in fact.get('source_ids', [])]
    for location in locations:
        source_id, locator = location['source_id'], location['locator']
        source = state['sources'].get(source_id, {})
        if source.get('kind') not in SOURCE_HISTORY:
            continue
        segments = source.get('segments')
        if isinstance(segments, list):
            excerpt = next((s.get('text') for s in segments if isinstance(s, dict) and s.get('locator') == locator), None)
        elif source.get('kind') == 'user_statement' and (locator in {None, 'user statement'}):
            locator = 'user statement'
            excerpt = source.get('text')
        else:
            # Hosts can register an exact quotation from an independently inspected document.
            excerpt = fact.get('quote') if len(fact.get('source_ids', [])) == 1 else None
        if isinstance(locator, str) and locator.strip() and isinstance(excerpt, str) and excerpt.strip():
            result.append({'fact_id': fact['id'], 'source_id': source_id, 'path': source.get('path'),
                           'sha256': source.get('sha256'), 'locator': locator, 'excerpt': excerpt})
    return result


def _fact_has_evidence(state, fact):
    locations = fact_locations(state, fact)
    return bool(locations) and len(locations) >= len(fact.get('evidence_locations', []))


def validate_claim_audit(state, artifact, *, final):
    audit = artifact.get('claim_audit')
    if audit is None:
        return ['complete historical artifact requires a claim audit'] if final else []
    if not isinstance(audit, dict) or not isinstance(audit.get('claims'), list):
        return ['claim audit requires a claims list']
    errors = []
    digest = audit.get('document_sha256')
    if final or digest is not None:
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            errors.append('claim audit requires a valid document_sha256')
    reviewed = audit.get('coverage_reviewed')
    if reviewed is not None and not isinstance(reviewed, bool):
        errors.append('claim audit coverage_reviewed must be boolean')
    if final and (reviewed is not True or not audit['claims']):
        errors.append('complete historical claim audit requires nonempty reviewed claims')
    registered = set(artifact.get('fact_ids', []))
    covered = set()
    for index, claim in enumerate(audit['claims'], 1):
        label = f'claim audit row {index}'
        if not isinstance(claim, dict) or not isinstance(claim.get('text'), str) or not claim['text'].strip():
            errors.append(f'{label}: exact claim text is required')
            continue
        category, verdict = claim.get('category'), claim.get('verdict')
        if not isinstance(category, str) or category not in CATEGORIES or not isinstance(verdict, str) or verdict not in VERDICTS:
            errors.append(f'{label}: invalid category or verdict')
            continue
        refs = claim.get('fact_ids', [])
        if not isinstance(refs, list) or any(not isinstance(ref, str) or ref not in registered or ref not in state['facts'] for ref in refs):
            errors.append(f'{label}: references must be registered artifact fact_ids')
            continue
        covered.update(refs)
        if final and (verdict != 'supported' or not refs):
            errors.append(f'{label}: completed claims must be supported by registered facts')
        if final and any(not _fact_has_evidence(state, state['facts'][ref]) for ref in refs):
            errors.append(f'{label}: each fact needs a current source location and excerpt')
    if final and (not registered or covered != registered):
        errors.append('complete historical claim audit must cover all registered fact_ids')
    return errors


def audit_document(state, artifact, workspace):
    """Read, but never update, the registered UTF-8 Markdown/text file."""
    audit = artifact.get('claim_audit') or {}
    claims = audit.get('claims', [])
    result = {'artifact_id': artifact['id'], 'status': artifact['status'], 'document_matches': False,
              'coverage_reviewed': audit.get('coverage_reviewed', False), 'claims': [], 'issues': [],
              'scope': 'Declared links and text version only; semantic support and claim completeness require review'}
    if not audit:
        result['issues'].append('no claim audit has been registered')
        return result
    path = workspace / artifact['path']
    try:
        if not path.resolve().is_relative_to(workspace) or path.is_symlink() or not path.is_file():
            raise ValueError('audit artifact must be a regular file in the workspace')
        if path.suffix.lower() not in {'.md', '.txt'} or path.stat().st_size > MAX_AUDIT_DOCUMENT_BYTES:
            raise ValueError('audit artifact must be bounded UTF-8 Markdown or text')
        with path.open('rb') as handle:
            raw = handle.read(MAX_AUDIT_DOCUMENT_BYTES + 1)
        if len(raw) > MAX_AUDIT_DOCUMENT_BYTES:
            raise ValueError('audit artifact exceeds size limit')
        body = raw.decode('utf-8')
        if hashlib.sha256(raw).hexdigest() != audit.get('document_sha256'):
            result['issues'].append('artifact content changed or has no reviewed document hash')
        for claim in claims:
            if claim['text'] not in body:
                result['issues'].append('declared claim is not present in the artifact: ' + claim['text'])
        result['document_matches'] = not result['issues']
    except (OSError, ValueError) as exc:
        result['issues'].append(str(exc))
    for claim in claims:
        sources = [item for fact_id in claim.get('fact_ids', []) for item in fact_locations(state, state['facts'][fact_id])]
        result['claims'].append({**claim, 'sources': sources})
    return result
