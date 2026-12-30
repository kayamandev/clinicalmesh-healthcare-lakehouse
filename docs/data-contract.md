# Input and output contract

- Input is UTF-8 JSON Lines. Each record has `format` (FHIR or HL7) and `payload`. FHIR Observation uses an ID, Patient reference, coding, valueQuantity and optional numeric meta.versionId. HL7 uses ORU with MSH, PID and one OBX. Optional envelope version is numeric.
- Bronze retains canonical event content and SHA-256 digest. Silver keys observations by format and ID and replaces only older versions. Patient identities are keyed with HMAC-SHA256. IDs are synthetic and must not be treated as de-identified data.
- Gold groups on observation code and measurement unit; no direct patient identifier is returned. The quarantine table contains only content hash and generic reason.
- Changing the HMAC key mid-run would split identities. Start a fresh demo output directory to rotate the key. Never provide real clinical data.
