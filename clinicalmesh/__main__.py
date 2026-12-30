import argparse
import json
import os
from pathlib import Path
from .pipeline import connect, ingest, gold

def main():
    p = argparse.ArgumentParser(description="ClinicalMesh synthetic clinical pipeline")
    p.add_argument("--input", type=Path, default=Path("data/events.jsonl"))
    p.add_argument("--output", type=Path, default=Path("output"))
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    # Fixed key is for reproducible synthetic demo data only.
    key = os.environ.get("CLINICALMESH_DEMO_KEY", "synthetic-demo-not-a-production-key").encode()
    db = connect(args.output / "clinical.db")
    with args.input.open(encoding="utf-8") as source:
        result = ingest(db, source, key)
    report = {"ingestion": result, "gold": gold(db)}
    db.close()
    (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
