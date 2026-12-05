#!/usr/bin/env python3
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
# AI-assisted (Claude, Anthropic), under the repository owner's direction.
"""loader_lookup (C59 S4): bounded lookup tools over a loader's two-layer IR, for a model with a small context.

The model sees a short summary and asks for what it needs. Every answer is exact (computed from the IR JSON written
by loader_ir) and short. Standard library only, so it runs anywhere the IR JSON is.

    tools = make_tools(IR_DIR)          # IR_DIR holds <loader key>.json (loader_ir records)
    # -> plain Python functions with type hints and docstrings, usable as LLM tools:
    summary(loader), list_features(loader, role, page), show_feature(loader, name), show_form(loader, name),
    show_readout(loader, word, bit), evaluate_words(loader, address, previous_words), bit_support(loader, word, bit)

bit_support needs the chain's previous words for each address: CHAIN_DIR/<loader key>.json holds a list of 2048
lists (the words the previous loader in the family leaves at each address; zeros for the first loader). By default
CHAIN_DIR is IR_DIR's sibling `chainprev`. Without that file the tool says so rather than guessing.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

PAGE = 40


NADDR = 2048
NSEL = 11


def _flip_masks():
    """For each address bit i, the bitset (over addresses) of addresses with bit i clear."""
    return [sum(1 << a for a in range(NADDR) if not (a >> i) & 1) for i in range(NSEL)]


def _support(v, zero_masks):
    """Address bits whose flip changes the boolean function v (a bitset over the 2048 addresses)."""
    out = []
    for i, m0 in enumerate(zero_masks):
        s = 1 << i
        flipped = ((v & m0) << s) | ((v >> s) & m0)
        if flipped != v:
            out.append(i)
    return out


def make_tools(ir_dir, chain_dir=None):
    ir_dir = Path(ir_dir)
    chain_dir = Path(chain_dir) if chain_dir is not None else ir_dir.parent / "chainprev"
    zero_masks = _flip_masks()

    @lru_cache(maxsize=64)
    def load(loader: str) -> dict:
        p = ir_dir / f"{loader}.json"
        if not p.is_file():
            raise KeyError(f"unknown loader {loader!r}")
        return json.loads(p.read_text())

    def _feat(rec, name):
        for f in rec["features"]:
            if f["name"] == name:
                return f
        return None

    def summary(loader: str) -> str:
        """Short summary of a chemistry loader: qubits, Toffoli gates, word widths, how many ANDs it computes (cached
        or written as products), their roles, and how many read the previous loader's words."""
        rec = load(loader)
        c, s = rec["circuit"], rec["summary"]
        return (f"loader {loader}: {c['qubits']} qubits, {c["toffolis"]} Toffoli gates, {c['cnots']} CNOTs. "
                f"Inputs: address bits x0..x10 and previous-word bits o<w>_<b> (word w, bit b; zero for the first "
                f"loader). Output words: widths {rec['word_bits']}. ANDs: {s['features']} = {s['cached']} cached + "
                f"{s['products']} products; roles {s['roles']}; {s['reading_previous_words']} read the previous words "
                f"(directly or through an earlier AND). Each new word bit is an XOR of columns [1, x, o, ANDs] "
                f"(use show_readout); each AND is (linear form) & (linear form) (use show_feature).")

    def list_features(loader: str, role: str = "", page: int = 0) -> str:
        """List the loader's ANDs in circuit order, 40 per page: name, kind, role, degree in the address bits, and
        whether it reads the previous words. role filters by 'high cache', 'low cache', 'mixed cache' or 'product'."""
        rec = load(loader)
        fs = [f for f in rec["features"] if not role or f["role"] == role]
        part = fs[page * PAGE:(page + 1) * PAGE]
        lines = [f"{f['name']}: {f['kind']}, {f['role']}, degree {f['degree']}"
                 + (", reads previous words" if f["reads_previous_words"] else "") for f in part]
        return f"{len(fs)} ANDs{(' with role ' + role) if role else ''}; page {page} of {max(0, (len(fs) - 1) // PAGE)}:\n" + "\n".join(lines)

    def show_feature(loader: str, name: str) -> str:
        """One AND: its two input linear forms (XORs of 1, x_i, o<w>_<b>, named forms L<n> and earlier ANDs), kind,
        role, degree, the address bits its value depends on, and whether it reads the previous words."""
        f = _feat(load(loader), name)
        if f is None:
            return f"no AND named {name!r}"
        return (f"{name} = ({f['inputs'][0]}) & ({f['inputs'][1]}); {f['kind']}, {f['role']}, degree {f['degree']}, "
                f"depends on {', '.join(f['support']) or 'no address bit'}"
                + ("; reads previous words" if f["reads_previous_words"] else ""))

    def show_form(loader: str, name: str) -> str:
        """A named linear form L<n>: the XOR of terms it stands for."""
        for f in load(loader)["linear_forms"]:
            if f["name"] == name:
                return f"{name} = " + " ^ ".join(f["terms"])
        return f"no linear form named {name!r}"

    def show_readout(loader: str, word: int, bit: int) -> str:
        """The new value of bit `bit` of word `word`: the XOR of these columns (1, address bits, previous-word bits,
        ANDs)."""
        rec = load(loader)
        cols = rec["readout"]["columns"]
        for r in rec["readout"]["rows"]:
            if r["word"] == word and r["bit"] == bit:
                return f"word_{word} bit {bit} = " + " ^ ".join(cols[j] for j in r["terms"])
        return f"no output bit word {word} bit {bit}"

    def evaluate_words(loader: str, address: int, previous_words: list[int]) -> list[int]:
        """Evaluate the loader exactly at one address (0..2047) given the previous loader's words (a list with one
        integer per word; zeros for the first loader). Returns the new words."""
        rec = load(loader)
        cols = rec["readout"]["columns"]
        forms = {f["name"]: f["terms"] for f in rec["linear_forms"]}
        v = {"1": 1}
        for i in range(11):
            v[f"x{i}"] = (int(address) >> i) & 1
        for w, width in enumerate(rec["word_bits"]):
            for b in range(width):
                v[f"o{w}_{b}"] = (int(previous_words[w]) >> b) & 1 if w < len(previous_words) else 0

        def ev(txt):
            x = 0
            for t in txt.split(" ^ "):
                t = t.strip()
                for u in (forms[t] if t in forms else ([t] if t and t != "0" else [])):
                    x ^= v[u]
            return x
        for f in rec["features"]:
            v[f["name"]] = ev(f["inputs"][0]) & ev(f["inputs"][1])
        bits = [sum(v[cols[j]] for j in r["terms"]) & 1 for r in rec["readout"]["rows"]]
        out, i = [], 0
        for w in rec["word_bits"]:
            out.append(sum(bits[i + j] << j for j in range(w)))
            i += w
        return out

    @lru_cache(maxsize=64)
    def _chain_bits(loader: str):
        """Every new word bit as a bitset over the 2048 addresses, on the family's chain."""
        p = chain_dir / f"{loader}.json"
        if not p.is_file():
            return None
        prev = json.loads(p.read_text())
        rec = load(loader)
        cols = rec["readout"]["columns"]
        forms = {f["name"]: f["terms"] for f in rec["linear_forms"]}
        full = (1 << NADDR) - 1
        v = {"1": full}
        for i in range(NSEL):
            v[f"x{i}"] = full ^ zero_masks[i]
        for w, width in enumerate(rec["word_bits"]):
            for b in range(width):
                v[f"o{w}_{b}"] = sum(1 << a for a in range(NADDR) if w < len(prev[a]) and (prev[a][w] >> b) & 1)

        def ev(txt):
            x = 0
            for t in txt.split(" ^ "):
                t = t.strip()
                for u in (forms[t] if t in forms else ([t] if t and t != "0" else [])):
                    x ^= v[u]
            return x
        for f in rec["features"]:
            v[f["name"]] = ev(f["inputs"][0]) & ev(f["inputs"][1])
        bits = {}
        for r in rec["readout"]["rows"]:
            x = 0
            for j in r["terms"]:
                x ^= v[cols[j]]
            bits[(r["word"], r["bit"])] = x
        return bits

    def bit_support(loader: str, word: int, bit: int) -> list[int]:
        """Which address bits (0..10) bit `bit` of new word `word` depends on, on the family's chain (the previous
        words are the ones the previous loader leaves at each address, so they change with the address too). Exact:
        evaluates the loader on all 2048 addresses and flips each address bit. Returns a sorted list."""
        bits = _chain_bits(loader)
        if bits is None:
            raise KeyError(f"no chain table for loader {loader!r}: bit_support needs the previous loader's words")
        if (int(word), int(bit)) not in bits:
            raise KeyError(f"no output bit word {word} bit {bit}")
        return _support(bits[(int(word), int(bit))], zero_masks)

    return [summary, list_features, show_feature, show_form, show_readout, evaluate_words, bit_support]
