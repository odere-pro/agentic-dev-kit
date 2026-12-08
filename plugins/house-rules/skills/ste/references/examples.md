<!-- lint-style: off before texts contain the faults that the after texts fix -->

# Examples

Each example has a `Profile:` line, a `Kind:` line, a `Rules:` line and two fenced blocks. The `Before:` block holds the fault. The `After:` block passes `ste_check` with the profile. The kind is `markdown`, `python`, `typescript` or `commit`.

## readme paragraph

Profile: readme
Kind: markdown
Rules: SD-1.8, SD-4.1, SD-4.2

Before:

```text
This tool basically makes it easy to spin up a local copy of the service, so you should be able to get going in no time.
```

After:

```text
This tool starts a local copy of the service. You can run the first request in 5 minutes.
```

## runbook step

Profile: runbook
Kind: markdown
Rules: SD-1.8, SD-5.1, SD-6.2

Before:

```text
1. Kick off the reindex and keep an eye on the logs, rolling back if things look off.
```

After:

```text
1. Start the reindex job.
2. Monitor the log of the worker for 5 minutes.
3. If the log shows more than 10 errors, roll back the release.
```

## adr decision

Profile: adr
Kind: markdown
Rules: SD-3.7, SD-6.1

Before:

```text
We should probably go with a queue here, since it might help with spikes and wouldn't block the API.
```

After:

```text
The team will use a queue between the API and the worker. The queue absorbs a spike in requests. The API does not wait for the worker.
```

## code comment in Python

Profile: code-comment
Kind: python
Rules: SD-1.11, SD-3.7, SD-10.10

Before:

```python
# We should retry here, e.g. when the host is slow, etc.
retries = 3
```

After:

```python
# The host can be slow. Retry 3 times to give it time to answer.
retries = 3
```

## code comment in TypeScript

Profile: code-comment
Kind: typescript
Rules: SD-1.8, SD-4.3, SD-10.10

Before:

```typescript
// This is the happy path, it's where we don't hit the cache.
const value = load(key);
```

After:

```typescript
// The cache has no entry for this key. Load the value from the store.
const value = load(key);
```

## docstring

Profile: code-comment
Kind: python
Rules: SD-3.5, SD-4.1, SD-3.7

Before:

```python
def total(items):
    """The total is calculated by summing the price of every item, and it might be zero when there aren't any items."""
    return sum(i.price for i in items)
```

After:

```python
def total(items):
    """Return the sum of the price of each item. Return 0 when the list has no item."""
    return sum(i.price for i in items)
```

## commit message

Profile: commit-message
Kind: commit
Rules: SD-10.7, SD-3.5, SD-4.1

Before:

```text
Fixed some stuff in the importer.

The importer wasn't handling empty files so it would blow up, so I've made it skip them.
```

After:

```text
fix: skip empty files in the importer

The importer failed on an empty file. It now skips the file and writes a warning to the log.
```

## pull request

Profile: pull-request
Kind: markdown
Rules: SD-6.1, SD-3.7, SD-1.11

Before:

```text
**Summary**
Some tweaks to the cache. Should be faster, etc.

**Risks**
Might break stuff.
```

After:

```text
**Summary**

This change adds a time limit to each cache entry. The cache then stops old data from growing.

**Changes**

- The cache removes an entry after 10 minutes.

**How to test**

1. Run `make test`.

**Risks**

An entry that is older than 10 minutes loads again from the store. Reads can be slower for a short time.
```

## error message

Profile: error-message
Kind: markdown
Rules: SD-1.8, SD-4.3, SD-3.5

Before:

```text
Whoops, we couldn't process that. Try again later?
```

After:

```text
The draft did not save. The connection to the server stopped. Wait 1 minute, then select **Save** again.
```

## api reference description

Profile: api-reference
Kind: markdown
Rules: SD-3.1, SD-4.1

Before:

```text
This is where you can get the list of orders, which may be filtered by the status of the order if needed.
```

After:

```text
Returns the list of orders. Use the `status` parameter to return only the orders with that status.
```

## how-to guide step

Profile: how-to-guide
Kind: markdown
Rules: SD-5.1, SD-3.7

Before:

```text
1. You'll want to go ahead and open the settings page and then you should turn on the export option.
```

After:

```text
1. Open the settings page.
2. Turn on the export option.
```

## incident report

Profile: incident-report
Kind: markdown
Rules: SD-3.1, SD-6.1

Before:

```text
So basically the DB got overloaded because somebody pushed a bad query and everything went sideways.
```

After:

```text
The database used all of its connections at 09:14 UTC. A new query held each connection for 30 seconds. The service returned errors until 09:41 UTC.
```

## ticket

Profile: ticket
Kind: markdown
Rules: SD-3.7, SD-6.1

Before:

```text
Users want a way to get their data out. It would be nice if this could be done soon.
```

After:

```text
**Summary:** Add an export of the user data.

**Acceptance criteria**

- The user must be able to select **Export** on the profile page.
- The export must contain all the data of the user in a JSON file.
```

## design proposal

Profile: design-proposal
Kind: markdown

See rules.md B.3 for an open question and B.1 for a decision.

## ui text

Profile: ui-text
Kind: markdown

See rules.md B.5 for a message to the user.

## agent instruction

Profile: agent-instruction
Kind: markdown

See rules.md B.2 for a requirement that an agent must follow.

## do not change: code block

Profile: readme
Kind: markdown
Rules: SD-10.1, SD-3.7

Keep a code block, a command and a path byte-identical. Change only the prose around them.

Before:

```text
You should run `make check` before you commit. The gate is in `scripts/gate.sh`.
```

After:

```text
You must run `make check` before you commit. The gate is in `scripts/gate.sh`.
```

## do not change: quoted text

Profile: readme
Kind: markdown
Rules: SD-10.1, SD-4.3

Keep a quotation, a proper name and an error string from a tool as they are. Put the quote in a block and change only the text around it.

Before:

```text
The tool says "Connection refused, couldn't reach host" so you gotta check the port.
```

After:

```text
The tool prints the message below. Check the port.

> Connection refused, couldn't reach host
```

## ask first: two readings

Profile: readme
Kind: markdown

Ask the user when two readings of a sentence give two different rewrites. Never choose one and change a fact or a decision.

Before:

```text
The service should retry failed jobs.
```

Reading A: the team requires a retry. Rewrite: "The service must retry a failed job."

Reading B: the team suggests a retry. Rewrite: "The service can retry a failed job."

Ask: "Does the service have to retry, or is the retry an option?"
