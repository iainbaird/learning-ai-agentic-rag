\# Secure Agentic RAG — Vehicle Leasing



\## Project Overview



A security-focused implementation of Agentic Retrieval-Augmented Generation (RAG) within a fictional vehicle leasing environment.



Inspired by Unit 3 of the Hugging Face Agents Course, this project investigates how AI agents can autonomously retrieve and combine information from multiple sources while maintaining application-level control over tool execution, data exposure and access permissions.



\*\*Project status:\*\* Active development.



\## Key Features



\- Multimodal RAG across TXT, PDF and PNG documents.

\- Local OCR with financial confidence validation.

\- Semantic retrieval and data minimisation.

\- Custom multi-tool agent orchestration.

\- Structured SQLite vehicle inventory.

\- Sequential current, upcoming and alternative vehicle searches.

\- Configurable, application-enforced customer eligibility.

\- Deterministic security testing and experimental evaluation.



\## System Architecture



```text

User <--> Agent Orchestration <--> OpenAI LLM

&#x20;                |

&#x20;         Untrusted tool request

&#x20;                |

========== Trust Boundary ==========

&#x20;                |

&#x20;         Application Dispatcher

&#x20;                |

&#x20;                +-- Knowledge Retrieval

&#x20;                |     +-- LlamaIndex

&#x20;                |     +-- TXT / PDF / PNG

&#x20;                |

&#x20;                +-- Inventory Retrieval

&#x20;                      +-- Sequential authorisation

&#x20;                      +-- Eligibility policy

&#x20;                      +-- Read-only SQLite

```



The LLM requests operations. The application validates, authorises and executes them.



\## Security Design



The system is structured around four security principles:



| Principle | Implementation |

|---|---|

| Input validation | Strict argument and parameter validation |

| Output validation | Restricted tool outputs and deterministic eligibility rejection |

| Data minimisation | Document chunking, similarity filtering and bounded retrieval |

| Authorisation | Tool allowlisting, sequential permissions and eligibility enforcement |



Security controls are enforced by application code rather than relying solely on prompt instructions.



\## Technology Stack



| Technology | Purpose |

|---|---|

| Python 3.12 | Application development |

| OpenAI GPT-4o-mini | Reasoning and tool selection |

| OpenAI text-embedding-3-small | Semantic embeddings |

| LlamaIndex | Knowledge retrieval |

| PyPDF | PDF extraction |

| Tesseract OCR and Pillow | Local image processing |

| SQLite | Structured vehicle inventory |

| JSON | Configurable eligibility policy |

| unittest.mock | Deterministic security testing |

| Git | Version control |



\## Experimental Highlights



| Experiment | Observed result |

|---|---|

| Document chunking | 54% reduction in average node size |

| Similarity filtering | 40% reduction in accepted nodes across six test queries |

| PDF extraction correction | 95.3% reduction in extracted PDF characters |

| OCR preprocessing | Financial extraction improved from 7/8 to 8/8 correct values |

| Iterative retrieval | Successful retrieval and combination of charges from multiple documents |

| Inventory dispatcher | 46 successful security checks |

| Agent regression | All four existing execution security checks passed |

| Deterministic eligibility rejection | 50% reduction in chat completion requests for the tested enquiry |



These results represent individual experiments and targeted security tests, not comprehensive security assurance or statistically representative performance benchmarks.



\## Documentation



\- \[System Architecture](docs/architecture.md) — Technical design, retrieval pipelines, inventory search and eligibility enforcement.

\- \[Security Design](docs/security.md) — Trust boundaries, threat-to-control mapping and known limitations.

\- \[Experimental Evaluation](docs/evaluation.md) — Experimental methodology, observed results and mitigation effectiveness.



\## Installation



Developed using Windows 11 and Python 3.12.



\### 1. Configure the Python environment



```powershell

python -m venv .venv

.\\.venv\\Scripts\\Activate.ps1

python -m pip install -r requirements.txt

```



\### 2. Install Tesseract OCR



```powershell

winget install --id tesseract-ocr.tesseract --exact --source winget

```



The configured executable path is:



`C:\\Program Files\\Tesseract-OCR\\tesseract.exe`



Update `rag/ocr\_reader.py` if installed elsewhere.



\### 3. Configure the OpenAI API



Create a `.env` file in the project root:



```text

OPENAI\_API\_KEY=your\_api\_key\_here

```



The `.env` file is excluded from version control. Live embedding and agent requests may incur API charges.



\### 4. Initialise the fictional inventory



On a fresh installation:



```powershell

python -m database.initialise\_db

python -m database.populate\_db

python -m database.verify\_db

```



The initial inventory contains 12 fictional vehicle records. Expected availability dates are generated relative to the population date and are not automatically refreshed.



\## Running the Project



| Operation | Command |

|---|---|

| Agent demonstration | `python -m tests.test\_agent` |

| Standalone retrieval | `python -m rag.retriever` |

| Standalone OCR | `python test\_ocr.py` |

| Agent security tests | `python -m tests.test\_agent\_security` |

| Inventory dispatcher tests | `python -m tests.test\_inventory\_dispatcher` |



Additional deterministic test modules are documented in the experimental evaluation.



\## Development Roadmap



\- \[x] Multimodal knowledge retrieval.

\- \[x] Local OCR and financial confidence validation.

\- \[x] Application-controlled agent orchestration.

\- \[x] SQLite inventory retrieval.

\- \[x] Policy-driven eligibility enforcement.

\- \[x] Sequential inventory authorisation.

\- \[x] Integrated inventory security experiments.

\- \[ ] Automotive web search.

\- \[ ] EV charging station finder API.

\- \[ ] Internal and external multi-tool integration.

\- \[ ] Structured policy and knowledge document synchronisation.

\- \[ ] Role-based access control.

\- \[ ] Langfuse observability and evaluation.

\- \[ ] Prompt injection and knowledge base poisoning experiments.

\- \[ ] Security mitigation and reassessment.

\- \[ ] Response integrity validation.



\## Acknowledgements



Inspired by the Hugging Face Agents Course, Unit 3: Agentic RAG.



The vehicle leasing scenario, custom orchestration, security controls and experimental evaluation extend the course material into a practical investigation of secure agentic AI systems.



\## Disclaimer



This is an educational and research-oriented prototype. All company policies, vehicle records and financial charges are fictional.



The system is not intended for production deployment or the processing of real customer information.

