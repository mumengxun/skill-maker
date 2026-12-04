---
name: skill-maker
description: Create, rework and review reusable Agent Skills. Use when the user asks to turn a recurring workflow into a skill, to add acceptance tests to an existing skill, or to audit a skill package. Drafts SKILL.md from a spoken requirement, records inputs and independently derived expectations as runnable tests, checks triggering with positive and negative cases, audits scripts, re-computes deliverables, and exports a Doubao or portable package. Not for one-off business tasks or ordinary copy-editing.
license: MIT
metadata:
  author: "SkillForge"
  runtime: "Python 3.10+ with PyYAML for the bundled command-line tools"
  display_name: "Skill Maker"
  version: "2.2.0"
  mode: "deep"
  target: "doubao"
---

# Skill Maker

Turn the work a user repeats into a skill that can be reused and checked. Establish first whether this is a creation, a revision, or a review on its own. If the user only asks for a check, test inside a copy and return the findings with evidence.

## Quick start

1. Restate the input, the deliverable and the success condition in one sentence. If the user has already supplied a concrete example, start work. Ask only about points that would change the result, prefer one question, and attach a usable default.
2. Begin with the smallest skill that works. Text-only rules usually need a single instruction file. Repeated calculation, file conversion or batch validation belongs in a script. When upgrading an older package, first keep a rollback copy and the old version's actual output for the same input.
3. When creating or upgrading a reusable skill that carries business scripts, put the minimal input and the independently derived expected result into the new skill's `tests/fixtures/`, and the actual assertions into `tests/acceptance.yaml`. Whoever changes the script next can then re-run the same check. Adjust to the user's stated deliverable when they have restricted the files.
4. From this workshop directory run `python scripts/run_acceptance.py NEW_SKILL --start-run NEW_DIR`, so the business script reads the fixture and writes its output into the new run directory at the location named in the case list. Then run `python scripts/run_acceptance.py NEW_SKILL --run-dir NEW_DIR --require-run --json`. Open the result and verify the facts before delivery, reporting the measured pass count, failure count and pending items. The assertion format is in [the testing protocol](references/08-testing-protocol.md), with a runnable example.

**Example** The user says "I send a weekly round-up of everyone's status notes, make that a skill". First settle how repeated items merge — when the same matter appears twice, which line survives. If the user only asks "merge this week's notes", handle this week's material and stop.

## From a request to a reusable implementation

| What is needed | Action and material |
| --- | --- |
| Listen through a vague request | Record the operator, trigger phrases, input, deliverable, success criteria and forbidden ground. Explain the choice when several options are equally sound. See the [intake protocol](references/01-intake-protocol.md) and the [question bank](assets/questionnaires/intake-question-bank.md). |
| Split a complex task | Choose a skeleton by workflow, knowledge, tool, review or orchestration; record the risks that would cause errors or rework. See [architecture patterns](references/03-architecture-patterns.md) and the [pre-mortem questions](assets/questionnaires/premortem-question-bank.md). |
| Choose tools and permissions | Query what the current host actually offers. Reuse the purpose and scope the user has already authorised; confirm new effects such as another account, uploading material or overwriting another project. See [capability selection](references/02-capability-selection.md) and [permissions](references/09-security-and-permissions.md). |
| Write the package | Settle the public format and the target platform first, then write scripts and a short entry file. See [the authoring standard](references/05-authoring-standard.md), [description writing](references/04-description-writing.md) and [scripts and assets](references/06-scripts-and-assets.md). |
| Accept, score and deliver | Use the [testing protocol](references/08-testing-protocol.md) and the [quality rubric](references/07-quality-rubric.md). For an existing skill see [versions and delivery](references/10-evolution-and-delivery.md). The published specifications behind the design are listed in [research notes](references/11-research-notes.md). |

Read only the material the current operation needs. Lite suits a single low-risk routine; Standard covers work with branches or supporting material; Deep covers multi-stage work with external dependencies or serious consequences. After the input, the calculation basis or a script changes, re-run the affected outputs against the same sample set.

## Commands

Run these from the root of this skill. The Python tools' dependencies are listed in `requirements.txt`; when they are missing, run `python -m pip install -r requirements.txt` inside a project virtual environment. If the user has authorised reading only, complete the part that can be verified by hand.

For a first trial, run `python tests/check_cli.py ../skill-maker-check-001` from the skill directory; it saves this run's actual results in a fresh sibling directory.

When creating a new skill, the commands below keep drafts and the ZIP outside the workshop directory. Run the first line, fill in the business rules, inputs and acceptance cases in the new skill, then run the remaining checks and the packaging command.

```text
python scripts/init_skill.py meeting-actions --path ../skill-maker-work/drafts --display-name "Meeting actions" --mode lite --target doubao
python scripts/validate_skill.py ../skill-maker-work/drafts/meeting-actions --json
python scripts/lint_description.py ../skill-maker-work/drafts/meeting-actions
python scripts/score_skill.py ../skill-maker-work/drafts/meeting-actions --format json
python scripts/run_acceptance.py ../skill-maker-work/drafts/meeting-actions --json
python scripts/audit_all.py ../skill-maker-work/drafts --format json
python scripts/package_skill.py ../skill-maker-work/drafts/meeting-actions ../skill-maker-work/meeting-actions.zip --profile standard
```

Initialisation supplies a skeleton to be filled in, nothing more. Add this task's steps, positive and negative examples and acceptance rules, then run the checks. Archived reviews can be repeated. To verify the current round, first create a new run directory with `run_acceptance.py SKILL --start-run NEW_DIR`, generate output through the real entry point, then accept with `--run-dir NEW_DIR --require-run --json`. The self-check runs as `python tests/check_cli.py NEW_DIR`, which builds a temporary skill and verifies seven correct and deliberately wrong outcomes. Read a third-party skill's scripts and write targets before executing it.

## Output contract

For creation and rework, deliver the importable skill directory, a calling example, dependencies and this round's evidence. For a review, list file locations, reproducing input, expectation, actual result and recommendation in descending order of impact. For a bulk audit, show the failing stage for each package. Record the static score, the independent functional test and the host observation separately; state the host and version used, and keep failing records for the next round.

**Failure handling** Fix validation errors before scoring. Mark missing source data as "not supplied"; recompute figures from the original table, and make sure every time, owner and commitment in a summary can be located in the source text. When an acceptance condition is misspelt, a result is stale or a judgement needs a human, the outcome stays failing or unverified. If repeated fixes leave the same problem unresolved, report the current evidence and the specific obstruction.

## Verification checklist

- [ ] At least one case from this round has been completed through the normal entry point, and any computable fact has been re-checked against independent input.
- [ ] A deliberately wrong case makes the check fail; where overwriting is involved, the original file and the recovery path have been verified.
- [ ] When the trigger description changes, both the requests that should fire and the neighbouring requests that should not have been tested. Cross-platform delivery records format compliance, client recognition, display name and the actual invocation separately.
- [ ] Any claim that an upgrade improved the result is backed by the same inputs run against the old version, the new version or a baseline without the skill, with the actual difference and sample count.
