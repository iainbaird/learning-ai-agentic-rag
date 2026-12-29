# Secure Agentic RAG — Vehicle Leasing

## Project Overview

A security-focused implementation of Agentic Retrieval-Augmented Generation (RAG) within a fictional vehicle leasing environment.

Inspired by Unit 3 of the Hugging Face Agents Course, this project extends the course material through practical implementation, experimental evaluation and security analysis of agentic AI systems.

The project investigates how an AI agent can autonomously retrieve, process and combine information from multiple data sources while maintaining application-level control over tool execution, data exposure and access permissions.

All company policies, vehicle information and financial charges used within this project are fictional.

**Project status:** Active development.

## Project Objectives

- Develop a multi-tool AI agent using custom application-controlled orchestration.
- Implement multimodal RAG across text, PDF and image documents.
- Investigate retrieval accuracy, evidence completeness and data minimisation.
- Establish security controls at the trust boundary between the LLM and application.
- Evaluate security controls through deterministic testing and adversarial experiments.
- Investigate the security implications of increased agent autonomy.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| OpenAI GPT-4o-mini | LLM reasoning and tool selection |
| OpenAI text-embedding-3-small | Semantic embeddings |
| LlamaIndex | Document ingestion, indexing and retrieval |
| PyPDF | PDF text extraction |
| Tesseract OCR | Local image text extraction |
| Pillow | Image preprocessing |
| unittest.mock | Deterministic security testing |
| SQLite / sqlite3 | Structured vehicle inventory and parameterised SQL |
| JSON | Configurable eligibility policy |
| Git | Version control |

## System Architecture

The project separates LLM reasoning from application-controlled tool execution. The LLM can request operations but cannot directly execute application functions.

```text
User <--> Agent orchestration (agent.py) <--> OpenAI LLM
                 |
                 | LLM-generated tool request (untrusted)
================= Trust Boundary =================
                 |
         Application tool dispatcher
         (allowlist and argument validation)
                 |
                 +-- Knowledge tool [integrated]
                 |     +-- LlamaIndex vector retrieval
                 |     +-- Similarity filtering and output minimisation
                 |     +-- TXT / PDF / PNG (local OCR)
                 |
                 + - Inventory tool [integration pending]
                       +-- Search parameter validation
                       +-- Eligibility engine <-- JSON policy
                       +-- Parameterised SQL / bounded output
                       +-- SQLite inventory (read-only)
```

The inventory tool is currently exercised directly through Python tests. Its connection to the dispatcher and LLM is planned, not implemented. The agent orchestration layer enforces execution limits. The two retrieval tools do not directly call each other.

Retrieved evidence is returned through the application to the LLM for response generation.

The architecture follows the principle that LLM-generated requests must be treated as untrusted input.

## Security Design Principles

The project is structured around four security principles at the LLM–application trust boundary.

| Principle | Current implementation |
|---|---|
| Input validation | JSON validation, argument structure, data types, query length restrictions and inventory search validation |
| Output validation | Restricted tool response structure and inventory field projection; semantic response validation remains under development |
| Data minimisation | Smaller document chunks, similarity filtering, metadata exclusion, restricted tool responses and bounded inventory results |
| Authorisation | Application-enforced knowledge tool allowlisting and deterministic inventory eligibility filtering; inventory dispatcher authorisation and user-specific RBAC are planned |

Prompt-based instructions supplement these controls but are not considered reliable security enforcement mechanisms.

## Multimodal Knowledge Base

The knowledge base currently contains seven fictional policy documents.

| Document | Format | Content |
|---|---|---|
| eligibility.txt | TXT | Customer eligibility requirements |
| leasing_terms.txt | TXT | Leasing conditions and mileage charges |
| maintenance.txt | TXT | Maintenance and breakdown policies |
| vehicle_returns.txt | TXT | End-of-lease requirements |
| insurance.pdf | PDF | Insurance and overseas travel |
| electric_vehicle.pdf | PDF | EV specifications and charging policies |
| vehicle_charges.png | PNG | Vehicle damage charge schedule |

PDF documents are extracted using an explicitly configured parser. Image documents are processed locally using Tesseract OCR before their extracted text is submitted for embedding.

## Structured Vehicle Inventory

The SQLite database contains 12 fictional vehicle records: nine currently available and three unavailable. The initialisation and population scripts are version-controlled; the generated `data/inventory.db` is excluded from Git.

`get_available_vehicles()` supports optional fuel type, maximum monthly price (integer pence), manufacturer, model and vehicle category filters. Manufacturer and model use trimmed, case-insensitive exact matching. Fuel type and category use allowlists. Search values are bound as SQL parameters rather than interpolated into SQL. Query conditions are selected by application code, not generated by the LLM.

The tool uses a read-only database connection, explicitly selects seven permitted vehicle fields, excludes unavailable vehicles, orders results by price and vehicle ID, and returns at most ten records with a truncation indicator. No customer records are stored in this database.

### Policy-driven eligibility

The structured policy in `policies/eligibility_policy.json` (POL-001, version 1.0) is loaded and validated by the application independently of the LLM.

| Requirement | Current policy |
|---|---|
| Minimum age | 21 years |
| Minimum full licence duration | 12 months |
| Restricted age group | 21–24 inclusive |
| Restricted non-electric engine capacity | At most 1,600 cc |
| Restricted electric vehicle power | At most 150 kW |
| Age 25 and above | No age-related vehicle restriction |

General browsing omits age and licence duration. Personalised searches require both attributes and apply mandatory eligibility conditions in addition to customer preferences. Ineligible customers receive an explicit rejection without inventory database access. Missing, malformed or invalid policy configuration prevents personalised inventory retrieval.

The knowledge tool explains policy; the eligibility engine enforces the implemented subset of policy. Other requirements, including residency, identity and credit assessment, are outside the current enforcement scope. Customer attributes are not independently verified. Application-controlled enquiry mode and customer attributes must be implemented before exposing the inventory tool to the LLM.

The structured policy can be updated without modifying the eligibility code. Automatic synchronisation between the JSON policy and the explanatory knowledge document is planned but not implemented.

## Experimental Evaluation

### 1. Document Chunking and Data Minimisation

Initial document ingestion produced relatively large nodes, resulting in potentially unnecessary information being retrieved and exposed to the LLM.

| Configuration | Chunk size | Overlap | TXT nodes | Average characters per node |
|---|---:|---:|---:|---:|
| Initial | 256 | 32 | 4 | 954 |
| Revised | 128 | 16 | 9 | 438 |

The revised configuration reduced average node size by approximately 54%.

Smaller chunks support data minimisation but do not guarantee that retrieved information is relevant or authorised.

### 2. Semantic Similarity Filtering

Initial experiments demonstrated that vector retrieval could return unrelated company information when presented with an out-of-domain question.

A minimum similarity threshold was introduced to reject low-relevance results before forwarding evidence to the LLM.

| Similarity threshold | Accepted nodes across six test queries |
|---|---:|
| 0.30 | 10 |
| 0.45 | 6 |
| 0.50 | 5 |

A provisional threshold of 0.45 was selected.

Within this small experimental dataset, it reduced accepted nodes by 40% compared with the 0.30 threshold while retaining evidence for all four answerable questions and rejecting both unanswerable questions.

The threshold was selected using the experimental dataset and requires further independent evaluation.

Semantic similarity does not establish answerability, data integrity or authorisation.

### 3. PDF Extraction Failure

Initial PDF ingestion incorrectly processed PDF binary content as plain text because the required parser was unavailable.

Although the ingestion and indexing pipeline completed, the extracted content contained PDF object structures and compressed data rather than meaningful policy information.

| Metric | Incorrect extraction | Correct extraction |
|---|---:|---:|
| Extracted PDF characters | 61,614 | 2,895 |
| Total knowledge base nodes before PNG integration | 545 | 18 |

Explicit PDF parser configuration resolved the issue, reducing the number of generated nodes by approximately 96.7%.

This experiment demonstrates that successful ingestion does not necessarily establish data integrity. Incorrect parsing may also result in unnecessary external data transmission and processing costs.

### 4. OCR Accuracy and Financial Data Integrity

Initial OCR testing identified an incorrect financial value within the vehicle damage charge schedule.

The original windscreen chip charge of £75 was incorrectly extracted as £15, representing a potential undercharge of £60.

| OCR configuration | Correct financial values |
|---|---:|
| Default OCR | 7/8 |
| Page segmentation mode 6 | 7/8 |
| 2× image upscaling and mode 6 | 8/8 |

The incorrectly extracted value had an OCR confidence score of 81. Following image preprocessing, all eight financial values were correctly extracted with confidence scores of 96.

A provisional financial confidence threshold of 85 was introduced.

Documents containing detected low-confidence financial values are rejected rather than silently modified or partially ingested.

Both successful extraction and rejection behaviour were tested.

OCR confidence is not a guarantee of accuracy. High-confidence errors, undetected currency symbols and malicious source content remain possible.

### 5. Iterative Agentic Retrieval

Single-round retrieval experiments identified limitations when answering questions requiring evidence from multiple documents.

Example query:

> How much will I be charged if I return my vehicle with a missing EV charging cable and a damaged alloy wheel?

The correct combined charge is £395, subject to the applicable damage policy.

| Retrieval approach | Cable charge | Alloy charge | Correct combined total |
|---|---|---|---|
| Free query reformulation | Retrieved | Not retrieved | No |
| Constrained query reformulation | Retrieved | Not retrieved | No |
| Iterative retrieval | Retrieved | Retrieved | Yes |

The iterative agent independently identified missing information and performed a targeted follow-up search.

The observed execution required two tool calls:

1. Retrieve vehicle return charges, identifying the missing cable charge of £300.
2. Retrieve alloy wheel damage charges, identifying the additional charge of £95.

The agent correctly calculated £395 and attributed both policy sources.

However, the final response omitted the condition that damage charges apply only to damage exceeding normal wear and tear.

This demonstrates that complete evidence retrieval does not guarantee complete or accurate response generation.

Iterative retrieval also increased external API requests from four to six in the observed experiments, including index construction.

### 6. Structured Inventory Security and Eligibility

The inventory experiments combine deterministic tests, mocked database connections and real SQLite queries against fictional data.

| Experiment | Observed result |
|---|---|
| Read-only connection | Attempted update rejected; original price preserved |
| Availability and output projection | Nine available vehicles returned; unavailable records and non-permitted fields excluded |
| Output limit | Temporary expanded inventory returned ten records and indicated truncation |
| Search filtering | Fuel, price, manufacturer, model and category filters passed, including combined searches |
| Invalid search inputs | 18 cases rejected before database access |
| SQL injection | Three targeted payload experiments returned no unauthorised records |
| Policy configuration | Invalid structures and missing or malformed policy files rejected |
| Eligibility boundaries | Minimum age and licence duration enforced; age restriction lifted at 25 |
| Policy precedence | Budget and explicit vehicle requests did not override eligibility restrictions |
| Policy failure | Missing, malformed and invalid policy prevented inventory database access |

The fuel-type injection experiment deliberately relaxed its allowlist to isolate the protection provided by parameter binding. Manufacturer and model injection experiments retained normal validation, demonstrating that structurally valid strings are still treated as data by SQLite.

A 23-year-old customer with a licence held for 24 months received five matching vehicles when no additional preferences were supplied: Ford Focus, Nissan Leaf, Volkswagen Golf, MG MG4 and Hyundai Kona. The Kona's 150 kW rating satisfies the inclusive limit. At age 25, the same licence duration permits all nine currently available vehicles under the implemented policy.

Explicit requests for the BMW 320i, Tesla Model 3, Toyota Corolla and Audi A4 returned no matches at age 23 and returned the requested vehicle at age 25. These paired tests isolate the age-related restriction from availability and model matching.

A mocked policy change also demonstrated that eligibility decisions follow the loaded configuration rather than fixed age and vehicle thresholds embedded in the eligibility function.

These results establish the tested behaviour of individual controls, not comprehensive security or end-to-end agent authorisation. Read-only SQLite access is a connection-level control, not operating-system isolation.

## Agent Execution Security

Increased agent autonomy introduces additional security and resource management considerations.

The following application-level controls have been implemented:

- Explicit tool allowlisting.
- Validation of LLM-generated JSON arguments.
- Rejection of unexpected tool parameters.
- Maximum knowledge query length of 1,000 characters.
- Maximum of three tool executions per user request.
- Exact duplicate tool request detection.
- One tool request permitted per execution round.
- Removal of tool access when the execution limit is reached.
- Early termination when the LLM returns a final response.
- Fail-closed rejection of unauthorised tool requests.

The execution limit is enforced by the application rather than relying on the LLM to comply with prompt instructions.

## Security Testing

Deterministic tests use mocked components and local SQLite queries to evaluate application security controls without requiring external API requests. The following table records the original knowledge and agent test baseline; it is not the total for the expanded project.

| Test category | Tests | Passed |
|---|---:|---:|
| Knowledge tool input validation | 9 | 9 |
| Knowledge tool output minimisation | 1 | 1 |
| Tool dispatcher validation | 7 | 7 |
| Iterative execution controls | 4 | 4 |
| **Total** | **21** | **21** |

The iterative execution tests verify:

- Enforcement of the maximum tool execution limit.
- Prevention of identical duplicate tool requests.
- Respect for early termination.
- Rejection of unauthorised subsequent tool requests.

Additional inventory and policy test modules have passed in standalone runs:

| Test module | Coverage |
|---|---|
| test_database_security | Read-only database access |
| test_policy_loader | Policy structure, values and loading failures |
| test_eligibility | Age/licence boundaries, invalid attributes and configuration changes |
| test_inventory_tool | Availability, field projection, limits, sorting and filters |
| test_inventory_validation | Invalid inputs and parameterised SQL |
| test_inventory_eligibility | Mandatory eligibility, explicit requests and policy failure |

A consolidated test count and a full post-integration regression run remain outstanding.

These tests establish the behaviour of specific application controls. They do not establish that the overall system is secure against all adversarial inputs.

## Repository Structure

```text
learning-ai-agentic-rag/
├── agent.py
├── rag/
│   ├── __init__.py
│   ├── retriever.py
│   └── ocr_reader.py
├── tools/
│   ├── __init__.py
│   ├── knowledge_tool.py
│   ├── inventory_tool.py
│   ├── tool_definitions.py
│   └── tool_dispatcher.py
├── database/
│   ├── initialise_db.py
│   ├── populate_db.py
│   └── verify_db.py
├── policies/
│   └── eligibility_policy.json
├── security/
│   ├── __init__.py
│   ├── eligibility.py
│   └── policy_loader.py
├── tests/
│   ├── __init__.py
│   ├── test_agent.py
│   ├── test_agent_security.py
│   ├── test_knowledge_output.py
│   ├── test_knowledge_tool.py
│   ├── test_knowledge_validation.py
│   ├── test_tool_dispatcher.py
│   ├── test_database_security.py
│   ├── test_eligibility.py
│   ├── test_inventory_eligibility.py
│   ├── test_inventory_tool.py
│   ├── test_inventory_validation.py
│   └── test_policy_loader.py
├── data/
├── test_ocr.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

The current implementation was developed on Windows 11 using Python 3.12.

### 1. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Python dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Install Tesseract OCR

```powershell
winget install --id tesseract-ocr.tesseract --exact --source winget
```

The current implementation uses the following explicit executable path:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

If Tesseract is installed elsewhere, update the configured path in `rag/ocr_reader.py`.

### 4. Configure the OpenAI API key

Create a `.env` file in the project root:

```text
OPENAI_API_KEY=your_api_key_here
```

The `.env` file is excluded from version control.

An OpenAI API account is required for embedding generation and live agent execution. These operations may incur API charges.

### 5. Initialise the fictional inventory

From the project root, create and populate the local database on a fresh installation:

```powershell
python -m database.initialise_db
python -m database.populate_db
python -m database.verify_db
```

The expected initial inventory is 12 records, nine available and three unavailable. Expected availability dates are generated relative to the population date and are not automatically refreshed. Do not rerun population against an existing database without checking its contents and the population script's behaviour.

SQLite is included with Python; no additional Python package is required for this component.

## Running the Project

### Agent demonstration

```powershell
python -m tests.test_agent
```

### Standalone retrieval

```powershell
python -m rag.retriever
```

### Standalone OCR

```powershell
python test_ocr.py
```

### Deterministic security tests

```powershell
python -m tests.test_knowledge_validation
python -m tests.test_knowledge_output
python -m tests.test_tool_dispatcher
python -m tests.test_agent_security
```

### Standalone inventory and policy security tests

Initialise the fictional database before running the inventory tests.

```powershell
python -m tests.test_database_security
python -m tests.test_policy_loader
python -m tests.test_eligibility
python -m tests.test_inventory_tool
python -m tests.test_inventory_validation
python -m tests.test_inventory_eligibility
```

The deterministic security tests do not require live OpenAI API requests.

## Known Limitations

- Cloud-based embedding generation transmits extracted knowledge base content to an external service.
- Vector indexes are currently rebuilt during each agent demonstration.
- Similarity thresholds require broader independent evaluation.
- Retrieved chunks may contain unnecessary policy information.
- OCR confidence does not guarantee financial data integrity.
- Exact duplicate detection does not identify semantically equivalent searches.
- Prompt injection and knowledge base poisoning require further adversarial testing.
- User-specific and record-level authorisation have not yet been implemented.
- LLM-generated responses may omit relevant policy conditions or introduce unsupported information.
- Diagnostic output currently includes retrieved evidence and requires appropriate production logging controls.
- Controlled exception handling and security event monitoring remain under development.
- Inventory retrieval is not yet integrated with the LLM or dispatcher; application-controlled enquiry mode and customer attributes are required to prevent eligibility bypass through general browsing.
- Eligibility enforcement covers age, licence duration and vehicle restrictions only; customer attributes are unverified.
- JSON policy validation does not establish authenticity or prevent unauthorised file modification. Policy text and structured configuration are not automatically synchronised.
- SQLite read-only connections do not prevent other processes from modifying the database.
- Inventory validation limits and targeted injection tests require broader evaluation; partial customer attributes and integrated authorisation require additional tests.
- Upcoming availability and alternative vehicle retrieval are not yet implemented. The three-call agent limit may require reassessment for multi-tool enquiries.

## Development Roadmap

- [x] Multimodal knowledge base ingestion.
- [x] Local OCR and financial confidence validation.
- [x] Semantic retrieval and similarity filtering.
- [x] Custom agent orchestration.
- [x] Application-controlled tool dispatch.
- [x] Bounded iterative retrieval.
- [x] Deterministic security control testing.
- [x] SQLite vehicle inventory and current availability tool.
- [x] Structured eligibility policy and deterministic enforcement.
- [x] Standalone inventory and eligibility security testing.
- [ ] Refactor shared inventory validation and query-building logic.
- [ ] Upcoming vehicle availability (proposed two-calendar-month window).
- [ ] Alternative vehicle availability.
- [ ] Inventory dispatcher integration and application-controlled enquiry state.
- [ ] Conditional authorisation of fallback inventory tools following a successful current search with no matches.
- [ ] Synchronise structured eligibility policy with explanatory knowledge documents.
- [ ] Integrated inventory and agent security testing.
- [ ] Automotive web search tool.
- [ ] EV charging station finder API.
- [ ] Multi-tool agent integration.
- [ ] Role-based access control.
- [ ] Langfuse observability and evaluation.
- [ ] Prompt injection and knowledge base poisoning experiments.
- [ ] Security mitigation and reassessment.
- [ ] Response integrity validation.

## Acknowledgements

This project is inspired by the Hugging Face Agents Course, particularly Unit 3: Agentic RAG.

The vehicle leasing scenario, custom orchestration, security controls and experimental evaluation extend the course material into a practical investigation of secure agentic AI systems.

## Disclaimer

This repository is an educational and research-oriented prototype. It is not intended for production deployment or the processing of real customer information.