import hashlib
import hmac
import json
import math
import sqlite3
from pathlib import Path

def token(key: bytes, value: str) -> str:
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()

def parse(event: dict) -> dict | None:
    """Recognize FHIR Patient, FHIR Observation, and HL7 ORU R01 (one OBX)."""
    kind, payload = event["format"], event["payload"]
    if kind == "FHIR":
        resource = payload["resourceType"]
        if resource == "Patient":
            if not payload["id"]:
                raise ValueError("missing patient id")
            return None
        if resource != "Observation":
            raise ValueError("unsupported resource")
        coding = payload["code"]["coding"][0]["code"]
        ref = payload["subject"]["reference"]
        if not ref.startswith("Patient/") or not ref[8:]:
            raise ValueError("invalid patient reference")
        identifier = payload["id"]
        version = int(payload.get("meta", {}).get("versionId", 1))
        value = float(payload["valueQuantity"]["value"])
        unit = payload["valueQuantity"]["unit"]
        patient = ref[8:]
    elif kind == "HL7":
        segments = {line.split("|")[0]: line.split("|") for line in payload.replace("\r", "\n").splitlines()}
        if segments["MSH"][8].split("^")[0] != "ORU":
            raise ValueError("unsupported HL7 message")
        patient = segments["PID"][3].split("^")[0]
        obx = segments["OBX"]
        identifier = segments["MSH"][9]
        coding = obx[3].split("^")[0]
        value = float(obx[5])
        unit = obx[6]
        version = int(event.get("version", 1))
    else:
        raise ValueError("unknown format")
    if not all(isinstance(x, str) and x for x in (identifier, patient, coding, unit)) or version < 1 or not math.isfinite(value):
        raise ValueError("invalid observation")
    return dict(id=f"{kind}:{identifier}", patient=patient, code=coding,
                value=value, unit=unit, version=version)

def connect(path: Path):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS bronze(hash TEXT PRIMARY KEY, raw TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS silver(id TEXT PRIMARY KEY, patient_key TEXT NOT NULL,
            code TEXT NOT NULL, unit TEXT NOT NULL, value REAL NOT NULL, version INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS quarantine(hash TEXT PRIMARY KEY, reason TEXT NOT NULL);
    """)
    return db

def ingest(db, lines, key: bytes):
    counters = {"accepted": 0, "duplicate": 0, "quarantine": 0, "stale": 0, "patient": 0}
    for line in lines:
        raw = line.strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
            raw = json.dumps(data, sort_keys=True, separators=(",", ":"))
        except json.JSONDecodeError:
            data = None
        digest = hashlib.sha256(raw.encode()).hexdigest()
        with db:
            cur = db.execute("INSERT OR IGNORE INTO bronze VALUES (?,?)", (digest, raw))
            if cur.rowcount == 0:
                counters["duplicate"] += 1
                continue
            try:
                record = parse(data)
                if record is None:
                    counters["patient"] += 1
                    continue
            except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError):
                db.execute("INSERT INTO quarantine VALUES (?,?)", (digest, "invalid clinical event"))
                counters["quarantine"] += 1
                continue
            cur = db.execute("""
              INSERT INTO silver VALUES (?,?,?,?,?,?)
              ON CONFLICT(id) DO UPDATE SET patient_key=excluded.patient_key,
              code=excluded.code, unit=excluded.unit, value=excluded.value, version=excluded.version
              WHERE excluded.version > silver.version
            """, (record["id"], token(key, record["patient"]), record["code"],
                  record["unit"], record["value"], record["version"]))
            counters["accepted" if cur.rowcount else "stale"] += 1
    return counters

def gold(db):
    return [dict(code=row[0], unit=row[1], observations=row[2], patients=row[3],
                 mean=round(row[4], 3))
            for row in db.execute("""SELECT code, unit, COUNT(*), COUNT(DISTINCT patient_key),
                 AVG(value) FROM silver GROUP BY code, unit ORDER BY code, unit""")]
