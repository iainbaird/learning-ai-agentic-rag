# Secure Policy Management and Synchronisation

## 1. Purpose

This component addresses inconsistencies between the human-readable policy
documents used by RAG and the structured business rules used by deterministic
application enforcement.

Policy management is implemented separately from the customer-facing agent.
The LLM cannot authorise, sign, approve or activate a policy.

The demonstration uses fictional vehicle leasing policies and simulated
administrative identities.

## 2. Policy Management Workflow

The policy lifecycle consists of the following stages:

1. An authorised policy author submits and digitally signs a policy document.
2. The application verifies the author's signature and document integrity.
3. An LLM extracts proposed structured eligibility rules.
4. The application validates the extracted rules.
5. An independent policy approver reviews the original document and JSON rules.
6. The approver digitally signs the reviewed artefacts.
7. The application independently verifies both signatures and activates the policy.
8. The agent verifies the active policy and rebuilds the RAG index on restart.

Unapproved documents and extracted rules remain outside the active RAG
knowledge base.

## 3. Post-Quantum Cryptography

The implementation uses ML-DSA-65, standardised under NIST FIPS 204, with
the Python cryptography library version 51.0.1.

The author and approver possess independent signing key pairs.

SHA-384 is used to bind signed manifests to the exact bytes of the
associated policy artefacts.

Separate ML-DSA signature contexts distinguish policy submission from
policy approval.

The implementation uses a standardised cryptographic algorithm but does
not claim formal FIPS cryptographic module validation.

## 4. Key Management and Trust Anchors

Private signing keys are stored as encrypted PKCS8 PEM files outside
the project repository.

Public keys are provisioned into:

    policy_management/trusted_keys/

The trusted key registry:

- Associates public keys with explicitly defined roles.
- Accepts only ML-DSA-65 public keys.
- Rejects duplicate keys registered for both roles.
- Rejects missing or malformed public keys.
- Returns an immutable role-to-key mapping.

The demonstration public keys may be published with the repository.
Private keys and passphrases must never be committed.

The application trusts its administratively provisioned public keys,
not public keys supplied with policy documents.

Both signing identities are controlled by the developer in this
demonstration. Production deployments require independently controlled
identities, appropriate operating-system access controls and protected
signing key storage.

## 5. Author Submission

The author submission manifest contains:

- Policy identifier.
- Policy version.
- SHA-384 hash of the original document.
- Signature purpose.

The author's ML-DSA-65 signature authenticates the manifest.

Policy verification independently checks the document, manifest,
signature, cryptographic context and authorised signing key.

An approver's key cannot be used to authorise a submission.

The verified policy is not automatically approved for activation.

## 6. AI-Assisted Policy Extraction

Only an authenticated policy document is forwarded to the LLM.

The extraction component uses a constrained JSON schema and does not
provide any executable tools to the model.

The model extracts business rules only. The application obtains the policy
identifier and version from the cryptographically verified manifest.

Missing or ambiguous values may be represented as null, but the
deterministic policy validator rejects incomplete or invalid rules.

The existing eligibility validator also rejects invalid field types,
unknown fields, inconsistent minimum ages and invalid age ranges.

Structured output validation does not guarantee semantic correctness.
An independent human review remains mandatory.

Extracted JSON is saved in the pending policy directory and is not
immediately available to the agent.

## 7. Independent Approval

The approver reviews the original policy document and the extracted
structured policy.

Approval requires explicit confirmation and the approver's private
key passphrase.

The approval manifest binds three exact artefacts:

- Original policy document.
- Author submission and its signature.
- Extracted structured policy.

Any subsequent modification invalidates approval verification.

The author cannot approve a policy using the author's signing key.

Verification requires public keys only. Neither the agent nor the LLM
needs access to private signing keys.

## 8. Controlled Activation

The agent and policy activation application use a shared exclusive
application lock.

Activation is performed during a maintenance window when the agent
is not running.

Before making any changes, the activation application:

- Verifies the author and approver signatures.
- Validates the structured policy.
- Confirms policy identifiers match.
- Confirms the proposed version is newer than the current version.

An activation marker is created before active files are replaced.

Individual files are replaced atomically, but the complete four-file
update is not a single atomic filesystem transaction.

The marker is removed only after the completed active policy and its
approval evidence have been successfully verified.

An interrupted activation prevents application startup and requires
administrative recovery.

The agent validates the active policy before authentication and RAG
index construction. The index is rebuilt at startup to ensure the
RAG document and deterministic policy refer to the same approved version.

Replay and rollback attempts through the normal activation workflow
are rejected.

## 9. Initial Policy Provisioning

The initial version 1.0 policy existed before the signing infrastructure
was introduced.

Rather than introduce hard-coded baseline hashes or an unsigned-policy
exception, the original document and structured policy were independently
signed and approved using the same workflow as subsequent updates.

The initial approval evidence was installed using:

    python -m policy_management.activate_policy --provision

Provisioning does not modify the original active policy files.
It verifies that the signed copies match them exactly.

All active policies are subject to the same signature verification
requirements, including the initial policy.

The repository subsequently contains the approved version 1.1 policy.

## 10. Running the Demonstration

The committed demonstration policy includes its public verification
keys and active approval evidence.

An appropriately configured clone can start the assistant using:

    python main.py

Private signing keys are not required to run the assistant or verify
its active policy.

To process a new policy update, an authorised administrator must have
access to the independently provisioned signing keys.

Stage the new document in:

    policy_management/pending/eligibility.txt

Previous staging artefacts should be retained or archived and removed
from the pending directory before beginning a new submission.

Run the following stages in order:

    python -m policy_management.submit_policy
    python -m policy_management.extract_policy
    python -m policy_management.approve_policy

After stopping the running assistant, activate the approved policy:

    python -m policy_management.activate_policy

Restart the assistant to verify the new policy and rebuild the
RAG index:

    python main.py

The key generation utility is:

    python -m policy_management.generate_keys

It refuses to overwrite existing keys. Generating alternative keys
does not grant authority to existing signed policies.

A separate trusted provisioning or key rotation procedure is required
when establishing new administrative identities.

## 11. Evaluation

### Automated Security Tests

| Test group | Tests passed |
|---|---:|
| ML-DSA-65 signature functionality | 3 |
| Trusted key registry | 6 |
| Policy submission | 11 |
| Policy extraction | 10 |
| Independent approval | 10 |
| Application lock | 4 |
| Policy activation | 12 |
| Total | 56 |

The 56 new tests were successfully executed alongside eight existing
RBAC integration tests, giving a combined result of 64/64 passing tests.

The new tests use real ML-DSA-65 cryptography, temporary files and
mocked LLM responses where appropriate.

### Live Policy Change

Policy POL-001 was updated from version 1.0 to version 1.1.

| Business rule | Version 1.0 | Version 1.1 |
|---|---:|---:|
| Minimum leasing age | 21 | 22 |
| Restricted age group | 21-24 | 22-24 |
| Minimum licence duration | 12 months | 12 months |
| Maximum restricted engine capacity | 1600 cc | 1600 cc |
| Maximum restricted EV power | 150 kW | 150 kW |

The live demonstration confirmed:

- Successful author signing and independent verification.
- Successful LLM extraction and deterministic validation.
- Successful approver signing and independent verification.
- Activation blocked while the agent held the application lock.
- Successful activation of version 1.1.
- Successful verification and RAG index rebuilding at startup.
- RAG-based answers stating the minimum age of 22.
- Deterministic rejection of a 21-year-old applicant.
- Restricted eligibility for a 22-year-old applicant.
- Unrestricted age-based eligibility for a 25-year-old applicant.
- Rejection of a repeated activation of version 1.1.

The existing eligibility, policy loader, inventory eligibility and
inventory dispatcher regression scripts also passed.

Eligibility and policy-loading unit tests were updated to use controlled
policy fixtures rather than rely on the deployed policy version.

These results represent targeted regression testing, not a complete
re-execution of every historical project test.

## 12. Remaining Limitations and Production Considerations

The implementation is a security-focused proof of concept.

Production enhancements include:

- Enterprise identity management and independently controlled signing keys.
- Hardware-backed or managed cryptographic key storage.
- Key rotation, revocation and protected trust anchor management.
- Tamper-resistant version state and audit logging.
- Protected filesystem permissions and controlled deployment.
- Automated recovery from interrupted activation.
- Background index rebuilding and atomic switching between policy snapshots.
- Scheduled policy activation and approval expiry.
- Stronger semantic validation of extracted business rules.
- Classification and governance of policy documents before external
  model processing.

The application lock coordinates cooperating processes on one machine.
It is not a replacement for operating-system access controls.

An unexpected process termination may leave a stale lock. Administrative
recovery must first establish that no process is still active and verify
the complete policy release before removing recovery markers.

Replay and rollback protection applies to the normal activation workflow.
An attacker able to replace the entire trusted deployment, including
public keys and active evidence, is outside that protection boundary.

Startup verification and locking are enforced through the normal main.py
entry point. Direct development calls to the agent do not automatically
inherit these safeguards.

Git line-ending conversion is disabled for the signed active policy
artefacts to preserve their exact cryptographically authenticated bytes.

## 13. References

- NIST FIPS 204: Module-Lattice-Based Digital Signature Standard.
  https://csrc.nist.gov/pubs/fips/204/final

- Python cryptography: ML-DSA signing.
  https://cryptography.io/en/stable/hazmat/primitives/asymmetric/mldsa/

- OpenAI: Structured Outputs.
  https://developers.openai.com/api/docs/guides/structured-outputs