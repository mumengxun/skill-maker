# Description engineering: make the skill appear when it should

> `description` is the main signal available when a host selects a skill automatically. A brilliant body that never fires does not exist.

## Contents

- [1. The formula](#1-the-formula)
- [2. Length and format](#2-length-and-format)
- [3. Finding the words](#3-finding-the-words)
- [4. Boundaries and collisions](#4-boundaries-and-collisions)
- [5. Good and bad descriptions](#5-good-and-bad-descriptions)
- [6. The trigger test set](#6-the-trigger-test-set)
- [7. Language and idiom](#7-language-and-idiom)
- [8. Regression after editing](#8-regression-after-editing)
- [9. Anti-patterns](#9-anti-patterns)

## 1. The formula

```
[what it does: verb + object + output] + [when to use it: real situation, the user's own words, file type] + [boundary: what it is not for]
```

Example:

```
Turn a meeting recording or shorthand note into minutes that can be sent as they are, with decisions, actions, owners and dates.
Use when the user says "write up the minutes", "turn this recording into minutes" or "summarise the meeting", or attaches a recording or shorthand note.
Not for plain transcription, proofreading a transcript, or scheduling a meeting.
```

## 2. Length and format

- The public format requires 1–1024 characters. The bundled tool treats 80 characters as one static signal of descriptive detail; a short description can still be valid, and its real effect is judged by the trigger cases.
- No angle brackets; no "I" or "I can help you".
- Third person, declarative. Few adjectives, more nouns and verbs.
- Do not write the workflow steps, or the model may act on the summary and skip the body.

## 3. Finding the words

Four sources:

1. **The user's own words** — how they described the job in the interview; take it verbatim.
2. **Synonyms** — minutes, meeting notes, post-meeting summary, meeting record.
3. **File types** — recording, m4a, docx, csv, screenshot.
4. **Situational words** — weekly meeting, retrospective, client visit, interview.

Cover at least five real trigger phrases; do not pile in unrelated popular terms.

## 4. Boundaries and collisions

- State the exclusion plainly: one-off tasks, the territory of a neighbouring skill, pure consultation.
- Compare against existing skills: if two descriptions overlap by more than 60 per cent, one of them must narrow.
- Three steps against collision:
  1. list the descriptions of the skills already in that field;
  2. find the overlapping words;
  3. separate them by combining object, situation and output.
- Example: if a general writing skill already exists, the new one should read "only social-commerce product notes, producing title, body and tags; not long-form articles".

## 5. Good and bad descriptions

| Bad | Why | Fix |
| --- | --- | --- |
| Helps the user with documents | So wide it fits everything and nothing | Name the document type, the action and the output |
| A powerful AI assistant | No task information | Name the task family |
| Can summarise, translate, rewrite, polish, lay out … | A pile of capabilities, chaotic triggering | Split into several skills |
| For improving work efficiency | No keywords | Use the situational words the user would say |

## 6. The trigger test set

Prepare for every skill:

- **five that should fire** — different phrasings, different lengths, including typos and casual speech;
- **three that should not** — neighbouring tasks, one-off chores, idle chat.

Judgement:

- recall = correct triggers / 5, target ≥ 80 per cent;
- false triggers ≤ 1;
- if either misses, fix the description — never patch the body to compensate.

Example, for a minutes skill:

```
Should fire:
1. Turn this recording into minutes for me
2. The weekly meeting is done, the shorthand is here, give me the summary
3. Turn this discussion into decisions and actions I can post in the channel
4. The client visit notes are a mess, tidy them into minutes and follow-ups
5. This is an interview recording, write it up as an assessment

Should not fire:
1. Translate this paragraph into English
2. Book me a meeting room
3. Write my annual review (no meeting input)
```

## 7. Language and idiom

- Write the description in the language most of your users speak; keep English keywords such as "meeting notes" or "CSV" where they raise recall.
- Include colloquial variants — "sort out", "knock together", "turn into".
- Do not turn the description into a thesaurus; pick the five to eight most frequent phrasings.

## 8. Regression after editing

1. Re-run the five plus three cases.
2. Check whether the skill now steals a neighbour's trigger.
3. Check length and forbidden characters.
4. Record the before-and-after difference and the reason.

## 9. Anti-patterns

- Putting "when to use" in the body and only "what it does" in the description.
- Writing "supports 100 features".
- Filling it with "smart", "powerful", "all-in-one".
- Copying another skill's description and changing two words.
- Adding keywords endlessly when triggering is poor, which only increases false triggers.
