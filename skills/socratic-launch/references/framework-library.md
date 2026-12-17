# Aspect-tree templates

How to use: pick the closest template, remove the aspects that don't apply, add the domain-specific aspects suggested by the domain overview and the benchmark, then mark the main line and set the order. Don't copy a template as is: for every aspect you keep, you should be able to say what goes wrong if it isn't settled.

Is it main line? Ask: if this aspect isn't settled, can work start? Can the product launch? If either answer is "no", it's main line.

## Size

- **S**: keep the aspects marked ★ and fold anything else you need into them as topics.
- **M**: ★ plus the aspects the benchmark and the risks call for.
- **L**: the whole template plus the additional aspects that apply.

## The Launch aspect

Every tree, whatever the template or size, ends with a main-line **Launch** aspect, worked through in phase 4: go/no-go criteria, rollback and kill criteria, release checklist, first iteration, success metrics and review dates. See `launch-playbook.md`. The tables below don't repeat it.

## 1. General software product (consumer or business)

| Aspect | Core questions |
|---|---|
| ★ Problem and goals | Whose problem, and what is it? How do they solve it today? Why now? What are the (measurable) success metrics? What are we explicitly not doing? |
| Users and scenarios | Who exactly are the core users? What are the 1–3 most important scenarios or user journeys? Are the people who pay the same as the people who use it? |
| ★ MVP scope | What's the smallest feature set that tests the core hypothesis? What are the acceptance criteria for each item? What waits for the next version? |
| Features and flows | What are the steps of each key flow? Exceptions and edge cases? Roles and permissions? |
| Data | What are the core data objects and how do they relate? Where does the data come from, how long is it kept, and who can see it? Does existing data need migrating or importing? |
| ★ Technical approach | Architecture and technology choices (and why)? Third-party dependencies and integrations? Where does it run? |
| Non-functional requirements | Performance, availability, security, privacy, compliance (as concrete numbers)? Cost ceiling? |
| Delivery plan | Milestones? People and responsibilities? Testing strategy? Launch and rollback plan? |
| Operations and growth | Where do the first users come from? Pricing? Support and feedback loop? Which metrics to watch after launch? |
| ★ Risks and hypotheses | What are the 3 hypotheses that would sink the project if wrong? What's the cheapest way to test each? |

## 2. Internal tool / productivity system

| Aspect | Core questions |
|---|---|
| ★ Problem and goals | How long does the current process take and how often does it go wrong (get the baseline first)? What should it improve to? |
| Users and scenarios | Which teams, how many people, how often? Who will champion it, and who will resist? |
| ★ MVP scope | Which part of the process is worth covering first? |
| ★ Existing systems and integrations | Which systems does it connect to (accounts, data sources, notifications)? Does it replace the old system or run alongside it? |
| Data and permissions | Who can view and who can edit? Is an audit log needed? |
| Technical approach | Build, low-code, or buy? Where is it deployed? |
| ★ Rollout and training | Who drives adoption? When is the old process retired? How are people trained? |
| Ownership | Who maintains it after launch? Who do people go to when something breaks? |
| Risks and hypotheses | Will people actually switch to it? How do we find out? |

## 3. AI / LLM application

Take "Problem and goals" (★), "Users and scenarios", "MVP scope", "Delivery plan" and "Risks and hypotheses" from the general template, then add:

| Aspect | Core questions |
|---|---|
| ★ Task definition and quality bar | What counts as a good output? Is there a set of reference answers? How costly is a wrong answer? |
| Data and knowledge sources | Where does the knowledge come from (documents, databases, live APIs)? How often is it updated? Are there access boundaries? |
| ★ Model and approach | Which kind of model and which approach (prompting, retrieval, fine-tuning, agents)? What latency and per-call cost are acceptable? |
| ★ Evaluation | How is the offline evaluation set built? What is monitored after launch? What share is spot-checked by people? |
| Safety and failure | How are hallucinations, overreach and harmful outputs prevented? What's the fallback when it fails, and when does a person take over? |
| Cost | Cost per call? Monthly cost at scale? Is there a path to bring it down? |

## 4. Platform / API / infrastructure

| Aspect | Core questions |
|---|---|
| ★ Consumers and contract | Who calls it? What SLA is promised? |
| ★ Interface design | Versioning strategy? How is backward compatibility kept? |
| Capacity and performance | Request and data volumes now and in a year? Performance targets? |
| ★ Reliability | What are the failure modes? How does it degrade? Disaster recovery? |
| Security | Authentication? Tenant isolation? Rate limiting? |
| Observability | Logs, metrics, tracing, alerts? |
| ★ Migration | How is the old system migrated? Gradual rollout plan? |
| Operations and ownership | Who is on call? What is the change process? |
| Developer experience | Docs, SDKs, examples, sandbox? |

## 5. Non-software project (physical business, event, content product, hardware, etc.)

| Aspect | Core questions |
|---|---|
| ★ Problem and goals | What problem, for whom? What does success look like? |
| Target customers and channels | Who are the customers? Through which channels do we reach them? |
| ★ Product or service definition | What exactly is offered, and to what standard? |
| Supply chain and resources | Where do the venue, people, materials and suppliers come from? |
| ★ Finances | Startup capital? Unit economics? Payback period? |
| Regulation and licensing | Which permits, licenses and insurance are needed? |
| ★ Execution plan | Timeline, owners, key milestones? |
| Marketing and acquisition | Where do the first customers come from? Cost of acquiring them? |
| Risks and contingencies | Where is it most likely to go wrong? What's the fallback? |

## Common additional aspects

Add these based on the benchmark and the domain overview: internationalization and localization, accessibility, payments and settlement, content moderation, offline and poor-network use, analytics and tracking, open platform and ecosystem, legal (terms of service, privacy policy).
