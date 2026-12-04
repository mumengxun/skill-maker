# Skill Maker

**Turn a recurring chore into a skill you can test, review and hand over.**

Almost everyone can get a model to do a job once. The hard part is the second time: the person who wrote the prompt has left, the rules were never written down, and nobody can tell whether the answer is still right. Skill Maker is an Agent Skill for building skills — it interviews you about the workflow, picks the right structure, writes the package, and gives you a test you can run again after the next change.

![Skill Maker: from a repeated chore to a tested skill](.github/workflow.svg)

## What you get

- **A skill that fires at the right moment.** The description is written from your own words, then checked against five requests that should trigger it and three that should not.
- **A test that catches business errors, not just broken syntax.** Inputs and independently derived expectations live in `tests/fixtures/`; assertions live in `tests/acceptance.yaml`.
- **Evidence before delivery.** A static score, a functional run and a host observation are recorded separately, so "it works" means something a colleague can repeat.

## Install

| Where you work | What to do |
| --- | --- |
| Doubao personal skill | Download `Skill-Maker-2.2.0-doubao.zip` from [Releases](../../releases) and keep it zipped. In the skill panel choose **Add → Upload skill**, then open **Skill Maker** from your personal skills. |
| Codex | Download `Skill-Maker-2.2.0-standard.zip`, unpack it into your project's `.agents/skills/`. The final path must be `.agents/skills/skill-maker/SKILL.md`. Start a new session and type `$skill-maker`. |
| Local tools only | Clone this repository, or unpack the standard package. Requirements: **Python 3.10+**. |

```bash
python -m pip install -r requirements.txt
python scripts/validate_skill.py . --json
```

If you download the repository as a ZIP from GitHub, rename the unpacked outer directory to `skill-maker` first: validation compares the directory name with the skill identifier.

## Thirty seconds to see it work

Paste this into a session that has Skill Maker loaded.

> Every Monday I get a delivery log. Make the filtering routine into a skill. Keep only rows marked "awaiting signature", de-duplicate by tracking number keeping the first occurrence, and preserve leading zeros. Check it against the sample below and leave a test that still runs next time the script changes.

| Tracking number | Status |
| --- | --- |
| 0017 | awaiting signature |
| A-03 | signed |
| 0017 | awaiting signature |
| B-08 | awaiting signature |

The expected output is two lines, `0017` then `B-08`. A script that writes the first one as `17`, or that keeps the duplicate, must fail the test. That is the whole point: the example is not decoration, it is the specification.

## Why not just write a longer prompt?

A prompt is advice. A skill is a contract.

| | A prompt | A Skill Maker package |
| --- | --- | --- |
| Where the rules live | In someone's chat history | In `SKILL.md`, versioned |
| Who can run it | Whoever has the prompt | Anyone with the skill installed |
| How you know it still works | You re-read the output and hope | `run_acceptance.py` returns a pass count |
| When the input format changes | Silent wrong answers | A failing case points at the line |
| What a reviewer sees | Nothing | File, case, expectation, actual result |

## What is inside

| Path | Purpose |
| --- | --- |
| `SKILL.md` | The entry point the host loads: when to use it, how the work proceeds, what counts as done |
| `references/01`–`11` | Intake, capability selection, five architectures, description writing, authoring standard, scripts, rubric, testing, security, delivery, sources |
| `assets/questionnaires/` | Domain question banks and a pre-mortem, so the interview is not improvised |
| `assets/templates/` | Skeleton `SKILL.md`, reference document, test plan and acceptance report |
| `assets/examples/` | A complete Lite skill and a complete Deep skill, both annotated |
| `scripts/` | Validation, description linting, scoring, acceptance runs, bulk audit, packaging |
| `tests/` | Seven self-checks with a real temporary skill, including deliberately wrong cases |

## The commands

| Command | What it answers |
| --- | --- |
| `validate_skill.py` | Is the package structurally valid for this platform? |
| `lint_description.py` | Will the description fire, and will it collide with a neighbouring skill? |
| `score_skill.py` | Where does it sit on the 100-point rubric, and what is being deducted? |
| `run_acceptance.py` | Do the declared cases pass, against archived output or this round's output? |
| `audit_all.py` | Which package in a directory is broken, and at which stage? |
| `package_skill.py` | Produce a portable or Doubao ZIP that imports cleanly |

Running the acceptance plan against this repository prints one line per case and a summary:

```text
$ python scripts/run_acceptance.py . --json
...
declared evidence archived | passed 7 | failed 0 | pending 0
```

The seven cases include a missing link, a Python syntax error, a misspelt assertion and evidence that needs a human. A check that only ever passes is not a check.

## Design principles

1. **A step without a verifiable output is not a step.** "Then polish it" is banned; "produce the section list, then check every heading maps to a source paragraph" is allowed.
2. **The example is the specification.** If the user can show one correct answer, the package ships with it as a fixture.
3. **Say what it will not do.** Every description ends with an explicit exclusion, because an over-broad skill steals work from better ones.
4. **Failures stay in the record.** A pass count without the failing cases is marketing.

## Limitations

- Trigger testing is only as good as the cases you write; the tool checks your cases, it cannot invent the fifth way a user might phrase the request.
- The static score is a heuristic. Two skills a few points apart are effectively equal.
- Automatic selection, file permissions and script execution depend on the host. Doubao, Codex and Claude Code each expose a different surface.
- The bundled tools do not run the target skill for you: an acceptance round expects real output written to the run directory, by the real entry point.

## Contributing

Issues and pull requests are welcome. If you find a case where a skill validated cleanly but behaved badly in production, that case is more useful than a feature request — send the input and the expectation.

## Also from this account

[BaseDraft](https://github.com/mumengxun/basedraft) takes the other half of the problem: once a skill has produced a draft, something has to hold the context it was written from and check the result before a human signs it. Same habits — local files, no account, checks you can re-run.

## Licence

[MIT](LICENSE). The demo companies, people and numbers are fictional.
