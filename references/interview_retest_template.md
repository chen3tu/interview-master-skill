# Independent retest worksheet

Use one capability per card. Record evaluation only after an actual attributable response. The optional local [CLI](../tools/interview_toolkit.py) persists the queue with existing `toolkit-state.json` records. In a chat-only host, maintain equivalent fields and give the candidate a copyable handoff.

| Field | Fill from the actual practice |
|---|---|
| Starting observation | [ID / question / actual answer excerpt / source locator] |
| Assistance on starting attempt | [independent / prompted / demonstrated] |
| Capability and criterion | [capability ID or name / behavior to look for] |
| Coach feedback | [gap, evidence and recommended correction] |
| New question | [exact wording and the inputs the candidate receives] |
| Changed condition | [one changed constraint and why it makes the transfer observable] |
| Retest status | [queued / waiting for response / independently assessed / assisted / skipped at candidate request] |
| Assistance on this prompt | [independent / prompted / demonstrated] |
| Retest response | [new response ID / source locator / exact actual excerpt, or blank while pending] |
| Evaluation after response | [criterion-level evidence / quality / remaining gap / next drill] |

## Operating sequence

1. Run formal practice one question at a time. Record the candidate's actual words and what help they had. Pause into coaching when requested. Preserve the pending question verbatim, including unresolved follow-ups. A pause by itself changes no assistance level. Give coaching in the requested language.
2. Resume from the same stored prompt. Discuss the user-requested hold or language change outside the quoted prompt. If coaching has revealed an approach for that prompt, track it as prompted or demonstrated on the card or in the continuation summary. Resolve the current question by taking its actual answer or honoring the user's request to move on. Preserve the original observation.
3. Choose a fresh prompt with a material change. Fix the observable criteria before asking the question. Queue it while another question is pending or start it if practice is clear. Show only the exact prompt and inputs. If the candidate already saw the answer for the variation, choose a different unseen variation for an independent retest.
4. While waiting, either answer the user's coaching request and record its assistance on this prompt or preserve the original pending prompt on return. Count hints about a solution approach as `prompted` and showing a worked answer as `demonstrated`. Clarifying the wording without suggesting an approach can preserve independence.
5. When the candidate answers, save their actual excerpt under a new observation linked to the original and the criterion. Evaluate the response within the declared scope, retain counterevidence and choose the next drill. A weak response can still be independently observed. A coached response can help plan practice. Another fresh variation is required to assess independent performance after assistance.

## Optional local tool actions

Use the actual Skill path and candidate workspace. Register the capability and the real original observation through the existing `record` command. The original observation references this capability via `capability_ids`. Each command below uses a JSON file with one action object.

```sh
python3 /path/to/skill/tools/interview_toolkit.py retests --workspace /path/to/candidate
python3 /path/to/skill/tools/interview_toolkit.py retest --workspace /path/to/candidate --input /path/to/action.json
python3 /path/to/skill/tools/interview_toolkit.py handoff --workspace /path/to/candidate
```

| Action | Required input fields besides `action` and retest `id` | Effect |
|---|---|---|
| `queue` | `original_observation_id`, `capability_id`, `prompt`, `changed_constraint`, `criteria`, `feedback` | Creates a queued exercise linked to the baseline. The current pending question stays in place. |
| `start` | None | Opens a queued exercise as the exact pending question after the previous question is resolved. |
| `assist` | `assistance` (`prompted` or `demonstrated`) | Records assistance on the active exercise. |
| `answer` | `observation_id`, `excerpt`, `locator`, `quality` (`weak`, `developing`, `meets`, `strong`), `feedback`. Optional `assistance`. | Links the actual response to the original, completes the active prompt and reports whether the declared result was independent or assisted. |
| `withdraw` | `reason` | Skips a queued or active exercise at the candidate's request and preserves the card without a new observation. |

`retests` shows the queue, while `handoff` shows the active prompt. Future queued prompts and internal criteria are coaching material. When a retest is active, use `answer` for an actual response so its queue entry and stage advance together. Tools record declared excerpts, locators, help and assessment. The coach verifies them against the candidate's actual turns.

[First-funding coaching and cross-session retest example](examples/practice_first_funding_retest.md)
