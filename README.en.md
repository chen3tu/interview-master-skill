# Interview Master · Interview Toolkit

Find evidence-backed highlights in your work, tell a clear project story, and rehearse with your own answers. Use `interview-master` to connect the workflow or install any of the six skills for one task.

[简体中文](README.md) · [v5 prerelease downloads](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0-alpha.3) · [Toolkit guide](docs/toolkit-usage.md) · [v4 downloads](https://github.com/chen3tu/interview-master-skill/releases/tag/v4.0.0-rc.2)

## Quick start

1. Download `interview-master-v5.0.0-alpha.3.zip` from the [v5.0.0-alpha.3 release](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0-alpha.3) or choose a standalone package below. If upgrading from v4, see [migration and rollback](docs/migration-v5.md).
2. **Codex** users can extract the ZIP into the interview project's `.agents/skills/` directory. Keep the full folder. The combined entry is `.agents/skills/interview-master/SKILL.md`. Start a new conversation in that project and select the project skill.
3. Ask for the task you need. A job description is optional when starting from work materials.

```text
Use interview-master to review the Word requirements and Excel campaign data I provide.
Pick two projects worth discussing. Show my contribution, observed results, and source locations.
I haven't chosen a target role. Suggest directions I can test and a small trial task.
```

If you have a job description, ask for a 30-second and a 90-second project story, then start a mock interview with one question at a time. See [installation and compatibility](docs/compatibility.md) for WorkBuddy, Claude, and other hosts.

## Choose a skill

| Task | Entry point | What you get |
|---|---|---|
| Find project highlights in work materials | [`interview-experience`](skills/interview-experience/SKILL.md) | Project cards, contribution boundaries, source evidence |
| Explore roles or a career move | [`interview-direction`](skills/interview-direction/SKILL.md) | Options, evidence, gaps, and trial tasks |
| Prepare for a specific role | [`interview-preparation`](skills/interview-preparation/SKILL.md) | Role mapping, short and detailed project stories, a phone-ready view |
| Practice, mock interview, or retest | [`interview-practice`](skills/interview-practice/SKILL.md) | Actual answers, feedback, and pending retest questions |
| Review an interview transcript | [`interview-review`](skills/interview-review/SKILL.md) | Question-by-question debrief, source locations, and follow-up actions |
| Compare offers or practice negotiation | [`interview-offer`](skills/interview-offer/SKILL.md) | Multi-year scenarios, terms to verify, and negotiation practice |

Start from work materials or a target role. The skills can share an interview workspace, so a source correction can flag the affected evidence and drafts. Switch among sprint, full preparation, coaching, and mock modes. Choose the explanation, sample answer, and mock interview languages separately. [Workflow and handoff guide](docs/toolkit-usage.md)

## Example outputs

- **Project story** · See one project adapted for two roles with 30- and 90-second versions. [Full draft](references/examples/preparation_project.md) · [Phone-ready view](references/examples/preparation_phone.md) · [Evidence index](references/examples/preparation_evidence.md)
- **Work samples** · Design a first-funding experiment with sample size and rollout guardrails, or run a backend migration exercise. [Securities growth](references/examples/securities_growth.md) · [Backend migration](references/examples/backend_migration.md) · [Role catalog](references/role_catalog.md)
- **Interview follow-up** · Review a timestamped interview or resume a pending retest across conversations. [Transcript debrief](references/examples/review_long_transcript_debrief.md) · [Retest](references/examples/practice_first_funding_retest.md)

## Release status and feedback

`v5.0.0-alpha.3` is a prerelease. Validation included 69 unit tests, six synthetic CLI checks, 13 v5 Codex scenarios, and three v4 comparisons. Client behavior in WorkBuddy and Claude, live job research, and outcomes from real candidate answers require separate verification. The toolkit reads user-specified inputs. Data handling depends on your host configuration. Keep personal materials in your own interview workspace. [Acceptance report](evals/toolkit/iteration-acceptance.md) · [Changelog](CHANGELOG.md)

[Report a problem or suggest a feature](https://github.com/chen3tu/interview-master-skill/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [Releasing](RELEASING.md) · [Security and privacy](SECURITY.md) · [MIT license](LICENSE)
