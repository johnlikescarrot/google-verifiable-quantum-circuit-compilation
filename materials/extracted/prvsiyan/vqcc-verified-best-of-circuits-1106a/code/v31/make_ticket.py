"""Write a DQI ticket: the given .kmb with one INFO_TAG op appended whose text is 'reroll:<label>' (no gate change).
Our own implementation of the layout described in the ThemBones notebook (Apache-2.0). usage: make_ticket.py IN.kmb LABEL OUT.kmb"""
import sys, struct, hashlib
src, label, dst = sys.argv[1:4]
buf = open(src, 'rb').read()
MAGIC = bytes.fromhex('d750c7d5c329d326e3cc9f6834f2b8bf')
assert buf[:16] == MAGIC
head = struct.unpack_from('<4I', buf, 16); counts = list(struct.unpack_from('<9Q', buf, 32))
assert head[0] == 2
pkts, pos = [], 104
while pos < len(buf):
    t, n = struct.unpack_from('<QQ', buf, pos); pkts.append((t, pos + 16, n)); pos += 16 + n
assert pos == len(buf) and [p[0] for p in pkts].count(1) == 1 and [p[0] for p in pkts].count(11) == 1
tag = ('reroll:' + label).encode()
out = bytearray(MAGIC) + struct.pack('<4I', *head)
counts[0] += 1; counts[7] += 1; counts[8] += len(tag)
out += struct.pack('<9Q', *counts)
for t, off, n in pkts:
    body = buf[off:off + n]
    if t == 1:
        body = body + bytes([0x06])
    elif t == 11:
        k = struct.unpack_from('<Q', body, 0)[0]
        ends = list(struct.unpack_from(f'<{k}Q', body, 8)); data = body[8 + 8 * k:]
        assert (ends[-1] if ends else 0) == len(data)
        ends.append(len(data) + len(tag))
        body = struct.pack('<Q', k + 1) + struct.pack(f'<{k + 1}Q', *ends) + data + tag
    out += struct.pack('<QQ', t, len(body)) + body
open(dst, 'xb').write(out)
print(label, len(out), hashlib.sha256(out).hexdigest())
