# Pre-mortem question bank

> How to use: assume the skill has failed completely one month after release, find the reason from each angle below, and write at least one countermeasure per angle. Anything that can be settled at selection time (S2) is not left to delivery (S6).

## 1. Triggering

1. The user said the words, the skill did not load. Why? (Missing keywords in the description, too abstract, stolen by another skill.)
2. It loaded when it should not have. Why? (Description too broad, overlapping with a general writing or search skill.)
3. Would a different phrasing still fire it? (Casual speech, typos, mixed language.)

## 2. Input

4. The material arrives in a different format from the one expected. Then what? (PDF treated as Word, GBK treated as UTF-8, a scan treated as text.)
5. The input is far too large, or far too small. Then what? (A one-hour recording, a 100,000-row CSV, a single sentence.)
6. Key information is missing. Does the skill invent it or stop and ask? (Name, date, amount, recipient.)

## 3. Output

7. The user will not send the result as it stands. Why? (Too long, too vague, wrong format, wrong tone.)
8. Fabricated content appears in the output. At which step? (Summarising, filling gaps, translating, giving examples.)
9. The user changes one thing and everything else moves. Why? (Coupled structure, unclear template.)

## 4. Execution

10. The script will not run on the target machine. Why? (Dependencies, paths, encoding, permissions, shell differences.)
11. A step fails halfway. Does the skill skip it silently? (No exit code, no checkpoint, a swallowed exception.)

## 5. Permission and security

12. Could the skill read data it should not, or send it somewhere it should not go? (Directory scope, network, logs, third-party tools.)
13. Once the user has authorised a purpose on the host, are high-risk actions still confirmed separately? (Deletion, publication, transfer.)

## 6. Maintenance

14. Three months from now, will anyone find where to change a rule? (Body and references duplicating each other, script and manual drifting apart.)
15. The platform fields or the tools change. Does the whole skill stop working? (Hard-coded fields, dependence on an old interface.)

## Output format

```markdown
| # | Failure scenario | Likelihood | Impact | Countermeasure | How it is verified |
| --- | --- | --- | --- | --- | --- |
| 1 | Description too abstract to fire | medium | high | Add five phrases in the user's words | Five positive, three negative trigger cases |
```

## Rules of use

- Cover at least eight angles; "testing was insufficient" is not an answer.
- Every countermeasure must land in a file: change the description, add a check, add a script, add a template, add a permission gate.
- Countermeasures are implemented at layout time (S4) and verified at delivery (S6). Unverified is unresolved.
