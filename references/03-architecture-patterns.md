# Architecture patterns: five skill skeletons

> Use during selection (S2) and when laying out the directory (S4). Pick the pattern before writing anything; the wrong pattern makes every later step rework.

## Contents

- [1. Selection tree](#1-selection-tree)
- [2. Workflow](#2-workflow)
- [3. Knowledge](#3-knowledge)
- [4. Tool](#4-tool)
- [5. Review](#5-review)
- [6. Orchestration](#6-orchestration)
- [7. Pattern and tier](#7-pattern-and-tier)
- [8. Naming conventions](#8-naming-conventions)
- [9. Combining and splitting](#9-combining-and-splitting)
- [10. Anti-patterns](#10-anti-patterns)


## 1. Selection tree

```
Is the request mainly "produce something in fixed steps"?
├─ yes → Are the steps fragile, must they be identical every time?
│         ├─ yes → Tool (scripts first) or Workflow (scripts + gates)
│         └─ no  → Workflow
└─ no  → Is it mainly judgement or review?
          ├─ yes → Review (checklist + grading + second pass)
          └─ no  → Is it mainly knowledge, style or experience?
                   ├─ yes → Knowledge (reference documents + examples)
                   └─ no  → several capabilities in sequence → Orchestration
```

## 2. Workflow

**Suits**: meeting minutes, weekly reports, release checks, onboarding, content pipelines.

**Layout**

```
skill/
├── SKILL.md          # stage map + input/output/gate for each step
├── references/
│   ├── checklist.md  # what to check at each step
│   └── examples.md   # good and bad examples
└── assets/
    └── output-template.md
```

**SKILL.md skeleton**

1. Trigger and boundary
2. Input requirements
3. Procedure (numbered, each step written as "do → produce → check")
4. Failure branches
5. Output contract
6. Acceptance checklist

**Key point**: every step must produce something verifiable. "Then polish it" is not a step.

## 3. Knowledge

**Suits**: brand voice, industry terminology, internal policy, house style, domain method.

**Layout**

```
skill/
├── SKILL.md          # index + core principles + which reference to read when
├── references/
│   ├── style-guide.md
│   ├── glossary.md
│   └── cases.md
└── assets/
    └── style-samples/
```

**Key point**: the entry file holds only the principles that apply every time; detail lives below. Split references by topic — one 2,000-line document is a failure.

## 4. Tool

**Suits**: format conversion, batch renaming, data validation, file tidying, chart generation.

**Layout**

```
skill/
├── SKILL.md          # commands + parameters + examples + error handling
├── scripts/
│   ├── main.py       # must offer --help and --dry-run
│   └── lib.py
└── references/
    └── formats.md
```

**Key point**: the script is the product, the entry file is the manual. Do not make the model rewrite the code each time.

## 5. Review

**Suits**: contract checks, compliance, code review, content risk grading.

**Layout**

```
skill/
├── SKILL.md          # dimensions + grading + output format
├── references/
│   ├── rules.md      # rule library, with clause numbers where they exist
│   └── cases.md      # past decisions
└── assets/
    └── report-template.md
```

**Key point**: separate fact, judgement and recommendation; every high-risk conclusion must prompt a human second pass; never issue an absolute legal opinion.

## 6. Orchestration

**Suits**: end-to-end work across several tools or skills, such as research → analysis → report → email.

**Layout**

```
skill/
├── SKILL.md          # state machine + data handover + failure recovery
├── references/
│   ├── contracts.md  # input/output contract per stage
│   └── fallbacks.md  # degraded paths
└── scripts/
    └── validate_handoff.py
```

**Key point**: stages exchange structured data, each can be retried on its own, and no stage may contaminate the next when it fails.

## 7. Pattern and tier

| Pattern | Usual tier | Minimum files |
| --- | --- | --- |
| Knowledge | Lite / Standard | SKILL.md + 1–3 references |
| Workflow | Standard | SKILL.md + checklist + template |
| Tool | Standard / Deep | SKILL.md + scripts + formats |
| Review | Deep | SKILL.md + rules + cases + report template |
| Orchestration | Deep | SKILL.md + contracts + fallbacks + validator |

## 8. Naming conventions

- Skill directory: `kebab-case`, identical to `name`.
- Reference documents: `01-topic.md`, `02-topic.md`; the prefix orders them and carries no meaning.
- Scripts: start with a verb — `validate_x.py`, `build_x.py`, `export_x.py`.
- Templates: `x-template.md`; examples: `example-x.md`.
- No `misc/`, `temp/` or `old/`; versions live in VERSION and the change log.

## 9. Combining and splitting

- One skill covers one family of tasks. Two unrelated frequent tasks mean two skills.
- Signals to split: the entry file contains two mutually exclusive "if the user wants A … if the user wants B …" branches; more than eight references; a description that has to be very long to cover everything.
- Signals to combine: several skills are always invoked together. Build an orchestration layer above them, but keep the lower skills independent.

## 10. Anti-patterns

- Forcing every request into Workflow and writing knowledge as steps.
- A Tool skill with no script, only "please run the following code".
- A Review skill with no grading standard, only "check carefully".
- An Orchestration skill with no data contract, passing results on in prose.
- Reaching for multi-agent architecture to look sophisticated.
