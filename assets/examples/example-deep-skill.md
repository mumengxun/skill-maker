# Example: a Deep skill (contract risk review)

> Purpose: a multi-stage, high-risk skill, showing where grading, disclaimers, human review and a rule library actually go.

## Layout

```
contract-risk-review/
├── SKILL.md
├── references/
│   ├── 01-review-dimensions.md   # dimensions and clause list
│   ├── 02-risk-grading.md        # high / medium / low tests
│   └── 03-disclaimer.md          # disclaimer and escalation path
├── assets/
│   └── report-template.md
├── scripts/
│   └── split_clauses.py        # split the contract into clauses with source positions
├── tests/
│   └── acceptance.yaml
└── agents/
    └── doubao.yaml
```

## Key passage from SKILL.md

```markdown
---
name: contract-risk-review
description: Review procurement, services, confidentiality and employment contracts clause by clause, returning risk grades, the basis for each, suggested edits and a list that needs human confirmation. Use when the user uploads a contract or asks "what are the traps in this contract", "review the supplier's clauses", or "is there anything unfavourable here". Not for legal advice, litigation, deciding whether a contract is enforceable, or standing in for a solicitor.
license: MIT
metadata:
  display_name: "Contract risk review"
  target: "doubao"
  version: "1.0.0"
  mode: "deep"
---

# Contract risk review

## Quick start

1. Upload the contract (PDF, DOCX or text) and state which side you are on.
2. Identify the clauses first, then score on three axes: likelihood, loss, remediability.
3. Return a risk table, suggested edits and the list that must be confirmed by a person.

## Procedure

### Step 1: identify and segment
- Input: the full contract
- Do: split by clause number and flag missing clauses (governing law, breach, confidentiality, intellectual property)
- Produce: a clause list
- Check: were annexes and side letters missed?

### Step 2: review clause by clause
- Input: the clause list plus your side
- Do: work through the twelve dimensions in references/01
- Produce: risk entries (position / quoted excerpt / problem / basis / recommendation)
- Check: does every entry cite a position in the source?

### Step 3: grade
- Input: the risk entries
- Do: grade high, medium or low on likelihood × loss × remediability
- Produce: a risk matrix
- Check: does every high risk include "what happens if this is not changed"?

### Step 4: report
- Input: the risk matrix
- Do: apply assets/report-template.md
- Produce: the review report
- Check: does it carry the disclaimer and the human-review list?

## Output contract

- One-page conclusion: N high risks, N medium risks, a recommendation on whether to sign
- Risk table: position / excerpt / grade / reason / suggested edit
- List of missing clauses
- Disclaimer: not legal advice; significant transactions need a solicitor

## Failure handling

- A scan that cannot be read: ask for OCR rather than guessing clause text
- No clause numbers: locate by page and paragraph
- "Just tell me whether I can sign it": refuse an absolute conclusion, return the risk list and a recommendation instead

## Verification checklist

- [ ] Every risk cites a position in the source
- [ ] Every high risk states the consequence
- [ ] No clause has been invented
- [ ] The disclaimer is present
- [ ] The human-review list is present
```

## Why this one is Deep

- Four stages, each with a gate.
- Three reference documents carry the dimensions, the grading and the disclaimer; the entry file repeats none of them.
- The boundary — no legal opinion — is explicit, which is what keeps a high-risk skill honest.
- The output contract demands source positions, which is what stops invented clauses.
