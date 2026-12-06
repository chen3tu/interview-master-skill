"""Persist an observed answer's transfer exercises in the existing practice state."""

import copy

from .state import set_stage, upsert_record


ASSISTANCE = ('independent', 'prompted', 'demonstrated')
QUALITY = ('weak', 'developing', 'meets', 'strong')


def list_retests(state):
    """Return declared exercises, including ones awaiting real answers."""
    exercises = []
    for observation in state['observations'].values():
        saved = observation.get('transfer_retests', {})
        if not isinstance(saved, dict) or any(not isinstance(item, dict) for item in saved.values()):
            raise ValueError('Observation transfer_retests must be an object of exercise records')
        exercises.extend(saved.values())
    return copy.deepcopy(exercises)


def _scope(exercise):
    return exercise.get('target_id'), exercise.get('round_id')


def practice_handoff(state):
    """Read the pending retests for the active target without clearing other rounds."""
    target = state['workflow'].get('target')
    pending = [
        {key: item[key] for key in ('id', 'prompt', 'target_id', 'round_id', 'resume_version_id')
         if key in item}
        for item in list_retests(state)
        if target and item.get('target_id') == target and item['status'] == 'waiting_for_user'
    ]
    return {
        'pending_question': pending[0]['prompt'] if len(pending) == 1 else None,
        'pending_retests': pending,
    }


def guard_practice_stage(state, stage, status, pending_question):
    """Prevent generic stage updates from losing an active retest's prompt."""
    if stage != 'practice':
        return
    active = next((item for item in list_retests(state)
                   if item['status'] == 'waiting_for_user' and _scope(item) == (None, None)), None)
    if active and (status not in {'in_progress', 'waiting_for_user'} or pending_question not in (None, active['prompt'])):
        raise ValueError('Use retest answer or withdraw to resolve the active prompt')
    if practice_handoff(state)['pending_retests'] and pending_question is not None:
        raise ValueError('Use a scoped retest to save a new question for this target')


def _required_text(request, field):
    value = request.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{field} must be nonempty text')
    return value


def _choice(request, field, choices, default=None):
    value = request.get(field, default)
    if value not in choices:
        raise ValueError(f'{field} must be one of: {", ".join(choices)}')
    return value


def _save_exercise(state, exercise):
    original_id = exercise['original_observation_id']
    existing = state['observations'][original_id].get('transfer_retests', {})
    upsert_record(state, 'observation', {
        'id': original_id,
        'transfer_retests': {**existing, exercise['id']: exercise},
    })


def _queue(state, request, exercise_id, existing):
    original_id = _required_text(request, 'original_observation_id')
    capability_id = _required_text(request, 'capability_id')
    original = state['observations'].get(original_id)
    if not original or capability_id not in original.get('capability_ids', []):
        raise ValueError('Original observation must exist and reference this capability')
    exercise = {
        'id': exercise_id,
        'original_observation_id': original_id,
        'capability_id': capability_id,
        'prompt': _required_text(request, 'prompt'),
        'changed_constraint': _required_text(request, 'changed_constraint'),
        'criteria': _required_text(request, 'criteria'),
        'feedback': _required_text(request, 'feedback'),
        'status': 'queued',
        'assistance': 'independent',
    }
    for field in ('target_id', 'round_id', 'resume_version_id'):
        if field in request:
            exercise[field] = _required_text(request, field)
    target = exercise.get('target_id')
    if target is not None and target not in state['targets']:
        raise ValueError('Retest target must reference a recorded target')
    if not target and ('round_id' in exercise or 'resume_version_id' in exercise):
        raise ValueError('Retest round and resume version require a target')
    version = exercise.get('resume_version_id')
    if version and not existing:
        records = state.get('resume_workspace', {})
        drafts = records.get('drafts', {})
        submission_matches = any(row['target_id'] == target and
                                 drafts[row['resume_id']]['revisions'][row['revision_id']]['artifact_id'] == version
                                 for row in records.get('submissions', {}).values())
        target_matches = any(draft['target_id'] == target and
                             any(row['artifact_id'] == version for row in draft['revisions'].values())
                             for draft in drafts.values())
        selected = records.get('selected', {}).get(target)
        selected_matches = bool(selected and
                                drafts[selected['resume_id']]['revisions'][selected['revision_id']]['artifact_id'] == version)
        if not (submission_matches or target_matches or selected_matches):
            raise ValueError('Retest resume_version_id must reference a resume artifact for this target')
    if existing:
        fields = (set(exercise) | set(existing)) - {
            'status', 'assistance', 'response_observation_id', 'withdrawal_reason'
        }
        if any(exercise.get(field) != existing.get(field) for field in fields):
            raise ValueError('Retest id already exists with different details')
        return existing
    _save_exercise(state, exercise)
    return exercise


def _answer(state, exercise, request):
    observation_id = _required_text(request, 'observation_id')
    assistance = _choice(request, 'assistance', ASSISTANCE, exercise['assistance'])
    assistance = max((assistance, exercise['assistance']), key=ASSISTANCE.index)
    answer = {
        'id': observation_id,
        'kind': 'practice',
        'capability_ids': [exercise['capability_id']],
        'assistance': assistance,
        'excerpt': _required_text(request, 'excerpt'),
        'locator': _required_text(request, 'locator'),
        'retest_id': exercise['id'],
        'original_observation_id': exercise['original_observation_id'],
        'quality': _choice(request, 'quality', QUALITY),
        'feedback': _required_text(request, 'feedback'),
    }
    answer.update({field: exercise[field] for field in ('target_id', 'round_id', 'resume_version_id')
                   if field in exercise})
    prior = state['observations'].get(observation_id)
    if exercise['status'] in {'assessed', 'assisted'}:
        if exercise['response_observation_id'] == observation_id and prior and all(prior.get(k) == v for k, v in answer.items()):
            return exercise
        raise ValueError('Retest already has a response; use a fresh variation for another attempt')
    _require_active(state, exercise)
    if prior:
        raise ValueError('Response must use a new observation id')
    upsert_record(state, 'observation', answer)
    capability_id = exercise['capability_id']
    observation_ids = state['capabilities'][capability_id].get('observation_ids', [])
    upsert_record(state, 'capability', {
        'id': capability_id, 'observation_ids': [*observation_ids, observation_id],
    })
    exercise.update({
        'assistance': assistance,
        'response_observation_id': observation_id,
        'status': 'assessed' if assistance == 'independent' else 'assisted',
    })
    if _scope(exercise) == (None, None):
        set_stage(state, 'practice', 'completed', 'Retest response received')
    return exercise


def _require_active(state, exercise):
    practice = state['workflow']['stages']['practice']
    legacy_prompt_matches = _scope(exercise) != (None, None) or practice.get('pending_question') == exercise['prompt']
    if exercise['status'] != 'waiting_for_user' or not legacy_prompt_matches:
        raise ValueError('Start and present this retest before recording assistance or an answer')


def apply_retest(state, request):
    """Apply one explicit action. The caller writes the updated state once."""
    if not isinstance(request, dict):
        raise ValueError('Retest input must be an object')
    action = _choice(request, 'action', ('queue', 'start', 'assist', 'answer', 'withdraw'))
    exercise_id = _required_text(request, 'id')
    exercises = list_retests(state)
    exercise = next((item for item in exercises if item['id'] == exercise_id), None)
    candidate = copy.deepcopy(state)
    if action == 'queue':
        exercise = _queue(candidate, request, exercise_id, exercise)
    elif exercise is None:
        raise ValueError('Unknown retest id')
    elif action == 'start':
        practice = state['workflow']['stages']['practice']
        if exercise['status'] == 'waiting_for_user':
            _require_active(state, exercise)
            return exercise
        if exercise['status'] != 'queued':
            raise ValueError('Only a queued retest can start')
        scope = _scope(exercise)
        legacy_pending = scope == (None, None) and practice.get('pending_question')
        scoped_pending = any(item['status'] == 'waiting_for_user' and _scope(item) == scope for item in exercises)
        if legacy_pending or scoped_pending:
            raise ValueError('Resolve the current pending practice question before starting a retest')
        exercise['status'] = 'waiting_for_user'
        if scope == (None, None):
            set_stage(candidate, 'practice', 'waiting_for_user', 'Retest awaiting response', pending_question=exercise['prompt'])
        _save_exercise(candidate, exercise)
    elif action == 'assist':
        _require_active(state, exercise)
        assistance = _choice(request, 'assistance', ASSISTANCE[1:])
        if ASSISTANCE.index(assistance) > ASSISTANCE.index(exercise['assistance']):
            exercise['assistance'] = assistance
            _save_exercise(candidate, exercise)
    elif action == 'withdraw':
        reason = _required_text(request, 'reason')
        if exercise['status'] == 'skipped' and exercise.get('withdrawal_reason') == reason:
            return exercise
        if exercise['status'] == 'waiting_for_user':
            _require_active(state, exercise)
            if _scope(exercise) == (None, None):
                set_stage(candidate, 'practice', 'skipped', reason)
        elif exercise['status'] != 'queued':
            raise ValueError('Only an unanswered retest can be withdrawn')
        exercise.update({'status': 'skipped', 'withdrawal_reason': reason})
        _save_exercise(candidate, exercise)
    else:
        exercise = _answer(candidate, exercise, request)
        if candidate != state:
            _save_exercise(candidate, exercise)
    if candidate != state:
        state.clear()
        state.update(candidate)
    return exercise
