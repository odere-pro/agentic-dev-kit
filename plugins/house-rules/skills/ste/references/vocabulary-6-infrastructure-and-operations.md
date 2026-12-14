---
description: "A reference of the ste skill: vocabulary 6: Infrastructure and operations."
tags: [reference, house-rules, skills]
timestamp: 2026-12-08T05:25:39Z
---

<!-- lint-style: off imported standard with counter-examples -->

# Vocabulary 6: Infrastructure and operations

| | |
|---|---|
| **Part of** | STE-SD (Simplified Technical English for Software Development) |
| **Version** | 0.1 (draft, all terms are proposals) |
| **Date** | 2026-12-03 |
| **Owner** | Not assigned |
| **Review cycle** | 12 months |

**Scope:** The machines, networks and cloud services on which the software runs, and the work to keep the software in operation.

## How to use this vocabulary

1. Use the term in the **Term** column. Do not use the words in the **Do not use** column.
2. A term has one home. If a term is in this file, no other vocabulary defines it.
3. If the same word has a second meaning in a different vocabulary, add the qualifier. See [Terms that need a qualifier](#terms-that-need-a-qualifier).
4. To add or change a term, open a pull request. The owner approves the change.

## Terms

### Environments

| Term | Type | Definition | Do not use |
|---|---|---|---|
| environment | noun | A complete and separate installation of the system for one purpose. | env, stage (for this meaning), stack (for this meaning), tier |
| production environment | noun | The environment that real users use. | prod, live, production (as a noun in formal text) |
| staging environment | noun | An environment that is as equal as possible to production and that the team uses for the final tests. | stage, pre-prod, UAT (for the environment) |
| development environment | noun | A shared environment in which developers try changes that are not complete. | dev, sandbox (for this meaning), playground |
| local environment | noun | The installation of the system on the computer of one developer. | localhost (for the environment), my machine |

### Compute

| Term | Type | Definition | Do not use |
|---|---|---|---|
| host | noun | A physical or virtual machine that runs software. | server (for the machine), box, node (outside a cluster) |
| virtual machine (VM) | noun | A machine that software simulates on a physical host. | instance (as a general word), box |
| container | noun | An isolated process that runs from a container image and shares the operating system of the host. | docker (for a container), pod (for one container) |
| container image | noun | A file that contains an application and all that it needs to run in a container. | image (alone, if other images are in the text), docker image, build |
| container orchestrator | noun | A system that starts, stops and moves containers across many hosts. Example: Kubernetes. | orchestrator (alone), scheduler (for this meaning) |
| cluster | noun | A group of hosts that a container orchestrator controls as one unit. | farm, fleet (for this meaning) |
| node | noun | One host in a cluster. | server, machine (in cluster text) |
| instance | noun | One running copy of a service. | replica (for a service), copy, pod (unless you refer to Kubernetes) |
| serverless function | noun | Code that the cloud provider runs on request, without a host that the team controls. | lambda (as a general word), FaaS, function (alone) |
| managed service | noun | A service that the cloud provider operates for the team. Example: a managed database. | PaaS (as a general word), hosted service |
| cloud provider | noun | The company that supplies the infrastructure. | vendor (for this meaning), hyperscaler, the cloud |
| region | noun | A geographic area in which a cloud provider has data centers. | location, geo, zone (for a region) |
| availability zone | noun | One separate data center or group of data centers in a region. | AZ (without a definition), zone (alone) |

### Network

| Term | Type | Definition | Do not use |
|---|---|---|---|
| network | noun | The set of connections through which hosts and services communicate. | net, wire |
| private network | noun | A network that hosts on the internet cannot reach directly. | VPC (as a general word), internal network, intranet |
| subnet | noun | A range of addresses in a network. | segment (for this meaning) |
| load balancer | noun | A component that divides incoming requests between the instances of a service. | LB (without a definition), balancer, router (for this meaning) |
| reverse proxy | noun | A component that receives requests for services and sends each request to the correct service. | proxy (alone), front end (for this meaning) |
| content delivery network (CDN) | noun | A network of servers that give static files to users from a location near them. | edge (as a noun), cache (for this meaning) |
| DNS record | noun | An entry that connects a domain name with an address or a different name. | DNS entry, DNS (for one record) |
| ingress | noun | Network traffic that comes into a network or a cluster. | inbound (as a noun) |
| egress | noun | Network traffic that goes out of a network or a cluster. | outbound (as a noun) |

### Management of infrastructure

| Term | Type | Definition | Do not use |
|---|---|---|---|
| infrastructure as code (IaC) | noun | The practice of the definition of infrastructure in files that the team keeps in a repository. | — |
| configuration drift | noun | A difference between the real infrastructure and its definition in code. | drift (alone), snowflake |
| autoscaling | noun | The automatic change of the number of instances as the load changes. | elastic scaling, auto-scale (as a noun) |
| capacity | noun | The maximum load that a system can process with its current resources. | headroom (for this meaning), horsepower |
| capacity planning | noun | The work to make sure that the system has enough capacity for the expected load. | sizing |
| quota | noun | A limit on the quantity of a resource that an account can use. | cap, allowance, rate limit (for this meaning) |
| maintenance window | noun | A planned period in which the team can do work that can interrupt the service. | downtime window, change window, outage window |

### Observation

| Term | Type | Definition | Do not use |
|---|---|---|---|
| monitoring | noun | The continuous collection and examination of data about the health of a system. | watching, surveillance |
| observability | noun | The degree to which a team can find the internal condition of a system from its logs, metrics and traces. | o11y (without a definition), visibility (for this meaning) |
| log | noun | The sequence of log entries that a program writes. | logs (for one sequence), log file (unless it is a file), output (for this meaning) |
| log entry | noun | One record in a log, with a time and a message. | log line, log message, log (for one record) |
| metric | noun | A number that the system measures at regular intervals. Example: the error rate. | KPI (for a technical metric), stat, measure, counter (as a general word) |
| trace | noun | The record of the path of one request through all services. | call chain, flow (for this meaning) |
| span | noun | One step in a trace, with a start time and a duration. | segment, hop |
| dashboard | noun | A page that shows a set of metrics as charts. | board, panel (for the page), monitor |
| health check | noun | A request that a system sends at regular intervals to make sure that a service operates. | heartbeat (for this meaning), ping, probe (unless you refer to Kubernetes) |
| alert | noun | An automatic message that tells the team that a metric crossed a threshold. | alarm, page (as a noun), notification (for this meaning), warning (for this meaning) |
| alert rule | noun | The condition that causes an alert. | alarm definition, monitor (as a noun) |
| threshold | noun | The value of a metric at which an alert rule or a decision applies. | limit (for this meaning), trigger point, cutoff |

### Performance and service levels

| Term | Type | Definition | Do not use |
|---|---|---|---|
| latency | noun | The time between a request and its response. | response time (in the same text), lag, delay, speed |
| throughput | noun | The number of requests or records that a system processes in a specified time. | traffic (for the number), volume, load (for this meaning) |
| error rate | noun | The percentage of requests that fail in a specified time. | failure rate (in the same text), errors (for the percentage) |
| percentile | noun | The value below which a specified percentage of measurements are. Example: p95 latency. | — |
| uptime | noun | The measured time or percentage in which a service was available. | availability (for the measured value) |
| downtime | noun | The measured time in which a service was not available. | outage (for the duration) |
| outage | noun | An event in which a service is not available to users. | downtime (for the event), crash (for a service), blackout |
| degraded service | noun | A condition in which a service operates, but more slowly or with fewer functions than usual. | brownout, partial outage, limp mode |
| service level indicator (SLI) | noun | A metric that measures one quality of a service as the user experiences it. | — |
| service level objective (SLO) | noun | The target value for a service level indicator. | target (alone), goal |
| service level agreement (SLA) | noun | A contract with a customer that states the service level and the penalty if the provider does not meet it. | SLO (for a contract), guarantee |
| error budget | noun | The quantity of failure that a service level objective permits in a specified time. | — |

### Incidents

| Term | Type | Definition | Do not use |
|---|---|---|---|
| incident | noun | An unplanned event that decreases or stops a service and that needs an immediate response. | issue, problem, fire, outage (for all incidents) |
| incident severity | noun | The level of an incident, given by its effect on users. Example: SEV1. | priority (for an incident), criticality |
| on-call engineer | noun | The person who must answer alerts during a specified period. | on-call (as a noun), duty officer, pager holder |
| escalation | noun | The transfer of an incident to a person or a team with more authority or knowledge. | bump, hand-up |
| incident commander | noun | The person who directs the response to an incident. | incident lead, incident manager |
| mitigation | noun | An action that decreases the effect of an incident before the team finds the root cause. | workaround (for an incident), stopgap, band-aid |
| root cause | noun | The first cause in the sequence of events that made the incident occur. | reason (in an incident report), RCA (for the cause) |
| incident report | noun | The document that records what occurred in an incident, why, and which actions will prevent it. | postmortem, post-incident review, RCA, retrospective (for an incident) |
| runbook | noun | A document with the exact steps for one operational task. | playbook, SOP, cheat sheet, wiki page |
| failover | noun | The automatic or manual move of work from a failed component to its redundant component. | switchover (unless it is planned), fallback (for this meaning) |
| disaster recovery | noun | The plan and the procedures to restore a service after the loss of a region or a data center. | DR (without a definition), business continuity (for this meaning) |
| recovery time objective (RTO) | noun | The maximum permitted time to restore a service after a failure. | — |
| recovery point objective (RPO) | noun | The maximum permitted age of the data that the team restores after a failure. | — |
| toil | noun | Manual operational work that repeats and that the team can automate. | grunt work, busywork |

## Technical verbs

| Verb | Approved meaning |
|---|---|
| provision | To create infrastructure resources. |
| configure | To set the configuration of a system. |
| scale up | To increase the number or the size of instances. |
| scale down | To decrease the number or the size of instances. |
| restart | To stop a process and start it again. |
| monitor | To collect and examine data about the health of a system continuously. |
| log | To write a log entry. |
| alert | To send an alert. |
| escalate | To transfer an incident to a person or a team with more authority or knowledge. |
| mitigate | To decrease the effect of an incident. |
| fail over | To move work from a failed component to its redundant component. |

## Terms from other vocabularies

Do not define these terms here. Use them as the other vocabulary defines them.

| Term | Home |
|---|---|
| availability, redundancy, single point of failure, fault tolerance | Vocabulary 1: System design and architecture |
| backup, replica, retention period | Vocabulary 3: Backend and data |
| deployment, release rollback, feature flag | Vocabulary 4: Delivery |
| firewall, security incident, audit log, secret | Vocabulary 7: Security and privacy |

## Terms that need a qualifier

| Word | In this vocabulary | In a different vocabulary |
|---|---|---|
| orchestrator | container orchestrator | orchestrator (Vocabulary 8) |
| server | host (for the machine) | server (the role, Vocabulary 1) |
| incident | incident | security incident (Vocabulary 7) |
| log | log | audit log (Vocabulary 7) |
| trace | trace | trajectory (Vocabulary 8) |
| instance | instance | — |
| image | container image | — |
| escalation | escalation | handoff to a person (Vocabulary 8) |
| quota | quota | rate limit (Vocabulary 3), token budget (Vocabulary 8) |
