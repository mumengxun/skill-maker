# Acceptance and regression

Write the task contract as cases that can tell a correct result from a wrong one, then run the target skill. Keep the input, the expected answer, the previous output and this round's output separate. Platform selection is observed in a real session; data cleaning, calculation and file conversion are better served by assertions with a definite answer.

## Reviewing existing artefacts

`python scripts/run_acceptance.py SKILL --json` checks the cases shipped with the package. A `evidence_mode: archived` value means existing artefacts were read. Exit code 0 means those artefacts satisfy the checks in the file. `release_ready` in the record stays false.

## Checking this round's output

1. Store the de-identified input and an expected result derived independently from that input in the target skill's `tests/fixtures/`. Write `tests/acceptance.yaml` first.
2. Run `python scripts/run_acceptance.py SKILL --start-run NEW_OUTSIDE_DIR --json`. Keep the run ID it returns. The script insists on a new directory and records content fingerprints for the skill code, the cases and the input.
3. Invoke the target skill, or the authorised business script, so it reads those inputs and writes its output into `tests/outputs/` inside the new directory, at the path named by the case. When platform selection is under test, keep the platform's raw session transcript and fill in the observation file described below.
4. Run `python scripts/run_acceptance.py SKILL --run-dir SAME_DIR --require-run --json`. It returns 0 only when every declared case passes. Changing the skill, the inputs or the cases means a new round. The run directory distinguishes where output came from; the caller still keeps the real execution record, and the platform concerned attests to the producer and the model identity.

## Case fields

```yaml
skill: order-checklist
cases:
  - id: keep-order-id
    type: functional
    input: tests/fixtures/order.txt
    output: tests/outputs/checklist.md
    checks:
      - source_facts: ["order CN-1042"]
      - contains: ["to be checked"]
      - forbidden: ["paid"]
  - id: adjacent-request
    type: trigger_negative
    query: "translate this notice for me"
    should_trigger: false
```

IDs are unique within a plan and use letters, digits, hyphens or underscores. Paths use forward slashes and are relative to the root. A functional case needs `output` and a non-empty `checks`. Each assertion object carries exactly one key.

The plan may declare `skill`, `version`, `cases`, `scope` and `required_case_types` at the top level. Every case shares `id`, `type` and an optional `input`. Functional cases add `output` and `checks`; trigger cases add `query` and `should_trigger`; boundary, conflict and regression cases add `query` and `expect`. A case with no `type` is checked as functional.

Field names are checked when a run starts, when an archive is reviewed and when the round is accepted. Misspell `required_case_type` (no trailing `s`) and the command exits non-zero, naming the misspelt field and where it sits. To add a management note to a plan or a case, use an extension such as `x-owner: on-call`. The character after `x-` must be a letter or digit; the rest may be letters, digits, underscores, dots or hyphens. The run manifest and the acceptance JSON list extension names in place under `extension_fields`, and the original values stay in the plan file. Extensions are notes only: acceptance still rests on the specified fields and assertions.

| Check | Value and judgement |
| --- | --- |
| `source_facts` | A non-empty list of strings. Each fact is verified to appear both in the read-only `input` and in the actual output. Use for identifiers, transcription, amounts and fixed conclusions. |
| `equals_fixture` | Relative path to an independent expected file inside the skill directory. Compared byte for byte, newlines and encoding included. Use for fixed formats, deterministic conversion and binary results. |
| `sha256` | A 64-character hexadecimal digest taken beforehand from an independent reference artefact. |
| `contains` / `forbidden` | Non-empty lists of strings that must appear, or must be absent, in the real output. |
| `min_chars` / `regex` | A positive lower bound on length, or one valid regular expression. Use for format checks. |
| `file_exists` | A file that must exist under the same output root. |

Constrain conclusions with business evidence. A regional conversion ranking, for instance, is recomputed from raw conversion and lead counts, and the ranking assertion is written from that. Meeting details are checked line by line for speaker, commitment and due date; anything unstated is marked as awaiting confirmation. Length or heading checks prove structure only. Text is read as UTF-8, with BOM allowed.

## Real observation

Trigger cases use `trigger_positive` and `trigger_negative`, with the user's words in `query`. Boundary, conflicting-input and regression cases use `boundary`, `adversarial` or `regression` and supply either `input` or `query` plus a judgeable string `expect`. Write each observation into `tests/evidence/<id>.json` under the current output root.

```json
{
  "case": "adjacent-request",
  "run_id": "<this run's ID>",
  "observer": "<the person who observed, or the instrumented platform tool>",
  "actual": false,
  "transcript": "tests/evidence/adjacent-request-transcript.txt"
}
```

Trigger results are booleans; behavioural results are strings on the same footing as `expect`. An independent, non-empty transcript is mandatory. A missing observation returns pending and blocks that round. Records that only say "passed" must gain their raw evidence before they can be reviewed again.

## Platform effect and comparison

In `config/forge.config.yaml`, `defaults` sets the target and mode used at initialisation, `modes` gives the structural validator its line, asset and test-plan limits, `scoring` controls the static score bands and thresholds, and `security` configures the read-only scan. Whoever releases the skill writes a test plan suited to the risk of the task and confirms permissions, invocation effect and data access on the host.

The acceptance JSON marks its scope with `scope: declared_cases_only`, and `declared_case_types` shows how many cases of each type were declared. With a single functional case, for example, `{"functional": 1}` supports a claim about that one function only. To prove triggering, boundaries, error recovery or other platform behaviour, add the matching positive and negative cases and keep the real run records. What a report may claim is bounded by those cases and those artefacts.

If the project agrees a minimum number of each case type, declare `required_case_types: {functional: 1, trigger_positive: 2, trigger_negative: 1, boundary: 1}` at the top of the plan. The program checks the type names and the positive lower bounds first, then verifies each piece of evidence. Any missing type, or any failing case, fails the whole plan.

Run sessions with the skill enabled and disabled using the same model, the same input and the same tool conditions. When an older version is involved, add it as a third group. Give each group a clean session, interleave the order of runs, and keep session IDs, elapsed time, tool calls, output and errors. Trigger cases record the expected trigger, the actual trigger and the candidate skills in context. Independent tasks should cover true positives, adjacent negatives, business facts, missing input and the fallback path; the number of cases follows the risk. Use the same, pre-written business judgement for both groups, plus a sampled human review. Report sample counts, successes, the difference, the range of variation and any platform left untested. One run proves one result. The current `release_ready` summarises only this round's declared cases; a combined grade also needs the structural check, real platform observation and a comparison run.
