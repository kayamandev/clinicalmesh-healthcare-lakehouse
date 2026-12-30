# Architecture and design decisions

## Data flow

```mermaid
flowchart LR
    A[Synthetic FHIR / HL7] --> B[Bronze event journal]
    B --> C{Validation}
    C -->|valid| D[Silver observations]
    C -->|invalid| Q[Quarantine]
    D --> E[Gold aggregates]
```

## Core capabilities

- Parse FHIR Patient and Observation resources plus HL7 ORU messages.
- Preserve raw bronze events with content hashes locally, normalize clinical observations, and quarantine invalid records.
- Use HMAC-based pseudonymous patient keys, event deduplication, and version-aware corrections.
- Publish only aggregate counts and values from silver to gold.

## Decisions

- Keep the executable demo deterministic and local to simplify review and testing.
- Separate input validation, transformation and serving logic. Use explicit state where replay or deduplication matters.
- Use synthetic examples, never sensitive or employer-owned data.
- Store outputs in a separate generated directory so the original inputs remain unchanged.

## Scaling path (not implemented or tested)

Replace the JSONL reader with Kafka or Event Hubs and bronze/silver/gold tables with Delta Lake and Spark Structured Streaming. Secure the raw layer with private networking, customer-managed keys, RBAC, Unity Catalog and retention policies. Validate against full FHIR profiles and HL7 specifications in a real integration.

## Constraints

The parser implements only a documented subset of FHIR R4 and HL7 v2. Local JSONL and SQLite are used as stand-ins for streaming and lakehouse storage. Pseudonymization is not anonymization or proof of HIPAA compliance. The synthetic bronze layer still contains identifiers; no actual patient information should be used.
