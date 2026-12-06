"""Keep editable resume drafts, verified version files, and submission snapshots."""

import copy
import hashlib
import os
import re
import tempfile
from pathlib import Path

from .claims import MAX_AUDIT_DOCUMENT_BYTES, audit_document
from .state import upsert_record

_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}\Z")
_EDIT_FIELDS = {"section_id", "section_title", "entry_id", "text", "fact_ids"}
_MAX_SNAPSHOT_BYTES = 16 * 1024 * 1024


def _id(value, label):
    if not isinstance(value, str) or not _ID_PATTERN.fullmatch(value):
        raise ValueError(f'{label} must be a safe ID (letters, digits, ".", "_" or "-")')
    return value


def _text(value, label):
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"{label} must be nonempty text")
    return value


def _heading(value, label):
    result = _text(value, label).strip()
    if len(result.splitlines()) != 1:
        raise ValueError(f"{label} must be on one line")
    return result


def _hash(body):
    return hashlib.sha256(body).hexdigest()


def _bounded_file(path, max_bytes):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular input file, not a symlink")
    with path.open("rb") as handle:
        data = handle.read(max_bytes + 1)
    if not data or len(data) > max_bytes:
        raise ValueError("Input file is empty or exceeds the resume file size limit")
    return data


def _safe_path(workspace, relative):
    path = workspace / relative
    if not path.resolve().is_relative_to(workspace) or path.is_symlink():
        raise ValueError("Resume output path escapes the workspace or is a symlink")
    return path


def _publish_bytes(workspace, relative, body):
    """Create a version file without overwriting any existing bytes."""
    path = _safe_path(workspace, relative)
    if path.exists():
        if _bounded_file(path, len(body)) != body:
            raise ValueError(f"Version file {relative} already exists with different content")
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".resume-", delete=False) as handle:
            temp = Path(handle.name)
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temp, path)
        if _bounded_file(path, len(body)) != body:
            raise ValueError("Resume file could not be verified after writing")
        return True
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def _target(state, request):
    target_id = request.get("target_id")
    if not isinstance(target_id, str) or target_id not in state["targets"]:
        raise ValueError("Record target_id before selecting or submitting a resume")
    return target_id


def _fact_ids(values, state):
    if not isinstance(values, list) or any(
        not isinstance(value, str) or value not in state["facts"] for value in values
    ):
        raise ValueError("fact_ids must reference registered facts")
    return list(dict.fromkeys(values))


def _workspace_records(state):
    return state.setdefault("resume_workspace", {"drafts": {}, "selected": {}, "submissions": {}})


def _entry_index(draft):
    return {
        entry_id: entry
        for section in draft["sections"].values()
        for entry_id, entry in section["entries"].items()
    }


def _check_base(request, draft):
    base = request.get("base")
    if type(base) is not int or base != draft["generation"]:
        raise ValueError(f"Stale resume draft; current base is {draft['generation']}")


def _edit(state, records, request, resume_id):
    draft = records["drafts"].get(resume_id)
    if draft is None:
        target_id = request.get("target_id")
        if target_id is not None:
            _target(state, request)
        draft = {"id": resume_id, "target_id": target_id, "generation": 0,
                 "sections": {}, "revisions": {}}
    elif "target_id" in request and request["target_id"] != draft["target_id"]:
        raise ValueError("Create a separate resume to change the target")
    _check_base(request, draft)
    edits = request.get("edits")
    if not isinstance(edits, list) or not edits:
        raise ValueError("edits must be a nonempty list")
    owners = {
        entry_id: section_id
        for section_id, section in draft["sections"].items()
        for entry_id in section["entries"]
    }
    changed = False
    seen = set()
    for edit in edits:
        if not isinstance(edit, dict) or set(edit) - _EDIT_FIELDS:
            raise ValueError("Invalid fields in resume edit")
        section_id = _id(edit.get("section_id"), "section_id")
        entry_id = _id(edit.get("entry_id"), "entry_id")
        if entry_id in seen or owners.get(entry_id, section_id) != section_id:
            raise ValueError("Duplicate entry edit or attempt to move an existing entry")
        seen.add(entry_id)
        body = _text(edit.get("text"), "text")
        section = draft["sections"].get(section_id)
        if section is None:
            section = {"title": _heading(edit.get("section_title"), "section_title"), "entries": {}}
            draft["sections"][section_id] = section
        elif "section_title" in edit and edit["section_title"] != section["title"]:
            raise ValueError("section_title must match the existing section")
        old = section["entries"].get(entry_id, {})
        fact_ids = _fact_ids(edit.get("fact_ids", old.get("fact_ids", [])), state)
        if old.get("text") != body or old.get("fact_ids") != fact_ids:
            section["entries"][entry_id] = {
                "text": body,
                "fact_ids": fact_ids,
                "confirmed_sha256": old.get("confirmed_sha256") if old.get("text") == body else None,
            }
            changed = True
    if changed:
        draft["generation"] += 1
        records["drafts"][resume_id] = draft
    return {"draft": draft}


def _confirm(draft, request):
    _check_base(request, draft)
    index = _entry_index(draft)
    ids = request.get("entry_ids")
    if not isinstance(ids, list) or not ids:
        raise ValueError("entry_ids must be a nonempty list")
    changed = False
    for entry_id in ids:
        entry = index.get(_id(entry_id, "entry_id"))
        if entry is None:
            raise ValueError(f"Unknown resume entry: {entry_id}")
        digest = _hash(entry["text"].encode("utf-8"))
        if entry["confirmed_sha256"] != digest:
            entry["confirmed_sha256"] = digest
            changed = True
    if changed:
        draft["generation"] += 1
    return {"draft": draft}


def _assemble(state, workspace, draft, request, pending):
    revision_id = _id(request.get("revision_id"), "revision_id")
    base = request.get("base")
    title = _heading(request.get("title", "简历"), "title")
    existing = draft["revisions"].get(revision_id)
    default_order = existing["section_ids"] if existing is not None else list(draft["sections"])
    section_ids = request.get("section_ids", default_order)
    if not isinstance(section_ids, list):
        raise ValueError("section_ids must be a list of section IDs")
    section_ids = [_id(value, "section_id") for value in section_ids]
    if existing is not None:
        if (base, title, section_ids) != (existing["base"], existing["title"], existing["section_ids"]):
            raise ValueError("Resume revision ID already has different content or order")
        _read_revision(workspace, existing)
        return {"revision": existing}
    _check_base(request, draft)
    if sorted(section_ids) != sorted(draft["sections"]):
        raise ValueError("section_ids must include each existing section once")
    if not section_ids:
        raise ValueError("Add at least one resume entry before assembling")
    lines = [f"# {title}"]
    fact_ids = []
    entry_ids = []
    unconfirmed = []
    for section_id in section_ids:
        section = draft["sections"][section_id]
        lines.append(f"## {section['title']}")
        for entry_id, entry in section["entries"].items():
            text = entry["text"]
            lines.append(text)
            fact_ids.extend(entry["fact_ids"])
            entry_ids.append(entry_id)
            if entry["confirmed_sha256"] != _hash(text.encode("utf-8")):
                unconfirmed.append(entry_id)
    content = ("\n\n".join(lines) + "\n").encode("utf-8")
    if len(content) > MAX_AUDIT_DOCUMENT_BYTES:
        raise ValueError("Resume exceeds the existing historical document size limit")
    fact_ids = list(dict.fromkeys(fact_ids))
    source_ids = list(dict.fromkeys(
        source_id for fact_id in fact_ids for source_id in state["facts"][fact_id]["source_ids"]
    ))
    path = f"resumes/{draft['id']}/{revision_id}.md"
    artifact_id = f"resume:{draft['id']}:{revision_id}"
    if artifact_id in state["artifacts"]:
        raise ValueError("Resume revision artifact ID already exists")
    revision = {"id": revision_id, "base": base, "path": path, "title": title,
                "entry_ids": entry_ids, "section_ids": section_ids,
                "unconfirmed_entries": unconfirmed, "artifact_id": artifact_id,
                "sha256": _hash(content), "parent": next(reversed(draft["revisions"]), None)}
    draft["revisions"][revision_id] = revision
    upsert_record(state, "artifact", {
        "id": artifact_id, "kind": "resume", "path": path, "status": "draft",
        "target_id": draft["target_id"], "fact_ids": fact_ids, "source_ids": source_ids,
    })
    pending[path] = content
    return {"revision": revision}


def _read_revision(workspace, revision):
    data = _bounded_file(_safe_path(workspace, revision["path"]), MAX_AUDIT_DOCUMENT_BYTES)
    if _hash(data) != revision["sha256"]:
        raise ValueError("Resume body changed outside the toolkit; import edits as a new revision")
    return data


def _use_revision(state, records, workspace, draft, request, pending):
    target = _target(state, request)
    if draft["target_id"] not in (None, target):
        raise ValueError("Resume draft belongs to a different target")
    revision_id = _id(request.get("revision_id"), "revision_id")
    revision = draft["revisions"].get(revision_id)
    if revision is None:
        raise ValueError("Unknown resume revision")
    selected = {"resume_id": draft["id"], "revision_id": revision_id}
    if request["action"] == "select":
        submission_id = request.get("submission_id")
        if submission_id is not None:
            submission = records["submissions"].get(_id(submission_id, "submission_id"))
            if not submission or any(submission[key] != value for key, value in {
                **selected, "target_id": target,
            }.items()):
                raise ValueError("Submitted snapshot does not match the selected target and revision")
            selected["submission_id"] = submission_id
            _read_revision(workspace, {"path": submission["body_snapshot_path"], "sha256": submission["body_sha256"]})
        else:
            _read_revision(workspace, revision)
        records["selected"][target] = selected
        return {"selected": selected}
    submission_id = _id(request.get("submission_id"), "submission_id")
    prior = records["submissions"].get(submission_id)
    if prior is not None:
        if any(prior.get(key) != value for key, value in {**selected, "target_id": target}.items()):
            raise ValueError("Submission ID already belongs to a different resume revision or target")
        body = _bounded_file(_safe_path(workspace, prior["body_snapshot_path"]), MAX_AUDIT_DOCUMENT_BYTES)
        if _hash(body) != revision["sha256"]:
            raise ValueError("Stored submission body no longer matches its recorded hash")
    else:
        body = _read_revision(workspace, revision)
    body_path = f"resumes/.submitted/{submission_id}/body.md"
    submission = {
        **selected, "id": submission_id, "target_id": target,
        "body_snapshot_path": body_path, "body_sha256": revision["sha256"],
        "snapshot_status": "unavailable",
    }
    pending[body_path] = body
    for field in ("round_id", "external_ref"):
        if request.get(field) is not None:
            submission[field] = _text(request[field], field)
    source_file = request.get("source_file")
    if source_file is not None:
        source = Path(_text(source_file, "source_file")).expanduser()
        suffix = source.suffix.lower()
        if suffix not in {".docx", ".pdf", ".md", ".txt"}:
            raise ValueError("Submission must be a DOCX, PDF, Markdown or text file")
        if "external_ref" in submission:
            raise ValueError("Provide source_file or external_ref, not both")
        data = _bounded_file(source, _MAX_SNAPSHOT_BYTES)
        if suffix in {".md", ".txt"}:
            if data != body:
                raise ValueError("Submitted text differs from its resume revision; import it as a new revision")
            submission["body_check"] = "exact_text"
        elif suffix == ".docx":
            from .resume_docx import verify_docx

            order = request.get("section_order")
            if order is not None:
                if not isinstance(order, list) or any(not isinstance(item, str) for item in order):
                    raise ValueError("section_order must list the exported section headings")
                submission["section_order"] = order
            verify_docx(data, body.decode("utf-8"), section_order=order)
            submission["body_check"] = "verified_docx_text_order_links"
        else:
            submission["body_check"] = "pdf_bytes_only"
        relative = f"resumes/.submitted/{submission_id}/submitted{suffix}"
        submission.update(snapshot_path=relative, snapshot_sha256=_hash(data), snapshot_status="saved")
        pending[relative] = data
    if prior is not None and prior != submission:
        raise ValueError("Submission ID already has different details or bytes")
    records["submissions"][submission_id] = submission
    return {"submission": submission}


def apply_resume(state, request, workspace, save):
    """Publish a new file before saving the pointer, under the caller's state lock."""
    if not isinstance(request, dict) or request.get("action") not in {
        "edit", "confirm", "assemble", "select", "submit"
    }:
        raise ValueError("Unknown resume action")
    records = _workspace_records(state)
    resume_id = _id(request.get("resume_id"), "resume_id")
    action = request["action"]
    pending = {}
    if action == "edit":
        result = _edit(state, records, request, resume_id)
    else:
        draft = records["drafts"].get(resume_id)
        if draft is None:
            raise ValueError("Unknown resume draft")
        if action == "confirm":
            result = _confirm(draft, request)
        elif action == "assemble":
            result = _assemble(state, workspace, draft, request, pending)
        else:
            result = _use_revision(state, records, workspace, draft, request, pending)

    created = []
    try:
        for path, body in pending.items():
            if _publish_bytes(workspace, path, body):
                created.append(path)
        save(state)
    except BaseException:
        for path in reversed(created):
            _safe_path(workspace, path).unlink(missing_ok=True)
        raise
    return result


def validate_resume_records(state):
    """Validate extension records without hydrating legacy workspaces on reads."""
    records = state.get("resume_workspace")
    if records is None:
        return []
    if not isinstance(records, dict) or any(
        not isinstance(records.get(key), dict) for key in ("drafts", "selected", "submissions")
    ):
        return ["resume_workspace requires drafts, selected and submissions objects"]
    drafts = records["drafts"]
    errors = []
    for key, draft in drafts.items():
        if not isinstance(draft, dict) or draft.get("id") != key or any(
            not isinstance(draft.get(field), dict) for field in ("sections", "revisions")
        ):
            errors.append(f"{key}: malformed resume draft")
            continue
        if type(draft.get("generation")) is not int or draft["generation"] < 1:
            errors.append(f"{key}: invalid resume generation")
        target = draft.get("target_id")
        if target is not None and (not isinstance(target, str) or target not in state["targets"]):
            errors.append(f"{key}: invalid draft target")
        for section in draft["sections"].values():
            if not isinstance(section, dict) or not isinstance(section.get("entries"), dict):
                errors.append(f"{key}: malformed resume section")
                continue
            for entry in section["entries"].values():
                if not isinstance(entry, dict) or not isinstance(entry.get("text"), str) or (
                    not isinstance(entry.get("fact_ids"), list)
                ) or "confirmed_sha256" not in entry:
                    errors.append(f"{key}: malformed resume entry")
        for revision_id, revision in draft["revisions"].items():
            if not isinstance(revision, dict) or revision.get("id") != revision_id:
                errors.append(f"{key}: malformed resume revision")
                continue
            artifact_id = revision.get("artifact_id")
            artifact = state["artifacts"].get(artifact_id) if isinstance(artifact_id, str) else None
            if artifact is None or artifact["kind"] != "resume" or artifact["path"] != revision.get("path"):
                errors.append(f"{key}/{revision_id}: missing resume artifact")
    if errors:
        return errors
    for collection in ("selected", "submissions"):
        for key, row in records[collection].items():
            if not isinstance(row, dict) or not all(
                isinstance(row.get(field), str) for field in ("resume_id", "revision_id")
            ):
                errors.append(f"{key}: malformed resume {collection} record")
                continue
            draft = drafts.get(row["resume_id"])
            if draft is None or row["revision_id"] not in draft["revisions"]:
                errors.append(f"{key}: missing linked resume revision")
            target = key if collection == "selected" else row.get("target_id")
            if not isinstance(target, str) or target not in state["targets"]:
                errors.append(f"{key}: invalid resume target")
            if collection == "submissions" and row.get("id") != key:
                errors.append(f"{key}: invalid submission identity")
    return errors


def _summarize_revision(state, workspace, version):
    artifact = state["artifacts"][version["artifact_id"]]
    version["status"] = artifact["status"]
    if workspace is not None:
        try:
            _read_revision(workspace, version)
            version["document_matches"] = True
        except (OSError, ValueError):
            version["document_matches"] = False
        if artifact["status"] == "complete":
            audited = {**artifact, "path": version["path"]}
            version["audit_matches"] = audit_document(state, audited, workspace)["document_matches"]


def resume_summary(state, workspace, target_id=None):
    records = state.get("resume_workspace", {"drafts": {}, "selected": {}, "submissions": {}})
    result = copy.deepcopy(records)
    if workspace is not None:
        for submission in result["submissions"].values():
            if submission["snapshot_status"] != "saved":
                continue
            try:
                snapshot = _safe_path(workspace, submission["snapshot_path"])
                data = _bounded_file(snapshot, _MAX_SNAPSHOT_BYTES)
                submission["snapshot_matches"] = _hash(data) == submission["snapshot_sha256"]
            except (OSError, ValueError):
                submission["snapshot_matches"] = False
    if target_id is None:
        for draft in result["drafts"].values():
            for version in draft["revisions"].values():
                _summarize_revision(state, workspace, version)
        return result
    submissions = [item for item in result["submissions"].values() if item["target_id"] == target_id]
    explicitly_selected = result["selected"].get(target_id)
    if explicitly_selected is not None:
        chosen = explicitly_selected
        reason = "selected"
    elif len(submissions) == 1:
        chosen = submissions[0]
        reason = "submitted"
    elif len(submissions) > 1:
        return {"reason": "multiple_submissions", "submissions": submissions,
                "selected": result["selected"].get(target_id)}
    else:
        return {"reason": "unavailable", "submissions": []}
    revision = result["drafts"][chosen["resume_id"]]["revisions"][chosen["revision_id"]]
    _summarize_revision(state, workspace, revision)
    matching = [
        item for item in submissions
        if (item["resume_id"], item["revision_id"]) == (chosen["resume_id"], chosen["revision_id"])
    ]
    submission = next(
        (item for item in matching if item["id"] == chosen.get("submission_id")),
        matching[0] if len(matching) == 1 else None,
    )
    if submission is not None:
        revision["working_path"] = revision["path"]
        revision["path"] = submission["body_snapshot_path"]
        _summarize_revision(state, workspace, revision)
    return {"reason": reason, "resume_id": chosen["resume_id"], "revision": revision,
            "submission": submission, "submissions": submissions}
