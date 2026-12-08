# Interview Master · Interview Toolkit

Find evidence-backed highlights in your work, tell a clear project story, and rehearse with your own answers. Use `interview-master` to connect the workflow or install a standalone skill for one task. The v5.1.0-alpha.1 prerelease adds résumé diagnosis, section-by-section editing, and editable Word export.

[简体中文](README.md) · [Try online](https://socialistic.ai/en/skill/interview-master-skill-6f4937?utm_source=github&utm_medium=readme&utm_campaign=20261204-niche-ai-sim-tools&utm_content=hyperlink) · [Download v5](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0) · [Résumé prerelease](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.1.0-alpha.1) · [Use cases and prompts](#use-cases-and-prompts) · [Toolkit guide](docs/toolkit-usage.md) · [v4 downloads](https://github.com/chen3tu/interview-master-skill/releases/tag/v4.0.0-rc.2)

## Quick start

1. Download `interview-master-v5.0.0.zip` from the [v5.0.0 release](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0) or choose a standalone package below. If upgrading from v4, see [migration and rollback](docs/migration-v5.md).
2. **Codex** users can extract the ZIP into the interview project's `.agents/skills/` directory. Keep the full folder. The combined entry is `.agents/skills/interview-master/SKILL.md`. Start a new conversation in that project and select the project skill.
3. Ask for the task you need. A job description is optional when starting from work materials. To edit a résumé, download the combined or standalone Interview Resume package from [v5.1.0-alpha.1](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.1.0-alpha.1).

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
| Write, revise, assemble, or format a résumé | [`interview-resume`](skills/interview-resume/SKILL.md) | General or targeted draft, edit notes, editable DOCX |
| Prepare for a specific role | [`interview-preparation`](skills/interview-preparation/SKILL.md) | Role mapping, short and detailed project stories, a phone-ready view |
| Practice, mock interview, or retest | [`interview-practice`](skills/interview-practice/SKILL.md) | Actual answers, feedback, and pending retest questions |
| Review an interview transcript | [`interview-review`](skills/interview-review/SKILL.md) | Question-by-question debrief, source locations, and follow-up actions |
| Compare offers or practice negotiation | [`interview-offer`](skills/interview-offer/SKILL.md) | Multi-year scenarios, terms to verify, and negotiation practice |

Start from work materials or a target role. The skills can share an interview workspace, so a source correction can flag the affected evidence and drafts. Switch among sprint, full preparation, coaching, and mock modes. Choose the explanation, sample answer, and mock interview languages separately. [Workflow and handoff guide](docs/toolkit-usage.md)

## Use cases and prompts

Copy a prompt below and replace the documents, roles, or terms with your own.

| Situation | What to ask | What you get |
|---|---|---|
| You have plenty of material and need to pick projects | Use `interview-experience` to review my requirements docs and campaign data. Pick two projects worth discussing. Separate team results, my contribution, and figures to verify. Show the source locations. | Project cards, evidence for contributions and results, and open questions |
| You're considering a career move | Use `interview-direction` to compare growth product management and product operations based on my projects. For each role, list daily tasks, evidence I have, my biggest gap, and a trial task I can finish in an hour. | Two role cards and trial tasks |
| You want to edit in sections and assemble a complete résumé | Use `interview-resume` to discuss my project section first, then revise my summary. Keep the sections I approved, assemble the full draft, and apply my Word layout. | Editable body, change notes, and DOCX |
| You have a securities growth job description and need a project story | Use `interview-preparation` to pick one of my projects for this role. Write a 30-second opener and a 90-second story. Highlight what I decided, my trade-offs, results, and figures to verify. | Two versions of the story, source locations, and role-specific follow-ups |
| You need to defend a first-funding A/B test | Use `interview-practice` to run a growth product mock interview about a funding reward shown after approval. Ask one question at a time about randomization, the primary metric, guardrails, and rollout. Wait for each answer, then change one constraint and let me retry independently. | Follow-up questions, feedback on real answers, and an independent retest |
| You have a transcript and need a plan for the next round | Use `interview-review` to go through the transcript by timestamp. Show what I said and what I left unanswered. Keep uncertain speaker labels open and pick two questions I should practice first. | Transcript-linked feedback, revised answers, and practice priorities |
| Two offers have different bonus and equity terms | Use `interview-offer` to compare first-year and three-year cash. Separate guaranteed pay, target bonus, payout timing, and signing bonus clawbacks. Flag missing equity terms and run one bonus negotiation exercise. | Comparable cash scenarios, terms to verify, and negotiation practice |

### Connect the workflow

- **You have work materials and are exploring roles.** Ask `interview-master` to find evidence-backed projects and skills in your requirements and spreadsheets, then propose two roles with trial tasks. Once you choose, reuse the same evidence to prepare your project story for that role.
- **You have a job description and an interview soon.** Ask `interview-master` for a 90-second story for a securities growth role, then run a mock interview around a first-funding A/B test. Review your actual answers and save the highest-priority retest question for the next session.

- **You want to tailor a résumé before preparing.** Ask `interview-master` for a draft aligned to the job description. Once you select or submit a revision, ask for preparation and practice based on that exact résumé. For a near-term interview, you can start with your existing material.

## Example outputs

- **Project story** · See one project adapted for two roles with 30- and 90-second versions. [Full draft](references/examples/preparation_project.md) · [Phone-ready view](references/examples/preparation_phone.md) · [Evidence index](references/examples/preparation_evidence.md)
- **Work samples** · Design a first-funding experiment with sample size and rollout guardrails, or run a backend migration exercise. [Securities growth](references/examples/securities_growth.md) · [Backend migration](references/examples/backend_migration.md) · [Role catalog](references/role_catalog.md)
- **Interview follow-up** · Review a timestamped interview or resume a pending retest across conversations. [Transcript debrief](references/examples/review_long_transcript_debrief.md) · [Retest](references/examples/practice_first_funding_retest.md)

## Release status and feedback

All seven `v5.0.0` install archives are byte-identical to the tested alpha.3 archives. Validation included 69 unit tests, six synthetic CLI checks, 13 v5 Codex scenarios, and three v4 comparisons. Client behavior in WorkBuddy and Claude, live job research, and outcomes from real candidate answers require separate verification. The toolkit reads user-specified inputs. Data handling depends on your host configuration. Keep personal materials in your own interview workspace. [Acceptance report](evals/toolkit/iteration-acceptance.md) · [Changelog](CHANGELOG.md)

[Report a problem or suggest a feature](https://github.com/chen3tu/interview-master-skill/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [Releasing](RELEASING.md) · [Security and privacy](SECURITY.md) · [MIT license](LICENSE)
