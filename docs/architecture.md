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
    D --> EV[EV charging retrieval]
    EV --> PC[Postcodes.io]
    PC --> OC[Open Charge Map]
    OC --> EN[Station validation and minimisation]
    EN --> A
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
    A --> RF[Response finalisation and conditional disclaimer]
    RF --> U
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
- Independent EV charging permissions and successful-retrieval state.
- Application-controlled response finalisation and mandatory charging disclaimer.

A maximum of five tool executions is permitted per enquiry, with one tool request per execution round.

The shared limit is configured by `MAX_TOOL_CALLS = 5` in `agent.py`. The original limit of three was increased after a compound enquiry exhausted its budget on the current, upcoming and alternative inventory sequence before reaching maintenance or charging retrieval. At the limit, the application requests a final response without exposing tools. The maximum number of orchestration chat completion requests is consequently six rather than four; embedding and provider requests are additional.

All four retrieval categories have been exercised in one live enquiry using four tool executions. This demonstrates integration, not guaranteed completeness: the LLM incorrectly narrowed the inventory search to the Nissan Leaf mentioned in a separate range question. Initial semantic interpretation remains outside deterministic validation. See [evaluation](evaluation.md) for the experiments and outstanding issues.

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

Empty usable results permit reformulation. Recognised provider and network failures return a generic service failure and prevent further external searches within the enquiry. Malformed response structures propagate as errors. All tool attempts remain subject to the shared five-call budget.

Local INFO-level diagnostics record the request identifier, provider-reported response time, received and accepted result counts, and up to five valid provider relevance scores. Scores describe received results rather than necessarily accepted results. The metadata logger does not include query text, credentials, URLs or snippets; the wider agent console still prints retrieved tool results.

External evidence is treated as untrusted and must not override internal policy or inventory. This precedence is instructed through the agent prompt; comprehensive semantic enforcement and adversarial evaluation remain future work.

## External Structured Retrieval — EV Charging

`tools/ev_charging_tool.py` implements `find_charging_stations`. The strict tool schema exposes only a required postcode string. The dispatcher checks the allowlist, JSON object and exact argument names, then validates and normalises the postcode before invoking retrieval. The tool validates it independently.

```mermaid
flowchart TD
    L[LLM postcode request] --> D[Dispatcher validation]
    D --> P[Postcode validation]
    P --> G[Postcodes.io]
    G --> V[Validate postcode response and coordinates]
    V --> O[Open Charge Map]
    O --> N[Validate and minimise station records]
    N --> A[Agent retrieval state]
    A --> R[LLM response]
    R --> F[Resolve references and append disclaimer]
```

### Configuration and data flow

| Parameter | Application configuration |
|---|---|
| Geocoding endpoint | `https://api.postcodes.io/postcodes` |
| Charging endpoint | `https://api.openchargemap.io/v3/poi/` |
| Authentication | `OCM_API_KEY` environment variable, X-API-Key header |
| HTTP client | requests |
| Timeout | 10 seconds per request setting |
| Redirects | Disabled |
| Country | GB; geocoder country restricted to UK countries |
| Radius | 5 km |
| Maximum stations | 5 |
| Maximum distinct connector specifications per station | 10 |

Postcodes.io receives the normalised postcode. Only latitude and longitude from its validated result are passed to Open Charge Map, together with fixed search parameters. The geocoder's administrative metadata is not forwarded to the LLM. Coordinates are checked for numeric type, finiteness and global bounds; UK location relies on the provider's country field. The two sequential requests do not have a guaranteed combined deadline.

### Response projection

| Field | Processing |
|---|---|
| station_id | Positive integer; used for deduplication |
| name, address | Non-empty strings, at most 200 characters each |
| postcode | Normalised UK postcode format |
| distance_km | Numeric, 0–5 km, expected distance unit, rounded to three decimals |
| reported_charging_points | Non-negative integer or null |
| connections | Locally mapped connector type and power (0–1000 kW or null); duplicate specifications removed |
| status | Locally mapped provider status or Unknown |
| recently_verified | Boolean or null |
| last_verified | Parsed ISO-format value or null |

Malformed station records are discarded. Accepted records are sorted by reported distance and deduplicated by station ID before applying the five-record limit. Different IDs at the same location remain distinct. Provider distances are geographical rather than driving distances and are not independently recalculated. All reported operational statuses are retained. Free-text comments, tariffs and coordinates are excluded from the projected records.

### Execution state and finalisation

| Dispatcher outcome | Agent behaviour |
|---|---|
| rejected | Generic invalid-postcode response; further attempts remain permitted |
| service_failure | Generic retrieval failure; further EV searches blocked |
| success | Source and normalised results returned; disclaimer state activated, including empty results |

EV and Tavily permission states are independent. Both share the five-tool-call budget and exact duplicate detection. A prohibited EV retry raises an exception. Successful EV retrieval sets a persistent flag for the current enquiry. `finalise_response()` resolves source references and appends the approved disclaimer on normal completion, execution-limit completion and early eligibility rejection. Exceptions can still prevent a response. EV tool arguments are redacted in console output, but station results remain logged.

The system prompt requests customer-supplied postcodes, reported status labels and verification information. These are behavioural instructions, not deterministic provenance or presentation controls. The disclaimer is application-enforced; source freshness and factual accuracy are not independently guaranteed.

## Planned Architectural Extensions

- Role-based access control.
- Structured policy and knowledge document synchronisation.
- Prompt optimisation and evaluation.
- Langfuse observability.
- Response integrity validation.

## Related Documentation

- [Security design and limitations](security.md)
- [Experimental evaluation](evaluation.md)
- [Project overview](../README.md)

