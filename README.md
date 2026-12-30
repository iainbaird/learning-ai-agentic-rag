# Secure Agentic RAG

### Security-Focused AI Agent Engineering | Vehicle Leasing

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-412991)
![LlamaIndex](https://img.shields.io/badge/LlamaIndex-RAG-764ABC)
![SQLite](https://img.shields.io/badge/SQLite-Inventory-003B57?logo=sqlite)
![Tavily](https://img.shields.io/badge/Tavily-Web_Search-2563EB)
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
- Evaluate security controls through practical experimentation.
- Identify limitations and assess mitigation effectiveness.

---

## System Architecture

```mermaid
flowchart TD
    U[User] <--> A[Agent Orchestration]
    A <--> L[OpenAI LLM]
    A --> T[Untrusted Tool Request]

    T --> B{{Application Trust Boundary}}

    subgraph Application["Application Security Controls"]
        B --> V[Input Validation]
        V --> D[Tool Dispatcher]
        D --> P[Authorisation]
    end

    P --> K[Knowledge Retrieval]
    P --> I[Inventory Retrieval]
    P --> W[External Web Search]

    K --> R[LlamaIndex]
    R --> F[TXT / PDF / PNG]

    I --> E[Eligibility Policy]
    E --> S[(Read-only SQLite)]

    W --> Q[Disclosure Validation]
    Q --> API[Tavily API]

    F --> O[Output Validation]
    S --> O
    API --> O

    O --> M[Data Minimisation]
    M --> A

    A --> C[Source Reference Validation]
    C --> U
```

The architecture treats LLM-generated tool requests and externally
retrieved content as untrusted.

Security decisions are enforced through application logic rather
than relying exclusively on prompt instructions.

The diagram represents the logical security architecture.
Individual controls are implemented across the dispatcher,
retrieval tools and agent orchestration.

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

### 4. Agent Orchestration

A custom orchestration layer coordinates the LLM and available
application tools.

The agent can select appropriate tools and perform additional
retrieval where the initial information is insufficient.

Application controls include:

- Explicit tool allowlisting.
- Strict tool argument schemas.
- Independent application-level validation.
- Duplicate tool request detection.
- A maximum of three tool calls per enquiry.
- Deterministic rejection of ineligible personalised searches.
- Application-controlled source reference resolution.

The orchestration layer retains authority over tool execution,
regardless of the instructions generated by the LLM.

---

## Security by Design

The project is structured around four core security principles.

| Principle | Application |
|---|---|
| **Input Validation** | Validate tool names, arguments, search criteria and external queries before execution. |
| **Output Validation** | Restrict returned fields, validate external responses and resolve approved source references. |
| **Data Minimisation** | Limit document context, database results, external disclosure and diagnostic metadata. |
| **Authorisation** | Enforce tool permissions, customer eligibility and sequential inventory access. |

### Security Considerations

| Threat | Implemented Control |
|---|---|
| Unauthorised tool execution | Explicit tool allowlisting |
| SQL injection | Parameterised queries |
| Unauthorised database modification | Read-only database connection |
| Excessive information disclosure | Bounded retrieval and restricted output fields |
| Eligibility bypass | Application-enforced structured policy |
| Search criteria manipulation | Application-controlled search state |
| Uncontrolled agent execution | Tool-call limits and duplicate detection |
| External disclosure of personal information | Query inspection and rejection |
| Fabricated source links | Application-controlled source registry |
| Repeated external service failures | Controlled retry and termination logic |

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
| External information retrieval | Tavily API |
| Policy configuration | JSON |
| Security testing | Python / unittest.mock |
| Version control | Git / GitHub |

---

## Technical Documentation

The supporting documentation provides a detailed record of
architectural decisions, security controls and experimental
evaluation.

| Document | Contents |
|---|---|
| [System Architecture](docs/architecture.md) | Technical implementation, retrieval pipelines, tool orchestration and eligibility enforcement |
| [Security Design](docs/security.md) | Trust boundaries, threat analysis, security controls and known limitations |
| [Experimental Evaluation](docs/evaluation.md) | Experimental methodology, observed results and mitigation effectiveness |

---

## Getting Started

### Prerequisites

- Python 3.12
- Tesseract OCR
- OpenAI API key
- Tavily API key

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

---

## Running the Project

### Agent Demonstration

```powershell
python -m tests.test_agent
```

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
```

Additional test modules are documented in the experimental
evaluation.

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
- [ ] EV charging station finder API

### Phase 4 — Integrated Security Architecture

- [ ] Internal and external multi-tool integration
- [ ] Prompt optimisation and evaluation
- [ ] Structured policy and knowledge document synchronisation
- [ ] Role-based access control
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

All company policies, vehicle inventory records and financial
charges are fictional. External information is retrieved from
third-party sources and is not independently verified.

The system is not intended for production deployment or the
processing of real customer information.