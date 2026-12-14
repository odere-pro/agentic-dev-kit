---
description: "A reference of the ste skill: the rules of Simplified Technical English for software development."
tags: [reference, house-rules, skills]
timestamp: 2026-12-08T05:25:39Z
---

<!-- lint-style: off imported standard with counter-examples -->

# STE-SD: Simplified Technical English for Software Development

| | |
|---|---|
| **Version** | 0.1 (draft for team review) |
| **Date** | 2026-12-03 |
| **Based on** | The structure and principles of ASD-STE100 Simplified Technical English |
| **Status** | Internal adaptation. Not an ASD publication. |

**Summary:** STE-SD is a controlled language for software documentation. It keeps the nine rule sections of ASD-STE100 and adapts them for software teams. It adds one section for software-specific text and one section for document types. Use it to write text that a reader can understand correctly the first time.

---

## Contents

- [0. About this standard](#0-about-this-standard)
- [Part 1: Writing rules](#part-1-writing-rules)
- [1. Words](#1-words)
- [2. Noun clusters](#2-noun-clusters)
- [3. Verbs](#3-verbs)
- [4. Sentences](#4-sentences)
- [5. Procedures](#5-procedures)
- [6. Descriptive writing](#6-descriptive-writing)
- [7. Warnings, cautions and notes](#7-warnings-cautions-and-notes)
- [8. Punctuation and word counts](#8-punctuation-and-word-counts)
- [9. Writing practices](#9-writing-practices)
- [10. Software text](#10-software-text)
- [Part 2: Dictionary](#part-2-dictionary)
- [Part 3: Document profiles](#part-3-document-profiles)
- [Part 4: Compliance](#part-4-compliance)
- [Appendix A: Differences from ASD-STE100](#appendix-a-differences-from-asd-ste100)
- [Appendix B: Examples](#appendix-b-examples)

---

## 0. About this standard

### 0.1 Purpose

STE-SD has three goals:

1. A reader understands each sentence correctly the first time.
2. A reader who uses English as a second language gets the same meaning as a native speaker.
3. A machine (a translation tool or an AI agent) gets the same meaning as a person.

### 0.2 Scope

STE-SD applies to text that software teams write for other people or for AI agents:

- Design proposals and architecture decision records (ADRs)
- READMEs, runbooks and how-to guides
- API reference text and code comments
- Commit messages and pull request descriptions
- Error messages, log messages and user interface (UI) text
- Tickets and agent instructions

STE-SD does not apply to marketing text, chat messages or source code.

### 0.3 Relation to ASD-STE100

ASD-STE100 is the controlled-language standard for aerospace and defense documentation. ASD maintains it. STE-SD uses the same structure: writing rules and a dictionary. STE-SD changes the content where software documentation has different needs. Appendix A lists the differences.

STE-SD does not copy the text or the dictionary of ASD-STE100. If you need the original standard, get it from ASD.

### 0.4 How to read the rules

- Each rule has an identifier (for example, `SD-4.1`).
- **must** shows a requirement.
- **can** shows an option.
- **Not STE-SD** shows text that breaks the rule.
- **STE-SD** shows the same text after correction.

### 0.5 The ten rules to remember

If you remember only ten rules, remember these:

1. Put the summary and the necessary decision at the top. (`SD-6.1`)
2. Use one term for one thing. (`SD-1.6`)
3. Use a maximum of 20 words in an instruction and 25 words in a description. (`SD-5.1`, `SD-6.2`)
4. Keep the articles: *a*, *an*, *the*. (`SD-4.2`)
5. Use the active voice and name the actor. (`SD-3.5`)
6. Do not use idioms or figures of speech. (`SD-1.8`)
7. Use a maximum of three nouns in a cluster. (`SD-2.1`)
8. Define each abbreviation at its first use. (`SD-1.9`)
9. Use *must* for a requirement and *can* for an option. Do not use *should*. (`SD-3.7`)
10. Put code elements in `code` format and do not change them. (`SD-10.1`)

---

# Part 1: Writing rules

## 1. Words

### SD-1.1 Use only three types of words

Use only these words:

- Approved words from the dictionary (Part 2, section D.1)
- Technical names (section D.3)
- Technical verbs (section D.4)

If a word is in the not-approved list (section D.2), use the alternative.

### SD-1.2 Use each approved word with one meaning

An approved word has one meaning and one part of speech. Do not use it in a different way.

| Not STE-SD | STE-SD |
|---|---|
| The service surfaces the error. | The service shows the error. |
| Check the box. (select) | Select the checkbox. |
| The job runs fine. (*fine* = correctly) | The job runs correctly. |

### SD-1.3 Use a technical name only as a noun or an adjective

Do not use a technical name as a verb.

| Not STE-SD | STE-SD |
|---|---|
| Slack the result to the team. | Send the result to the team in Slack. |
| We will Terraform the cluster. | We will create the cluster with Terraform. |

### SD-1.4 Use the official name

Use the name that the product, the code or the glossary gives. Use the same spelling and the same capital letters.

| Not STE-SD | STE-SD |
|---|---|
| Postgres, postgres, PG | PostgreSQL |
| the indicators table | the `draft_indicators` table |

### SD-1.5 Use the shortest clear name

If two official names are available, use the shorter name. Do not make a name shorter if the short name is not official.

### SD-1.6 Use one term for one thing

After you select a term, use only that term. A different word tells the reader that you refer to a different thing.

| Not STE-SD | STE-SD |
|---|---|
| The **indicator** shows the impact. The **signal** is read-only. Each **cue** has a priority. | The **indicator** shows the impact. The indicator is read-only. Each indicator has a priority. |

Each project must have a glossary (section D.5). The glossary gives the one term for each thing.

### SD-1.7 Do not use a term for two things

One term must refer to one thing. If *review* is a database record, do not also use *review* for the activity. Use a second term (for example, *review task*) or a verb (*examine*).

### SD-1.8 Do not use idioms, figures of speech or slang

These words do not translate correctly. They also have different meanings for different readers.

| Not STE-SD | STE-SD |
|---|---|
| blast radius | the number of affected documents |
| ripple effect | effect on other documents |
| badge soup | too many labels on one screen |
| cold content | content that no reader used in 90 days |
| happy path | the usual flow without errors |
| low-hanging fruit | changes that need little work |
| under the hood | internally |
| out of the box | by default |
| boil the ocean | do too much work at one time |

Team jargon is permitted only if the glossary contains it.

### SD-1.9 Define each abbreviation at its first use

Write the full term, then the abbreviation in parentheses. After that, use only the abbreviation.

- **STE-SD:** A subject-matter expert (SME) examines the draft. The SME then approves the draft.

Section D.6 lists abbreviations that you can use without a definition (for example, API, URL, HTTP).

### SD-1.10 Use American English spelling

Write *color*, *behavior*, *canceled*, *license*. Code elements keep their original spelling.

### SD-1.11 Do not use Latin abbreviations

| Not STE-SD | STE-SD |
|---|---|
| e.g. | for example |
| i.e. | that is |
| etc. | (give the full list, or write *and other items*) |
| via | through, with |
| vs. | compared with |

---

## 2. Noun clusters

### SD-2.1 Use a maximum of three nouns in a cluster

A long cluster of nouns is difficult to read. The reader cannot tell which noun is the primary noun.

| Not STE-SD | STE-SD |
|---|---|
| tenant LLM budget limit check failure | a failure of the check on the LLM budget of the tenant |
| draft indicator snapshot build job | the job that builds the indicator snapshot of a draft |

### SD-2.2 If a technical name has more than three nouns, make it clear

Use one of these methods:

- Put the full name in `code` format if it is a code element: `DraftIndicatorSnapshotBuilder`.
- Use a hyphen between words that are closely related: *check-round result table*.
- Give the long name one time, then use a shorter name: *the indicator snapshot build job (the build job)*.

### SD-2.3 Put an article or a demonstrative before a noun cluster

Use *a*, *an*, *the*, *this* or *these*. Then the reader knows where the cluster starts.

| Not STE-SD | STE-SD |
|---|---|
| Queue reads check result cache. | The queue reads the check-result cache. |

---

## 3. Verbs

### SD-3.1 Use only these verb forms

| Form | Example | Use |
|---|---|---|
| Infinitive | to start, start | General |
| Imperative | Start the service. | Instructions |
| Simple present | The service starts. | Facts, behavior of the system |
| Simple past | The service started. | Incidents, history, commit bodies |
| Simple future | The service will start. | Plans and proposals |

Do not use other tenses.

| Not STE-SD | STE-SD |
|---|---|
| The team has been migrating the tables. | The team migrates the tables. (now) / The team migrated the tables. (complete) |
| The job would have failed. | The job fails if … |

### SD-3.2 Use the past participle only as an adjective

- **STE-SD:** The service is *deployed*. Use the *cached* result.
- **Not STE-SD:** The team has *deployed* the service.

### SD-3.3 Do not use the *-ing* form of a verb

The *-ing* form can be a verb, a noun or an adjective. This causes ambiguity.

| Not STE-SD | STE-SD |
|---|---|
| Running the migration locks the table. | The migration locks the table. |
| After restarting the worker, check the log. | After you restart the worker, examine the log. |

Exception: an *-ing* word is permitted if it is a technical name (section D.3). Examples: *logging*, *caching*, *load balancing*, *testing*, *monitoring*, *routing*.

### SD-3.4 Use a verb to show an action

Do not change a verb into a noun.

| Not STE-SD | STE-SD |
|---|---|
| Perform a validation of the input. | Validate the input. |
| The worker does the computation of the score. | The worker calculates the score. |
| Make a decision about the tier. | Decide the tier. |

### SD-3.5 Use the active voice and name the actor

- In procedures, use only the active voice.
- In descriptive text, use the active voice. The passive voice is permitted only if the actor is unknown or not important.

| Not STE-SD | STE-SD |
|---|---|
| The snapshot is saved when the round completes. | The worker saves the snapshot when the round completes. |
| Served over REST and MCP. | The API serves the indicators through REST and MCP. |
| Blocks are not fetched twice. | The worker gets the blocks only one time. |

In software, the actor is frequently a component. Name the component.

### SD-3.6 Do not use phrasal verbs if one verb is available

| Not STE-SD | STE-SD |
|---|---|
| spin up | start, create |
| tear down | remove, delete |
| kick off | start |
| figure out | find, calculate |
| fall back to | use … as an alternative |
| roll out | release |

Exception: phrasal verbs that are technical verbs in section D.4 (for example, *log in*, *roll back*, *scale up*).

### SD-3.7 Use *must*, *can* and *will* with one meaning

| Word | Meaning | Example |
|---|---|---|
| **must** | Requirement | The client must send the token. |
| **must not** | Prohibition | The service must not log secrets. |
| **can** | Option or ability | The curator can open the summary. |
| **will** | Future | Phase 2 will add the new route. |

Do not use *should*, *may*, *might*, *could*, *would*, *shall* or *need to*. These words do not tell the reader if something is a requirement.

| Not STE-SD | STE-SD |
|---|---|
| Indicators should omit the counts when Phase 2 is off. | Indicators must omit the counts when Phase 2 is off. |
| The call may fail. | The call can fail. |
| We might add a profile later. | We will possibly add a profile later. |

---

## 4. Sentences

### SD-4.1 Write short and clear sentences

Put one idea in one sentence. If a sentence has two ideas, make two sentences.

### SD-4.2 Do not omit words

Keep articles, subjects and verbs. Do not write in a telegraphic style.

| Not STE-SD | STE-SD |
|---|---|
| Deterministic, $0 LLM cost, no Anchor changes. | This tier is deterministic. It has no LLM cost. It needs no changes in Anchor. |
| Compute once per round: build and persist snapshot. | Calculate the indicators one time for each round. Then save the snapshot. |

Exceptions: titles, table cells, labels in diagrams, commit subject lines and UI text can omit words. See section 10.

### SD-4.3 Do not use contractions

Write *do not*, *cannot*, *it is*. Do not write *don't*, *can't*, *it's*.

Exception: UI text can use contractions if the product style guide permits them.

### SD-4.4 Use a vertical list for three or more items

| Not STE-SD | STE-SD |
|---|---|
| The scan finds API keys, tokens, private keys, passwords, email addresses and phone numbers. | The scan finds these items: <br>- API keys and tokens <br>- Private keys and passwords <br>- Email addresses and phone numbers |

Use a numbered list if the sequence is important. Use a bulleted list if the sequence is not important.

### SD-4.5 Use a table to compare items

If you compare three or more items by two or more properties, use a table.

### SD-4.6 Use connecting words to join related sentences

Short sentences can lose the logic between them. Use connecting words to keep the logic: *thus*, *then*, *but*, *and*, *because*, *as a result*, *for example*, *also*.

- **STE-SD:** The tenant is over budget. Thus the worker does not call the LLM. But the worker continues to build the other indicators.

### SD-4.7 Make each reference clear

Do not start a sentence with *this*, *it* or *they* if the reader cannot tell what the word refers to. Repeat the noun.

| Not STE-SD | STE-SD |
|---|---|
| The worker reads the cache and the queue. It is slow. | The worker reads the cache and the queue. The cache is slow. |

---

## 5. Procedures

Procedures tell the reader what to do. Examples: runbooks, setup steps, how-to guides, release steps.

### SD-5.1 Use a maximum of 20 words in each sentence

A code element counts as one word. See `SD-8.5`.

### SD-5.2 Write one instruction in each step

Put two actions in one step only if they occur at the same time.

| Not STE-SD | STE-SD |
|---|---|
| 1. Stop the worker, run the migration and restart it. | 1. Stop the worker. <br>2. Run the migration. <br>3. Start the worker. |

### SD-5.3 Use the imperative

| Not STE-SD | STE-SD |
|---|---|
| The operator should restart the worker. | Restart the worker. |
| You will want to check the log. | Examine the log. |

### SD-5.4 Put the condition before the instruction

The reader must know the condition before the reader does the action.

| Not STE-SD | STE-SD |
|---|---|
| Roll back the release if the error rate is more than 2%. | If the error rate is more than 2%, roll back the release. |

### SD-5.5 Put the command in a code block

Do not put a command in the middle of a sentence. Put the instruction first, then the code block.

````markdown
3. Run the migration.
```bash
npm run migrate -- --env staging
```
````

### SD-5.6 Give the expected result after an important step

- **STE-SD:** 4. Open the health page. The page shows `status: ok`.

### SD-5.7 Start a procedure with the conditions

Before step 1, list these items:

- What the reader must have (access, tools, versions)
- What must be true (for example, *The worker is stopped.*)
- How long the procedure takes, if this is important

### SD-5.8 Give the rollback steps

If a procedure changes a production system, the procedure must include the steps to go back.

---

## 6. Descriptive writing

Descriptive text gives information. Examples: design proposals, ADRs, READMEs, API descriptions, incident reports.

### SD-6.1 Put the conclusion first

Start each document with a summary of a maximum of five sentences. The summary must tell the reader these things:

1. What the document proposes or describes
2. Why it is important
3. What the reader must do (decide, review, or only read)

Also start each section with its most important sentence.

### SD-6.2 Use a maximum of 25 words in each sentence

### SD-6.3 Use one topic in each paragraph

Start the paragraph with the topic sentence. The other sentences give details about that topic.

### SD-6.4 Use a maximum of six sentences in each paragraph

Do not use one-sentence paragraphs many times in sequence. Change the length of sentences and paragraphs so that the text stays easy to read.

### SD-6.5 Give new information slowly

Put a known thing at the start of a sentence and the new information at the end. Introduce one new term at a time.

### SD-6.6 Give the reason

A design document must explain *why*. Use *because* or *thus* to connect a decision with its reason.

- **STE-SD:** The worker calculates the indicators one time for each round, because a calculation on each page load is slow and expensive.

### SD-6.7 Separate facts, decisions and open questions

Use different sections or clear labels. The reader must know if a sentence is a fact, a decision or a proposal.

| Label | Tense | Example |
|---|---|---|
| Fact (current system) | Simple present | The curator sees the number of findings. |
| Decision or proposal | *will* / *We propose* | The queue will show two indicators. |
| Requirement | *must* | The payload must not contain secrets. |
| Open question | Question | Which indicators will the queue show? |

### SD-6.8 Give each open question an owner and a default

Write the question, the owner and the proposed answer.

- **STE-SD:** **Q3 (Owner: Product):** Will the indicator stay hidden when the tenant has no traffic? **Proposal:** Yes.

### SD-6.9 Give numbers and units

Do not use words such as *fast*, *large*, *soon* or *many* if a number is available.

| Not STE-SD | STE-SD |
|---|---|
| The route is fast. | The route responds in less than 200 ms. |
| a major rewrite | a change to more than 30% of the blocks |

---

## 7. Warnings, cautions and notes

ASD-STE100 uses warnings and cautions for risks to people and equipment. STE-SD uses them for risks to data, security and service.

### SD-7.1 Use three levels

| Level | Use it for | Markdown |
|---|---|---|
| **WARNING** | Data loss that you cannot reverse, a security breach, or a legal risk | `> [!WARNING]` |
| **CAUTION** | Downtime, cost, or damage that you can reverse | `> [!CAUTION]` |
| **Note** | Information that helps the reader | `> [!NOTE]` |

### SD-7.2 Start a warning or a caution with a clear command

If a condition applies, put the condition first.

### SD-7.3 Be specific

| Not STE-SD | STE-SD |
|---|---|
| Be careful with production data. | Do not run this script in the production database. |

### SD-7.4 Give the risk

Tell the reader what occurs if the reader does not obey.

> [!WARNING]
> Do not run `drop_tenant.sql` without a backup. The script deletes all data of the tenant, and you cannot get the data back.
> [!CAUTION]
> Before you start the reindex job, tell the support team. The search is not available for approximately 10 minutes.

### SD-7.5 Put the warning before the step

The reader must read the warning before the reader does the action.

### SD-7.6 Do not put an instruction in a note

A note gives information only. If the reader must do something, write a step, a caution or a warning.

---

## 8. Punctuation and word counts

### SD-8.1 Use a colon to introduce a list or an example

### SD-8.2 Do not use a dash to join two sentences

Make two sentences, or use a connecting word.

| Not STE-SD | STE-SD |
|---|---|
| The worker saves the snapshot when the round completes—never on page refresh. | The worker saves the snapshot when the round completes. The worker does not build the snapshot when the page refreshes. |

### SD-8.3 Do not use a slash between words

A slash can mean *and*, *or*, or *and/or*. Write the word.

| Not STE-SD | STE-SD |
|---|---|
| sensitive/internal-only content | sensitive content or internal-only content |
| runs/completes | runs or completes |

Exception: a slash is permitted in code, paths, URLs, units (`req/s`) and official names (`CI/CD`, `I/O`).

### SD-8.4 Use parentheses only for these purposes

- To define an abbreviation
- To give a reference (for example, a rule number or a figure)
- To give a short example or a unit

Do not put a full sentence or a second idea in parentheses.

### SD-8.5 Count words in this way

| Item | Count |
|---|---|
| A code element in `code` format | 1 word |
| A number, with or without a unit | 1 word |
| An abbreviation | 1 word |
| A hyphenated word | 1 word |
| A title in italics or quotation marks | 1 word |
| Text in parentheses | Count as a separate sentence |
| Each item of a vertical list | Count as a separate sentence |

### SD-8.6 Use a hyphen to join words that work as one adjective

Examples: *read-only route*, *check-round result*, *plain-language summary*.

### SD-8.7 Use a serial comma

Write *a, b, and c* in a sentence. If the items are long, use a vertical list (`SD-4.4`).

---

## 9. Writing practices

### SD-9.1 Rewrite, do not replace

If you replace only the not-approved words, the sentence can become unclear. Read the sentence, find the meaning, then write a new sentence.

| Original | Word replacement only | STE-SD rewrite |
|---|---|---|
| The T3 tier degrades gracefully when the tenant is over budget. | The T3 tier decreases correctly when the tenant is over budget. | If the tenant is over budget, the worker does not call the LLM. The other indicators stay available. |

### SD-9.2 Describe the behavior, not the quality

Words such as *gracefully*, *seamlessly*, *robust* and *simply* do not tell the reader what occurs. Describe what the system does.

### SD-9.3 Write for a reader who does not know the context

Assume that the reader knows software development but does not know your project. An AI agent is also a reader of this type.

### SD-9.4 Do a check after you write

Read the text one time as a new team member. If you must read a sentence two times, rewrite the sentence.

---

## 10. Software text

This section has no equivalent in ASD-STE100.

### SD-10.1 Put code elements in `code` format and do not change them

Code elements are names that the reader can find in the code or type into a tool. Examples: identifiers, file paths, commands, routes, field names, configuration keys, values.

- Do not translate a code element.
- Do not make it plural with *s*. Write *`Review` records*, not *`Review`s*.
- Do not use a code element as a verb. Write *run `git rebase`*, not *`rebase` the branch*.

### SD-10.2 Do not use a code element as a general word

If the text refers to the idea, use the glossary term. If the text refers to the element in the code, use `code` format.

- **STE-SD:** A curator examines a draft. The system stores each examination as a `Review` record.

### SD-10.3 Placeholders

Write a placeholder in angle brackets and lowercase: `<tenant-id>`. Explain each placeholder after the code block.

### SD-10.4 Error messages

An error message must have three parts in this sequence:

1. What occurred
2. Why it occurred, if the system knows
3. What the user can do

| Not STE-SD | STE-SD |
|---|---|
| Oops! Something went wrong. | The file did not upload. The file is larger than 20 MB. Select a smaller file. |
| Invalid input. | The date is not valid. Use the format YYYY-MM-DD. |

Do not blame the user. Do not use humor. Do not show internal data such as a stack trace or a secret.

### SD-10.5 Log messages

- Write a log message in the simple past or the simple present: *Saved the snapshot.* / *The token is not valid.*
- Put variable data in fields, not in the sentence.
- A log message must not contain secrets or personal data.

### SD-10.6 UI text

- Use a verb for a button: *Save*, *Approve the draft*.
- Use the same term in the UI, in the documentation and in the glossary.
- UI text can omit articles if space is limited. Keep the term and the verb.
- Do not use color or a symbol as the only carrier of meaning.

### SD-10.7 Commit messages

| Part | Rule |
|---|---|
| Subject line | Imperative. Maximum 72 characters. No period. Articles can be omitted. |
| Body | Full sentences. Tell *what* changed and *why*. Simple past or simple present. |

````text
Add grounding-impact route to review API
The curator needs the number of answers that use a changed block.
This route joins the changed blocks with the interaction data.
The route excludes replay traffic.
````

### SD-10.8 Pull request descriptions

Use this structure: **Summary** (what and why), **Changes** (list), **How to test** (procedure, section 5), **Risks** (section 7).

### SD-10.9 API reference text

- Start the description of an operation with a verb in the simple present: *Returns the indicators of a review.*
- For each parameter, give the type, the unit, the default value and the limits.
- For each error, give the condition that causes it.

### SD-10.10 Code comments

- Explain *why*, not *what*. The code shows what.
- Use full sentences with articles.
- Do not use `TODO` without an owner or a ticket: `TODO(PROJ-123): Remove this flag after the migration.`

### SD-10.11 Agent instructions and prompts

All rules of sections 1 to 9 apply. Also obey these rules:

- Give one instruction in each sentence.
- Use *must* and *must not* for constraints.
- Put the condition first (`SD-5.4`).
- Do not use capital letters or repeated words for emphasis.

### SD-10.12 Diagrams

- Each node label uses a glossary term or a code element.
- Each arrow has a direction. Label an arrow if its meaning is not obvious.
- Text in a diagram can omit articles.

---

# Part 2: Dictionary

The dictionary controls the words. It has six parts:

| Part | Content | Who maintains it |
|---|---|---|
| D.1 | Approved general words | STE-SD owner |
| D.2 | Not-approved words and alternatives | STE-SD owner |
| D.3 | Technical name categories | STE-SD owner |
| D.4 | Technical verb categories | STE-SD owner |
| D.5 | Project glossary (template) | Each project |
| D.6 | Abbreviations that need no definition | STE-SD owner |

> [!NOTE]
> D.1 and D.2 are starter lists. They are not complete. Add a word only if the team agrees on one meaning for it.

## D.1 Approved general words (starter list)

Each word has one part of speech and one meaning.

### Verbs

| Word | Approved meaning | Do not use it for |
|---|---|---|
| add | To put one more item in a set | — |
| apply | To put a change or a rule into effect | — |
| approve | To accept formally | — |
| calculate | To get a result with mathematics | — |
| cause | To make something occur | — |
| change | To make or become different | — |
| compare | To examine two items for differences | — |
| complete | To finish | — |
| contain | To have inside | — |
| continue | To not stop | — |
| create | To make a new item | — |
| decrease | To make or become smaller | — |
| delete | To remove permanently | — |
| do | To perform an action | — |
| examine | To look at carefully | — |
| find | To discover or locate | — |
| get | To receive or read | *understand* |
| give | To supply | — |
| increase | To make or become larger | — |
| keep | To continue to have | — |
| make | To produce | — |
| move | To change position or location | — |
| obey | To do what a rule says | — |
| occur | To happen | — |
| open | To make available for use or view | — |
| prevent | To make sure that something does not occur | — |
| read | To get data from | — |
| remove | To take away | — |
| replace | To put a new item in the place of an old item | — |
| save | To write data so that it stays | — |
| select | To choose | — |
| send | To cause to go to a destination | — |
| set | To give a value to | — |
| show | To make visible | — |
| start | To begin | — |
| stop | To end an operation | — |
| tell | To give information to | — |
| use | To operate or apply for a purpose | — |
| write | To put data into | — |

### Other words

| Word | Part of speech | Approved meaning |
|---|---|---|
| after, before | conjunction, preposition | Time sequence |
| also | adverb | In addition |
| and, or, but | conjunction | — |
| approximately | adverb | Almost equal to |
| available | adjective | Ready for use |
| because | conjunction | Gives the reason |
| correct | adjective | Without error |
| current | adjective | That exists now |
| different | adjective | Not the same |
| each | adjective | Every one of a set, taken separately |
| equal | adjective | The same in quantity |
| if | conjunction | Gives a condition |
| large, small | adjective | Size |
| maximum, minimum | noun, adjective | Limits |
| necessary | adjective | Needed |
| new, old | adjective | — |
| only | adverb | And nothing more |
| possible | adjective | That can occur |
| same | adjective | Not different |
| then | adverb | Next in sequence |
| thus | adverb | As a result |
| until | conjunction | Up to the time that |
| when | conjunction | At the time that |
| while | conjunction | During the time that (not *although*) |

## D.2 Not-approved words and alternatives (starter list)

| Not approved | Use | Example in STE-SD |
|---|---|---|
| ability to | can | The curator can open the draft. |
| accomplish, achieve | do, complete | Complete the migration. |
| additional | more, other | Add more workers. |
| allow, enable (general) | let, make … possible; can | The route lets the client read the indicators. |
| although, whereas | but | The job is slow, but it is correct. |
| as (reason) | because | Stop the job because the queue is full. |
| assist, facilitate | help | The summary helps the curator. |
| calibrate (figurative) | adjust, set | The curator adjusts the review effort. |
| check (verb, general) | examine; make sure that | Make sure that the worker is stopped. |
| collapse (figurative) | decrease, summarize | The summary decreases the read time. |
| commence, initiate, kick off | start | Start the job. |
| currently | now | The route is not available now. |
| defer | do later; move to version 2 | We will add this indicator in version 2. |
| degrade gracefully | (describe the behavior) | See `SD-9.1`. |
| determine | find, calculate, decide | Find the cause. |
| ensure, verify | make sure that | Make sure that the test passes. |
| essentially, basically, simply, just | (delete) | — |
| fetch (general text) | get | The worker gets the blocks. |
| fix (noun) | correction | The correction is in version 2.3. |
| flag (verb) | mark; show | The scan marks the paragraph. |
| handle | process; (name the action) | The worker processes the event. |
| however | but | — |
| impact (verb) | have an effect on; change | The draft changes five documents. |
| in order to | to | — |
| issue (general) | problem, error, defect | — |
| leverage, utilize | use | — |
| modify, alter | change | — |
| multiple, several, numerous | (give the number); many | — |
| obtain, retrieve | get | — |
| once (= when) | when, after | After the round completes, … |
| once (= one time) | one time | — |
| perform, carry out, execute (general) | do, run | Run the script. |
| persist (verb) | save | The worker saves the snapshot. |
| prior to | before | — |
| provide | give, supply | — |
| require | need; must | The route needs a token. |
| seamless, robust, graceful, elegant | (describe the behavior) | — |
| should, may, might, shall | must, can, will | See `SD-3.7`. |
| since (reason) | because | — |
| subsequent | next, later | — |
| sufficient | enough | — |
| surface (verb) | show | The card shows the indicators. |
| terminate | stop, end | — |
| touch (figurative) | change; use | The draft changes two warnings. |
| trigger (verb, general) | start, cause | The push starts a check round. |
| upon | when, on | — |
| via | through, with | — |
| while (contrast) | but | — |
| wish, desire | want | — |

## D.3 Technical name categories

A word is a technical name if it is in one of these categories. A technical name does not have to be in D.1. Use it only as a noun or an adjective (`SD-1.3`).

| # | Category | Examples |
|---|---|---|
| 1 | Names of products, services, components and modules | PostgreSQL, the curation worker, `neo-curation` |
| 2 | Names in code: identifiers, types, fields, routes, files, paths | `DraftIndicators`, `access_labels`, `GET /reviews/{id}` |
| 3 | Names of tools, languages, frameworks and protocols | TypeScript, Terraform, HTTP, OAuth |
| 4 | Software concepts and data structures | queue, cache, index, snapshot, schema, endpoint, token, transaction |
| 5 | Software processes and practices (includes *-ing* names) | deployment, logging, caching, testing, code review, continuous integration |
| 6 | Environments and infrastructure | production, staging, cluster, container, region |
| 7 | Roles and teams | curator, operator, tenant, administrator, the platform team |
| 8 | UI elements | button, tab, dialog, checkbox, table row |
| 9 | States, statuses and levels | `open`, `resolved`, blocker, tier 1 |
| 10 | Errors, events and signals | timeout, exception, `409 Conflict`, alert |
| 11 | Units, quantities and metrics | ms, MB, requests per second, latency, error rate, percentile |
| 12 | Documents, standards and regulations | ADR, runbook, RFC 9110, GDPR |
| 13 | Domain terms of the product, defined in the project glossary | finding, indicator, draft, publication |
| 14 | Mathematical, logical and data terms | sum, average, boolean, null, hash |

## D.4 Technical verb categories

A technical verb describes a software operation that has no simple general word. Use it only with its software meaning.

| # | Category | Verbs |
|---|---|---|
| 1 | Build and release | build, compile, deploy, release, roll back, package, install, configure, migrate, provision |
| 2 | Source control | commit, push, pull, merge, rebase, branch, tag, clone, revert |
| 3 | Data operations | query, index, cache, parse, serialize, encode, decode, validate, sort, filter, join, hash, back up, restore |
| 4 | Security | authenticate, authorize, encrypt, decrypt, sign, revoke, rotate |
| 5 | Runtime operations | run, call, return, throw, catch, retry, time out, restart, scale up, scale down, poll, subscribe, publish, schedule, queue |
| 6 | Observation and test | log, monitor, trace, debug, test, mock, benchmark, profile |
| 7 | User operations | click, type, log in, log out, scroll, upload, download, drag |
| 8 | AI operations | prompt, embed, retrieve, ground, fine-tune, evaluate |

> [!NOTE]
> In D.2, *retrieve* and *execute* are not approved as general words. In D.4, *retrieve* is approved only for AI retrieval. Write *run* for code and commands.

## D.5 Project glossary (template)

Each project keeps a glossary in its repository (for example, `docs/glossary.md`). The glossary is the source for `SD-1.6` and `SD-1.7`.

| Term | Type | Definition | Do not use | Code element |
|---|---|---|---|---|
| indicator | noun | A read-only item of context about a draft. It does not block approval. | signal, cue, chip, badge | `DraftIndicators` |
| finding | noun | A defect on a draft that a person can act on. It has a lifecycle. | flag, issue, alert | `Finding` |
| draft | noun | A proposed new version of a document that waits for review. | submission, change | `Draft` |
| curator | noun | A person who approves or rejects drafts. | reviewer, editor | — |

Rules for the glossary:

1. Each glossary has one owner.
2. A new term needs a definition of one or two sentences in STE-SD.
3. The *Do not use* column lists the synonyms that writers used before.
4. If a term changes, change the documentation and the UI text in the same release.

## D.6 Abbreviations that need no definition

API, CI/CD, CLI, CPU, CSS, CSV, DNS, HTML, HTTP, HTTPS, ID, IDE, I/O, IP, JSON, OS, PDF, PR (in a repository context), RAM, REST, SDK, SQL, SSH, TLS, UI, URL, UTC, UUID, XML, YAML.

Define all other abbreviations at first use (`SD-1.9`). This includes LLM, MCP, PII, SME, KB, SLA and all project abbreviations.

---

# Part 3: Document profiles

Each document type uses the general rules (sections 1 to 4, 8 and 9) and the sections in this table.

| Document type | Primary sections | Sentence limit | Special rules |
|---|---|---|---|
| Design proposal | 6, 7 | 25 | Summary first. Open questions with owner and default. |
| ADR | 6 | 25 | Structure: Context, Decision, Consequences. Decision uses *will*. |
| README | 5, 6 | 20 and 25 | First paragraph tells what the project does. Then: install, use, configure. |
| Runbook | 5, 7 | 20 | Conditions first. Rollback steps. Expected results. |
| How-to guide | 5 | 20 | One task in each guide. |
| API reference | 6, 10.9 | 25 | Descriptions start with a present-tense verb. |
| Incident report | 6 | 25 | Simple past. Timeline in UTC. No blame. |
| Commit message | 10.7 | 72 characters (subject) | Imperative subject. |
| Pull request | 10.8, 5, 7 | 25 | Summary, Changes, How to test, Risks. |
| Error message | 10.4 | 20 | What, why, what to do. |
| UI text | 10.6 | 20 | Glossary terms only. Articles can be omitted. |
| Code comment | 10.10 | 25 | Explain why. |
| Ticket | 5, 6 | 25 | Summary, context, acceptance criteria as a list with *must*. |
| Agent instruction | 5, 10.11 | 20 | One instruction in each sentence. |

## Template: design proposal

````markdown
# <Title>
**Summary:** <What we propose. Why. What the reader must do.>
## 1. Problem
<Who has the problem. What they cannot do now. One goal sentence.>
## 2. Proposal
<What will change. Use a table to compare options.>
## 3. Design
<How it works. One diagram. Key decisions with reasons.>
## 4. Risks
<Warnings and cautions. What we will not do.>
## 5. Delivery
<Phases as a numbered list.>
## 6. Open questions
<Question. Owner. Proposal.>
## Glossary
<New terms, or a link to the project glossary.>
````

## Template: runbook

````markdown
# <Task name>
**Use this runbook when:** <condition>
**Time:** <duration> · **Owner:** <team>
## Before you start
- <Access, tools, state of the system>
## Procedure
1. <Instruction.>
<Expected result.>
## Rollback
1. <Instruction.>
## Escalation
<Who to tell, and when.>
````

---

# Part 4: Compliance

## 4.1 Checklist for the writer

**Document**

- [ ] The summary is at the top (`SD-6.1`).
- [ ] Each term agrees with the glossary (`SD-1.6`).
- [ ] Each abbreviation has a definition at first use (`SD-1.9`).

**Sentences**

- [ ] Instructions have a maximum of 20 words. Descriptions have a maximum of 25 words.
- [ ] Each sentence has its articles, a subject and a verb (`SD-4.2`).
- [ ] Each sentence is in the active voice, or the actor is not important (`SD-3.5`).
- [ ] No sentence uses *should*, *may* or *might* (`SD-3.7`).
- [ ] No sentence joins two ideas with a dash or parentheses (`SD-8.2`, `SD-8.4`).

**Words**

- [ ] No idioms or figures of speech (`SD-1.8`).
- [ ] No words from the not-approved list (D.2).
- [ ] No noun cluster has more than three nouns (`SD-2.1`).
- [ ] Code elements are in `code` format (`SD-10.1`).

**Risk**

- [ ] Each warning has a command and a risk, and comes before the step (section 7).

## 4.2 Automatic checks

A prose linter (for example, Vale) can do these checks in the editor and in continuous integration:

| Check | Rule | Method |
|---|---|---|
| Sentence length | `SD-5.1`, `SD-6.2` | Word count for each sentence |
| Not-approved words | D.2 | Substitution list |
| Glossary synonyms | `SD-1.6` | Substitution list from the *Do not use* column |
| Modal verbs | `SD-3.7` | Word list |
| Contractions | `SD-4.3` | Pattern |
| Latin abbreviations | `SD-1.11` | Word list |
| Passive voice | `SD-3.5` | Pattern (warning only) |
| Abbreviations without definition | `SD-1.9` | Pattern and exception list (D.6) |

A linter cannot check meaning. A person must check `SD-1.7`, `SD-6.6` and `SD-9.1`.

## 4.3 Levels of compliance

| Level | Requirement | Use for |
|---|---|---|
| **Level 1: Core** | The ten rules in section 0.5 | All internal documents |
| **Level 2: Full** | All rules in Part 1 and the dictionary | Runbooks, API reference, error messages, UI text, text for customers, text for translation, agent instructions |

Start with Level 1. Move a document type to Level 2 when the team is ready.

## 4.4 Ownership and change

- STE-SD has one owner. The owner approves changes to the rules and to D.1 to D.4.
- Each project owns its glossary (D.5).
- To propose a change, open a pull request against this file. Give one example of text that the change makes better.

---

# Appendix A: Differences from ASD-STE100

| Topic | ASD-STE100 | STE-SD |
|---|---|---|
| Domain | Aerospace and defense maintenance | Software development |
| Dictionary | A fixed general dictionary of approximately 900 approved words | A starter list. Each project adds a glossary. |
| Technical names | Categories for aircraft parts, tools and materials | Categories for software (D.3) |
| Technical verbs | Manufacturing, computing and other categories | Software operations only (D.4) |
| *-ing* forms | Not permitted, with the technical-name exception | Same rule. Many software process names are technical names. |
| Safety instructions | Warnings and cautions for injury and equipment damage | Warnings and cautions for data, security and service (section 7) |
| Conclusion first | Not a rule | A rule (`SD-6.1`) |
| Reasons and open questions | Not included | Rules `SD-6.6` to `SD-6.8` |
| Code elements | Not included | Section 10 |
| Document profiles | Procedures and descriptive text | 14 document types (Part 3) |
| Compliance | Full | Two levels (Part 4) |

# Appendix B: Examples

## B.1 Architecture decision

**Original**

> Compute once per check round: Build and persist a bounded `DraftIndicators` snapshot in `neo-curation` when a draft's check round runs/completes—never on page refresh. This keeps queue reads fast, auditable, and cost-bounded.

**STE-SD**

> The worker builds the indicators one time for each check round. The worker then saves them as a `DraftIndicators` snapshot in `neo-curation`. The worker does not build the indicators when the page refreshes. As a result, the queue reads fast, each snapshot has an audit record, and the cost has a limit.

## B.2 Security requirement

**Original**

> Security invariant: Never store or log raw matched secrets or PII in events, audit records, or indicator payloads—report only the category and location.

**STE-SD**

> [!WARNING]
> Do not write a secret or personally identifiable information (PII) to an event, an audit record, or an indicator payload. Write only the category and the location. If you write the value, the log exposes it to all operators.

## B.3 Open question

**Original**

> Cold-start UX: When a tenant has no Anchor interaction traffic yet (new deployment or pre-launch KB), should Indicator #2 stay silent rather than repeatedly saying "0 retrievals" on every draft? (Recommendation: yes—only show "Cold" once the KB has baseline traffic.)

**STE-SD**

> **Q3 (Owner: Product): Tenants without traffic.** A new tenant has no interaction data. Will indicator 2 stay hidden for this tenant? **Proposal:** Yes. Show "No retrievals in 90 days" only after the knowledge base has traffic.

## B.4 Runbook step

**Original**

> Kick off the reindex and keep an eye on the logs, rolling back if things look off.

**STE-SD**

> 1. Start the reindex job.
> 2. Monitor the log of the worker for 5 minutes.
> 3. If the log shows more than 10 errors, roll back the release.

## B.5 Error message

**Original**

> Whoops, we couldn't process that. Try again later?

**STE-SD**

> The draft did not save. The connection to the server stopped. Wait 1 minute, then select **Save** again.
