import glob
import json
import os
import sys

from src.pipeline import run_pipeline

print("Working folder:", os.getcwd())

vendors_path = "data/existing_vendors.json"
if not os.path.exists(vendors_path):
    sys.exit(f"ERROR: {vendors_path} not found. Run this from the project root folder.")
vendors = json.load(open(vendors_path, encoding="utf-8"))

files = sys.argv[1:] or sorted(glob.glob("data/submissions/*.json"))
print(f"Found {len(files)} submission file(s)")
if not files:
    sys.exit("ERROR: no submission files found in data/submissions/")

for path in files:
    sub = json.load(open(path, encoding="utf-8"))
    print("=" * 70)
    print(sub["submission_id"], "-", sub["scenario"])
    for ev in run_pipeline(sub, vendors):
        if ev["stage"] == "Result":
            r = ev["data"]
            print(f"\n  >>> STATUS: {r['status']}")
            for reason in r["reasons"]:
                print("      -", reason)
            print("\n  EMAIL DRAFT:\n")
            print("   ", r["email"].replace("\n", "\n    "))
        elif ev["status"] == "done":
            print(f"  [{ev['stage']}] {ev['detail']}")