# Example: a plan of 2 slices

```text
Budget: 300 production lines and 1 requirement ID for each slice (devkit.toml [slice]).

## Slice 1: read the new document type

- Goal: The reader returns the fields of the new document type.
- Files: app/src/app/reader.py
- First test: test_reader_returns_fields_of_the_new_type shows the field list for a synthetic file.
- Line estimate: 80 production lines
- Explain: Why the reader maps by key. Which test fails when a field name changes.

## Slice 2: show the new type in the report

- Goal: The report has one section for the new document type.
- Files: app/src/app/rules.py, app/src/app/cli.py
- First test: test_report_has_a_section_for_the_new_type shows the section title in the command output.
- Line estimate: 120 production lines
- Explain: Why the rule table is data. What breaks when the section order changes.
```
