# Package format and authoring rules

`SKILL.md` sits at the root of the package, and the directory name matches `name`. The public format requires `name` and `description`. Optional fields are `license`, `compatibility`, `metadata` and the experimental `allowed-tools`. Extended information goes in `metadata`, with string values throughout. The licence follows the original package, or whichever licence the user has named.

```yaml
---
name: meeting-actions
description: Extract actions, owners and due dates from meeting minutes, for follow-up after the meeting.
metadata:
  display_name: "Meeting actions"
  target: "doubao"
  version: "1.0.0"
  mode: "lite"
---
```

Body examples should be concrete: the source line "the supplier quote has not arrived, Xiao Yang is chasing it" and the matching output "Xiao Yang | chase supplier quote | no date given". Every fact must be traceable; when a date, a contact or a budget is missing, follow the output contract.

Write down the decisions another operator would need. Conditional rules belong in a reference document, linked by a relative path to the actual file, with the entry file saying when to read it. Platform panels use the matching `agents` configuration, with names kept consistent. A portable target should describe its capability from the public entry point alone.
