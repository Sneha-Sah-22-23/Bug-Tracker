import random
from datetime import date, timedelta
from db import db_connection, init_db, add_defect

random.seed(42)
DB = "defects.db"

modules = ["auth", "ui", "db", "api", "payments"]

# cause: weight (higher = more common)
causes = {
    "coding mistake": 14,
    "skill gap": 4,
    "bad test data": 5,
    "faulty library": 3,
    "poor design": 22,
    "missed code review": 12,
    "server config": 10,
    "OS mismatch": 3,
    "slow build tool": 3,
    "hardware limits": 2,
    "missing test case": 9,
    "wrong test criteria": 3,
}
fix_range = {"low": (0.5, 3), "medium": (2, 8), "high": (5, 20)}

with db_connection(DB) as cur:
    init_db(cur)
    for i in range(150):
        cause = random.choices(list(causes), weights=list(causes.values()))[0]
        severity = random.choices(["low", "medium", "high"], weights=[5, 3, 2])[0]
        lo, hi = fix_range[severity]
        created = date.today() - timedelta(days=random.randint(0, 55))
        fix = round(random.uniform(lo, hi), 1) if random.random() < 0.85 else None
        add_defect(cur, f"Defect {i + 1}", random.choice(modules), cause,
                   severity, created.isoformat(), fix)

print("Inserted 150 defects")