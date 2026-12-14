---
description: "A reference of the ste skill: vocabulary 8: AI and agentic development."
tags: [reference, house-rules, skills]
timestamp: 2026-12-08T05:25:39Z
---

<!-- lint-style: off imported standard with counter-examples -->

# Vocabulary 8: AI and agentic development

| | |
|---|---|
| **Part of** | STE-SD (Simplified Technical English for Software Development) |
| **Version** | 0.1 (draft, all terms are proposals) |
| **Date** | 2026-12-03 |
| **Owner** | Not assigned |
| **Review cycle** | 3 months |

**Scope:** Software that uses AI models, and systems in which a model does actions. Part A contains the model terms. Part B contains the agent terms.

> [!NOTE]
> This area changes quickly, and the industry does not agree on all terms. Examine this vocabulary each 3 months. If a model provider or a framework uses a different name for a thing, write the provider name in `code` format and use the term of this vocabulary in the text.

## How to use this vocabulary

1. Use the term in the **Term** column. Do not use the words in the **Do not use** column.
2. A term has one home. If a term is in this file, no other vocabulary defines it.
3. If the same word has a second meaning in a different vocabulary, add the qualifier. See [Terms that need a qualifier](#terms-that-need-a-qualifier).
4. Do not write about a model or an agent as a person. A model *generates*, *selects* and *returns*. It does not *think*, *want*, *feel* or *understand*.

---

# Part A: Model terms

**The boundary:** Part A is about what a model gets as input, what it gives as output, and how good the output is.

## A.1 Models

| Term | Type | Definition | Do not use |
|---|---|---|---|
| model | noun | A program that was trained on data and that generates an output from an input. | AI (for one model), the AI, bot, brain, engine, algorithm (for a trained model) |
| large language model (LLM) | noun | A model that was trained on a very large quantity of text and that generates text. | GPT (as a general word), chatbot (for the model), generative AI (for one model) |
| small language model (SLM) | noun | A language model that is small enough to run at low cost and that usually does one narrow task. | mini model, tiny model, lightweight model |
| foundation model | noun | A large model for general use that other products and models build on. | base model (unless you refer to fine-tuning), frontier model (for all) |
| model provider | noun | The company or the service that makes a model available through an API. | vendor (for this meaning), LLM provider (in the same text), lab |
| model version | noun | The exact identifier of one release of a model. Example: `claude-sonnet-4-5`. | model name (for the exact identifier), snapshot |
| model parameter | noun | One of the numbers in a model that training sets. | parameter (alone), weight (in the same text) |
| multimodal model | noun | A model that accepts or generates more than one type of data, for example text and images. | vision model (for all), omni model |
| classifier | noun | A model that puts an input into one of a fixed set of classes. | detector (for all), filter (for the model) |
| model router | noun | A component that selects which model processes each request. | router (alone), dispatcher, switch, gateway (for this meaning) |
| fallback model | noun | The model that the system uses when the first model is not available or fails. | backup model, secondary model |

## A.2 Training

| Term | Type | Definition | Do not use |
|---|---|---|---|
| training | noun | The process that sets the model parameters from data. | learning (for the process), teaching |
| training data | noun | The data that the training uses. | corpus (for all types), dataset (if the purpose is important) |
| fine-tuning | noun | Additional training of an existing model on a smaller data set for a specific task. | tuning (alone), retraining, customization (for this meaning) |
| distillation | noun | The training of a small model to give the same outputs as a large model. | compression (for this meaning), shrinking |
| knowledge cutoff | noun | The date after which the training data contains no information. | training cutoff (in the same text), cutoff (alone) |

## A.3 Input

| Term | Type | Definition | Do not use |
|---|---|---|---|
| token | noun | The unit of text that a model reads and generates. A token is a word or a part of a word. | word (for a token), piece, access token (this is a different thing) |
| context | noun | All the input that the model receives for one inference: the prompts, the messages, the tool results and the files. | memory (for this meaning), history (for all input), prompt (for all input) |
| context window | noun | The maximum number of tokens that a model can receive and generate in one inference. | context length (in the same text), context size, memory (for this meaning) |
| prompt | noun | The text instruction that a person or a program gives to a model. | query (for an instruction), question (for all prompts), command, ask (as a noun) |
| system prompt | noun | The prompt that the developer or the operator sets. It applies to the full conversation and comes before the user prompt. | system message (in the same text), preamble, instructions (alone), meta prompt |
| user prompt | noun | The prompt that the user writes. | user message (in the same text), input (alone), query |
| prompt template | noun | A prompt with placeholders that a program fills before it sends the prompt. | prompt (for the template), skeleton |
| few-shot example | noun | An example of an input and the correct output that the prompt contains. | shot, demo, sample (in a prompt) |
| prompt cache | noun | A mechanism of the model provider that keeps a processed part of the context, so that later requests cost less. | cache (alone), context cache (in the same text) |
| context engineering | noun | The work to select and arrange what goes into the context, so that the model has the necessary information and no more. | prompt engineering (for this meaning), context stuffing |

## A.4 Output

| Term | Type | Definition | Do not use |
|---|---|---|---|
| inference | noun | One run of a model that generates an output from a context. | call (for the run), generation (in the same text), prediction (for a language model) |
| model output | noun | The data that a model generates in one inference. | completion, response (alone), answer (for all outputs), reply, generation |
| structured output | noun | A model output that obeys a specified schema, for example a JSON schema. | JSON mode (as a general word), formatted output |
| reasoning output | noun | The text in which a model works through a problem before it gives the final model output. | thinking, thoughts, chain of thought (for the output), scratchpad |
| streaming | noun | The delivery of the model output in parts while the model generates it. | — |
| temperature | noun | A setting that controls how much the model output changes between inferences with the same context. | creativity, randomness (for the setting) |
| output limit | noun | The maximum number of tokens that the model can generate in one inference. | max tokens (unless you refer to the API field), length limit |
| stop reason | noun | The value that tells why the model stopped the generation. Example: the output limit. | finish reason (in the same text), end reason |
| token usage | noun | The number of input tokens and output tokens of one inference or one agent run. | consumption, spend (for tokens), cost (for a token count) |
| token budget | noun | The maximum token usage that a task, an agent run or a tenant is permitted. | allowance, quota (for this meaning), cap |
| time to first token | noun | The time between the request and the first part of a streamed model output. | TTFT (without a definition), first-byte time |

## A.5 Retrieval

| Term | Type | Definition | Do not use |
|---|---|---|---|
| embedding | noun | A list of numbers that represents the meaning of a text or of other data. | vector (for an embedding, in the same text), encoding (for this meaning) |
| vector store | noun | A database that stores embeddings and finds the nearest ones to a query. | vector database (in the same text), vector DB, index (for the database) |
| similarity search | noun | A search that finds the items whose embeddings are nearest to the embedding of the query. | semantic search (in the same text), vector search, nearest-neighbor lookup |
| chunk | noun | A part of a document that the system stores and retrieves as one unit. | passage (in the same text), segment, snippet, piece |
| retrieval | noun | The step that finds the relevant chunks or records for a query. | search (for this step), lookup, recall (for the step) |
| retrieval-augmented generation (RAG) | noun | A method in which the system retrieves relevant content and puts it in the context before the inference. | grounded generation (in the same text), search-augmented |
| reranker | noun | A model that puts retrieved chunks in a better sequence of relevance. | re-ranker, second-stage ranker |
| knowledge base | noun | The collection of approved content from which the system retrieves. | KB (without a definition), corpus (for this meaning), docs (for the collection) |
| grounding | noun | The connection of each statement in a model output to a source in the context. | anchoring, sourcing |
| citation | noun | A reference in a model output to the source of a statement. | source link (in the same text), footnote, attribution |

## A.6 Quality and evaluation

| Term | Type | Definition | Do not use |
|---|---|---|---|
| evaluation | noun | A measurement of the quality of model outputs or agent runs against a defined set of cases. | eval (in formal text), test (for a model), benchmark (for an internal set), check |
| evaluation case | noun | One input with its expected output or its grading rule. | eval, test case (for a model), example, sample |
| golden set | noun | A set of evaluation cases whose expected outputs are approved by experts. | golden dataset (in the same text), gold standard, ground truth (for the set), reference set |
| evaluator | noun | The code, the model or the person that gives a score to a model output. | grader (in the same text), judge, scorer, checker |
| model evaluator | noun | An evaluator that is a model. | LLM judge, LLM-as-a-judge, auto-grader, AI judge |
| human review | noun | The examination and the score of model outputs by a person. | manual eval, human eval, spot check |
| rubric | noun | The written criteria that an evaluator uses to give a score. | scoring guide (in the same text), checklist (for this meaning) |
| accuracy | noun | The percentage of evaluation cases for which the model output is correct. | correctness (for the number), quality (for this number) |
| precision | noun | Of the items that the model marked as positive, the percentage that are correct. | accuracy (for this meaning) |
| recall | noun | Of all the positive items, the percentage that the model found. | coverage (for this meaning), sensitivity (in the same text) |
| faithfulness | noun | The degree to which a model output contains only statements that the context supports. | groundedness (in the same text), factuality (for this meaning) |
| hallucination | noun | A statement in a model output that is false or that no source supports, written as a fact. | confabulation, fabrication (in the same text), made-up answer, lie |
| model drift | noun | A change in the quality of model outputs with time, because the model version or the input data changed. | drift (alone), decay, regression (for this meaning) |

## A.7 Safety of models

| Term | Type | Definition | Do not use |
|---|---|---|---|
| prompt injection | noun | An attack in which text in the context contains instructions that make the model do something that the operator did not intend. | injection (alone), prompt hacking, prompt attack |
| jailbreak | noun | A prompt that makes a model ignore its safety rules. | bypass (as a noun), unlock, exploit (for a prompt) |
| content filter | noun | A component that blocks an input or a model output that breaks a content rule. | moderation (for the component), safety filter (in the same text), censor |
| red-team exercise | noun | A planned attempt by authorized persons to make a model or an agent behave in an unsafe way. | red teaming (as a noun in formal text), adversarial testing (in the same text), pen test (for a model) |
| untrusted content | noun | Content in the context that does not come from the operator or the user. Examples: a web page, a tool result, a file. | external data (for this meaning), third-party input, tainted input |

---

# Part B: Agent terms

**The boundary:** Part B is about what a model is permitted to do, and how people control and examine the work.

## B.1 Agents and runs

| Term | Type | Definition | Do not use |
|---|---|---|---|
| agent | noun | A system in which a model selects and does actions with tools, in a loop, until a task is complete. | AI agent (after the first use), bot, assistant (for an agent), copilot, AI worker, digital employee |
| workflow | noun | A sequence of model inferences and tool calls in which code sets the path, not the model. | agent (for a fixed sequence), chain, pipeline (for this meaning), flow |
| agent loop | noun | The cycle in which an agent gets context, does an inference, makes tool calls, and reads the tool results. | loop (alone), ReAct loop (as a general word), think-act cycle |
| agent run | noun | One full execution of an agent for one task, from the first prompt to the final result. | session (for one task), job (for this meaning), execution, invocation, rollout |
| agent session | noun | A sequence of agent runs and messages that share one context. | conversation (for an agent), thread, chat (for an agent), session (alone) |
| turn | noun | One message from the user or one full response of the agent in an agent session. | round, exchange, step (for this meaning) |
| agent step | noun | One inference together with its tool calls and tool results in an agent loop. | step (alone), iteration, hop, action (for the full step) |
| task | noun | One unit of work with a defined result that a person or an agent gives to an agent. | job, mission, ask (as a noun), ticket (for this meaning), request (for this meaning) |
| goal | noun | The result that the task must achieve, as the person states it. | objective (in the same text), intent, mission |
| harness | noun | The software that runs the agent loop: it builds the context, runs the tool calls and applies the permissions. | scaffold, scaffolding, runtime (for this meaning), framework (for one product), wrapper |
| background agent | noun | An agent that runs without a person who watches the run. | async agent, headless agent, autonomous agent (for this meaning), unattended agent |
| scheduled task | noun | A task that the system starts at a specified time or interval. | cron job (for an agent), routine, trigger, automation |

## B.2 Tools and extensions

| Term | Type | Definition | Do not use |
|---|---|---|---|
| tool | noun | A function that the harness makes available to the model, with a name, a description and an input schema. | function (for a tool), plugin (for one tool), action (for a tool), capability, API (for a tool) |
| tool definition | noun | The name, the description and the input schema of a tool, as the context contains them. | tool spec, tool schema (for the full definition), function declaration, manifest |
| tool call | noun | A model output that asks the harness to run one tool with specified inputs. | function call, tool use (in the same text), tool invocation, action |
| tool result | noun | The data that the harness returns to the model after a tool call. | tool output (in the same text), tool response, observation, function result |
| Model Context Protocol (MCP) | noun | An open protocol through which a harness connects to external tools and data. | — |
| MCP server | noun | A program that makes tools and data available through the Model Context Protocol. | MCP (for a server), connector (unless the product uses this name), MCP tool (for the server), integration |
| MCP client | noun | The part of the harness that connects to an MCP server. | MCP host (for the client) |
| skill | noun | A folder of instructions and files that an agent loads when a task needs it. | playbook, recipe, prompt (for a skill), macro, capability |
| plugin | noun | A package that adds skills, tools, agent hooks or subagents to a harness in one installation. | extension (in the same text), add-on, skill (for a package), pack |
| agent hook | noun | A script that the harness runs automatically at a defined point of the agent loop. Example: before each tool call. | hook (alone), callback, trigger, interceptor |
| agent instruction file | noun | A file in a repository that gives standing instructions to all agents that operate in it. Example: `CLAUDE.md`. | rules file, memory file (for this meaning), system prompt (for the file), config (for this file) |
| code execution | noun | The ability of an agent to run code that it wrote, in a sandbox. | code interpreter (unless the product uses this name), running code (as a noun) |
| computer use | noun | The ability of an agent to operate a graphical interface through screenshots, the pointer and the keyboard. | desktop automation (for this meaning), screen control, GUI agent (for the ability) |

## B.3 Multi-agent systems

| Term | Type | Definition | Do not use |
|---|---|---|---|
| multi-agent system | noun | A system in which two or more agents do parts of one task. | swarm, crew, agent team (in formal text), agent mesh, hive |
| orchestrator | noun | The agent that divides a task, gives the parts to subagents, and combines their results. | lead agent (in the same text), manager agent, supervisor, coordinator, planner (for this role), main agent |
| subagent | noun | An agent that an orchestrator starts for one part of a task. It has its own context. | sub-agent, child agent, worker (for an agent), helper, delegate |
| handoff | noun | The transfer of a task, with its context, from one agent to a different agent. | delegation (in the same text), transfer (as a general word), routing (for this meaning), pass-off |
| handoff to a person | noun | The transfer of a task from an agent to a person because the agent cannot or must not continue. | escalation (for an agent), human takeover, fallback to human, bail-out |
| handoff summary | noun | The text that tells the receiver of a handoff what was done, what was found, and what is necessary next. | handoff note (in the same text), brief, context dump, status |

## B.4 Plans and memory

| Term | Type | Definition | Do not use |
|---|---|---|---|
| plan | noun | The ordered list of steps that an agent writes before it does a task. | strategy, approach, roadmap (for a task), to-do list (for a plan), outline |
| execution plan | noun | A plan that a person approved and that a ticket or a review comment contains, so that an agent can do it. | implementation plan (in the same text), fix plan, agent plan, spec (for a plan), runbook (for this meaning) |
| specification | noun | A document that states what the result of a task must be and how to prove that it is correct. | spec (in formal text), requirements doc, PRD (for this meaning), brief |
| stop condition | noun | The rule that ends an agent run. Examples: the task is complete, the token budget is used, the turn limit is reached. | exit condition (in the same text), termination criteria, halt rule |
| turn limit | noun | The maximum number of agent steps in one agent run. | max turns (unless you refer to the setting), iteration cap, step limit (in the same text) |
| memory | noun | Information that the system keeps outside the context and gives to an agent in a later agent session. | context (for stored information), knowledge (for memory), history (for this meaning), long-term memory (in the same text) |
| session memory | noun | Information that an agent keeps only for the current agent session. | short-term memory, working memory, scratchpad (for this meaning) |
| context compaction | noun | The replacement of the older part of the context with a summary, so that the agent session can continue in the context window. | compression (for this meaning), summarization (for this step), truncation (if a summary is kept), pruning |
| checkpoint | noun | A saved condition of an agent run or of the files, to which the system can return. | snapshot (for this meaning), save point, restore point |

## B.5 Control and safety

| Term | Type | Definition | Do not use |
|---|---|---|---|
| tool permission | noun | The rule that tells if an agent can do a specified tool call: permitted, permitted after human approval, or blocked. | permission (alone), access (for a tool), allow rule, grant |
| permission mode | noun | The setting that tells how the harness applies tool permissions in an agent run. Example: ask before each change. | approval mode (in the same text), autonomy mode, trust level |
| human approval | noun | The explicit agreement of a person before an agent does a specified action. | human in the loop (for one approval), HITL, sign-off, confirmation (in the same text), green light |
| human oversight | noun | The ability of people to see, to stop and to correct what an agent does. | human in the loop (for the general ability), supervision (in the same text), babysitting |
| autonomy level | noun | The degree to which an agent does actions without human approval. | independence, freedom, agency (for this meaning), trust (for this meaning) |
| guardrail | noun | A control in code that blocks or changes an agent action or a model output that breaks a rule. | safety rail, safeguard (in the same text), filter (for all guardrails), policy (for the code), prompt (a prompt is not a guardrail) |
| destructive action | noun | An action that deletes or overwrites data, or that a person cannot easily reverse. Examples: a delete, a force push, a sent email. | dangerous action, risky action, irreversible action (unless it cannot be reversed at all) |
| reversible action | noun | An action whose effect a person or the agent can fully remove. | safe action, undoable action |
| dry run | noun | An execution that shows what an action will change but that changes nothing. | simulation (for this meaning), preview (in the same text), test run (for this meaning), what-if |
| agent identity | noun | The identity under which an agent does actions in other systems. It is separate from the identity of the person. | bot account, agent user, service account (unless it is one) |

## B.6 Evaluation of agents

| Term | Type | Definition | Do not use |
|---|---|---|---|
| trajectory | noun | The full recorded sequence of agent steps in one agent run: each inference, tool call and tool result. | trace (for an agent run), transcript (unless it is only the messages), rollout, path, log (for this meaning) |
| agent evaluation | noun | An evaluation that measures the final result and the trajectory of agent runs. | agent eval (in formal text), agent test, agent benchmark (for an internal set) |
| task success rate | noun | The percentage of tasks in an evaluation that the agent completed correctly. | pass rate (in the same text), completion rate, win rate, accuracy (for agent tasks) |
| tool call error | noun | A tool call that failed, used the incorrect tool, or used incorrect inputs. | tool misuse, bad call, tool hallucination |

---

## Technical verbs

| Verb | Approved meaning |
|---|---|
| prompt | To give a prompt to a model. |
| generate | To make a model output. Use this verb for a model. Do not use *write*, *think* or *say*. |
| train | To set the model parameters from data. |
| fine-tune | To train an existing model more for a specific task. |
| embed | To calculate an embedding for data. |
| retrieve | To find relevant chunks or records for a query. Use this verb only for retrieval. |
| ground | To connect a statement to a source in the context. |
| evaluate | To measure the quality of model outputs or agent runs with an evaluation. |
| call | To make a tool call. Example: *The agent calls the `search` tool.* |
| hand off | To transfer a task from one agent to a different agent or to a person. |
| approve | To give human approval. |
| compact | To replace the older part of the context with a summary. |
| stream | To deliver a model output in parts. |

## Terms from other vocabularies

Do not define these terms here. Use them as the other vocabulary defines them.

| Term | Home |
|---|---|
| timeout, retry, idempotent operation | Vocabulary 1: System design and architecture |
| rate limit, cache, schema, structured data terms | Vocabulary 3: Backend and data |
| pull request, code review, ticket, commit | Vocabulary 4: Delivery |
| regression, baseline, benchmark, false positive, flaky test | Vocabulary 5: Testing and quality |
| metric, latency, alert, incident | Vocabulary 6: Infrastructure and operations |
| sandbox, least privilege, secret, audit log, personal data, allowlist | Vocabulary 7: Security and privacy |

## Terms that need a qualifier

| Word | In this vocabulary | In a different vocabulary |
|---|---|---|
| token | token | access token (Vocabulary 7) |
| model | model | domain model (Vocabulary 1) |
| parameter | model parameter | query parameter, path parameter (Vocabulary 3) |
| cache | prompt cache | cache (Vocabulary 3) |
| orchestrator | orchestrator | container orchestrator (Vocabulary 6) |
| server, client | MCP server, MCP client | server, client (Vocabulary 1) |
| session | agent session | session (Vocabulary 7) |
| permission | tool permission | permission (Vocabulary 7) |
| hook | agent hook | pre-commit hook (Vocabulary 4) |
| trace | trajectory | trace (Vocabulary 6) |
| review | human review | code review (Vocabulary 4) |
| plan | plan, execution plan | test plan (Vocabulary 5) |
| test | evaluation | test (Vocabulary 5) |
| escalation | handoff to a person | escalation (Vocabulary 6) |
| injection | prompt injection | injection attack (Vocabulary 7) |
| workflow | workflow | pipeline (Vocabulary 4) |
| step | agent step | stage (Vocabulary 4) |
| budget | token budget | error budget (Vocabulary 6) |
| drift | model drift | configuration drift (Vocabulary 6) |
