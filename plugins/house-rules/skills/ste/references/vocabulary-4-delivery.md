---
description: "A reference of the ste skill: vocabulary 4: Delivery."
tags: [reference, house-rules, skills]
timestamp: 2026-12-08T05:25:39Z
---

<!-- lint-style: off imported standard with counter-examples -->

# Vocabulary 4: Delivery

| | |
|---|---|
| **Part of** | STE-SD (Simplified Technical English for Software Development) |
| **Version** | 0.1 (draft, all terms are proposals) |
| **Date** | 2026-12-03 |
| **Owner** | Not assigned |
| **Review cycle** | 12 months |

**Scope:** The flow of a code change from the first commit to production: source control, code review, build, and release.

## How to use this vocabulary

1. Use the term in the **Term** column. Do not use the words in the **Do not use** column.
2. A term has one home. If a term is in this file, no other vocabulary defines it.
3. If the same word has a second meaning in a different vocabulary, add the qualifier. See [Terms that need a qualifier](#terms-that-need-a-qualifier).
4. To add or change a term, open a pull request. The owner approves the change.

## Terms

### Planning of work

| Term | Type | Definition | Do not use |
|---|---|---|---|
| ticket | noun | A record of one unit of work in the tracking tool. | issue, card, story (for all types), task (for this meaning) |
| backlog | noun | The ordered list of tickets that the team did not start. | to-do list, queue (for this meaning) |
| definition of done | noun | The list of conditions that a ticket must meet before the team closes it. | DoD (without a definition), exit criteria |

### Source control

| Term | Type | Definition | Do not use |
|---|---|---|---|
| repository | noun | The store of the source code and its full history. | repo, codebase (for the store), project (for this meaning) |
| monorepo | noun | One repository that contains the code of many services or packages. | — |
| branch | noun | A separate line of commits in a repository. | fork (for this meaning), stream |
| main branch | noun | The branch that contains the code that the team releases. | master, trunk, mainline, default branch |
| feature branch | noun | A branch on which a developer makes one change before the merge into the main branch. | topic branch, dev branch, working branch |
| commit | noun | One saved set of changes in a repository, with a message and an author. | check-in, revision, changeset, patch (for this meaning) |
| commit message | noun | The text that describes a commit. | commit log, description (for a commit) |
| diff | noun | The list of lines that a change adds and removes. | delta, changes (for the list), redline |
| tag | noun | A name that points to one commit, usually a release. | label (for this meaning) |
| fork | noun | A copy of a repository under a different owner. | — |
| merge conflict | noun | A condition in which two branches changed the same lines and the tool cannot combine them. | conflict (alone), clash, collision |
| branch protection | noun | A rule that prevents direct changes to a branch without the necessary checks. | branch lock |
| pre-commit hook | noun | A script that runs automatically before the tool saves a commit. | hook (alone), git hook (for all hooks) |
| trunk-based development | noun | A practice in which developers merge small changes into the main branch frequently. | — |

### Code review

| Term | Type | Definition | Do not use |
|---|---|---|---|
| pull request (PR) | noun | A request to merge the commits of one branch into a different branch, with a review. | merge request, MR, change request (for this meaning), patch |
| code review | noun | The examination of a pull request by a person or a tool before the merge. | review (alone), peer review, CR |
| author | noun | The person or the agent that opened the pull request. | owner (for a pull request), submitter, contributor |
| reviewer | noun | The person or the tool that examines the pull request. | approver (unless the person approved), checker |
| review comment | noun | A remark that a reviewer writes on a line or on the full pull request. | feedback (for one remark), note, nit |
| approval | noun | The formal statement of a reviewer that the pull request can be merged. | sign-off, LGTM, thumbs-up, green light |
| code owner | noun | The person or the team that must approve changes to a specified part of the repository. | maintainer (for this meaning), gatekeeper |

### Build

| Term | Type | Definition | Do not use |
|---|---|---|---|
| build | noun | The process that converts source code into a form that can run. Also one run of this process. | compile (as a noun), make |
| build artifact | noun | A file that a build makes and that the team deploys or publishes. | artifact (alone), binary (for all types), output |
| package | noun | A unit of code with a name and a version that a different project can install. | lib, module (for a published unit) |
| package registry | noun | A service that stores packages and makes them available for installation. | repo (for this meaning), package repository, feed |
| lockfile | noun | A file that records the exact version of each dependency. | lock (alone) |
| dependency update | noun | A change that moves a dependency to a newer version. | bump, upgrade (for a dependency) |
| linter | noun | A tool that finds style errors and probable defects in source code without running it. | lint (as a noun), checker |
| formatter | noun | A tool that changes the layout of source code to one standard. | prettifier, beautifier |
| static analysis | noun | The examination of source code by a tool without running the code. | static check, SAST (for all analysis) |

### Pipeline

| Term | Type | Definition | Do not use |
|---|---|---|---|
| pipeline | noun | The automated sequence of stages that builds, tests and deploys a change. | CI (for the pipeline), workflow (unless the tool uses this name), build (for the full sequence) |
| stage | noun | One phase of a pipeline. Example: the test stage. | phase, step (for a group of jobs) |
| pipeline job | noun | One unit of work in a stage. | job (alone), task, step, action |
| runner | noun | The machine or the process that runs pipeline jobs. | agent (for this meaning), executor, build server |
| continuous integration (CI) | noun | The practice of an automatic build and test for each change that a developer pushes. | — |
| continuous delivery | noun | The practice in which each change that passes the pipeline is ready for a release. A person starts the release. | CD (without a definition) |
| continuous deployment | noun | The practice in which each change that passes the pipeline goes to production automatically. | CD (without a definition) |
| quality gate | noun | A condition that a change must pass before the pipeline continues. | gate (alone), check (as a general word), guard |

### Release

| Term | Type | Definition | Do not use |
|---|---|---|---|
| deployment | noun | The installation of a version of the software in an environment. | deploy (as a noun), push (for this meaning), rollout (for this meaning), ship |
| release | noun | A version of the software that the team makes available to users. Also the act of doing this. | launch, go-live, drop, ship (as a noun) |
| release candidate | noun | A version that becomes the release if the final tests find no blocking defect. | RC (without a definition), beta (for this meaning) |
| semantic version | noun | A version number of the form `MAJOR.MINOR.PATCH`, in which each part has a defined meaning. | semver (without a definition) |
| release notes | noun | The document that tells users what changed in a release. | what's new, announcement |
| changelog | noun | The file that lists all changes of each version, for developers. | history (for this file), release log |
| hotfix | noun | An urgent release that corrects one defect in production. | patch (for this meaning), quick fix, emergency fix |
| release rollback | noun | The return of an environment to the version before the last deployment. | rollback (alone), revert (for a deployment), backout |
| roll-forward | noun | The correction of a defective release through a new release, not through a release rollback. | fix forward |
| feature flag | noun | A configuration value that turns a function on or off without a deployment. | feature toggle, switch, kill switch, flag (alone) |
| canary release | noun | A release to a small part of the users first, to find defects before the full release. | canary (alone), pilot (for this meaning) |
| rolling deployment | noun | A deployment that replaces the instances of a service one group at a time. | rolling update, rolling restart |
| blue-green deployment | noun | A deployment with two equal environments. The team moves the traffic from the old one to the new one. | red-black deployment, A/B deployment |
| deployment freeze | noun | A period in which the team does no deployments to production. | code freeze (for this meaning), change freeze, lockdown |

### Delivery metrics

| Term | Type | Definition | Do not use |
|---|---|---|---|
| lead time for changes | noun | The time from a commit to its deployment in production. | cycle time (for this meaning), turnaround |
| deployment frequency | noun | The number of deployments to production in a specified time. | release cadence, velocity (for this meaning) |
| change failure rate | noun | The percentage of deployments that cause a failure in production. | — |

## Technical verbs

| Verb | Approved meaning |
|---|---|
| commit | To save a set of changes in the repository. |
| push | To send local commits to the remote repository. |
| pull | To get commits from the remote repository and merge them into the local branch. |
| clone | To make a local copy of a repository. |
| merge | To combine the commits of one branch into a different branch. |
| rebase | To move the commits of a branch onto a new base commit. |
| squash | To combine many commits into one commit. |
| revert | To make a new commit that cancels an earlier commit. |
| tag | To give a name to a commit. |
| build | To convert source code into a form that can run. |
| deploy | To install a version of the software in an environment. |
| release | To make a version available to users. |
| roll back | To return an environment to the version before the last deployment. |
| approve | To state formally that a pull request can be merged. |

## Terms from other vocabularies

Do not define these terms here. Use them as the other vocabulary defines them.

| Term | Home |
|---|---|
| dependency, breaking change, deprecation, configuration | Vocabulary 1: System design and architecture |
| test suite, regression, acceptance criteria, defect | Vocabulary 5: Testing and quality |
| environment, production environment, container image | Vocabulary 6: Infrastructure and operations |
| secret, dependency scan, secret scanning | Vocabulary 7: Security and privacy |
| execution plan, agent | Vocabulary 8: AI and agentic development |

## Terms that need a qualifier

| Word | In this vocabulary | In a different vocabulary |
|---|---|---|
| commit | commit | transaction commit (Vocabulary 3) |
| rollback | release rollback | transaction rollback (Vocabulary 3) |
| pipeline | pipeline | data pipeline (Vocabulary 3) |
| job | pipeline job | background job (Vocabulary 3) |
| artifact | build artifact | — |
| review | code review | access review (Vocabulary 7), human review (Vocabulary 8) |
| hook | pre-commit hook | agent hook (Vocabulary 8) |
| runner | runner | worker (Vocabulary 3) |
