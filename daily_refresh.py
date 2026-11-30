import json
from pathlib import Path
from engine import run_all
p=Path("data/settings.json")
cfg=json.loads(p.read_text()) if p.exists() else {}
results=run_all(cfg)
print("Daily scan finished:")
for company,count,status in results: print(f"{company}: {count} | {status}")
