import json
from pathlib import Path
from app.repositories.store import create_record, add_audit

ROOT = Path(__file__).resolve().parents[2]
for collection, filename in [("incidents", "incidents.json"), ("equipment", "equipment.json"), ("inventory", "inventory.json")]:
    rows = json.loads((ROOT / "sample-data" / filename).read_text(encoding="utf-8"))
    for row in rows:
        created = create_record(collection, row)
        add_audit(f"{collection}.seeded", collection, created["id"], "Sample data loaded")
    print(f"Loaded {len(rows)} {collection} records")
