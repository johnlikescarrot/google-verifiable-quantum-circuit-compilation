Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

# Overnight task: find cheaper exact rewrites of real circuit windows

Open this folder as your workspace: `/Users/asad.ali/Quantum-Kaggle/research/antigravity_fusion_windows_20261117/`. Work on your own through the night; nobody will answer questions until morning.

**What you have**
- `tasks.json`: 137 real windows from our best fusion circuit (inverse square root, 43 qubits).
  - `tasks.json["system"]` explains the exact semantics: CX/CCX/CCZ/CSWAP/HMR/conditions, the cost rule (expected executed Toffoli-like ops) and the equivalence rule. Read it first.
  - Each task has a ready `prompt`: the window's ops, its EXACT entry facts (constants, XOR relations and other relations true on every reachable state), the dead qubits/bits, its expected cost, a proven lower bound and the `headroom`.
- `checker/check_one.py`: the exact checker (stage a), our own code.
  - Run: `python3 checker/check_one.py <WINDOW_ID> proposals/<WINDOW_ID>.txt`
  - It returns `status` (valid / not_cheaper / not_equivalent / parse error ...) and the old and new expected cost.
  - It is light: one process, milliseconds to seconds per check. If plain `python3` lacks numpy, use `/usr/bin/arch -arm64 /Users/asad.ali/Quantum-Kaggle/.venv/bin/python`.

**Your job**
- For as many windows as possible, write a rewrite with strictly lower expected cost that the checker reports `valid`.
- Start with the windows with the largest `headroom` (cost minus lower bound) and largest `exp_cost`.
- Skip `W02975`; it's already solved.
- Save every attempt as `proposals/<WINDOW_ID>.txt`, run the checker on it, and iterate.

Tricks that are allowed and exact:
- use the entry facts (a constant or XOR relation can delete or merge gates);
- use dead qubits/bits;
- measurement-based uncomputation (HMR plus a conditional fix-up);
- phase-polynomial identities.

Here is the one that already worked: two CCZ sharing a control q, with phase q·(ab + ac + bc), become one CCZ plus a CZ after CX conjugation, because ab + ac + bc = (a+c)(b+c) + c.

**Rules (important)**
- Do NOT run anything heavy on this Mac: no parallel jobs, no long scripts, no simulations of the whole circuit. Only `check_one.py` runs, one at a time. The owner's laptop must stay cool.
- Don't modify `tasks.json` or `checker/`. Don't open other folders in Quantum-Kaggle, don't touch git, don't go online.
- Only rewrites that `check_one.py` reports `valid` count. Don't claim savings it didn't confirm.
- Keep `RESULTS.md` updated as you go, one line per window tried:
  `WINDOW_ID | old expected cost | best new expected cost | status | proposals file | one-line idea`.
  Put any `valid` ones at the top.

When you finish all windows, or by about 08:00 PKT, write a short summary at the top of `RESULTS.md`: how many windows were tried, how many valid, and the total expected-Toffoli saving.
