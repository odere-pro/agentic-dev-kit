---
description: "A reference of the ste skill: vocabulary 3: Backend and data."
tags: [reference, house-rules, skills]
timestamp: 2026-12-08T05:25:39Z
---

<!-- lint-style: off imported standard with counter-examples -->

# Vocabulary 3: Backend and data

| | |
|---|---|
| **Part of** | STE-SD (Simplified Technical English for Software Development) |
| **Version** | 0.1 (draft, all terms are proposals) |
| **Date** | 2026-12-03 |
| **Owner** | Not assigned |
| **Review cycle** | 12 months |

**Scope:** Server logic, the interfaces between systems, and the storage and movement of data.

## How to use this vocabulary

1. Use the term in the **Term** column. Do not use the words in the **Do not use** column.
2. A term has one home. If a term is in this file, no other vocabulary defines it.
3. If the same word has a second meaning in a different vocabulary, add the qualifier. See [Terms that need a qualifier](#terms-that-need-a-qualifier).
4. To add or change a term, open a pull request. The owner approves the change.

## Terms

### APIs

| Term | Type | Definition | Do not use |
|---|---|---|---|
| backend | noun | The code that runs on the server and that the user does not see. | server side (as a noun), back-end, back end |
| API | noun | The interface through which a program uses a service. | interface (if you refer to a specific API), integration point |
| endpoint | noun | One operation of an API, identified by an HTTP method and a path. Example: `GET /reviews/{id}`. | route (for an API), URL (for the operation), API (for one operation) |
| resource | noun | A thing that an API makes available, identified by a URL. Example: a review. | object, entity (in API text) |
| request | noun | The data that a client sends to an endpoint. | call (as a noun), hit |
| response | noun | The data that an endpoint sends back to the client. | reply, answer, return (as a noun) |
| payload | noun | The data in the body of a request or a response. | body (unless you refer to the HTTP body), blob |
| header | noun | A name and a value that a request or a response carries in addition to the payload. | — |
| status code | noun | The number in a response that tells the result of the request. Example: `404`. | error code (for all codes), return code |
| query parameter | noun | A name and a value after the `?` in a URL. | query string (for one parameter), param, argument |
| path parameter | noun | A variable part of the path of an endpoint. Example: `{id}`. | URL parameter, param |
| handler | noun | The function that processes the request for one endpoint. | controller (unless the framework uses this name), resolver |
| middleware | noun | Code that runs before or after the handler for many endpoints. | interceptor, filter (for this meaning) |
| webhook | noun | A request that a system sends to a URL of a different system when an event occurs. | callback (for this meaning), push notification |
| pagination | noun | The division of a large result into pages that the client requests one at a time. | paging |
| cursor | noun | A value that identifies the position from which the next page of results starts. | bookmark, offset (unless it is a row count) |
| rate limit | noun | The maximum number of requests that a client can send in a specified time. | throttle (as a noun), quota (for this meaning) |
| API gateway | noun | A component that receives all requests and sends each one to the correct service. | gateway (alone), front door, edge |
| API version | noun | The identifier of one contract of an API. | — |
| input validation | noun | The check that the data in a request obeys the rules of the contract. | validation (alone), sanity check |
| serialization | noun | The conversion of data in memory to a format that a program can send or save. | marshalling, encoding (for this meaning) |

### Background work

| Term | Type | Definition | Do not use |
|---|---|---|---|
| background job | noun | A unit of work that runs outside a request. | job (alone, if a pipeline job is also in the text), task (for this meaning) |
| worker | noun | A process that runs background jobs. | consumer (for this meaning), runner (for this meaning) |
| job queue | noun | A list of background jobs that wait for a worker. | queue (alone), backlog (for this meaning) |
| scheduled job | noun | A background job that runs at specified times. | cron job, cron, timer |
| batch job | noun | A background job that processes many records in one run. | bulk job, batch (alone) |

### Cache

| Term | Type | Definition | Do not use |
|---|---|---|---|
| cache | noun | A fast store that keeps a copy of data so that the system does not calculate or read it again. | buffer (for this meaning), memo |
| cache hit | noun | A read in which the cache contains the data. | — |
| cache miss | noun | A read in which the cache does not contain the data. | — |
| cache invalidation | noun | The removal of data from the cache because the source data changed. | cache bust, purge, flush (for this meaning) |
| time to live (TTL) | noun | The time after which the cache removes an item. | expiry (as a noun for the duration), lifetime |

### Databases

| Term | Type | Definition | Do not use |
|---|---|---|---|
| database | noun | A system that stores data and lets programs read and change it with queries. | DB, data store (for a database), persistence layer |
| relational database | noun | A database that stores data in tables and uses SQL. | SQL database, RDBMS (without a definition) |
| document database | noun | A database that stores each record as a document, for example in JSON format. | NoSQL (for this meaning) |
| key-value store | noun | A database that stores each value under one key. | KV store, dictionary |
| object storage | noun | A service that stores files as objects under a key. | bucket (for the service), blob store, file storage |
| schema | noun | The definition of the tables, the columns and the constraints of a database. | data model (for this meaning), structure |
| table | noun | A set of rows with the same columns in a relational database. | relation, entity (for this meaning) |
| row | noun | One entry in a table. | tuple, line |
| column | noun | One named property of a table. Each row has one value for it. | attribute (in database text) |
| record | noun | One item of stored data, in any type of database. | entry, item, object (for this meaning) |
| field | noun | One named value in a record. | property, attribute (in the same text) |
| primary key | noun | The column or columns that identify each row of a table. | ID (for the constraint), PK |
| foreign key | noun | A column that refers to the primary key of a different table. | FK, reference (for this meaning) |
| unique constraint | noun | A rule that two rows cannot have the same value in a column. | — |
| null value | noun | The marker that a field has no value. | empty, blank, nil, none (in database text) |
| index | noun | A data structure that makes the search in a column faster. | — |
| query | noun | A request to a database to read or change data. | statement (unless you refer to SQL syntax), lookup |
| join | noun | A query operation that combines rows from two tables. | — |
| database view | noun | A saved query that programs can read as a table. | view (alone) |
| connection pool | noun | A set of open database connections that the program uses again. | — |
| N+1 query problem | noun | A defect in which the code runs one query for a list and then one more query for each item. | N+1 (alone) |

### Transactions and consistency

| Term | Type | Definition | Do not use |
|---|---|---|---|
| transaction | noun | A group of database operations that all succeed or all fail together. | unit of work, atomic operation |
| transaction commit | noun | The step that makes the changes of a transaction permanent. | commit (alone) |
| transaction rollback | noun | The step that cancels all changes of a transaction. | rollback (alone), undo, abort |
| isolation level | noun | The rule that controls what one transaction can see of a different transaction that is not complete. | — |
| lock | noun | A mechanism that prevents changes to data by a second transaction. | — |
| deadlock | noun | A condition in which two transactions each wait for a lock that the other transaction holds. | hang, freeze |

### Change and protection of data

| Term | Type | Definition | Do not use |
|---|---|---|---|
| schema migration | noun | A versioned script that changes the schema. | migration (alone), DDL change, DB change |
| seed data | noun | Initial data that a script puts in a database. | fixtures (for this meaning), sample data, dummy data |
| soft delete | noun | An operation that marks a record as deleted but keeps it in the database. | archive (for this meaning), logical delete |
| hard delete | noun | An operation that removes a record permanently. | purge, physical delete |
| backup | noun | A copy of data that the team keeps to restore the data after a loss. | snapshot (for this meaning), dump |
| retention period | noun | The time for which the system keeps data before it deletes the data. | TTL (for stored data), lifetime |
| replica | noun | A copy of a database that receives all changes from the primary database. | slave, secondary, mirror, standby |
| primary database | noun | The database that accepts writes and sends the changes to the replicas. | master, leader, main |
| replication lag | noun | The time between a write on the primary database and the same change on a replica. | delay, drift |
| partition | noun | One part of a table that the database stores separately, divided by a rule. | — |
| shard | noun | One of many databases that each hold a part of the same data set. | partition (for a separate database) |
| normalization | noun | The design of tables so that each fact is stored in only one place. | — |
| denormalization | noun | The deliberate copy of data into more than one place to make reads faster. | — |

### Movement of data

| Term | Type | Definition | Do not use |
|---|---|---|---|
| data pipeline | noun | A sequence of steps that moves data from a source to a destination and changes it. | pipeline (alone), ETL (as a general word), flow, feed |
| stream | noun | A continuous sequence of records that a program processes as they arrive. | feed, firehose |
| data warehouse | noun | A database for analysis that collects data from many sources. | DWH, lake (for this meaning) |

## Technical verbs

| Verb | Approved meaning |
|---|---|
| query | To send a query to a database. |
| index | To add data to an index. |
| cache | To put data in a cache. |
| serialize | To convert data in memory to a format for transport or storage. |
| parse | To read text in a format and convert it to data in memory. |
| validate | To make sure that data obeys the rules. |
| migrate | To apply a schema migration. |
| back up | To make a backup. |
| restore | To put data from a backup back into the database. |
| replicate | To copy changes from the primary database to a replica. |
| paginate | To divide a result into pages. |

## Terms from other vocabularies

Do not define these terms here. Use them as the other vocabulary defines them.

| Term | Home |
|---|---|
| service, client, contract, idempotent operation, timeout, retry, message queue | Vocabulary 1: System design and architecture |
| access token, API key, encryption at rest, personal data | Vocabulary 7: Security and privacy |
| latency, throughput | Vocabulary 6: Infrastructure and operations |
| vector store, embedding | Vocabulary 8: AI and agentic development |

## Terms that need a qualifier

| Word | In this vocabulary | In a different vocabulary |
|---|---|---|
| commit | transaction commit | commit (Vocabulary 4) |
| rollback | transaction rollback | release rollback (Vocabulary 4) |
| pipeline | data pipeline | pipeline (Vocabulary 4) |
| job | background job | pipeline job (Vocabulary 4) |
| migration | schema migration | system migration (Vocabulary 1) |
| table | table | data table (Vocabulary 2) |
| field | field | form field (Vocabulary 2) |
| view | database view | view (Vocabulary 2) |
| key | primary key, foreign key | encryption key, API key (Vocabulary 7) |
| parameter | query parameter, path parameter | model parameter (Vocabulary 8) |
| cache | cache | prompt cache (Vocabulary 8) |
