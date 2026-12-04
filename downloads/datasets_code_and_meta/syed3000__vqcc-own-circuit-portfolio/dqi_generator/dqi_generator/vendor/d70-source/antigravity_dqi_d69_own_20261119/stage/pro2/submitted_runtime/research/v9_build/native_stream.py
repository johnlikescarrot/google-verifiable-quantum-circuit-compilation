#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact native KMB gzip/FIFO transport, without an uncompressed raw cache."""
from pathlib import Path
import gzip
import hashlib
import json
import os
import stat
import subprocess
import sys
import time

NOTICE = Path(__file__).read_text().splitlines()[1][2:]
CHUNK = 1024*1024


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_receipt(path, result):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(result, indent=2)+'\n')
    temporary.replace(path)


def pump(mode, pipe, compressed, receipt):
    """A small independent process owns gzip and the exact native-byte hash."""
    began = time.monotonic()
    pipe, compressed, receipt = map(Path, (pipe, compressed, receipt))
    checksum, count = hashlib.sha256(), 0
    if mode == 'compress':
        # Open the FIFO first: subsequent output errors close the native
        # writer's reader instead of leaving it waiting for an absent peer.
        with pipe.open('rb') as source, compressed.open('wb') as raw_target:
            with gzip.GzipFile(filename='', fileobj=raw_target, mode='wb',
                               compresslevel=1, mtime=0) as target:
                for block in iter(lambda: source.read(CHUNK), b''):
                    checksum.update(block)
                    count += len(block)
                    target.write(block)
    else:
        assert mode == 'decompress'
        # Likewise, connect the native reader before checking the gzip file.
        # Malformed compressed input then gives EOF and a nonzero pump exit.
        with pipe.open('wb') as target, gzip.open(compressed, 'rb') as source:
            for block in iter(lambda: source.read(CHUNK), b''):
                checksum.update(block)
                count += len(block)
                target.write(block)
    result = dict(notice=NOTICE, status='PASS_EXACT_NATIVE_KMB_STREAM_TRANSFER', mode=mode,
                  uncompressed_sha256=checksum.hexdigest(), uncompressed_bytes=count,
                  compressed_sha256=digest(compressed), compressed_bytes=compressed.stat().st_size,
                  deterministic_gzip_header=True, seconds=time.monotonic()-began)
    write_receipt(receipt, result)


def transfer(circuit, compressed, receipt, mode, *, expected_raw=None):
    """Return (native circuit, transfer receipt), using the native KMB codec."""
    import kickmix as km
    assert mode in ('compress', 'decompress')
    compressed, receipt = Path(compressed), Path(receipt)
    compressed.parent.mkdir(parents=True, exist_ok=True)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    assert not receipt.exists(), 'Use a new transfer receipt for each native operation.'
    if mode == 'compress':
        assert circuit is not None and not compressed.exists()
    else:
        assert circuit is None and compressed.is_file()
    pipe = compressed.with_name(compressed.name+f'.{mode}.{os.getpid()}.fifo')
    assert not pipe.exists()
    os.mkfifo(pipe)
    child = subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve()),
                              '--pump', mode, str(pipe), str(compressed), str(receipt)])
    try:
        if mode == 'compress':
            circuit.to_file(str(pipe), format='kmb')
        else:
            circuit = km.Circuit.from_file(str(pipe), format='kmb')
        returncode = child.wait(timeout=600)
        assert returncode == 0, ('native_stream_pump_failed', mode, returncode)
        result = json.loads(receipt.read_text())
        assert result['status'] == 'PASS_EXACT_NATIVE_KMB_STREAM_TRANSFER'
        assert result['mode'] == mode
        assert result['compressed_sha256'] == digest(compressed)
        assert result['compressed_bytes'] == compressed.stat().st_size
        if expected_raw:
            assert result['uncompressed_sha256'] == expected_raw
        return circuit, result
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)
        if pipe.exists():
            assert stat.S_ISFIFO(pipe.stat().st_mode)
            pipe.unlink()


if __name__ == '__main__':
    assert len(sys.argv) == 6 and sys.argv[1] == '--pump'
    pump(*sys.argv[2:])
