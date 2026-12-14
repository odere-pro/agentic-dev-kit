---
description: "A reference of the ste skill: vocabulary 1: System design and architecture."
tags: [reference, house-rules, skills]
timestamp: 2026-12-08T05:25:39Z
---

<!-- lint-style: off imported standard with counter-examples -->

# Vocabulary 1: System design and architecture

| | |
|---|---|
| **Part of** | STE-SD (Simplified Technical English for Software Development) |
| **Version** | 0.1 (draft, all terms are proposals) |
| **Date** | 2026-12-03 |
| **Owner** | Not assigned |
| **Review cycle** | 12 months |

**Scope:** The structure of a software system, the relations between its parts, and the decisions about its design. All other vocabularies reuse these terms.

## How to use this vocabulary

1. Use the term in the **Term** column. Do not use the words in the **Do not use** column.
2. A term has one home. If a term is in this file, no other vocabulary defines it.
3. If the same word has a second meaning in a different vocabulary, add the qualifier. See [Terms that need a qualifier](#terms-that-need-a-qualifier).
4. To add or change a term, open a pull request. The owner approves the change.

## Terms

### Structure

| Term | Type | Definition | Do not use |
|---|---|---|---|
| system | noun | A set of software parts that operate together for one purpose. | platform (as a general word), solution |
| service | noun | A program that runs continuously and does work for clients through an interface. | app (for a backend program), daemon |
| component | noun | A part of a system that has one clear responsibility and a defined interface. | piece, block, building block |
| module | noun | A unit of source code that groups related functions and that other code can import. | package (unless it is a published package) |
| library | noun | Code that a program includes and calls. A library does not run by itself. | lib, toolkit |
| interface | noun | The set of operations that a component makes available to other components. | surface, facade (unless it is the design pattern) |
| contract | noun | The agreed rules of an interface: the inputs, the outputs, the errors and the guarantees. | agreement, spec (as a short form) |
| dependency | noun | A component, a service or a library that a different component needs to operate. | dep, requirement (for this meaning) |
| layer | noun | A group of components with the same level of responsibility. A layer calls only the layer below it. | tier (keep *tier* for levels of service or cost) |
| boundary | noun | The line between two components or two systems. Data and calls cross a boundary only through an interface. | border, edge, seam |
| client | noun | A program that sends a request to a service. | consumer, caller (as a general word) |
| server | noun | The program that receives a request and sends the response. Use this term for the role, not for the machine. | backend (for this meaning) |
| monolith | noun | A system that the team deploys as one unit. | big ball of mud, legacy app |
| microservice | noun | A small service that the team deploys independently and that owns its data. | micro, mini service |
| tenant | noun | A customer organization whose data and configuration are separate from other customers in the same system. | account (for this meaning), customer instance |
| multi-tenancy | noun | A design in which one system serves many tenants. | — |
| configuration | noun | The values that change the behavior of a system without a change to its code. | config, settings (in technical text) |
| domain model | noun | The set of concepts and rules of the business area, as the code represents them. | model (alone), business objects |
| bounded context | noun | A part of the system in which each domain term has exactly one meaning. | — |

### Communication between components

| Term | Type | Definition | Do not use |
|---|---|---|---|
| synchronous call | noun | A call in which the client waits for the response before it continues. | blocking call, sync call |
| asynchronous call | noun | A call in which the client continues before the response is available. | async call, fire and forget |
| event | noun | A record that something occurred in the system. Other components can react to it. | signal, notification (for this meaning) |
| message | noun | A unit of data that one component sends to a different component through a message queue. | packet, envelope |
| message queue | noun | A component that holds messages until a subscriber reads them. | queue (alone, if a job queue is also in the text), bus |
| publisher | noun | A component that sends events or messages. | producer, emitter |
| subscriber | noun | A component that receives events or messages. | consumer, listener |
| event-driven architecture | noun | A design in which components communicate through events and not through direct calls. | EDA (without a definition) |
| state | noun | The data that a component keeps between two requests. | status (for this meaning) |
| stateless service | noun | A service that keeps no state between requests. | — |
| stateful service | noun | A service that keeps state between requests. | — |
| idempotent operation | noun | An operation that gives the same result when a client does it one time or many times. | safe operation, repeatable operation |

### Quality attributes

| Term | Type | Definition | Do not use |
|---|---|---|---|
| quality attribute | noun | A property of the system that you can measure and that is not a function. Examples: availability, scalability. | non-functional requirement, NFR, "-ility" |
| availability | noun | The percentage of time in which the system does its function correctly. | uptime (keep *uptime* for the measured value) |
| scalability | noun | The ability of a system to do more work when you add resources. | elasticity (for this meaning) |
| horizontal scaling | noun | An increase in capacity through more instances. | scale-out |
| vertical scaling | noun | An increase in capacity through a larger instance. | scale-up (as a noun) |
| reliability | noun | The ability of a system to operate without failure for a specified time. | robustness, stability |
| maintainability | noun | The ease with which a team can change the system. | — |
| consistency | noun | The property that all clients read the same data at the same time. | — |
| eventual consistency | noun | The property that all copies of data become the same after some time, but not immediately. | lazy consistency |
| fault tolerance | noun | The ability of a system to continue to operate when a component fails. | graceful degradation, resilience (as a general word) |
| single point of failure | noun | A component whose failure stops the full system. | SPOF (without a definition), weak link |
| redundancy | noun | More than one instance of a component, so that the system continues if one instance fails. | — |

### Resilience mechanisms

| Term | Type | Definition | Do not use |
|---|---|---|---|
| timeout | noun | The maximum time that a client waits for a response. | deadline (for this meaning) |
| retry | noun | A second or later attempt of an operation that failed. | re-attempt |
| backoff | noun | An increase of the wait time between retries. | cool-down |
| circuit breaker | noun | A mechanism that stops calls to a service that fails, and permits them again after a wait time. | fuse, kill switch |
| backpressure | noun | A mechanism by which a slow component tells a fast component to send less data. | throttling (for this meaning) |

### Change and decisions

| Term | Type | Definition | Do not use |
|---|---|---|---|
| design proposal | noun | A document that describes a problem, a proposed design, and the open questions. | design doc, RFC, tech spec, one-pager |
| architecture decision record (ADR) | noun | A short document that records one design decision, its context and its consequences. | decision log, decision doc |
| trade-off | noun | A decision in which an advantage in one quality attribute causes a disadvantage in a different one. | compromise, balance |
| constraint | noun | A limit that the design must obey. | restriction, limitation |
| design pattern | noun | A known solution to a problem that occurs frequently. | pattern (alone, if the meaning is not clear), recipe |
| anti-pattern | noun | A common solution that causes more problems than it solves. | bad practice, code smell (for design) |
| technical debt | noun | Work that the team must do later because of a faster solution now. | tech debt, cruft, mess |
| legacy system | noun | An old system that is in use but that the team does not develop actively. | old system, dinosaur |
| system migration | noun | The move of functions or users from one system to a different system. | migration (alone), cutover (for the full process) |
| backward compatibility | noun | The property that a new version operates correctly with clients of an older version. | backwards compat |
| breaking change | noun | A change that makes existing clients fail. | incompatible change, break |
| deprecation | noun | The formal statement that a function will be removed in a later version. | sunset, end of life (unless it is the removal date) |
| integration | noun | A connection between two systems through an interface. | hook-up, bridge, plumbing |
| third-party service | noun | A service that a different company operates and that the system uses. | external, vendor (for the service), SaaS (as a general word) |

## Technical verbs

| Verb | Approved meaning |
|---|---|
| call | To start an operation of a component through its interface. |
| publish | To send an event or a message to a message queue. |
| subscribe | To register a component so that it receives events or messages. |
| scale | To change the capacity of a system. |
| deprecate | To state formally that a function will be removed. |
| integrate | To connect two systems through an interface. |
| time out | To stop a wait because the timeout is complete. |
| retry | To do an operation again after a failure. |

## Terms from other vocabularies

Do not define these terms here. Use them as the other vocabulary defines them.

| Term | Home |
|---|---|
| API, endpoint, cache, rate limit | Vocabulary 3: Backend and data |
| load balancer, latency, throughput, failover | Vocabulary 6: Infrastructure and operations |
| deployment, release | Vocabulary 4: Delivery |

## Terms that need a qualifier

| Word | In this vocabulary | In a different vocabulary |
|---|---|---|
| component | component | UI component (Vocabulary 2) |
| state | state | UI state (Vocabulary 2) |
| event | event | UI event (Vocabulary 2) |
| model | domain model | model (Vocabulary 8) |
| migration | system migration | schema migration (Vocabulary 3) |
| server | server (the role) | host (Vocabulary 6), MCP server (Vocabulary 8) |
| client | client | MCP client (Vocabulary 8) |
