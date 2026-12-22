"""Safe to re-run: inserts or updates by id, deletes nothing."""
import json, sys
from pathlib import Path
root = Path(__file__).parents[1]
sys.path.insert(0, str(root / "backend"))
from app.core.db import SessionLocal as Session
from app.models import Dish, Restaurant

with Session.begin() as s:
    for model, name in ((Restaurant, "restaurants"), (Dish, "dishes")):
        rows = json.loads((root / "data/dataset" / f"{name}.json").read_text(encoding="utf-8-sig"))
        for row in rows:
            s.merge(model(**row))
        s.flush()
        print(name, len(rows))
