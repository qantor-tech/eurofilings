"""Fail if docs or code contain the patterns we decided to avoid (filler words, dashes, extra classes)."""

import json
import re
import subprocess
import sys
from pathlib import Path

WORDS = ["robust", "holistic", "nuanced", "comprehensive", "landscape", "underscore", "highlight", "showcase",
         "pivotal", "seamless", "testament", "multifaceted", "delve", "navigate", "leverage", "powerful",
         "enterprise-ready", "blazing", "importantly", "crucially", "notably", "it is worth noting",
         "in today's", "when it comes to", "in the realm of", "in conclusion", "to summarize", "ultimately"]
STARTS = ["Furthermore", "Moreover", "Additionally", "Overall"]
problems = []

# --- 1: text ----
texts = [Path(p) for p in ["README.md", "CONTRIBUTING.md"]] + list(Path("examples").glob("*.ipynb"))
messages = subprocess.run(["git", "log", "--format=%B"], capture_output=True, text=True).stdout
for name, text in [(str(p), p.read_text()) for p in texts] + [("commit messages", messages)]:
    if name.endswith(".ipynb"):
        # only the text cells: code has minus signs and the saved outputs are data
        cells = json.loads(text)["cells"]
        text = "\n".join("".join(cell["source"]) for cell in cells if cell["cell_type"] == "markdown")
    low = text.lower()
    for w in WORDS:
        if re.search(r"\b" + re.escape(w) + r"\b", low):
            problems.append(f"{name}: '{w}'")
    for s in STARTS:
        if re.search(r"(^|[.!?]\s+)" + s + r"\b", text, re.M):
            problems.append(f"{name}: sentence starts with '{s}'")
    # a hyphen between two words with spaces around it (list bullets at the line start are fine)
    if re.search("[–—]|\\S - ", re.sub(r"```.*?```", "", text, flags=re.S)):
        problems.append(f"{name}: dash used as punctuation")
    if re.search("[\U0001F300-\U0001FAFF☀-➿]", text):
        problems.append(f"{name}: emoji")
    if re.search(r"not [^.]{1,40}, but ", low):
        problems.append(f"{name}: 'not ..., but ...'")

# --- 2: code ----
code = "\n".join(p.read_text() for p in Path("src/eurofilings").glob("*.py"))
if len(re.findall(r"^class ", code, re.M)) > 1:
    problems.append("code: more than one class")
for bad in ["import abc", "from abc", "import enum", "from enum", "import logging", "Args:", "Returns:", "Optional[", "Union["]:
    if bad in code:
        problems.append(f"code: '{bad}'")
if re.search(r"^\s*@", code, re.M):
    problems.append("code: decorator")
imports = set(re.findall(r"^(?:import|from) (\w+)", code, re.M))
extra = imports - {"json", "re", "time", "pathlib", "argparse", "numpy", "pandas", "requests", "openpyxl", "eurofilings"}
if extra:
    problems.append(f"code: unexpected imports {sorted(extra)}")

print("\n".join(problems) if problems else "slop check: nothing found")
sys.exit(1 if problems else 0)
