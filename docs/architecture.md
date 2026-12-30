# System Architecture

## Architectural Overview

The system separates LLM reasoning from application-controlled tool execution. The LLM can request operations but cannot directly execute application functions.

```mermaid
flowchart TD
    U[User] <--> A[Agent orchestration]
    A <--> L[OpenAI LLM]
    A --> B{{Untrusted tool request / trust boundary}}
    B --> D[Application dispatcher]
    D --> K[Knowledge retrieval]
    D --> I[Inventory retrieval]
    D --> W[External web search]
    K --> R[LlamaIndex / similarity filtering]
    R --> F[TXT / PDF / PNG]
    I --> E[Sequential authorisation / eligibility]
    E --> P[JSON policy]
    E --> S[(Read-only SQLite / parameterised SQL)]
    W --> Q[Disclosure validation]
    Q --> T[Tavily API]
    T --> N[Response normalisation]
    N --> C[Source registry]
    C --> A
```

Retrieved evidence is returned through the application to the LLM for response generation. The retrieval tools do not directly call each other.

## Agent Orchestration

The custom orchestration layer uses the OpenAI API with GPT-4o-mini for reasoning, tool selection and response generation.

The application manages:

- Tool registration and dispatch.
- Conversation messages and retrieved evidence.
- Iterative information retrieval.
- Inventory search state.
- Customer eligibility attributes.
- Tool execution limits.
- Duplicate request detection.
- Deterministic eligibility rejection.
- External search retry permissions and per-enquiry source registry.

A maximum of three tool executions is permitted per enquiry, with one tool request per execution round.

## Multimodal Knowledge Retrieval

LlamaIndex provides document ingestion, indexing and semantic retrieval.

### Knowledge Base

The knowledge base contains seven fictional policy documents.

| Document | Format | Content |
|---|---|---|
| eligibility.txt | TXT | Customer eligibility requirements |
| leasing_terms.txt | TXT | Leasing conditions and mileage charges |
| maintenance.txt | TXT | Maintenance and breakdown policies |
| vehicle_returns.txt | TXT | End-of-lease requirements |
| insurance.pdf | PDF | Insurance and overseas travel |
| electric_vehicle.pdf | PDF | EV specifications and charging policies |
| vehicle_charges.png | PNG | Vehicle damage charge schedule |

### Document Processing

Documents are loaded from the designated data directory using explicitly permitted file formats.

PDF extraction uses PyPDF through an explicitly configured reader. Image documents are processed locally using Tesseract OCR and Pillow.

Image preprocessing uses two-times upscaling and page segmentation mode 6. A provisional financial confidence threshold of 85 is applied to detected currency values.

Documents failing the financial confidence check are rejected.

### Indexing and Retrieval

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

## Structured Vehicle Inventory

The SQLite database contains 12 fictional vehicle records: nine currently available and three unavailable.

The database initialisation and population scripts are version-controlled. The generated inventory database is excluded from Git.

No customer records are stored in the inventory database.

### Search Parameters

The inventory tools support:

- Manufacturer.
- Model.
- Fuel type.
- Vehicle category.
- Maximum monthly price in integer pence.

Manufacturer and model use trimmed, case-insensitive exact matching. Fuel type and vehicle category use predefined allowlists.

SQL conditions are constructed by application code using parameterised values rather than LLM-generated SQL.

### Sequential Inventory Retrieval

The inventory search follows the behaviour of a vehicle leasing adviser.

```text
Current availability
        |
        +-- Matches found --> Return results
        |
        +-- No matches
                |
        Upcoming availability
                |
                +-- Matches found --> Return results
                |
                +-- No matches
                        |
                Alternative availability
                        |
                Return results
```

The sequence terminates when matches are found, an execution error occurs or the customer is explicitly ineligible.

#### Current Availability

The current availability tool retrieves vehicles marked as available.

Results are ordered by monthly price and vehicle ID.

#### Upcoming Availability

The upcoming availability tool retrieves unavailable vehicles with valid expected availability dates within the next 60 days, including both date boundaries.

Results are ordered by expected availability date, monthly price and vehicle ID.

Expected availability dates are not guaranteed.

#### Alternative Availability

Alternative retrieval searches currently available vehicles while relaxing manufacturer and model preferences only.

Budget, fuel type, vehicle category and eligibility restrictions remain unchanged.

Alternative retrieval is permitted only when the original enquiry specifies a manufacturer or model and both preceding searches return no matches.

### Inventory Output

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

## Policy-Driven Eligibility

The application loads and validates a structured eligibility policy independently of the LLM.

Policy file: `policies/eligibility_policy.json`

Policy identifier: POL-001, version 1.0.

| Requirement | Current policy |
|---|---|
| Minimum age | 21 years |
| Minimum full licence duration | 12 months |
| Restricted age group | 21-24 inclusive |
| Restricted non-electric engine capacity | At most 1,600 cc |
| Restricted electric vehicle power | At most 150 kW |
| Age 25 and above | No age-related vehicle restriction |

### Enquiry Modes

General browsing omits age and licence duration.

Personalised searches require both attributes and enforce mandatory eligibility conditions alongside customer search preferences.

The application supplies customer attributes directly to the dispatcher. These attributes are not included in the LLM tool argument definitions.

### Search State

The initial inventory search establishes application-controlled state containing:

- Original vehicle search criteria.
- Customer age and licence duration.
- Initial search execution status.
- Upcoming search authorisation.
- Alternative search authorisation.

Subsequent searches reuse the stored criteria and customer attributes.

Only one initial inventory search is permitted per enquiry. Upcoming and alternative authorisations are consumed before their respective inventory functions execute.

### Eligibility Rejection

General customer ineligibility prevents inventory database access and subsequent inventory searches.

The application communicates explicit eligibility rejection directly to the customer without requesting another LLM-generated response.

Vehicle-specific restrictions do not prevent further searches, provided the original eligibility constraints remain enforced.

### Policy Separation

The knowledge retrieval tool explains company policy. The eligibility engine enforces the implemented structured policy.

The structured configuration can be updated without modifying the eligibility implementation.

Residency, identity verification and credit assessment are outside the current enforcement scope. Automatic synchronisation between structured policy and explanatory documents is not yet implemented.

## External Web Search

The `tools/web_search_tool.py` module integrates Tavily through a dedicated application-controlled tool. The LLM supplies only a search query; provider configuration and credentials remain under application control.

### Retrieval Pipeline

```mermaid
flowchart TD
    A[LLM search request] --> B[Dispatcher and query validation]
    B --> C{Potential sensitive data?}
    C -->|Yes| D[Reject / permit reformulation]
    C -->|No| E[Tavily API]
    E --> F[Normalise and validate results]
    F --> G[Source registry]
    G --> H[Source IDs, titles and snippets to LLM]
    H --> I[Generated response]
    I --> J[Resolve registered references]
```

### Provider Configuration

| Parameter | Configuration |
|---|---|
| SDK | tavily-python 0.8.5 |
| Search depth | basic |
| Maximum query length | 500 characters |
| Maximum results | 5 |
| Request timeout setting | 10 seconds |
| Generated answer | Disabled |
| Raw page content | Disabled |
| Maximum title length | 200 characters |
| Maximum URL length | 2,048 characters |
| Maximum snippet length | 1,500 characters |

The API key is loaded from the environment. The timeout is an SDK request setting, not a guaranteed end-to-end deadline.

### Query Validation and Disclosure

The application validates the query type, length and non-empty content. Regular expressions detect potential email addresses, telephone numbers and UK postcodes before transmission to Tavily. Rejected queries may be reformulated within the existing tool-call budget. These filters are not comprehensive DLP and do not prevent information already supplied to OpenAI from reaching that provider.

### Response Normalisation

Tavily results are projected into `title`, `href` and `body`. Relevance scores must be finite numeric values between zero and one; no minimum relevance threshold is imposed. Invalid individual results are discarded, malformed response structures are rejected, and accepted results are bounded by the configured limits. URLs must have HTTP or HTTPS schemes, a hostname and no embedded credentials. Structural validation does not establish website safety or factual accuracy.

### Source Registry

`security/source_registry.py` maintains a separate registry for each enquiry. The application assigns identifiers such as S1 and retains the corresponding URLs locally. The structured evidence supplied to the LLM contains the source identifier, title and snippet instead of the URL field. The application resolves references in the final response using the registered URLs and rejects unknown identifiers and directly generated HTTP, HTTPS or WWW links.

This mechanism controls reference resolution, not factual support or citation completeness. Retrieved text can itself contain URLs, and the current response checks are not a comprehensive hyperlink parser.

### Failure Handling and Diagnostics

Empty usable results permit reformulation. Recognised provider and network failures return a generic service failure and prevent further external searches within the enquiry. Malformed response structures propagate as errors. All tool attempts remain subject to the shared three-call budget.

Local INFO-level diagnostics record the request identifier, provider-reported response time, received and accepted result counts, and up to five valid provider relevance scores. Scores describe received results rather than necessarily accepted results. The metadata logger does not include query text, credentials, URLs or snippets; the wider agent console still prints retrieved tool results.

External evidence is treated as untrusted and must not override internal policy or inventory. This precedence is instructed through the agent prompt; comprehensive semantic enforcement and adversarial evaluation remain future work.

## Planned Architectural Extensions

- EV charging station finder API.
- Multi-tool integration across internal and external sources.
- Role-based access control.
- Langfuse observability.
- Prompt optimisation and evaluation.
- Structured policy and knowledge document synchronisation.
- Response integrity validation.

## Related Documentation

- [Security design and limitations](security.md)
- [Experimental evaluation](evaluation.md)
- [Project overview](../README.md)

