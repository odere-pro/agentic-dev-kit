# Fields of one row

One row is one main step, not one prompt. Each field has less than 300 characters and no personal data.

| Option | Required | Content |
|---|---|---|
| `--app` | yes | The app folder |
| `--ref` | yes | A requirement ID, or a block such as `PREP` or `EVAL` |
| `--task` | yes | What the step did |
| `--tool` | yes | The tool or the model |
| `--asked` | yes | What you asked |
| `--got` | yes | What came back |
| `--decision` | yes | `kept`, `changed` or `rejected` |
| `--why` | yes | The reason for the decision |
| `--minutes` | yes | The time of the step. Ask the owner when it is not known |
| `--ai-wrong` | no | Where the AI output was wrong, and how you caught it |
| `--not-delegated` | no | A task that you kept from AI on purpose |
