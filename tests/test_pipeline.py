import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('analyze', ROOT / 'scripts/analyze.py')
analyze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyze)


def candidate(path, extra=None, dqi=b'dqi'):
    with zipfile.ZipFile(path, 'w') as z:
        for name, value in {'invsqrt.kmb': b'inv', 'dqi.kmb': dqi,
                            'dfthcsos/angle_k_0.kmb': b'angle',
                            'dfthcsos/submission.npz': b'table'}.items():
            z.writestr(name, value)
        if extra:
            z.writestr(extra, 'bad')


class PipelineTest(unittest.TestCase):
    def test_rejects_unsafe_extra_and_noncontiguous(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'submission.zip'
            candidate(p, '../escape')
            with self.assertRaises(ValueError):
                analyze.inspect_archive(p)
            candidate(p, 'dfthcsos/angle_k_2.kmb')
            with self.assertRaises(ValueError):
                analyze.inspect_archive(p)

    def test_ambiguous_candidates_fail_closed_and_report(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            output = root / 'downloaded' / 'outputs'
            output.mkdir(parents=True)
            candidate(output / 'submission1.zip')
            candidate(output / 'submission2.zip', dqi=b'different')
            report, result = root / 'report.json', root / 'result.zip'
            cmd = [sys.executable, str(ROOT / 'scripts/analyze.py'), '--downloaded', str(root / 'downloaded'), '--report', str(report), '--out', str(result)]
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertFalse(result.exists())
            self.assertIn('Multiple different', json.loads(report.read_text())['error'])
            self.assertEqual(subprocess.run(cmd + ['--select', str(output / 'submission2.zip')], capture_output=True).returncode, 0)
            self.assertEqual(result.read_bytes(), (output / 'submission2.zip').read_bytes())

    def test_missing_verifiers_is_failure(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'submission.zip'
            candidate(p)
            cmd = [sys.executable, str(ROOT / 'scripts/verify_submission.py'), '--submission', str(p), '--competition-data', t]
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)


if __name__ == '__main__':
    unittest.main()
