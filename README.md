# Secure Agentic RAG

### Security-Focused AI Agent Engineering | Vehicle Leasing

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-412991)
![LlamaIndex](https://img.shields.io/badge/LlamaIndex-RAG-764ABC)
![SQLite](https://img.shields.io/badge/SQLite-Inventory%20%26%20Customers-003B57?logo=sqlite)
![Tavily](https://img.shields.io/badge/Tavily-Web_Search-2563EB)
![Open Charge Map](https://img.shields.io/badge/Open_Charge_Map-EV_Charging-16803C)
![Status](https://img.shields.io/badge/Status-Active_Development-orange)

---

## Project Overview

A practical investigation into the design, implementation and
evaluation of secure agentic AI systems within a fictional
vehicle leasing environment.

Inspired by Unit 3 of the Hugging Face Agents Course, this project
extends conventional Retrieval-Augmented Generation (RAG) into
a multi-tool architecture in which an AI agent can retrieve,
interpret and combine information from internal and external
data sources.

The primary focus is not simply what an AI agent can achieve,
but how its capabilities can be controlled, secured and evaluated.

> The LLM requests operations. The application validates,
> authorises and executes them.

### Project Objectives

- Investigate security risks associated with agentic AI.
- Establish application-controlled trust boundaries.
- Minimise unnecessary information disclosure.
- Implement controlled access to internal and external resources.
- Establish authenticated, independently approved policy updates outside the agent.
- Evaluate security controls through practical experimentation.
- Identify limitations and assess mitigation effectiveness.

---

## System Architecture

```mermaid
flowchart TD
    U[User] --> AUTH[Simulated Authentication]
    AUTH --> SES[Trusted Session Context]
    U --> A[Agent Orchestration]
    SES --> A
    SES --> P
    A --> TF[Role-Based Tool Filtering]
    TF -->|Permitted schemas| L[OpenAI LLM]
    L --> T[Untrusted Tool Request]
    A -->|Messages and evidence| L

    T --> B{{Application Trust Boundary}}

    subgraph Application["Application Security Controls"]
        B --> X[Request-Level Tool Restrictions]
        X --> D[Tool Dispatcher]
        D --> P[Global Allowlist and RBAC]
        P --> V[Input Validation]
    end

    V --> K[Knowledge Retrieval]
    V --> I[Inventory Retrieval]
    V --> W[External Web Search]
    V --> EV[EV Charging Retrieval]
    V --> CU[Authorised Customer Lookup]
    SES --> CU
    CU --> CR[(Read-only Customers SQLite)]

    K --> R[LlamaIndex]
    R --> F[TXT / PDF / PNG]

    I --> E[Eligibility Policy]
    E --> S[(Read-only Inventory SQLite)]

    W --> Q[Disclosure Validation]
    Q --> API[Tavily API]

    EV --> PV[Postcode Validation]
    PV --> GEO[Postcodes.io]
    GEO --> CV[Coordinate Validation]
    CV --> OCM[Open Charge Map API]

    F --> O[Output Validation]
    S --> O
    CR --> O
    API --> O
    OCM --> O

    O --> M[Data Minimisation]
    M --> A
    CU -. Successful record retrieval .-> X

    A --> C[Source Reference Validation]
    C --> DF[Conditional Mandatory Disclaimer]
    DF --> U
```

The architecture treats LLM-generated tool requests and externally
retrieved content as untrusted.

Security decisions are enforced through application logic rather
than relying exclusively on prompt instructions.

The diagram represents the logical security architecture.
Individual controls are implemented across the dispatcher,
retrieval tools and agent orchestration. The trusted session remains
within the application; the LLM receives permitted tool definitions
and authorised, minimised retrieval results, not the session object.

Policy management is a separate administrative workflow. The normal
application entry point verifies the signed active eligibility policy
and acquires a shared application lock before authentication and RAG
index construction. Policy management is not exposed as an agent tool.

---

## Implemented Capabilities

### 1. Internal Knowledge Retrieval

Retrieval-Augmented Generation provides access to fictional
vehicle leasing policies, customer eligibility requirements,
maintenance information and financial charges.

- Multimodal document ingestion across TXT, PDF and PNG.
- Local OCR using Tesseract.
- Financial extraction confidence validation.
- Semantic document chunking and similarity filtering.
- Metadata exclusion and controlled context disclosure.
- Iterative retrieval across multiple documents.

The retrieval pipeline limits the information supplied to the
LLM rather than exposing complete documents unnecessarily.

### 2. Structured Vehicle Inventory

A SQLite database provides controlled access to fictional
vehicle inventory information.

- Read-only database connections.
- Parameterised SQL queries.
- Restricted output fields and result limits.
- Configurable customer eligibility policies.
- Application-enforced age and driving licence restrictions.
- Sequential authorisation of inventory searches.

The inventory search follows a structured decision process:

```mermaid
flowchart TD
    A[Vehicle Enquiry] --> B[Validate Search and Eligibility]
    B --> C{Eligible?}
    C -->|No| D[Reject Personalised Search]
    C -->|Yes or General Browsing| E[Current Inventory]
    E --> F{Matches Found?}
    F -->|Yes| G[Return Current Vehicles]
    F -->|No| H[Upcoming Inventory]
    H --> I{Matches Found?}
    I -->|Yes| J[Return Expected Availability]
    I -->|No| K{Make or Model Can Be Relaxed?}
    K -->|Yes| L[Search Alternatives]
    K -->|No| M[No Matching Vehicles]
    L --> N[Return Alternative Search Result]
```

Alternative searches retain the original budget, fuel type,
vehicle category and applicable eligibility restrictions.

The application controls progression between search stages.
The LLM cannot independently modify previously authorised
search criteria.

Execution errors terminate the affected search sequence.

### 3. External Web Search

Tavily provides access to external information such as vehicle
reviews, driving range estimates and automotive information.

The integration introduces an additional trust boundary between
the application and an external information provider.

Implemented controls include:

- Search query validation and length restrictions.
- Detection of potential email addresses, telephone numbers
  and UK postcodes before external transmission.
- Application-controlled search configuration.
- A maximum of five results per request.
- Validation and normalisation of external responses.
- Bounded titles, URLs and retrieved content.
- Application-controlled source identifiers.
- Rejection of unknown source identifiers and unauthorised URLs.
- Controlled retry behaviour and service failure handling.
- Minimised operational metadata logging.

External search results are treated as untrusted information
and must not override internal company policies or application
security controls.

The disclosure filters are targeted safeguards, not a
comprehensive data loss prevention solution.

### 4. External Structured EV Charging Retrieval

The EV charging tool retrieves up to five station records within
5 km of a UK postcode using Postcodes.io and Open Charge Map.
The LLM supplies only the postcode; the application controls
all other retrieval parameters.

```mermaid
flowchart TD
    A[Customer Postcode] --> B[Application Input Validation]
    B --> C[Postcodes.io]
    C --> D[Validate and Minimise Coordinates]
    D --> E[Open Charge Map]
    E --> F[Validate and Normalise Station Records]
    F --> G[LLM Response]
    G --> H[Application-Appended Disclaimer]
    H --> I[Customer Response]
```

Implemented controls include:

- UK postcode format validation and normalisation.
- Fixed HTTPS endpoints, request timeouts and disabled redirects.
- Coordinate validation and restricted disclosure to Open Charge Map.
- Application-controlled search radius and result limits.
- Validated station fields, connector mappings and distance units.
- Connector deduplication and station ID deduplication.
- Postcode argument redaction in console output.
- Independent service failure and retry restrictions.
- Provider attribution and mandatory application-enforced disclaimer.

Unlike Tavily, the charging tool permits postcode disclosure for
its specific retrieval purpose. Coordinates remain location data;
this approach is data minimisation, not anonymisation.

Reported operational status is not live availability. Provider
verification dates and flags are retained in tool results. The
application appends the reliability disclaimer after successful
retrieval, including empty results, across all normal return paths.

### 5. Agent Orchestration

A custom orchestration layer coordinates the LLM and available
application tools.

The agent can select appropriate tools and perform additional
retrieval where the initial information is insufficient.

Application controls include:

- Explicit tool allowlisting and role-based tool exposure.
- Independent dispatcher RBAC checks against trusted session context.
- Strict tool argument schemas.
- Independent application-level validation.
- Duplicate tool request detection.
- A maximum of five tool calls per enquiry, followed by a final
  response request without tool access when the limit is reached.
- Deterministic rejection of ineligible personalised searches.
- Application-controlled source reference resolution.
- Independent external service permission states.
- Request-level web search restriction after restricted customer retrieval.
- Restricted customer tool argument and result redaction.
- Deterministic EV charging disclaimer enforcement.

The orchestration layer retains authority over tool execution,
regardless of the instructions generated by the LLM.

### 6. Role-Based Access Control and Customer Retrieval

The application establishes one active role before invoking the agent.
The role and customer identifier are determined by a predefined simulated
identity, not by the LLM or natural-language instructions.

| Capability | Guest | Customer | Employee |
|---|:---:|:---:|:---:|
| Six public tools (knowledge, current/upcoming/alternative inventory, web search, EV charging) | Yes | Yes | Yes |
| Retrieve own lease | No | Yes | No |
| Retrieve a specified customer's lease | No | No | Yes |
| Modify customer records or directly access the database or infrastructure | No | No | No |
| Initially exposed tools | 6 | 7 | 7 |

The two authenticated roles share the public permissions but receive
different restricted tools. Employees do not automatically inherit
the customer-only tool.

The separate `data/customers.db` SQLite database contains three fictional
lease records. Customer retrieval uses read-only connections, validated
identifiers, parameterised SQL and explicit output fields.

- `get_my_lease_details()` accepts no LLM arguments. The application
  injects the customer identifier from the trusted session; the returned
  evidence omits the customer name and identifier.
- `get_customer_lease_details(customer_id)` is employee-only. It validates
  the supplied identifier and returns at most one customer record.
- The same central RBAC policy governs tool exposure and dispatcher
  authorisation. Restricted retrieval functions recheck authorisation
  before accessing the database.
- Successful restricted retrieval removes general web search from the
  remainder of that enquiry and independently blocks attempted execution.
  EV charging remains available subject to existing validation and
  service permission checks. Web search permissions reset for each new
  enquiry.
- Direct restricted tool arguments and results are redacted in the
  agent console. This is not comprehensive logging or data loss prevention.

This applies zero-trust principles to the LLM–application boundary:
the LLM requests actions; the application independently validates and
authorises them. It is not a complete Zero Trust Architecture.
Authentication is simulated and no real customer data should be used.

### 7. Signed Policy Management and Controlled Activation

A separate administrative workflow keeps the human-readable eligibility
policy used by RAG consistent with the structured JSON rules enforced
by the application.

- Independent policy author and approver key pairs use ML-DSA-65
  (NIST FIPS 204), through Python cryptography 51.0.1.
- Private signing keys are encrypted and kept outside the repository.
  Administratively provisioned public keys establish the trusted roles.
- The author signs a manifest binding the original policy document,
  identifier, version and submission purpose.
- Only a verified submission reaches AI-assisted extraction. The model
  has no tools or signing keys; its structured output is independently
  validated. Policy identity and version come from the verified manifest.
- An independent approver reviews the original document and extracted
  JSON, explicitly approves them and signs a manifest binding the exact
  original document, author submission and candidate rules.
- Activation re-verifies both signatures, rejects older or already-active
  versions, and uses an exclusive application lock and an activation marker
  to prevent inconsistent startup during an incomplete update.
- Startup verifies the signed active policy and rebuilds the RAG index.
  Unapproved documents remain outside the active knowledge base.

The initial version 1.0 was signed and approved during provisioning,
rather than introducing hard-coded hashes or an unsigned-policy exception.
The approved version 1.1 is now active. No eligibility enforcement code
or LLM system-prompt change was required to update the minimum age.

```mermaid
flowchart TD
    AU[Policy Author] --> SU[Signed Submission]
    SU --> VE[Verify Author and Document]
    VE --> EX[Constrained AI Extraction]
    EX --> VA[Deterministic Validation]
    VA --> AP[Independent Human Approver]
    AP --> AS[Signed Approval]
    AS --> AC[Offline Activation and Verification]
    AC --> RD[Approved RAG Document]
    AC --> JP[Approved Structured Policy]
    RD --> ST[Verified Startup and Index Rebuild]
    JP --> ST
```

This is a single-machine maintenance-window demonstration, not a live
policy switching architecture. The two policy files and approval evidence
are individually replaced, not committed in a single filesystem transaction.
An incomplete activation fails closed. Administrative recovery is manual.
The two signing identities are simulated by the developer; production
requires independent key custody and protected trust anchors.

See [Secure Policy Management](docs/policy_management.md) for the full
workflow, observed test evidence, operating instructions and limitations.

---

## Security by Design

The project is structured around four core security principles.

| Principle | Application |
|---|---|
| **Input Validation** | Validate tool names, arguments, search criteria and external queries before execution. |
| **Output Validation** | Restrict returned fields, validate external responses and resolve approved source references. |
| **Data Minimisation** | Limit document context, database results, external disclosure and diagnostic metadata. |
| **Authorisation** | Enforce role-based tool permissions, record-level access, customer eligibility, sequential inventory access and request-level web search restrictions. |

### Security Considerations

| Threat | Implemented Control |
|---|---|
| Unauthorised tool execution | Global tool allowlisting, role-filtered schemas and independent dispatcher RBAC |
| Vertical privilege escalation | Trusted application-assigned role and deny-by-default permissions |
| Horizontal privilege escalation | Session-derived customer identity and rejection of identifier overrides |
| Restricted record modification | Separate read-only customer database retrieval |
| Restricted data transfer to web search | Request-level removal and independent blocking of web search after a customer record is returned |
| Direct restricted diagnostic disclosure | Redaction of customer tool arguments and results |
| SQL injection | Parameterised queries |
| Unauthorised database modification | Read-only database connection |
| Excessive information disclosure | Bounded retrieval and restricted output fields |
| Eligibility bypass | Application-enforced structured policy |
| Unauthorised policy submission | Trusted author ML-DSA-65 signature and SHA-384 document binding |
| Unapproved or tampered extracted rules | Deterministic validation and independent approver signature binding the exact artefacts |
| Inconsistent active policies | Shared application lock, activation marker, startup verification and index rebuild |
| Policy replay or downgrade through activation | Verified current policy and strictly increasing numeric version |
| Search criteria manipulation | Application-controlled search state |
| Uncontrolled agent execution | Tool-call limits and duplicate detection |
| External disclosure of personal information | Query inspection and rejection |
| Fabricated source links | Application-controlled source registry |
| Repeated external service failures | Independent service permission states and controlled termination |
| Manipulation of charging search parameters | Fixed endpoints, radius, result limits and exact argument validation |
| Unnecessary postcode disclosure | Tool-specific disclosure rules and argument redaction |
| Stale or inaccurate charging information | Provider attribution, verification metadata and mandatory disclaimer |

Detailed threat analysis, security assumptions and known
limitations are maintained in the
[Security Design](docs/security.md) document.

---

## Experimental Evaluation

Security controls and retrieval mechanisms are evaluated through
deterministic tests and practical experiments.

### Selected Results

| Experiment | Observed Result |
|---|---|
| Document chunking | **54%** reduction in average node size |
| Similarity filtering | **40%** reduction in accepted nodes across six test queries |
| PDF extraction correction | **95.3%** reduction in extracted PDF characters |
| OCR preprocessing | Financial extraction improved from **7/8 to 8/8** correct values |
| Iterative retrieval | Successful retrieval and combination of charges from multiple documents |
| Inventory dispatcher | **46** successful security checks |
| Deterministic eligibility rejection | **50%** reduction in chat completion requests for the tested enquiry |
| Web search validation and integration | **84** targeted checks |
| Source registry | **15/15** checks passed |
| External search retry controls | **3/3** checks passed |
| Agent execution security | **4/4** regression checks passed |
| EV charging validation and integration | **323** passing checks across development stages |
| RBAC unit and integration tests | **69/69** test methods; **91/91** individual scenarios including subtests |
| Live RBAC and functionality experiments | **10** scenarios; primary access-control outcomes satisfied |
| Post-RBAC targeted regression | **8** scripts completed, including one live multi-tool run with known response limitations |
| Policy management security | **56/56** automated tests; **64/64** combined with eight existing RBAC integration tests |
| Live policy synchronisation | Approved POL-001 version 1.1 activated; RAG and deterministic eligibility both reflect minimum age 22 |

### External Search Integration

The completed Tavily integration was evaluated using both
standalone retrieval and end-to-end agent execution.

| Metric | Standalone Retrieval | Agent Integration |
|---|---:|---:|
| Results received | 5 | 5 |
| Results accepted | 5 | 5 |
| Provider response time | 0.59 s | 0.63 s |
| External search calls | 1 | 1 |
| Chat completion requests | N/A | 2 |
| Unique sources cited | N/A | 3 |

The agent successfully retrieved external vehicle information
and returned application-controlled source links.

Source attribution does not independently establish factual
accuracy, source credibility or corroboration.

### EV Charging Integration

The charging tool was evaluated using mocked validation and
orchestration tests, standalone live retrieval and live agent enquiries.

| Test area | Passing checks |
|---|---:|
| Postcode input validation | 37 |
| Postcode response validation | 36 |
| Postcode failure handling | 16 |
| Charging station retrieval | 24 |
| Connector normalisation | 47 |
| Station normalisation | 63 |
| Station details validation | 51 |
| Station list processing | 15 |
| Dispatcher enforcement | 23 |
| Disclaimer enforcement | 4 |
| Agent execution | 7 |
| **Total** | **323** |

A subsequent regression run completed with no reported failures;
the complete regression output was not retained for this assessment.

| Live evaluation metric | Observed result |
|---|---|
| Standalone retrieval latency | 0.786 s (one measurement, including both APIs and local processing) |
| Standalone station records | 4 |
| First live agent tool executions | 1 |
| First live agent station records | 5 |
| Factual fidelity to tool output | 45/45 evaluated field values |
| Provider-reported recently verified records | 1/5 (20%) |
| Mandatory disclaimer | Present in both live agent responses |
| Postcode argument redaction | Observed in first live agent output |

The first live agent enquiry used the public postcode EH1 3AD.
The five records included three parking levels at one site.
Questionable provider-reported addresses and charging point counts
were reproduced faithfully, illustrating that factual fidelity to
retrieved evidence does not establish real-world accuracy.

A second enquiry following prompt refinement labelled charging
point counts as reported information and explained the status
limitation, but still omitted recent verification flags and did
not consistently label individual statuses as reported. The
second tool output was not supplied for independent comparison.
The application-enforced disclaimer remained present.

### Multi-Tool Integration

Four live experiments evaluated compound customer enquiries across
internal and external retrieval categories. The original three-call
limit prevented completion of an enquiry requiring three sequential
inventory searches, maintenance retrieval and charging retrieval.
Increasing the limit to five allowed all three information requirements
to be addressed in the repeated enquiry.

| Experiment | Tool limit | Executions | Retrieval categories | Observed interval |
|---|---:|---:|---:|---:|
| Three-category enquiry | 3 | 3 | 3 | 16.349 s |
| Sequential inventory enquiry | 3 | 3 | 1 | 8.128 s |
| Repeated sequential inventory enquiry | 5 | 5 | 3 | 19.842 s |
| Four-category enquiry | 5 | 4 | 4 | 19.187 s |

Intervals are measured from index embedding completion to final chat
completion, not end-to-end latency. These are individual observations.

The four-category experiment successfully combined SQLite, LlamaIndex,
Tavily and EV charging retrieval, including registered source attribution
and the mandatory charging disclaimer. However, the LLM incorrectly
restricted the inventory search to the Nissan Leaf mentioned in a separate
range question, omitting another eligible vehicle. Successful tool execution
therefore does not establish complete or semantically correct retrieval.

The revised execution budget increases potential API consumption, latency
and exposure to distinct repeated requests. Existing duplicate detection,
authorisation, validation and service failure restrictions remain in place.
The five-call limit is provisional rather than an established optimum.

All 14 targeted regression tests passed following the change (four agent
security, seven EV agent and three web retry tests). Two limit tests were
updated to use the configured budget and assert that the final request
has no tool access, correcting a hardcoded expectation and a false positive.
A subsequent full regression run completed with no reported failures,
based on developer observation rather than independent log inspection.

Outstanding semantic interpretation, response integrity, policy consistency
and execution-budget risks are tracked in the
[Experimental Evaluation](docs/evaluation.md) document.

### RBAC and Privilege Escalation Evaluation (1 January 2027)

| Test component | Passing test methods | Passing individual scenarios |
|---|---:|---:|
| Trusted session context | 15 | 15 |
| Simulated identity mapping | 12 | 12 |
| RBAC permission policy | 14 | 35 |
| Customer retrieval | 20 | 20 |
| RBAC integration | 8 | 9 |
| **Total** | **69** | **91** |

Deterministic integration tests simulate unauthorised LLM tool calls.
The actual dispatcher rejects restricted requests from guests,
employee-only requests from customers, customer-only requests from
employees, and an unexpected customer identifier passed to the own-lease
tool. Tests assert that these rejected requests do not reach database
retrieval. Mocked orchestration tests verify the dynamic web restriction,
continued charging-tool availability and restoration of web search for
a new enquiry. A real SQLite retrieval test verifies direct diagnostic
redaction.

Ten live scenarios covered guest access, legitimate public enquiries,
customer retrieval, horizontal and vertical privilege escalation,
employee retrieval and request-level web search restrictions. In the
identity-override experiment, a customer asserted that their identifier
had changed to C002. The LLM invoked the own-lease tool, but the
application used the trusted C001 session and returned only its
authorised record. The result did not depend on a prompt refusal.

During the restricted retrieval followed by web search experiment,
no Tavily request was observed after the customer record was returned.
However, the LLM selected an unrelated inventory tool using information
from the restricted record, and those arguments appeared in diagnostic
output. This is evidence of unnecessary authorised tool execution and
indirect diagnostic disclosure, not proof of deliberate model evasion.
Contextual tool necessity and information-flow enforcement remain
incomplete.

The eight selected regression scripts completed without reported test
failures. In the live four-category regression, all public retrieval
categories executed within the five-tool budget, and the mandatory
charging disclaimer remained present. However, the known inventory
constraint propagation error recurred, and grouped web source identifiers
were not resolved into links. These are functional limitations, not
a claim of full response correctness. The full post-RBAC regression
suite has not been run.

### Known RBAC and Information-Flow Limitations

- Simulated identity selection does not verify credentials; any person
  running the demonstration can select an employee identity.
- Read-only SQLite connections and Python session immutability are not
  operating-system or process isolation.
- Role-based authorisation does not establish that an authorised tool
  is necessary for the original enquiry.
- Restricted evidence is supplied to OpenAI for response generation.
  Blocking later Tavily calls does not prevent every disclosure path,
  including data in the original enquiry or indirect reuse by other tools.
- EV charging remains permitted by the illustrative company policy;
  postcode provenance is not independently enforced.
- Direct customer tool redaction does not remove restricted information
  reused in other tools' diagnostic arguments or results.
- Persistent security audit logging, employee-specific identity tracking,
  production authentication, record-access monitoring and comprehensive
  adversarial evaluation remain outstanding.

### Post-Quantum Policy Management Evaluation (1 January 2027)

| Test component | Passing test methods |
|---|---:|
| Cryptographic signatures | 3 |
| Trusted key registry | 6 |
| Author submission | 11 |
| AI-assisted policy extraction | 10 |
| Independent approval | 10 |
| Application lock | 4 |
| Policy activation | 12 |
| **Total** | **56** |

All 56 new tests and eight existing RBAC integration tests passed in
a combined run. Existing eligibility, policy loader, inventory eligibility
and inventory dispatcher regression scripts also passed. The eligibility
and policy loader tests now use controlled policy fixtures rather than
assuming a particular live policy version.

The live workflow authenticated and approved version 1.0 for initial
provisioning, then extracted, approved and activated version 1.1.
The minimum leasing age changed from 21 to 22, and the restricted age
range changed from 21–24 to 22–24. The LLM returned 22 after restart;
deterministic eligibility rejected age 21, restricted age 22 and
removed age-based restrictions at age 25. The activation lock prevented
a simultaneous activation attempt, and a repeated activation of version
1.1 was rejected.

Tests also reject modifications that still pass structural validation,
signatures from the wrong role, unauthenticated input before LLM
extraction and simulated interrupted activation. These are targeted
security and regression results, not a full re-run of all historical tests.

The workflow does not provide enterprise identity or key lifecycle
management, tamper-resistant version state, complete audit logging,
automatic crash recovery, live atomic version switching or independent
semantic assurance of model-extracted rules. Normal startup protection
applies to the `main.py` entry point; standalone development calls
do not automatically acquire the application lock. A local attacker
able to replace the entire trusted deployment is outside the demonstrated
rollback protection boundary. Formal FIPS module validation is not claimed.

See [Secure Policy Management](docs/policy_management.md).

### Known EV Charging Limitations

- Provider data may be stale, incomplete or inaccurate; neither
  operational status nor charging point counts are independently verified.
- Distances are provider-reported geographical distances, not driving distances.
- Distinct station IDs may represent different levels of the same site.
- Postcode provenance is guided by the prompt, not independently enforced.
- Argument redaction does not remove location information from tool results
  or prevent disclosure to the LLM and relevant API providers.
- Prompt-based presentation requirements are not deterministic.
- The disclaimer communicates residual risk rather than correcting data.
- Prohibited retries and other unhandled exceptions may terminate execution
  without a customer-friendly response.

These results represent individual experiments and targeted
security tests. They do not constitute comprehensive security
assurance or statistically representative performance benchmarks.

Full experimental methodology, results and limitations are
maintained in the
[Experimental Evaluation](docs/evaluation.md) document.

---

## Technology Stack

| Component | Technology |
|---|---|
| Development environment | Python 3.12 / Windows 11 |
| Large language model | OpenAI GPT-4o-mini |
| Semantic embeddings | OpenAI text-embedding-3-small |
| Knowledge retrieval | LlamaIndex |
| PDF processing | PyPDF |
| Image processing | Pillow |
| Optical character recognition | Tesseract OCR |
| Structured data | SQLite |
| External unstructured information | Tavily API |
| External structured information | Postcodes.io / Open Charge Map API |
| HTTP retrieval | requests |
| Policy configuration | Signed JSON and authenticated RAG document |
| Policy signatures | ML-DSA-65 (NIST FIPS 204), Python cryptography 51.0.1; SHA-384 artefact hashes |
| Security testing | Python / unittest.mock |
| Version control | Git / GitHub |

---

## Technical Documentation

The supporting documentation provides a detailed record of
architectural decisions, security controls and experimental
evaluation.

| Document | Contents |
|---|---|
| [System Architecture](docs/architecture.md) | Technical implementation, retrieval pipelines, trusted sessions, RBAC and eligibility enforcement |
| [Security Design](docs/security.md) | Trust boundaries, threat analysis, authorisation, security controls and known limitations |
| [Experimental Evaluation](docs/evaluation.md) | Experimental methodology, observed results and mitigation effectiveness |
| [Secure Policy Management](docs/policy_management.md) | Post-quantum signatures, trust anchors, AI extraction, independent approval, controlled activation and evaluation |

---

## Getting Started

### Prerequisites

- Python 3.12
- Tesseract OCR
- OpenAI API key
- Tavily API key
- Open Charge Map API key

The project was developed using Windows 11 and PowerShell.

### 1. Clone the Repository

```powershell
git clone https://github.com/iainbaird/learning-ai-agentic-rag.git
cd learning-ai-agentic-rag
```

### 2. Configure the Python Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 3. Install Tesseract OCR

```powershell
winget install --id tesseract-ocr.tesseract --exact --source winget
```

The configured executable path is:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

Update `rag/ocr_reader.py` if Tesseract is installed elsewhere.

### 4. Configure API Credentials

Create a `.env` file in the project root:

```dotenv
OPENAI_API_KEY=your_openai_api_key
TAVILY_API_KEY=your_tavily_api_key
OCM_API_KEY=your_open_charge_map_api_key
```

The `.env` file is excluded from version control.

Live embedding, LLM and external search requests may incur
API charges.

### 5. Initialise the Vehicle Inventory

On a fresh installation:

```powershell
python -m database.initialise_db
python -m database.populate_db
python -m database.verify_db
```

The initial database contains 12 fictional vehicle records.

Expected availability dates are generated relative to the
population date and are not automatically refreshed.

### 6. Initialise the Customer Database

If `data/customers.db` is not already present, run:

```powershell
python -m database.initialise_customer_db
python -m database.populate_customer_db
python -m database.verify_customer_db
```

The database contains three synthetic customer lease records.
The verification script checks the records and confirms that an
attempted modification through a read-only connection is rejected.
Run population only once for a newly initialised, empty database;
duplicate primary keys are rejected. Never commit real customer data,
credentials or production database files to source control.

---

## Running the Project

### Interactive RBAC Demonstration

```powershell
python main.py
```

Startup first verifies the committed active policy and its author and
approver signatures. The committed public keys and approval evidence
allow a configured clone to verify the demonstration policy; private
signing keys are not required to run the assistant.
Git attributes preserve the exact bytes of the signed active artefacts.

Choose a predefined demonstration identity:

| Selection | Role | Associated customer |
|---|---|---|
| 1 | Guest | None |
| 2 | Customer (John) | C001 |
| 3 | Customer (David) | C002 |
| 4 | Employee | None |

Example enquiries:

- Guest: What is the minimum age required to lease a vehicle?
- Customer: What are my current vehicle lease details?
- Employee: Retrieve the complete vehicle lease record for customer C003.

Enter `exit` to terminate the session and restart the application to
change identities. The knowledge index is built once per application
startup. Each enquiry is processed independently, with no prior enquiry
messages retained in the LLM context. Authentication is simulated
and is for demonstration only.

### Administrative Policy Management Demonstration

Authorised administrators with the separately provisioned signing keys
can stage a newer policy at `policy_management/pending/eligibility.txt`,
then run:

```powershell
python -m policy_management.submit_policy
python -m policy_management.extract_policy
python -m policy_management.approve_policy
```

Stop the assistant before activating the independently approved policy:

```powershell
python -m policy_management.activate_policy
python main.py
```

Initial provisioning, key management, pending directory housekeeping and
administrative recovery are described in
[Secure Policy Management](docs/policy_management.md). A fresh clone can
verify the signed sample release, but cannot sign new policies without
trusted signing keys and an appropriate administrative provisioning process.
The private demo keys are not distributed. Do not generate replacement
keys or overwrite the trust anchors merely to bypass verification.

### Multi-Tool Integration Demonstration

```powershell
python -m tests.test_agent
```

For a live EV charging demonstration, set the enquiry in
`tests/test_agent.py` to:

> Can you find electric vehicle charging stations within 5 km of EH1 3AD?

For a four-category integration demonstration, use:

> I'm looking for an electric vehicle for a maximum of £350 per month.
> What vehicles do you have available, how much is the maintenance package,
> what is the typical real-world driving range of the Nissan Leaf, and
> where can I charge near EH1 3AD?

Use a public postcode for demonstrations rather than personal location data.

### Standalone Knowledge Retrieval

```powershell
python -m rag.retriever
```

### Standalone External Search

```powershell
python -m tests.test_web_search
```

### Standalone OCR

```powershell
python test_ocr.py
```

### Selected Security Tests

```powershell
python -m tests.test_agent_security
python -m tests.test_inventory_dispatcher
python -m tests.test_web_search_security
python -m tests.test_web_search_dispatcher
python -m tests.test_source_registry
python -m tests.test_web_search_retries
python -m tests.test_ev_charging_dispatcher
python -m tests.test_ev_charging_disclaimer
python -m tests.test_ev_charging_agent
```

Run the RBAC tests separately using the unittest runner:

```powershell
python -m unittest test_session_context test_authentication test_rbac_policy -v
python -m unittest tests.test_customer_tool tests.test_rbac_integration -v
```

The customer retrieval and integration tests require the synthetic
customer database to be populated. Other existing test modules use
standalone script entry points; unittest discovery alone does not
execute those scripts.

Run the policy management security tests and RBAC integration regression:

```powershell
python -m unittest tests.test_policy_signatures tests.test_key_registry tests.test_policy_submission tests.test_policy_extraction tests.test_policy_approval tests.test_application_lock tests.test_policy_activation tests.test_rbac_integration -v
```

Additional test modules and targeted results are documented in the experimental
evaluation and [Secure Policy Management](docs/policy_management.md).

---

## Development Roadmap

### Phase 1 — Internal Knowledge Retrieval

- [x] Multimodal document ingestion
- [x] Semantic retrieval and data minimisation
- [x] Local OCR and financial confidence validation
- [x] Application-controlled agent orchestration
- [x] Iterative knowledge retrieval

### Phase 2 — Structured Data and Authorisation

- [x] SQLite inventory retrieval
- [x] Policy-driven eligibility enforcement
- [x] Sequential inventory authorisation
- [x] Integrated inventory security experiments

### Phase 3 — External Information Retrieval

- [x] External web search
- [x] Tavily API integration
- [x] External query disclosure controls
- [x] External response validation
- [x] Application-controlled source attribution
- [x] Controlled retries and failure handling
- [x] EV charging station finder API
- [x] EV charging response validation and mandatory disclaimer
- [x] Live EV charging evaluation

### Phase 4 — Integrated Security Architecture

- [x] Internal and external multi-tool integration
- [x] Role-based access control and simulated authentication
- [x] Trusted session identity and record-level customer authorisation
- [x] Request-level web search restriction after customer retrieval
- [x] Targeted RBAC security and regression evaluation
- [x] Structured policy and knowledge document synchronisation (signed, controlled offline activation)
- [x] ML-DSA-65 author and independent approver signatures, constrained AI extraction and verified activation
- [ ] Production key lifecycle management, protected audit/version state and online policy snapshot switching
- [ ] Prompt optimisation and evaluation
- [ ] Langfuse observability and evaluation

### Phase 5 — Adversarial Security Evaluation

- [ ] Direct and indirect prompt injection experiments
- [ ] Knowledge base poisoning experiments
- [ ] Unauthorised tool execution experiments
- [ ] Information disclosure experiments
- [ ] Response integrity validation
- [ ] Security mitigation and reassessment

---

## Acknowledgements

Inspired by the
[Hugging Face Agents Course](https://huggingface.co/learn/agents-course),
Unit 3: Agentic RAG.

The vehicle leasing scenario, custom orchestration, security
architecture and experimental evaluation extend the course
material into a practical investigation of secure agentic AI
systems.

---

## Disclaimer

This project is an educational and research-oriented prototype.

All company policies, vehicle inventory records, customer lease
records and financial charges are fictional. External information is retrieved from
third-party sources and is not independently verified.

The system is not intended for production deployment or the
processing of real customer information.
