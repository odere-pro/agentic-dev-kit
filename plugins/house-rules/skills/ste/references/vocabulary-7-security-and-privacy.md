---
description: "A reference of the ste skill: vocabulary 7: Security and privacy."
tags: [reference, house-rules, skills]
timestamp: 2026-12-08T05:25:39Z
---

<!-- lint-style: off imported standard with counter-examples -->

# Vocabulary 7: Security and privacy

| | |
|---|---|
| **Part of** | STE-SD (Simplified Technical English for Software Development) |
| **Version** | 0.1 (draft, all terms are proposals) |
| **Date** | 2026-12-03 |
| **Owner** | Not assigned |
| **Review cycle** | 12 months |

**Scope:** The protection of systems and data, the control of access, and the correct use of personal data.

> [!CAUTION]
> The privacy terms in this file are plain-language definitions for engineering documents. They are not legal definitions. For a legal or compliance document, use the definitions that your legal team approves.

## How to use this vocabulary

1. Use the term in the **Term** column. Do not use the words in the **Do not use** column.
2. A term has one home. If a term is in this file, no other vocabulary defines it.
3. If the same word has a second meaning in a different vocabulary, add the qualifier. See [Terms that need a qualifier](#terms-that-need-a-qualifier).
4. To add or change a term, open a pull request. The owner approves the change.

## Terms

### Identity and access

| Term | Type | Definition | Do not use |
|---|---|---|---|
| identity | noun | The record that represents one person or one program in the system. | account (for this meaning), user (for a program) |
| principal | noun | A person or a program that can request access to a resource. | actor (in access-control text), subject (for this meaning) |
| service account | noun | An identity for a program, not for a person. | bot account, machine user, system user, robot |
| authentication | noun | The process that proves that a principal is who it says it is. | auth, login (for the process), authN |
| authorization | noun | The process that decides if an authenticated principal can do an operation. | auth, authZ, access check, permissions (for the process) |
| credential | noun | A secret value that a principal uses for authentication. Examples: a password, an API key. | creds, login (for this meaning), secret (if you mean a credential of a person) |
| password | noun | A secret text that a person types for authentication. | passcode, pass, PIN (unless it is numeric) |
| multi-factor authentication (MFA) | noun | Authentication that needs two or more different types of proof. | 2FA (unless there are exactly two factors), two-step login |
| single sign-on (SSO) | noun | A method in which one authentication gives access to many systems. | federated login (as a general word) |
| session | noun | The period in which a system accepts requests from a principal after authentication. | login (for the period), visit |
| access token | noun | A value with a limited life that a client sends with each request to prove its authorization. | token (alone), bearer, JWT (as a general word), key (for this meaning) |
| refresh token | noun | A value that a client uses to get a new access token without a new authentication. | — |
| API key | noun | A secret value with a long life that identifies a program to an API. | token (for this meaning), key (alone), secret (for this meaning) |
| role | noun | A named set of permissions that an administrator gives to principals. | group (for this meaning), profile, persona |
| permission | noun | The right to do one operation on one type of resource. | privilege, right, grant, entitlement, scope (unless you refer to OAuth) |
| role-based access control (RBAC) | noun | A method in which principals get permissions only through roles. | — |
| least privilege | noun | The principle that a principal has only the permissions that its work needs. | minimal access, need-to-know (for this meaning) |
| access review | noun | A regular examination of who has which permissions. | recertification, access audit |
| allowlist | noun | A list of the items that a control permits. All other items are blocked. | whitelist, safe list |
| denylist | noun | A list of the items that a control blocks. All other items are permitted. | blacklist, block list |

### Secrets and cryptography

| Term | Type | Definition | Do not use |
|---|---|---|---|
| secret | noun | A value that gives access and that only authorized principals must know. Examples: an API key, an encryption key. | sensitive value, credential (for all secrets), password (for all secrets) |
| secret manager | noun | A service that stores secrets and controls access to them. | vault (as a general word), key store (for all secrets) |
| secret scanning | noun | The automatic search for secrets in source code and in logs. | credential scanning, leak detection |
| encryption | noun | The conversion of data into a form that only a holder of the key can read. | encoding (for this meaning), scrambling, obfuscation |
| encryption at rest | noun | The encryption of data while a system stores it. | storage encryption, disk encryption (for all types) |
| encryption in transit | noun | The encryption of data while it moves through a network. | transport encryption, wire encryption, SSL |
| encryption key | noun | The secret value that an algorithm uses to encrypt or decrypt data. | key (alone), cipher (for this meaning) |
| key rotation | noun | The replacement of a secret or an encryption key with a new one at regular intervals. | key refresh, re-keying, key cycling |
| hash | noun | A value of fixed length that a function calculates from data and that cannot be converted back. | checksum (for security), digest (in the same text), fingerprint |
| salt | noun | Random data that a system adds to a password before it calculates the hash. | — |
| digital signature | noun | A value that proves who made the data and that the data did not change. | signature (alone), sign-off, seal |
| certificate | noun | A signed document that connects an identity with a public key. | cert, SSL certificate |

### Threats and weaknesses

| Term | Type | Definition | Do not use |
|---|---|---|---|
| threat | noun | A possible event that can cause damage to a system or to data. | risk (for this meaning), danger |
| vulnerability | noun | A weakness in a system that an attacker can use. | hole, flaw, bug (for a security weakness), exposure (for this meaning) |
| exploit | noun | The code or the method that uses a vulnerability. | hack, attack (for the code) |
| risk | noun | The combination of the probability of a threat and the size of its effect. | threat (for this meaning), exposure |
| attack surface | noun | All points at which an attacker can try to get into a system. | exposure, footprint |
| threat model | noun | A document that lists the threats to a system and the controls against them. | risk assessment (for this meaning), security review (for the document) |
| attacker | noun | A person or a program that tries to do unauthorized operations. | hacker, bad actor, adversary, threat actor, malicious user |
| injection attack | noun | An attack in which the attacker sends data that the system runs as code or as a command. | — |
| SQL injection | noun | An injection attack that changes a database query. | SQLi (without a definition) |
| cross-site scripting (XSS) | noun | An attack that makes the browser of a user run the script of the attacker in a trusted page. | script injection (for this meaning) |
| cross-site request forgery (CSRF) | noun | An attack that makes the browser of a user send an unwanted request to a system that trusts the user. | session riding, one-click attack |
| denial-of-service attack | noun | An attack that makes a service unavailable through too many requests or a defect. | DoS (without a definition), flood |
| phishing | noun | An attack that uses a false message to make a person give credentials or run software. | scam email, spoofing (for this meaning) |
| CVE identifier | noun | The public identifier of a known vulnerability. Example: `CVE-2024-12345`. | CVE (for the vulnerability itself) |

### Controls

| Term | Type | Definition | Do not use |
|---|---|---|---|
| control | noun | A measure that decreases a risk. | safeguard, countermeasure, protection (for one measure) |
| security policy | noun | A document of rules that people and systems must obey to protect systems and data. | guideline (for a rule that is mandatory) |
| firewall | noun | A component that permits or blocks network traffic by a set of rules. | filter (for this meaning), wall |
| sandbox | noun | An isolated environment in which code runs without access to other systems or data. | jail, playground, test environment (for this meaning) |
| tenant isolation | noun | The controls that prevent access by one tenant to the data of a different tenant. | data separation, segregation |
| security patch | noun | A software update that removes a vulnerability. | patch (alone), fix (as a noun), hotfix (for this meaning) |
| security scan | noun | An automatic search for vulnerabilities in code, in container images or in a system that runs. | scan (alone), vuln scan, audit (for an automatic scan) |
| dependency scan | noun | A security scan of the dependencies of a project for known vulnerabilities. | SCA (without a definition), supply-chain scan |
| penetration test | noun | A planned attack on a system by authorized persons, to find vulnerabilities. | pen test, pentest, ethical hack, red team (for this meaning) |
| audit log | noun | A log that records who did which security-relevant operation and when. It cannot be changed. | audit trail, activity log, history (for this meaning) |
| audit record | noun | One entry in an audit log. | audit event, audit entry |
| security incident | noun | An event in which a person or a program got, or tried to get, unauthorized access to a system or data. | incident (alone), breach (for all security incidents), hack |
| data breach | noun | A security incident in which unauthorized persons got access to data. | leak (in a formal document), exposure, spill |
| compliance | noun | The condition in which a system and its processes obey a specified law or standard. | conformance (for laws), certification (for the condition) |

### Privacy

| Term | Type | Definition | Do not use |
|---|---|---|---|
| personal data | noun | Data that identifies a person or that can be connected with an identified person. | PII (without a definition), personal information, user data (for this meaning), private data |
| sensitive data | noun | Data that causes serious damage if unauthorized persons read it. The data classification lists the types. | confidential data (unless it is a classification level), secret data |
| data classification | noun | The set of levels that tell how the team must protect each type of data. Example: public, internal, restricted. | sensitivity labels, data tiers |
| data subject | noun | The person that personal data is about. | user (for this meaning), owner (of personal data), individual |
| consent | noun | The clear agreement of a data subject to a specified use of the personal data. | opt-in (for the agreement), permission (for this meaning) |
| data minimization | noun | The principle that a system collects and keeps only the personal data that its purpose needs. | — |
| anonymization | noun | The permanent removal of all data that can identify a person. No person can reverse it. | de-identification (for this meaning), scrubbing, masking (for this meaning) |
| pseudonymization | noun | The replacement of data that identifies a person with a code. A holder of the key can reverse it. | anonymization (for this meaning), tokenization (for this meaning), masking |
| redaction | noun | The removal or the cover of sensitive data in a document, a log or a message before other persons see it. | masking (in the same text), scrubbing, censoring |
| data residency | noun | The requirement that data stays in a specified country or region. | data sovereignty (for this meaning), data location |

## Technical verbs

| Verb | Approved meaning |
|---|---|
| authenticate | To prove the identity of a principal. |
| authorize | To decide that a principal can do an operation. |
| encrypt | To convert data into a form that only a holder of the key can read. |
| decrypt | To convert encrypted data back into its initial form. |
| hash | To calculate a hash from data. |
| sign | To add a digital signature to data. |
| rotate | To replace a secret or an encryption key with a new one. |
| revoke | To cancel an access token, a certificate or a permission before its end date. |
| redact | To remove or cover sensitive data. |
| scan | To do a security scan. |
| log in | To start a session through authentication. |
| log out | To end a session. |

## Terms from other vocabularies

Do not define these terms here. Use them as the other vocabulary defines them.

| Term | Home |
|---|---|
| tenant, third-party service | Vocabulary 1: System design and architecture |
| cookie | Vocabulary 2: Frontend and UI |
| input validation, rate limit, retention period, backup | Vocabulary 3: Backend and data |
| false positive | Vocabulary 5: Testing and quality |
| incident, incident report, private network | Vocabulary 6: Infrastructure and operations |
| prompt injection, guardrail, tool permission, human approval | Vocabulary 8: AI and agentic development |

## Terms that need a qualifier

| Word | In this vocabulary | In a different vocabulary |
|---|---|---|
| token | access token, refresh token | token (Vocabulary 8) |
| key | encryption key, API key | primary key, foreign key (Vocabulary 3) |
| incident | security incident | incident (Vocabulary 6) |
| log | audit log | log (Vocabulary 6) |
| permission | permission | tool permission (Vocabulary 8) |
| session | session | agent session (Vocabulary 8) |
| review | access review | code review (Vocabulary 4), human review (Vocabulary 8) |
| patch | security patch | — |
| injection | injection attack, SQL injection | prompt injection (Vocabulary 8) |
