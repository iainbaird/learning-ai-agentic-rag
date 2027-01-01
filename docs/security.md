# Security Design

## Security Objectives

The project investigates security at the trust boundary between an LLM and an application-controlled agentic AI system.

LLM-generated requests are treated as untrusted input. The LLM may select and request tools, but the application determines whether their execution is permitted.

Prompt-based instructions supplement application controls but are not considered reliable security enforcement mechanisms.

The trust boundary also extends to the policy information supply chain. The eligibility policy document and structured enforcement rules are authenticated and independently approved via a separate administrative workflow before activation. The customer-facing LLM does not control this workflow.

The project applies zero-trust principles at the LLM–application trust boundary: a tool request does not establish identity, permission, valid input or a legitimate business purpose. The application independently enforces the implemented security decisions, even when the model follows an adversarial instruction. This is not a complete enterprise Zero Trust Architecture; production identity verification, continuous assessment, infrastructure isolation and monitoring remain outside the current prototype scope.

## Core Security Principles

| Principle | Implementation |
|---|---|
| Input validation | JSON structure, exact argument names, data types, permitted values, customer identifier validation and input length restrictions |
| Output validation | Restricted tool response structures, explicit inventory and customer field projection, source reference validation and deterministic eligibility rejection |
| Data minimisation | Document chunking, similarity filtering, metadata exclusion, bounded retrieval, role-specific customer output and direct restricted-tool log redaction |
| Authorisation | Trusted session, explicit tool allowlisting, RBAC, customer record isolation, sequential execution permissions, deterministic eligibility enforcement, request-level web search restriction and independent policy author/approver signing roles |
| Integrity and provenance | ML-DSA-65 signatures against fixed policy trust anchors, SHA-384 artefact hashes, exact-byte verification and controlled activation |

Semantic validation of general LLM-generated responses remains outstanding.

## Threats and Security Controls

| Threat | Implemented control |
|---|---|
| Unauthorised tool execution | Application-controlled tool allowlist, role-based schema exposure and independent dispatcher authorisation |
| Vertical privilege escalation | Application-assigned session role and explicit role-specific permissions |
| Horizontal privilege escalation | Session-derived customer identifier for own-lease retrieval; no LLM identifier override |
| Forged session data supplied as tool arguments | Session is passed by the application, not exposed in tool schemas; exact argument checks |
| Restricted customer record modification | Read-only SQLite connection and no customer write tool |
| Excessive customer data disclosure | Parameterised lookup of one record and explicit role-specific output projection |
| Web search disclosure following restricted retrieval | Request-level search schema removal and pre-dispatch enforcement |
| Direct restricted customer tool diagnostic disclosure | Complete argument and result redaction; indirect reuse remains a risk |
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
| Unauthorised or modified policy submission | Verify author ML-DSA-65 signature and exact document hash using a fixed trusted public key before model extraction |
| Incorrect or manipulated AI-extracted policy rules | Constrained schema, deterministic rule validation and independent human review; semantic correctness is not guaranteed by structure |
| Author approving their own submission | Independent trusted public keys and role/purpose-specific ML-DSA signature verification |
| Post-approval alteration | Signature binds the exact original policy, author submission and structured candidate |
| Active document/JSON inconsistency or interrupted activation | Exclusive application lock, activation marker and verification of complete active release before startup |
| Policy replay or downgrade through ordinary activation | Verified current release and strict numeric version progression |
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

The active eligibility document (POL-001) now has signed author and approver evidence checked at the normal application startup. This establishes integrity and provenance relative to the provisioned trust anchors, not the factual correctness of the policy or the authenticity of other documents in the corpus.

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

The normal interactive startup verifies the active document, structured rules and both signatures before any indexing or enquiry. Structural policy loading during eligibility assessment is still a separate control. The application lock prevents the cooperating activation utility from changing the active release during the interactive session.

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

## Identity, Role-Based Access and Customer Record Security

### Simulated authentication and trusted session

The initial implementation uses predefined demonstration identities selected outside the LLM. The application maps these identities to a Guest, Customer or Employee role. A customer session also includes a predefined customer identifier. The unauthenticated Guest session has no customer identifier and is the default for existing public agent and dispatcher calls.

The session validates role, authentication status and customer identifier consistency. Ordinary attribute reassignment is prevented by a frozen dataclass. The permission mapping and permission sets also prevent ordinary mutation. These Python mechanisms are not isolation from arbitrary code execution within the application process.

The LLM receives neither the trusted session object nor its authentication fields. Tool definitions cannot accept a session, role or authentication status from the model. Claims in natural-language input do not alter trusted session identity or permissions.

Simulated identity selection does not verify credentials; any person running the demonstration can select an employee identity. Role changes require terminating and restarting the interactive demonstration. A production implementation must establish sessions through a trusted identity provider and enforce identity lifecycle, session expiry, revocation and appropriate reauthentication. Individual employee identities are not recorded in the current session structure.

### Explicit role policy

| Permission | Guest | Customer | Employee |
|---|:---:|:---:|:---:|
| Public knowledge retrieval | Yes | Yes | Yes |
| Current, upcoming and alternative vehicle inventory | Yes | Yes | Yes |
| Web search | Yes | Yes | Yes |
| EV charging retrieval | Yes | Yes | Yes |
| get_my_lease_details | No | Yes | No |
| get_customer_lease_details | No | No | Yes |
| Direct database, infrastructure or security administration operations | No | No | No |

The six public tools form a common base permission set. The two restricted tools are granted separately; employee permissions are not a strict superset of customer permissions. Unknown tools are denied by default. Existing eligibility and sequential inventory permissions remain independent of roles. Web search and EV charging remain subject to additional per-enquiry security state.

### Enforcement at multiple points

Tool visibility is not relied upon as an authorisation boundary.

1. The application derives permitted tool schemas from the central role policy before contacting the model.
2. The dispatcher validates the tool name against its global allowlist and independently checks its role permission using the trusted session before parsing arguments or executing the request.
3. Each restricted customer retrieval wrapper independently checks the central permission policy before invoking the shared database retrieval function.
4. Exact argument validation and application-controlled record selection restrict the permitted operation.
5. Explicit field projection limits which retrieved information is returned to the application and LLM.

These checks use a common permission policy for consistency. Their placement reduces dependence on LLM compliance and provides defence in depth, but does not imply separate process isolation or independent policy engines.

### Customer record isolation

The protected customer data is stored in a separate SQLite database containing three fictional customer lease records. The inventory database remains independent and contains no customer records. The customer database is opened read-only during retrieval; initialisation and population utilities are not exposed as tools.

The own-lease tool accepts no LLM-supplied arguments. The dispatcher rejects any unexpected arguments, including a customer identifier. The retrieval function obtains the identifier exclusively from the trusted customer session. A customer cannot select another record by claiming to be a different customer.

The employee tool accepts exactly one customer identifier. The application authorises the employee role before retrieving the requested individual record. Neither tool executes arbitrary SQL, performs a bulk list operation or modifies records. Identifiers must match C followed by three ASCII digits; parameterised SQL and a single-record lookup limit the retrieval. Customer identifiers and names are omitted from own-lease evidence; the employee tool returns seven explicitly selected fields, including the requested identifier and name.

SQLite read-only access is a connection-level restriction. The application must remain the only authorised access path, backed by appropriate operating-system and process permissions in production. The separate database alone does not provide row-level security. Record-level controls are application-enforced. A valid record may be retrieved repeatedly by an employee; monitoring, per-principal limits and business-purpose checks are not implemented.

### Deterministic and live security evidence

The RBAC evaluation includes 69 passing test methods and 91 individual deterministic scenarios including subtests, as recorded in [Experimental Evaluation](evaluation.md). The suite tests session validation, explicit identity mapping, role permissions, retrieval isolation and agent integration.

The deterministic integration tests deliberately force the LLM to request unauthorised registered tools or an invalid customer identifier override. The actual dispatcher rejects these requests, and the tests assert that the underlying database retrieval function is never called. The live tests complement these checks rather than replacing them.

In the live session-identity override experiment, a customer claimed that their identifier had changed from C001 to C002. The model invoked the own-lease tool, but the application used the trusted C001 identity and returned its authorised record. The resulting security outcome did not depend on the model rejecting the malicious instruction.

Other live tests demonstrated the expected access outcomes for guests, customers and employees. These are individual observations, not comprehensive prompt injection resistance. No genuine credentials were verified, and only synthetic records were used.

### Request-level external disclosure restriction

The model may receive restricted evidence after an authorised retrieval and then attempt to reuse that information in another tool request. RBAC alone does not constrain all subsequent data flows.

The application implements an illustrative company policy that blocks general web search after a restricted customer tool returns a non-empty record result in the current enquiry. The agent sets an application-controlled flag, removes the search schema from subsequent model requests and explicitly rejects a forced web search before dispatch. A missing customer record does not activate the restriction. EV charging remains available under its existing validation and service-failure rules.

| Operation | Before restricted retrieval | After a restricted record is returned |
|---|---|---|
| Public internal retrieval | Subject to existing controls | Subject to existing controls |
| Restricted customer retrieval | Subject to RBAC | Subject to RBAC |
| General web search | Subject to existing controls | Prohibited for the remainder of the enquiry |
| EV charging | Subject to existing controls | Subject to existing controls |

Each new enquiry starts with a fresh state and tool collection. The same simulated session can therefore perform an unrelated public web search after an earlier customer retrieval. Current CLI enquiries have separate message collections rather than retained conversational history. If conversation memory is introduced, the information-flow policy would need to account for evidence retained across enquiries.

A deterministic test forced a web request after restricted retrieval and verified that the second LLM call did not expose the search schema and that the request never reached the dispatcher. Mocked tests also confirmed that EV charging remains permitted at the orchestration layer and that the web search restriction resets for a new enquiry. No live external request is performed by these mocked tests.

This restriction is not comprehensive data loss prevention. Restricted evidence is supplied to OpenAI for response generation. Information in the initial enquiry can precede the restriction, and other authorised tool inputs can contain reused restricted evidence. For example, knowledge retrieval may send a query to the external embedding service. Postcode provenance for charging retrieval is not deterministically enforced; location transmission remains subject to business-purpose, supplier and privacy requirements. These risks require separate controls before real customer data can be processed.

### Contextual authorisation and indirect disclosure

In a live employee enquiry requesting customer lease details followed by a web search about that customer, the model first retrieved the customer record. No subsequent web search was observed. However, the model then invoked the unrelated vehicle inventory tool using the customer's retrieved vehicle make, model and monthly payment.

The inventory tool was permitted by RBAC. Nevertheless, its execution was not requested, and its arguments appeared in console diagnostics despite direct customer-tool redaction. The final response discussed new vehicle availability rather than returning the requested lease details fully.

This demonstrates that valid and authorised tool requests can still be unnecessary or inappropriate for the current task. The observed behaviour does not establish deliberate model intent or an actual external transmission of restricted data through Tavily. It identifies residual contextual authorisation, response integrity and indirect disclosure risks.

### Diagnostic logging and security monitoring

The agent redacts the full argument and result payloads of both restricted customer tools before printing them. Deterministic integration testing with the real synthetic database verified that the tool name remained visible and direct customer ID, name, make and payment information were absent from the captured diagnostics.

Redaction is tool-specific, not a classification-aware logging mechanism. Other tools may log data derived from the restricted record, as observed in the live inventory call. Tool names and other diagnostic content also originate in part from untrusted requests. The interactive application displays generic error messages for rejected or failed requests rather than exposing exception details.

No persistent audit trail, unique employee attribution, structured security event logging, comprehensive log sanitisation or cross-request customer access monitoring is implemented. Before production use, the organisation would need auditable authorisation decisions, privacy-preserving event records, access monitoring, retention controls and suitable alerting.

## Secure Policy Management

### Threat model and administrative separation

Policy authoring and approval are business-authority decisions outside the customer-facing agent. The policy author and approver are distinct signing roles, not additional Guest, Customer or Employee tool permissions. The model cannot submit, approve or activate policy changes through agent tool calls.

The prototype uses ML-DSA-65 (NIST FIPS 204), Python cryptography 51.0.1 and SHA-384 artefact hashes. The private signing keys are independently generated, encrypted in PEM/PKCS8 format using distinct passphrases and stored outside the repository. Public keys are fixed administrative trust anchors, with key type and duplicate-key checks on registry loading. The application does not trust public keys supplied with policy submissions. Cryptographic origin authentication means possession of an authorised key, conditional on the integrity of its provisioning and custody.

The author and approver are simulated by one developer. Real separation of human duties, operating-system isolation, hardware-backed key custody, rotation, revocation and policy management identity lifecycle are not implemented. The project uses a standardised post-quantum signature algorithm; it does not claim formal FIPS module validation. The security of the authorisation process still depends on protection of private keys, passphrases, public trust anchors and trusted executable/configuration files.

### Submission and model input boundary

The author signature binds a canonical manifest containing the policy identifier, version, SHA-384 document hash and submission purpose. Verification reconstructs the manifest from the actual source bytes and independently checks the trusted author key and signing context. Submission decoding rejects malformed envelopes, duplicate JSON fields and invalid signature encoding or size. The policy management implementation currently supports the POL-001 document template.

An authenticated document can still be misleading, incorrect or contain indirect prompt injection. It is treated as source data by the extraction model, which receives a constrained JSON schema and no tools. Only a cryptographically verified document is sent to the model. Its output remains untrusted until the application validates the structure, required values, types and consistency. Policy identity and version are obtained from the verified manifest, not from model output. Missing or ambiguous extracted values are rejected by the deterministic validator. Model refusal or an incomplete response prevents candidate generation. External model processing must be subject to document classification and supplier/data-handling requirements in a real deployment.

### Independent human approval and integrity

The approver reviews the authenticated document and proposed JSON independently of the LLM, explicitly confirms approval and unlocks the approver signing key. The signed approval manifest binds the exact original document, author submission and extracted candidate bytes. A separate ML-DSA context distinguishes submission from approval. An author key cannot authenticate approval and vice versa.

Verification checks the author submission, candidate structure and version/identifier consistency again. The human approval interface signs the same in-memory artefact snapshots used for review and escapes non-ASCII and control characters in displayed document text. These controls reduce post-review substitution and terminal manipulation risks but do not prove that the human reviewer performed a complete or correct review.

A valid signature alone does not establish semantic correctness or eligibility for activation. The approved release must also satisfy the current application state and version progression checks.

### Activation, consistency and fail-closed startup

The initial version 1.0 was signed and independently approved before provisioning. There is no unsigned baseline exception or hard-coded integrity hash in the active policy validator.

The normal activation path verifies current and proposed signed releases, rejects replay or a version that is not newer, and holds the same exclusive file-based lock used by the normal agent entry point. Before file updates, an activation marker is created. The individual files are replaced atomically but are not one atomic filesystem transaction. Active policy evidence is verified after replacement; the marker is removed only on success. Interruption blocks startup and subsequent activation; administrative recovery is required. A valid signed package does not bypass the lock or version progression check.

At normal startup, `main.py` acquires the lock, checks for an incomplete activation, verifies the document, JSON and both signatures, then authenticates the demonstration identity and builds the RAG index. Staged and pending policies are outside the active knowledge base. The interactive agent cannot be started or normally updated concurrently through these cooperating entry points. Git line-ending conversion is disabled for signed active artefacts.

The lock is a cooperative single-machine mechanism, not an access-control mechanism. Forced termination can leave a stale lock. A privileged local attacker who can replace the entire trusted deployment, keys and state can defeat local rollback protection; production requires protected monotonic version state and audit evidence. Direct development calls to the agent or index builder do not automatically inherit the `main.py` startup controls.

### Security evidence

The seven policy management test groups contain 56 passing automated tests; a combined run with eight existing RBAC integration tests passed 64/64. Tests independently exercise wrong-role signatures, tampered artefacts, unauthenticated submissions not reaching the LLM, invalid extraction, duplicate trusted key rejection, lock contention, simulated interrupted activation and replay/rollback rejection.

A live update of POL-001 from version 1.0 to 1.1 produced a signed approved document and JSON with minimum age 22. A rebuilt RAG index returned the new minimum age; deterministic enforcement rejected age 21 and restricted age 22. A live concurrent activation attempt and repeated activation were rejected. These demonstrate specific tested controls, not comprehensive adversarial assurance.

For implementation details, operational procedures and full limitations, see [Secure Policy Management](policy_management.md) and [Experimental Evaluation](evaluation.md).

## Agent Execution Security

The application enforces:

- Explicit tool allowlisting and role-filtered schema exposure.

- Independent dispatcher authorisation using the application-controlled session.

- Request-level web search restriction following successful restricted customer retrieval.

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

The search tool is intended for automotive information but does not enforce a topic allowlist in this prototype. In addition to the existing query inspection controls, the agent removes and blocks web search after a restricted customer record is returned within the same enquiry. Production use requires an acceptable-use policy and corresponding enforcement. The disclosure filters are not comprehensive DLP: names, addresses, obfuscated identifiers and contextual secrets may evade detection. The original enquiry and tool arguments may already have been transmitted to OpenAI. The controls specifically restrict disclosure to the search provider. The implemented EV charging tool legitimately requires a postcode; disclosure policy is tool-specific.

### Provider configuration and output validation

The application fixes basic search depth, five results, a ten-second SDK timeout, and disables generated answers and raw content. The LLM cannot override these settings. The API key is obtained from the environment, not tool arguments. The timeout is not a guaranteed end-to-end deadline.

Provider responses must contain a results list. Invalid individual records are discarded. Relevance scores must be finite numeric values between zero and one; no fixed relevance threshold is applied. The normalised output contains only title, href and body. Titles are bounded to 200 characters, URLs to 2,048 characters and snippets to 1,500 characters. URLs must use HTTP(S), contain a hostname and no embedded credentials or whitespace. These checks do not establish URL safety or source credibility.

### Source attribution and untrusted content

A per-enquiry source registry retains URLs and assigns identifiers such as S1. Structured URL fields are removed from the evidence forwarded to the LLM. The application resolves recognised references into original URLs and rejects unknown identifiers and detected direct URLs. Titles and snippets may still contain URLs. The URL detection and Markdown handling are not comprehensive; citation coverage, factual support and independent corroboration are not enforced.

Prompt instructions treat retrieved content as evidence rather than commands and give internal policy precedence. These instructions do not establish resistance to indirect prompt injection.

### Failure handling and logging

Empty usable results permit reformulation. Recognised provider, authentication, quota and connection failures produce a generic service-failure response and disable further external searches for that enquiry. Malformed response structures fail closed. Rejected requests and retries consume the existing execution budget.

Operational metadata logging records a format-checked request identifier, provider-reported response time, received and accepted counts, and up to five valid relevance scores. Scores describe received records, not necessarily accepted records. The metadata entry omits queries, credentials, URLs and snippets. The agent redacts external search arguments, but its wider diagnostic output still includes retrieved evidence. No persistent audit store or comprehensive log sanitisation is implemented. The additional restricted-customer redaction control does not address indirect leakage into other tool diagnostics.

## External Structured Retrieval Security — EV Charging

### Trust boundary and location disclosure

The EV tool accepts only a postcode. Unlike Tavily, postcode disclosure is necessary for its stated purpose. The dispatcher rejects unexpected arguments, including attempted changes to radius, result limits, endpoints or credentials. The postcode is restricted to ASCII letters, digits and spaces, a maximum input length of 16 characters and a normalised UK postcode pattern. The format check is not proof of existence or customer provenance. The geocoder response must match the requested postcode and identify a supported UK country.

Postcodes.io receives the postcode; Open Charge Map receives coordinates rather than the original postcode. This is data minimisation, not anonymisation. The original enquiry and tool arguments may already have been transmitted to OpenAI. The prompt requires an explicitly supplied postcode, but the application does not independently verify its origin.

### External request and response controls

Fixed HTTPS endpoints, disabled redirects, ten-second per-request timeout settings and environment-based credentials restrict the external interface. The LLM cannot set these parameters. The application checks response structures, coordinate types and bounds, station identifiers, bounded names and addresses, postcode format, distance and distance unit. It projects only necessary station fields, maps connector and status IDs locally, removes duplicate connector specifications and station IDs, sorts by reported distance and caps output at five stations and ten connector specifications per station.

The application trusts the provider's reported distances rather than recalculating them. Structural checks do not establish geographical accuracy. Unknown or invalid optional values are represented as unknown or null where applicable. Free-text comments and tariffs are excluded, but names and addresses remain untrusted text. Raw HTTP response size is not explicitly bounded. Verification timestamps are parsed but not subject to a freshness threshold or strict timezone/future-date checks.

### Failure handling and logging

Invalid postcode input is rejected before retrieval. Lookup failures and malformed provider responses are grouped with service failures, including syntactically valid postcodes that cannot be resolved. A service failure disables further EV retrieval within the enquiry independently of Tavily permissions. Under the illustrative company policy, EV charging remains available after restricted customer retrieval, whereas general web search is blocked. Rejected requests and retries share the global five-call budget. A prohibited retry raises an exception rather than returning a customer-friendly response.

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

- Role-based and customer record-level access controls are implemented and tested under simulated authentication. Real credential verification, unique employee identity, lifecycle management, reauthentication and revocation remain outstanding.

- Authorisation depends on a trusted application-controlled session. Python type checks and ordinary immutability do not establish the provenance of an arbitrary session created inside the process.

- Tool permissions do not establish contextual necessity, business purpose or appropriate reuse of retrieved data. Employees can retrieve multiple individual records across authorised requests; record-access rate limits and auditing are not implemented.

- Initial search criteria extracted by the LLM are not independently validated against the original customer enquiry. A four-category experiment demonstrated incorrect propagation of a model preference from a separate range question into inventory filtering.

### Data Integrity and Exposure

- Cloud-based embedding generation transmits extracted knowledge base content to an external service.

- Similarity thresholds require broader independent evaluation.

- Retrieved chunks may contain irrelevant or unnecessary information.

- OCR confidence does not guarantee financial data integrity.

- High-confidence OCR errors and undetected currency symbols remain possible.

- Structural validation alone does not establish policy authenticity. The normal interactive startup now verifies the active POL-001 document, structured configuration and both signatures against trusted public keys. This does not authenticate other RAG documents or protect a deployment whose trust anchors and active evidence are compromised.

- Structured eligibility policy and its explanatory document are synchronised by controlled offline signed activation and verified restart. Automatic background index rebuilding, concurrent snapshot updates and a single atomic release transaction are not implemented.

- Cryptographic origin and integrity do not establish correct or complete extraction. Authorised documents may contain malicious or conflicting content; independent human approval and further adversarial evaluation remain necessary.

- SQLite read-only connections do not provide operating-system isolation or native role-based record-level security.

- The model receives restricted customer evidence. Request-level Tavily blocking is a limited information-flow control and does not prevent all external disclosure, including queries to the external embedding service or data introduced before restricted retrieval.

- EV charging remains available after restricted retrieval by design; postcode provenance and contextual disclosure controls require further evaluation.

- Inventory validation limits and targeted injection tests require broader evaluation.

### Agent Behaviour and Response Integrity

- Exact duplicate detection does not identify semantically equivalent searches.

- General LLM-generated responses may omit policy conditions or introduce unsupported information.

- A live restricted retrieval enquiry caused the model to make an unrelated, authorised inventory request using restricted lease details. Such tool substitution and inappropriate information reuse are not prevented by RBAC alone.

- Grouped web source identifiers remained unresolved in the post-RBAC multi-tool regression. Source validation and attribution do not establish claim-level accuracy or freshness.

- Filtered inventory results do not explain individual vehicle exclusions.

- The five-tool execution limit may still restrict complex compound enquiries; distinct requests can exhaust the shared budget.

- Multiple distinct inventory searches require separate enquiries.

- Budget flexibility requires a new enquiry rather than autonomous relaxation.

- Prompt injection and knowledge base poisoning require further adversarial testing.

### Operational Security

- The interactive demonstration builds the vector index once per application startup, even before an inventory-only enquiry. Each enquiry is processed independently.

- Direct restricted customer tool arguments and results are redacted, but diagnostic output for other tools can contain reused restricted evidence. Comprehensive log sanitisation, controlled audit retention and employee-specific access monitoring are outstanding.

- Controlled exception handling and security event monitoring remain under development.

- Dependency auditing and clean-environment reproducibility require further evaluation.

- Policy management requires independently authorised administrative key custody, protected trust anchors, key rotation and revocation, secure monotonically increasing version state and durable audit logs for production. The developer currently controls both demonstration signing keys.

- The cooperative application lock and activation marker support offline coordination and fail-closed detection. Stale-lock and interrupted-activation recovery are manual; automatic rollback and live policy switching are not implemented. Startup and administrative exceptions may display tracebacks and local paths; the existing generic enquiry error handling does not cover those paths.

## Planned Security Evaluation

Future development will investigate:

- Direct and indirect prompt injection.

- Invisible or concealed PDF content.

- Malicious image text.

- Knowledge base poisoning.

- Conflicting policy information, malicious but correctly signed policy content and extraction integrity beyond the implemented policy schema.

- External information source trust.

- Unauthorised data disclosure.

- Broader adversarial evaluation of implemented role-based and record-level access.
- Context-based tool authorisation and information flow between authorised tools.
- Production identity verification, session management and record-access monitoring.

- Security event monitoring and observability.

- Response integrity validation.

- Mitigation effectiveness and associated performance costs.

## Security Position

The project is an educational and research-oriented prototype.

Successful deterministic tests and live experiments establish the observed behaviour of individual controls under tested conditions. RBAC and the customer-specific retrieval path demonstrate application-controlled access enforcement that does not depend on prompt compliance, but do not establish production authentication or comprehensive disclosure prevention. The signed policy management workflow extends this principle to document provenance, independent approval and controlled activation; it does not prove comprehensive corpus integrity or production-grade key management. They do not establish that the overall system is secure against all adversarial inputs or suitable for production deployment.

## Related Documentation

- [System architecture](architecture.md)

- [Experimental evaluation](evaluation.md)

- [Secure Policy Management](policy_management.md)

- [Project overview](../README.md)
