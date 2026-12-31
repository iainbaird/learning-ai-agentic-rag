# Security Design

## Security Objectives

The project investigates security at the trust boundary between an LLM and an application-controlled agentic AI system.

LLM-generated requests are treated as untrusted input. The LLM may select and request tools, but the application determines whether their execution is permitted.

Prompt-based instructions supplement application controls but are not considered reliable security enforcement mechanisms.

## Core Security Principles

| Principle | Implementation |
|---|---|
| Input validation | JSON structure, argument names, data types, permitted values and input length restrictions |
| Output validation | Restricted tool response structures, inventory field projection and deterministic eligibility rejection |
| Data minimisation | Document chunking, similarity filtering, metadata exclusion and bounded retrieval |
| Authorisation | Tool allowlisting, sequential execution permissions and deterministic eligibility enforcement |

Semantic validation of general LLM-generated responses remains outstanding.

## Threats and Security Controls

| Threat | Implemented control |
|---|---|
| Unauthorised tool execution | Application-controlled tool allowlist |
| Malformed tool requests | JSON and argument validation |
| Unexpected tool parameters | Explicit parameter validation |
| Excessive knowledge queries | Maximum query length |
| Unbounded agent execution | Maximum of five tool executions |
| Repeated tool requests | Exact duplicate request detection |
| Excessive data retrieval | Chunking, similarity filtering and result limits |
| Internal path disclosure | Absolute path metadata exclusion |
| Incorrect PDF extraction | Explicit PDF parser configuration |
| Low-confidence financial OCR | Image preprocessing and confidence-based rejection |
| SQL injection | Parameterised SQL and controlled query construction |
| Inventory modification | Read-only SQLite connections |
| Unauthorised inventory fields | Explicit SQL field projection |
| Eligibility bypass | Mandatory application-enforced policy conditions |
| Policy loading failure | Fail-closed personalised retrieval |
| Premature fallback searches | Sequential application authorisation |
| Search criteria manipulation | Stored original search criteria |
| Repeated fallback execution | Single-use authorisation |
| Search state reset | One initial inventory search per enquiry |
| Customer attribute manipulation | Application-controlled eligibility attributes |
| Eligibility rejection misinterpretation | Deterministic application response |
| External disclosure of detected identifiers | Query inspection before provider invocation |
| Excessive external retrieval | Fixed provider configuration and bounded normalised output |
| Fabricated source links | Per-enquiry source registry and reference checks |
| Repeated provider failure | Application-controlled retry permissions |
| Unauthorised EV search parameters | Exact postcode-only argument validation and fixed endpoints |
| Unnecessary location disclosure | Tool-specific disclosure and coordinate-only geocoding projection |
| Omission of charging reliability warning | Application-enforced disclaimer after successful retrieval |
| Stale charging data | Provider attribution, verification metadata and mandatory warning; residual accuracy risk |

These controls address specific tested behaviours and do not establish comprehensive system security.

## Knowledge Retrieval Security

### Document Ingestion

Document ingestion is restricted to the designated data directory and explicitly permitted file formats.

PDF extraction uses a configured parser rather than relying on generic file ingestion.

Image extraction is performed locally using Tesseract OCR. Detected financial values below the configured confidence threshold cause document rejection.

Successful parsing and high OCR confidence do not establish document authenticity or integrity.

### Data Minimisation

Document chunking reduces the amount of information retrieved for individual queries.

Semantic similarity filtering rejects low-relevance retrieval candidates before they are forwarded to the LLM.

Absolute file paths are excluded from embedding and LLM metadata.

The knowledge tool exposes source filenames and retrieved text rather than complete internal document objects.

Semantic similarity does not establish answerability, data integrity or authorisation.

### External Data Exposure

Local PDF and OCR processing reduces the need to transmit original documents to external services.

However, extracted knowledge base content is transmitted to the external embedding service during index construction.

Accepted retrieval results are subsequently transmitted to the LLM for response generation.

Only fictional, non-sensitive information is used within the current prototype.

## Inventory Security

### Controlled Database Access

The LLM cannot generate or execute arbitrary SQL.

Application code constructs query conditions using predefined operations and parameterised values.

Search parameters are validated before database access.

The database connection is opened in read-only mode. Queries explicitly select permitted vehicle fields and enforce result limits.

The inventory database contains no customer records.

Read-only SQLite access is a connection-level control and does not prevent other processes from modifying the database.

### Eligibility Enforcement

Eligibility decisions are made by application code using a validated structured policy.

Mandatory eligibility conditions take precedence over customer vehicle preferences and budget constraints.

The application supplies age and licence duration independently of LLM-generated tool arguments.

Personalised retrieval fails closed when customer attributes or policy configuration are invalid.

General customer ineligibility prevents inventory database access.

The implemented policy covers age, licence duration and age-related vehicle restrictions. It does not establish complete customer eligibility.

### Sequential Authorisation

The application controls the permitted inventory search sequence:

1. Current availability.

2. Upcoming availability.

3. Alternative availability.

Upcoming retrieval requires a completed current search with no matches.

Alternative retrieval requires completed current and upcoming searches with no matches, together with an original manufacturer or model preference.

Explicit customer ineligibility, execution failure or matching results prevent progression to subsequent search stages.

Upcoming and alternative authorisations are consumed before their respective functions execute.

### Search State Integrity

Original search criteria and customer eligibility attributes are retained within application-controlled enquiry state.

Upcoming and alternative tools accept no search arguments from the LLM.

Alternative retrieval relaxes manufacturer and model preferences only.

Budget, fuel type, vehicle category and eligibility restrictions remain enforced.

Repeated initial inventory searches are rejected within the same enquiry, preventing the LLM from resetting search state and replacing the original constraints.

The application reuses the original customer attributes during subsequent searches, even when different or incomplete attributes are supplied to the dispatcher.

### Deterministic Eligibility Rejection

An explicit eligibility rejection is communicated directly by the application.

The agent execution loop terminates without requesting an additional LLM-generated response.

This prevents the LLM from misinterpreting customer ineligibility as vehicle unavailability or suggesting unauthorised subsequent searches.

## Agent Execution Security

The application enforces:

- Explicit tool allowlisting.

- JSON argument validation.

- Rejection of unexpected tool parameters.

- Maximum knowledge query length of 1,000 characters.

- Maximum of five tool executions per enquiry.

- One tool request per execution round.

- Exact duplicate tool request detection.

- Removal of tool access when the execution limit is reached.

- Early termination when the LLM returns a final response.

- Fail-closed rejection of unauthorised tool requests.

- Immediate termination following explicit eligibility rejection.

These controls operate independently of prompt instructions.

### Execution budget reassessment (31 December 2026)

The global limit was increased from three to five following a legitimate compound enquiry that consumed all three original executions on sequential inventory retrieval. Repeating the enquiry with five permitted executions allowed maintenance and charging retrieval to complete. The revised limit is provisional, not an established optimum.

The maximum tool budget increased by 66.7%, and the maximum orchestration chat completion count increased from four to six (50%). This increases potential external API consumption, latency, retrieved evidence exposure and opportunities for malicious or unnecessary requests. A tool execution is not equivalent to one API request: charging retrieval uses two external services, and knowledge retrieval can require embeddings. The limit is not a monetary, token or elapsed-time cap.

Existing allowlisting, argument validation, sequential inventory authorisation, exact duplicate detection and independent service-failure permissions remain unchanged. Distinct requests may still exhaust the budget. The application removes tools from the final completion request at the limit, but the LLM may misleadingly promise further retrieval or omit unmet requirements.

All 14 targeted regression checks passed after correcting two tests that assumed the old limit. A subsequent full script regression run had no reported failures; its complete output was not inspected. Dynamic limit tests verify enforcement of the configured value, not independent approval of that value. Further adversarial testing and Langfuse evaluation are planned. See the outstanding issues register in [Experimental Evaluation](evaluation.md).

## External Web Search Security

### External trust boundary and disclosure

Tavily replaces DDGS as the external search provider. The application validates the query before constructing the provider client. Queries must be non-empty strings of at most 500 characters. Targeted regular expressions reject potential email addresses, telephone numbers and UK postcodes. Rejected requests return a generic reason; reformulation is permitted within the global five-call budget and is independently validated.

The search tool is intended for automotive information but does not enforce a topic allowlist in this prototype. Production use requires an acceptable-use policy and corresponding enforcement. The disclosure filters are not comprehensive DLP: names, addresses, obfuscated identifiers and contextual secrets may evade detection. The original enquiry and tool arguments may already have been transmitted to OpenAI. The controls specifically restrict disclosure to the search provider. The implemented EV charging tool legitimately requires a postcode; disclosure policy is tool-specific.

### Provider configuration and output validation

The application fixes basic search depth, five results, a ten-second SDK timeout, and disables generated answers and raw content. The LLM cannot override these settings. The API key is obtained from the environment, not tool arguments. The timeout is not a guaranteed end-to-end deadline.

Provider responses must contain a results list. Invalid individual records are discarded. Relevance scores must be finite numeric values between zero and one; no fixed relevance threshold is applied. The normalised output contains only title, href and body. Titles are bounded to 200 characters, URLs to 2,048 characters and snippets to 1,500 characters. URLs must use HTTP(S), contain a hostname and no embedded credentials or whitespace. These checks do not establish URL safety or source credibility.

### Source attribution and untrusted content

A per-enquiry source registry retains URLs and assigns identifiers such as S1. Structured URL fields are removed from the evidence forwarded to the LLM. The application resolves recognised references into original URLs and rejects unknown identifiers and detected direct URLs. Titles and snippets may still contain URLs. The URL detection and Markdown handling are not comprehensive; citation coverage, factual support and independent corroboration are not enforced.

Prompt instructions treat retrieved content as evidence rather than commands and give internal policy precedence. These instructions do not establish resistance to indirect prompt injection.

### Failure handling and logging

Empty usable results permit reformulation. Recognised provider, authentication, quota and connection failures produce a generic service-failure response and disable further external searches for that enquiry. Malformed response structures fail closed. Rejected requests and retries consume the existing execution budget.

Operational metadata logging records a format-checked request identifier, provider-reported response time, received and accepted counts, and up to five valid relevance scores. Scores describe received records, not necessarily accepted records. The metadata entry omits queries, credentials, URLs and snippets. The agent redacts external search arguments, but its wider diagnostic output still includes retrieved evidence. No persistent audit store or comprehensive log sanitisation is implemented.

## External Structured Retrieval Security — EV Charging

### Trust boundary and location disclosure

The EV tool accepts only a postcode. Unlike Tavily, postcode disclosure is necessary for its stated purpose. The dispatcher rejects unexpected arguments, including attempted changes to radius, result limits, endpoints or credentials. The postcode is restricted to ASCII letters, digits and spaces, a maximum input length of 16 characters and a normalised UK postcode pattern. The format check is not proof of existence or customer provenance. The geocoder response must match the requested postcode and identify a supported UK country.

Postcodes.io receives the postcode; Open Charge Map receives coordinates rather than the original postcode. This is data minimisation, not anonymisation. The original enquiry and tool arguments may already have been transmitted to OpenAI. The prompt requires an explicitly supplied postcode, but the application does not independently verify its origin.

### External request and response controls

Fixed HTTPS endpoints, disabled redirects, ten-second per-request timeout settings and environment-based credentials restrict the external interface. The LLM cannot set these parameters. The application checks response structures, coordinate types and bounds, station identifiers, bounded names and addresses, postcode format, distance and distance unit. It projects only necessary station fields, maps connector and status IDs locally, removes duplicate connector specifications and station IDs, sorts by reported distance and caps output at five stations and ten connector specifications per station.

The application trusts the provider's reported distances rather than recalculating them. Structural checks do not establish geographical accuracy. Unknown or invalid optional values are represented as unknown or null where applicable. Free-text comments and tariffs are excluded, but names and addresses remain untrusted text. Raw HTTP response size is not explicitly bounded. Verification timestamps are parsed but not subject to a freshness threshold or strict timezone/future-date checks.

### Failure handling and logging

Invalid postcode input is rejected before retrieval. Lookup failures and malformed provider responses are grouped with service failures, including syntactically valid postcodes that cannot be resolved. A service failure disables further EV retrieval within the enquiry independently of Tavily permissions. Rejected requests and retries share the global five-call budget. A prohibited retry raises an exception rather than returning a customer-friendly response.

The agent redacts EV tool arguments in console output. Returned station addresses remain visible and may indirectly reveal approximate customer location. No comprehensive log sanitisation or persistent audit mechanism is implemented.

### Provider reliability and mandatory disclaimer

Live evaluation identified stale verification dates, questionable address/postcode consistency and potentially inaccurate charging point counts. These values originated in the retrieved evidence. All provider-reported statuses are retained because old operational and non-operational labels may no longer reflect reality. No claim of live availability is made by the tool.

For this educational prototype, Open Charge Map is retained with explicit source attribution and a mandatory warning:

> Charging station information is provided by Open Charge Map and may be incomplete, outdated or inaccurate. Operational status, charging specifications and availability are not guaranteed. Please confirm current availability, compatibility and access restrictions with the charging network operator before travelling.

The application appends this text after source reference resolution whenever successful EV retrieval has occurred, including empty results. The state persists for the enquiry and applies to all three normal return paths. It is not dependent on the LLM reproducing the warning. Unhandled exceptions can still prevent response delivery.

The prompt also requests reported-status labels and verification flags. Live testing showed incomplete compliance. The disclaimer does not correct misleading claims, verify source accuracy or eliminate reliance risk. Production deployment would require supplier assessment, freshness requirements and stronger response integrity controls.

## Known Limitations

### Identity and Authorisation

- Customer eligibility attributes are self-reported and not independently verified.

- Residency, identity and credit assessment are outside the implemented eligibility scope.

- User-specific role-based and record-level access controls remain outstanding.

- Initial search criteria extracted by the LLM are not independently validated against the original customer enquiry. A four-category experiment demonstrated incorrect propagation of a model preference from a separate range question into inventory filtering.

### Data Integrity and Exposure

- Cloud-based embedding generation transmits extracted knowledge base content to an external service.

- Similarity thresholds require broader independent evaluation.

- Retrieved chunks may contain irrelevant or unnecessary information.

- OCR confidence does not guarantee financial data integrity.

- High-confidence OCR errors and undetected currency symbols remain possible.

- Policy configuration validation does not establish authenticity or prevent unauthorised modification.

- Structured eligibility policy and explanatory documents are not automatically synchronised.

- SQLite read-only connections do not provide operating-system isolation.

- Inventory validation limits and targeted injection tests require broader evaluation.

### Agent Behaviour and Response Integrity

- Exact duplicate detection does not identify semantically equivalent searches.

- General LLM-generated responses may omit policy conditions or introduce unsupported information.

- Filtered inventory results do not explain individual vehicle exclusions.

- The five-tool execution limit may still restrict complex compound enquiries; distinct requests can exhaust the shared budget.

- Multiple distinct inventory searches require separate enquiries.

- Budget flexibility requires a new enquiry rather than autonomous relaxation.

- Prompt injection and knowledge base poisoning require further adversarial testing.

### Operational Security

- Vector indexes are rebuilt during each agent demonstration, including inventory-only enquiries.

- Diagnostic output includes retrieved evidence and requires appropriate production logging controls.

- Controlled exception handling and security event monitoring remain under development.

- Dependency auditing and clean-environment reproducibility require further evaluation.

## Planned Security Evaluation

Future development will investigate:

- Direct and indirect prompt injection.

- Invisible or concealed PDF content.

- Malicious image text.

- Knowledge base poisoning.

- Conflicting policy information.

- External information source trust.

- Unauthorised data disclosure.

- Role-based tool access.

- Security event monitoring and observability.

- Response integrity validation.

- Mitigation effectiveness and associated performance costs.

## Security Position

The project is an educational and research-oriented prototype.

Successful deterministic tests and live experiments establish the observed behaviour of individual controls under tested conditions. They do not establish that the overall system is secure against all adversarial inputs or suitable for production deployment.

## Related Documentation

- [System architecture](architecture.md)

- [Experimental evaluation](evaluation.md)

- [Project overview](../README.md)
