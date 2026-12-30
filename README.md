# ClinicalMesh | Healthcare Lakehouse

An incremental clinical event pipeline with a bronze, silver and gold data model, supporting a small FHIR and HL7 v2 subset.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![Local demo](https://img.shields.io/badge/demo-local-238636)
![Data](https://img.shields.io/badge/data-synthetic-blue)

An independent, AI-assisted engineering portfolio project. It uses synthetic data only and is not a production deployment or a former employer's code.

## What it demonstrates

- Parse FHIR Patient and Observation resources plus HL7 ORU messages.
- Preserve raw bronze events with content hashes locally, normalize clinical observations, and quarantine invalid records.
- Use HMAC-based pseudonymous patient keys, event deduplication, and version-aware corrections.
- Publish only aggregate counts and values from silver to gold.

## Architecture

```mermaid
flowchart LR
    A[Synthetic FHIR / HL7] --> B[Bronze event journal]
    B --> C{Validation}
    C -->|valid| D[Silver observations]
    C -->|invalid| Q[Quarantine]
    D --> E[Gold aggregates]
```

## Run it locally

Requires Python 3.11 or newer. No credentials, paid cloud services or third-party packages are required.

```bash
python -m clinicalmesh --input data/events.jsonl --output output
```

Windows users can substitute `py -3` for `python`. Commands run from the repository root. Generated files are written to `output/` by default and ignored by Git.

## Verify

```bash
python -m unittest discover -s tests -v
python -m compileall -q clinicalmesh
```

The included CI workflow is configured to test Python 3.11 and 3.12 on Ubuntu. It has not run on GitHub yet. The included container is an optional packaging path; it has not been built or deployed in this workspace.

## Optional container usage

```bash
docker build -t local-portfolio-demo .
docker run --rm local-portfolio-demo
```

The container writes outputs inside its own filesystem and prints the report. Use the Python commands above if you want to inspect the generated local files.

## Directory guide

| Path | Purpose |
| --- | --- |
| `clinicalmesh/` | Application source and entry point |
| `tests/` | Automated regression tests |
| `data/` | Synthetic example inputs |
| `docs/` | Architecture, trade-offs and runbook |
| `.github/workflows/ci.yml` | GitHub Actions checks |
| `Dockerfile` | Local container packaging |

## Scope and limitations

The parser implements only a documented subset of FHIR R4 and HL7 v2. Local JSONL and SQLite are used as stand-ins for streaming and lakehouse storage. Pseudonymization is not anonymization or proof of HIPAA compliance. The synthetic bronze layer still contains identifiers; no actual patient information should be used.

## Enterprise extension (design only)

Replace the JSONL reader with Kafka or Event Hubs and bronze/silver/gold tables with Delta Lake and Spark Structured Streaming. Secure the raw layer with private networking, customer-managed keys, RBAC, Unity Catalog and retention policies. Validate against full FHIR profiles and HL7 specifications in a real integration.

See [architecture notes](docs/architecture.md) and [operations runbook](docs/runbook.md) before adapting the demo to other environments.

## Data contract and example output

See [data contract](docs/data-contract.md) and [example report](docs/example-report.json) for the synthetic input schema and a verified local run.
