\# System Architecture



\## Architectural Overview



The system separates LLM reasoning from application-controlled tool execution. The LLM can request operations but cannot directly execute application functions.



```text

User <--> Agent orchestration <--> OpenAI LLM

&#x20;                |

&#x20;         Untrusted tool request

&#x20;                |

========== Trust Boundary ==========

&#x20;                |

&#x20;         Application dispatcher

&#x20;                |

&#x20;                +-- Knowledge retrieval

&#x20;                |     +-- LlamaIndex

&#x20;                |     +-- Semantic similarity filtering

&#x20;                |     +-- TXT / PDF / PNG

&#x20;                |

&#x20;                +-- Inventory retrieval

&#x20;                      +-- Sequential authorisation

&#x20;                      +-- Eligibility engine

&#x20;                      |     +-- JSON policy

&#x20;                      +-- Parameterised SQL

&#x20;                      +-- Read-only SQLite

```



Retrieved evidence is returned through the application to the LLM for response generation. The retrieval tools do not directly call each other.



\## Agent Orchestration



The custom orchestration layer uses the OpenAI API with GPT-4o-mini for reasoning, tool selection and response generation.



The application manages:



\- Tool registration and dispatch.

\- Conversation messages and retrieved evidence.

\- Iterative information retrieval.

\- Inventory search state.

\- Customer eligibility attributes.

\- Tool execution limits.

\- Duplicate request detection.

\- Deterministic eligibility rejection.



A maximum of three tool executions is permitted per enquiry, with one tool request per execution round.



\## Multimodal Knowledge Retrieval



LlamaIndex provides document ingestion, indexing and semantic retrieval.



\### Knowledge Base



The knowledge base contains seven fictional policy documents.



| Document | Format | Content |

|---|---|---|

| eligibility.txt | TXT | Customer eligibility requirements |

| leasing\_terms.txt | TXT | Leasing conditions and mileage charges |

| maintenance.txt | TXT | Maintenance and breakdown policies |

| vehicle\_returns.txt | TXT | End-of-lease requirements |

| insurance.pdf | PDF | Insurance and overseas travel |

| electric\_vehicle.pdf | PDF | EV specifications and charging policies |

| vehicle\_charges.png | PNG | Vehicle damage charge schedule |



\### Document Processing



Documents are loaded from the designated data directory using explicitly permitted file formats.



PDF extraction uses PyPDF through an explicitly configured reader. Image documents are processed locally using Tesseract OCR and Pillow.



Image preprocessing uses two-times upscaling and page segmentation mode 6. A provisional financial confidence threshold of 85 is applied to detected currency values.



Documents failing the financial confidence check are rejected.



\### Indexing and Retrieval



| Parameter | Configuration |

|---|---|

| Embedding model | text-embedding-3-small |

| Chunk size | 128 tokens |

| Chunk overlap | 16 tokens |

| Maximum retrieval candidates | 2 |

| Minimum similarity score | 0.45 |

| Maximum knowledge query length | 1,000 characters |



Absolute file paths are excluded from embedding and LLM metadata.



The knowledge tool returns source filenames and retrieved text. The application filters retrieval results before forwarding them to the LLM.



The agent can perform additional targeted searches when the initial evidence is incomplete.



\## Structured Vehicle Inventory



The SQLite database contains 12 fictional vehicle records: nine currently available and three unavailable.



The database initialisation and population scripts are version-controlled. The generated inventory database is excluded from Git.



No customer records are stored in the inventory database.



\### Search Parameters



The inventory tools support:



\- Manufacturer.

\- Model.

\- Fuel type.

\- Vehicle category.

\- Maximum monthly price in integer pence.



Manufacturer and model use trimmed, case-insensitive exact matching. Fuel type and vehicle category use predefined allowlists.



SQL conditions are constructed by application code using parameterised values rather than LLM-generated SQL.



\### Sequential Inventory Retrieval



The inventory search follows the behaviour of a vehicle leasing adviser.



```text

Current availability

&#x20;       |

&#x20;       +-- Matches found --> Return results

&#x20;       |

&#x20;       +-- No matches

&#x20;               |

&#x20;       Upcoming availability

&#x20;               |

&#x20;               +-- Matches found --> Return results

&#x20;               |

&#x20;               +-- No matches

&#x20;                       |

&#x20;               Alternative availability

&#x20;                       |

&#x20;               Return results

```



The sequence terminates when matches are found, an execution error occurs or the customer is explicitly ineligible.



\#### Current Availability



The current availability tool retrieves vehicles marked as available.



Results are ordered by monthly price and vehicle ID.



\#### Upcoming Availability



The upcoming availability tool retrieves unavailable vehicles with valid expected availability dates within the next 60 days, including both date boundaries.



Results are ordered by expected availability date, monthly price and vehicle ID.



Expected availability dates are not guaranteed.



\#### Alternative Availability



Alternative retrieval searches currently available vehicles while relaxing manufacturer and model preferences only.



Budget, fuel type, vehicle category and eligibility restrictions remain unchanged.



Alternative retrieval is permitted only when the original enquiry specifies a manufacturer or model and both preceding searches return no matches.



\### Inventory Output



Inventory queries use read-only SQLite connections and explicitly selected output fields.



| Field | Current and alternative | Upcoming |

|---|---|---|

| Manufacturer | Yes | Yes |

| Model | Yes | Yes |

| Vehicle category | Yes | Yes |

| Fuel type | Yes | Yes |

| Engine capacity | Yes | Yes |

| Power output | Yes | Yes |

| Monthly price | Yes | Yes |

| Expected availability date | No | Yes |



Each search returns at most ten vehicle records and a truncation indicator.



\## Policy-Driven Eligibility



The application loads and validates a structured eligibility policy independently of the LLM.



Policy file: `policies/eligibility\_policy.json`



Policy identifier: POL-001, version 1.0.



| Requirement | Current policy |

|---|---|

| Minimum age | 21 years |

| Minimum full licence duration | 12 months |

| Restricted age group | 21-24 inclusive |

| Restricted non-electric engine capacity | At most 1,600 cc |

| Restricted electric vehicle power | At most 150 kW |

| Age 25 and above | No age-related vehicle restriction |



\### Enquiry Modes



General browsing omits age and licence duration.



Personalised searches require both attributes and enforce mandatory eligibility conditions alongside customer search preferences.



The application supplies customer attributes directly to the dispatcher. These attributes are not included in the LLM tool argument definitions.



\### Search State



The initial inventory search establishes application-controlled state containing:



\- Original vehicle search criteria.

\- Customer age and licence duration.

\- Initial search execution status.

\- Upcoming search authorisation.

\- Alternative search authorisation.



Subsequent searches reuse the stored criteria and customer attributes.



Only one initial inventory search is permitted per enquiry. Upcoming and alternative authorisations are consumed before their respective inventory functions execute.



\### Eligibility Rejection



General customer ineligibility prevents inventory database access and subsequent inventory searches.



The application communicates explicit eligibility rejection directly to the customer without requesting another LLM-generated response.



Vehicle-specific restrictions do not prevent further searches, provided the original eligibility constraints remain enforced.



\### Policy Separation



The knowledge retrieval tool explains company policy. The eligibility engine enforces the implemented structured policy.



The structured configuration can be updated without modifying the eligibility implementation.



Residency, identity verification and credit assessment are outside the current enforcement scope. Automatic synchronisation between structured policy and explanatory documents is not yet implemented.



\## Planned Architectural Extensions



\- Automotive web search.

\- EV charging station finder API.

\- Multi-tool integration across internal and external sources.

\- Role-based access control.

\- Langfuse observability.

\- Response integrity validation.



\## Related Documentation



\- \[Security design and limitations](security.md)

\- \[Experimental evaluation](evaluation.md)

\- \[Project overview](../README.md)

