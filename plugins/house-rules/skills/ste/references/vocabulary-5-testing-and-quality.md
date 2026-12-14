---
description: "A reference of the ste skill: vocabulary 5: Testing and quality."
tags: [reference, house-rules, skills]
timestamp: 2026-12-08T05:25:39Z
---

<!-- lint-style: off imported standard with counter-examples -->

# Vocabulary 5: Testing and quality

| | |
|---|---|
| **Part of** | STE-SD (Simplified Technical English for Software Development) |
| **Version** | 0.1 (draft, all terms are proposals) |
| **Date** | 2026-12-03 |
| **Owner** | Not assigned |
| **Review cycle** | 12 months |

**Scope:** The methods and the records that show that the software is correct, and the terms for defects.

## How to use this vocabulary

1. Use the term in the **Term** column. Do not use the words in the **Do not use** column.
2. A term has one home. If a term is in this file, no other vocabulary defines it.
3. If the same word has a second meaning in a different vocabulary, add the qualifier. See [Terms that need a qualifier](#terms-that-need-a-qualifier).
4. To add or change a term, open a pull request. The owner approves the change.

> [!NOTE]
> The words *test*, *mock* and *benchmark* are nouns and also technical verbs in this vocabulary. This is a deliberate difference from ASD-STE100.

## Terms

### Structure of tests

| Term | Type | Definition | Do not use |
|---|---|---|---|
| test | noun | A procedure that runs a part of the software and compares the actual result with the expected result. | check (for a test), spec (for a test) |
| test case | noun | One test with its inputs, its steps and its expected result. | scenario (for one test), example |
| test suite | noun | A named group of test cases that run together. | test set, tests (for the group), test pack |
| test run | noun | One execution of a test suite, with its results. | test pass (for this meaning), test cycle |
| test plan | noun | A document that tells what the team will test, how, and when. | test strategy (for one release), QA plan |
| test report | noun | The record of the results of a test run. | results (for the document) |
| setup | noun | The steps that prepare the conditions before a test. | arrange, before hook, init |
| teardown | noun | The steps that remove the conditions after a test. | cleanup, after hook |
| assertion | noun | A statement in a test that compares an actual value with an expected value. | check (for this meaning), expectation |
| expected result | noun | The result that the test case specifies. | expected, desired outcome |
| actual result | noun | The result that the software gave in the test run. | observed result, output (for this meaning) |
| acceptance criteria | noun | The list of conditions that a change must meet before the team accepts it. | AC (without a definition), requirements (for this list), success criteria |

### Types of tests

| Term | Type | Definition | Do not use |
|---|---|---|---|
| unit test | noun | A test of one function or one class, without its dependencies. | micro test, small test |
| integration test | noun | A test of two or more components together, with real connections between them. | component test (for this meaning), service test |
| end-to-end test | noun | A test of a full user flow through the complete system. | E2E (without a definition), system test, UI test (for this meaning), functional test |
| contract test | noun | A test that makes sure that a service obeys the contract that its clients expect. | API test (for this meaning) |
| smoke test | noun | A short test that makes sure that the most important functions operate after a deployment. | sanity test, quick check |
| regression test | noun | A test that makes sure that a function that operated before continues to operate. | — |
| acceptance test | noun | A test that makes sure that a change meets its acceptance criteria. | UAT (without a definition), sign-off test |
| performance test | noun | A test that measures the speed and the resource use of the software. | perf test, speed test |
| load test | noun | A performance test with the expected number of users or requests. | volume test |
| stress test | noun | A performance test with more load than the system is designed for. | torture test, soak test (for this meaning) |
| snapshot test | noun | A test that compares the current output with a saved copy of an earlier output. | golden file test, approval test |
| visual regression test | noun | A snapshot test that compares images of the UI. | screenshot test, pixel test |
| manual test | noun | A test that a person does by hand from a test case. | hand test, click test |
| exploratory test | noun | A test in which a person examines the software without a test case, to find defects. | ad hoc test, monkey test |
| mutation testing | noun | A method that makes small changes in the code to see if the test suite finds them. | — |
| test-driven development (TDD) | noun | A practice in which the developer writes the test before the code. | test-first (as a noun) |

### Test doubles and data

| Term | Type | Definition | Do not use |
|---|---|---|---|
| test double | noun | An object that replaces a real dependency in a test. Mock, stub, fake and spy are types of test double. | mock (for all types), dummy |
| stub | noun | A test double that returns fixed answers. It does not check how the code called it. | mock (for this meaning) |
| mock | noun | A test double that checks that the code called it in the expected way. | stub (for this meaning) |
| fake | noun | A test double with a simple implementation that operates. Example: a database in memory. | simulator, emulator (for this meaning) |
| spy | noun | A test double that records the calls to it and passes them to the real dependency. | — |
| fixture | noun | A fixed set of data or objects that a test uses as its start condition. | seed data (for a test), sample, test setup (for the data) |
| test data | noun | All data that tests use as input. | dummy data, fake data, mock data |
| test environment | noun | An environment that the team uses only for tests. | QA (for the environment), sandbox (for this meaning) |

### Results

| Term | Type | Definition | Do not use |
|---|---|---|---|
| pass | noun | The result of a test in which the actual result agrees with the expected result. | green, success (for a test) |
| fail | noun | The result of a test in which the actual result does not agree with the expected result. | red, break, failure (for one test result) |
| skip | noun | The result of a test that the tool did not run. | ignore, pending, disabled |
| flaky test | noun | A test that gives a pass and a fail for the same code in different test runs. | unstable test, intermittent test, random failure |
| false positive | noun | A result that reports a problem that does not exist. | false alarm, noise |
| false negative | noun | A result that reports no problem when a problem exists. | miss, escape (for this meaning) |
| code coverage | noun | The percentage of the lines or branches of the code that the test suite runs. | test coverage (for the number), coverage (alone) |
| test coverage | noun | The degree to which the test cases include the requirements and the risks. This term is not a number. | coverage (alone) |
| baseline | noun | A saved measurement that later measurements are compared with. | reference (for this meaning), golden value |
| benchmark | noun | A standard test that measures performance and gives a result that you can compare. | speed test, bake-off |

### Defects

| Term | Type | Definition | Do not use |
|---|---|---|---|
| defect | noun | A fault in the software that makes it give an incorrect result or behave in an unexpected way. | bug, issue, glitch, problem (in a defect record), gremlin |
| regression | noun | A defect in a function that operated correctly in an earlier version. | breakage, step back |
| severity | noun | The size of the effect of a defect on the users or the system. | criticality, seriousness |
| priority | noun | The sequence in which the team will correct defects. | urgency, importance |
| reproduction steps | noun | The procedure that makes a defect occur again. | repro, repro steps, how to reproduce |
| correction | noun | The change that removes a defect. | fix (as a noun), patch (for this meaning), workaround (unless it is temporary) |
| workaround | noun | A temporary method to prevent the effect of a defect without a correction. | hack, band-aid, quick fix |

## Technical verbs

| Verb | Approved meaning |
|---|---|
| test | To do a test on a part of the software. |
| assert | To state in a test that a value must be equal to an expected value. |
| mock | To replace a dependency with a mock. |
| stub | To replace a dependency with a stub. |
| reproduce | To make a defect occur again. |
| pass | To give a pass result. |
| fail | To give a fail result. |
| benchmark | To measure performance with a benchmark. |

## Terms from other vocabularies

Do not define these terms here. Use them as the other vocabulary defines them.

| Term | Home |
|---|---|
| quality gate, pipeline, linter, static analysis | Vocabulary 4: Delivery |
| environment, staging environment, root cause | Vocabulary 6: Infrastructure and operations |
| penetration test, security scan, vulnerability | Vocabulary 7: Security and privacy |
| evaluation, golden set, evaluator | Vocabulary 8: AI and agentic development |

## Terms that need a qualifier

| Word | In this vocabulary | In a different vocabulary |
|---|---|---|
| coverage | code coverage, test coverage | — |
| plan | test plan | plan, execution plan (Vocabulary 8) |
| environment | test environment | environment (Vocabulary 6) |
| test (for an AI model) | Do not use *test* | evaluation (Vocabulary 8) |
| fixture | fixture | seed data (Vocabulary 3) |
