from pathlib import Path
import re

html = Path("BRD/output/d9a14751/BRD.html").read_text(encoding="utf-8")
idx = html.find('id="sec_13"')
next_idx = html.find('<section class="page"', idx + 10)
sec_13 = html[idx:next_idx]
print(f"Sec 13 length: {len(sec_13):,}")

# check if there are repeated blocks or what tags exist
for tag in ['<table', '<div class="er-table"', '<tr', '<div']:
    print(f"Count of {tag}: {sec_13.count(tag)}")

# check first 1000 chars of sec_13
print("--- First 1000 chars of sec_13 ---")
print(sec_13[:1000])
