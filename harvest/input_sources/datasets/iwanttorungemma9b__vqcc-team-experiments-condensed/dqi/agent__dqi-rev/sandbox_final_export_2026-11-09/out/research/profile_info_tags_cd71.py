"""Count raw Toffoli-like gates inside the INFO_TAG scopes of section streams."""
from __future__ import annotations

import json
import lzma
from collections import Counter
from pathlib import Path

ROOT = Path("/home/user/work/bundle/dqi_sections_cd71")
SECTIONS = ("extract", "unextract", "synthesis", "unsynthesis", "convert", "unconvert")
out = {"counted_gate_classes": ["CCX", "CCZ", "CSWAP"], "sections": {}}

for section in SECTIONS:
    stack: list[str] = []
    inclusive: Counter[str] = Counter()
    exclusive: Counter[str] = Counter()
    occurrences: Counter[str] = Counter()
    gates_by_tag_class: dict[str, Counter[str]] = {}
    bad_nesting = []
    total = Counter()
    with lzma.open(ROOT / f"{section}.kmx.xz", "rt") as stream:
        for line_no, line in enumerate(stream, 1):
            if line.startswith("INFO_TAG "):
                value = line.split('"', 1)[1].rsplit('"', 1)[0]
                if value.startswith("@enter:"):
                    name = value[7:]
                    stack.append(name)
                    occurrences[name] += 1
                elif value.startswith("@exit:"):
                    name = value[6:]
                    if not stack or stack[-1] != name:
                        bad_nesting.append({"line": line_no, "exit": name,
                                            "active": stack[-1] if stack else None})
                    else:
                        stack.pop()
                continue
            gate = line.split(maxsplit=1)[0] if line else ""
            if gate in ("CCX", "CCZ", "CSWAP"):
                total[gate] += 1
                for name in stack:
                    inclusive[name] += 1
                    gates_by_tag_class.setdefault(name, Counter())[gate] += 1
                if stack:
                    exclusive[stack[-1]] += 1

    out["sections"][section] = {
        "total_by_gate_class": dict(total),
        "total_toffoli_like": sum(total.values()),
        "scope_occurrences": dict(occurrences),
        "inclusive_toffoli_like_by_scope": dict(inclusive),
        "exclusive_toffoli_like_by_scope": dict(exclusive),
        "gate_classes_by_scope_inclusive": {
            name: dict(counts) for name, counts in gates_by_tag_class.items()
        },
        "bad_nesting": bad_nesting,
        "unclosed_scopes": stack,
    }

path = Path(__file__).with_name("info_tag_profile_cd71.json")
path.write_text(json.dumps(out, indent=2) + "\n")
for name, row in out["sections"].items():
    print(name, row["total_toffoli_like"], row["inclusive_toffoli_like_by_scope"])
