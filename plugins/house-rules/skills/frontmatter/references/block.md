---
description: "A reference of the frontmatter skill: the block, the tags and the finding codes."
tags: [reference, house-rules, skills]
timestamp: 2026-12-14T09:31:20Z
---

# The block, the tags and the finding codes

## The block

```text
---
description: "One sentence that says what the file holds."
tags: [adr, docs]
timestamp: 2026-12-08T15:23:51Z
---
```

- Line 1 is `---`. Then come exactly the keys `description`, `tags` and `timestamp`, in this order. Then `---`, one blank line and the content.
- The description is one line in double quotes, with no inner quote and no backslash. It has 1 to `max_description` characters (default 200) and ends with a period.
- The first tag is the kind. Each other tag is a value of `[frontmatter] scopes` or the name of a feature folder. A block has 1 to `max_tags` tags (default 5).
- The timestamp is a real UTC time in the form `YYYY-MM-DDTHH:MM:SSZ`.

## The default kinds

`agents`, `todo`, `readme`, `changelog`, `adr`, `spec`, `design`, `plan`, `runbook`, `eval`, `record` and `generated`. A project list in `[frontmatter] kinds` replaces them. The list must hold `record`.

## The codes

| Code | Finding |
|---|---|
| FB-01 | No block, or line 1 is not `---` |
| FB-02 | The keys or the blank line after the block are wrong |
| FB-03 | A bad description, or a description that a different file has |
| FB-04 | A bad tags line, a first tag that is not a kind, or a tag that is not in a list |
| FB-05 | A file in a feature folder without the tag of its folder |
| FB-06 | A bad timestamp |
| FB-07 | A timestamp that changed after the reference of `--base` |
| WR-01 | `stamp`: the file has a block |
| WR-02 | `restore`: the committed file has no block |
| WR-03 | `stamp`: the file is exempt |
