# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Check the own kmb reader: rebuild kmx lines from the SOA arrays and compare with kickmix's
own kmx export of the same file (non-metadata ops)."""
import sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmbsoa import read_kmb, operand_index, NAMES, HAS_COND
from kmscan import parse_kmx

d = read_kmb(sys.argv[1])
ops = [o for o in parse_kmx(sys.argv[2]) if o.name not in ('REGISTER', 'APPEND_TO_REGISTER')]
t = d['type']
ix = operand_index(t)
lines = []
for k in range(len(t)):
    ty = int(t[k]); base = ty & ~HAS_COND
    name = NAMES[base] if base != 0x01 or not (ty & HAS_COND) else 'PUSH_CONDITION'
    if ty == 0x81:
        lines.append('PUSH_CONDITION if b%d' % d['bc'][ix['ic'][k]]); continue
    parts = [name]
    if ix['is3'][k]:
        j = ix['i3'][k]; parts += ['q%d' % d['qqq0'][j], 'q%d' % d['qqq1'][j], 'q%d' % d['qqq2'][j]]
    elif ix['is2'][k]:
        j = ix['i2'][k]; parts += ['q%d' % d['qq0'][j], 'q%d' % d['qq1'][j]]
    elif ix['is1'][k]:
        parts += ['q%d' % d['q0'][ix['i1'][k]]]
    if ix['hasb'][k]:
        parts += ['b%d' % d['b0'][ix['ib'][k]]]
    if ix['hasc'][k]:
        parts += ['if', 'b%d' % d['bc'][ix['ic'][k]]]
    lines.append(' '.join(parts))
mism = [(i, a, b.line) for i, (a, b) in enumerate(zip(lines, ops)) if a != b.line and not b.line.startswith('Z_POW')]
print('ops', len(lines), len(ops), 'mismatches (excluding Z_POW angle text)', len(mism), mism[:5])
