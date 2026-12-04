# Example: a Lite skill (email tone shift)

> Purpose: the smallest complete single-file skill. Save the fenced block as `email-tone-shift/SKILL.md` and it validates as a portable package. For a Chinese display panel in Doubao, initialise with the `doubao` target instead.

```markdown
---
name: email-tone-shift
description: Rewrite an email in a named tone while keeping every fact, salutation, number and commitment unchanged, and return a version that can be sent as it is. Use when the user says "make this email politer", "firm but not rude", "send it to a client or to my manager", or pastes an email body and asks for a different tone. Not for writing an email from scratch, translating one, or drafting formal correspondence that carries legal commitments.
license: MIT
metadata:
  display_name: "Email tone shift"
  target: "portable"
  version: "1.0.0"
---

# Email tone shift

## Quick start

1. Paste the original email and name the target tone: polite, direct, firm, reassuring.
2. State who the recipient is: client, manager, colleague, supplier.
3. Receive the rewritten email plus three notes on what changed.

## Input

- The original body (required, plain text)
- The target tone (required: one of four, or your own)
- The recipient's role (required)
- Anything that must survive verbatim (optional: figures, deadlines, commitments)

## Procedure

1. Extract the facts: salutation, request, figures, dates, commitments, next step.
2. Diagnose the tone: too blunt, too soft, too long, accusatory, vague.
3. Rewrite in order — salutation and opening, then the request, then the close.
4. Self-check: has any fact changed? Has a new commitment appeared? Is it longer than 1.2 times the original?
5. Output the rewrite plus the change notes.

## Output contract

- One email body, ready to send
- Three notes in the form "what changed / why"
- A separate "needs your confirmation" list if the original had a gap

## Example

Good: "Get me the proposal now" becomes "Could you send me the proposal as soon as you can? Thanks." — with the note "command turned into a request; the urgency in the original is kept".

Bad: adding "do let me know if this is inconvenient, we completely understand" when the original promised nothing of the kind. That is new content, not a change of tone.

## Failure handling

- No recipient given: assume a colleague, and say so.
- The original carries a legal commitment: change the tone only, and suggest a legal review.
- The original is very long (over 2,000 words): offer a summary version first, then ask whether to rewrite the whole text.

## Verification checklist

- [ ] Facts, figures, dates and commitments unchanged
- [ ] No new commitment introduced
- [ ] Tone matches the target
- [ ] No longer than 1.2 times the original
```

## Why this scores well

- The description states what it does, when to use it, what it excludes, and the words users actually say.
- The body is short but complete: input, procedure, output contract, good and bad examples, failure handling, checklist.
- One file is enough. References and scripts were not bolted on to look thorough.
