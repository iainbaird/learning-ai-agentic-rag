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
| Git | Version control |

## System Architecture

The project separates LLM reasoning from application-controlled tool execution. The LLM can request operations but cannot directly execute application functions.

```text
User
  |
  v
Agent Orchestration
  |
  v
OpenAI LLM
  |
  | Tool request
  v
========== Trust Boundary ==========
  |
  v
Application Tool Dispatcher
  |
  +-- Tool allowlisting
  +-- Argument validation
  +-- Execution limits
  |
  v
Knowledge Retrieval Tool
  |
  +-- Input validation
  +-- Semantic retrieval
  +-- Similarity filtering
  +-- Output minimisation
  |
  v
LlamaIndex Vector Index
  |
  +-- TXT documents
  +-- PDF documents
  +-- PNG documents (local OCR)
```

Retrieved evidence is returned through the application to the LLM for response generation.

The architecture follows the principle that LLM-generated requests must be treated as untrusted input.

## Security Design Principles

The project is structured around four security principles at the LLM–application trust boundary.

| Principle | Current implementation |
|---|---|
| Input validation | JSON validation, argument structure, data types and query length restrictions |
| Output validation | Restricted tool response structure; semantic response validation remains under development |
| Data minimisation | Smaller document chunks, similarity filtering, metadata exclusion and restricted tool responses |
| Authorisation | Application-enforced tool allowlisting; user-specific RBAC is planned |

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

Deterministic tests use mocked components to evaluate application security controls without requiring external API requests.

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
│   ├── tool_definitions.py
│   └── tool_dispatcher.py
├── security/
│   └── __init__.py
├── tests/
│   ├── __init__.py
│   ├── test_agent.py
│   ├── test_agent_security.py
│   ├── test_knowledge_output.py
│   ├── test_knowledge_tool.py
│   ├── test_knowledge_validation.py
│   └── test_tool_dispatcher.py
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

## Development Roadmap

- [x] Multimodal knowledge base ingestion.
- [x] Local OCR and financial confidence validation.
- [x] Semantic retrieval and similarity filtering.
- [x] Custom agent orchestration.
- [x] Application-controlled tool dispatch.
- [x] Bounded iterative retrieval.
- [x] Deterministic security control testing.
- [ ] SQLite vehicle inventory and availability tool.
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