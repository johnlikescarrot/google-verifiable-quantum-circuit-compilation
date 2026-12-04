import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from scripts.collect_kernels import collect


class Api:
    def __init__(self, count=10): self.count = count
    def kernels_list(self, **kwargs):
        assert kwargs['sort_by'] == 'scoreDescending'
        return [SimpleNamespace(ref=f'user/kernel-{i}') for i in range(self.count)]
    def kernels_pull(self, ref, path, metadata):
        Path(path).mkdir(parents=True)
        (Path(path) / 'metadata.json').write_text('{}')
    def kernels_output(self, ref, path, force):
        if ref.endswith('-3'): raise RuntimeError('sensitive message')
        Path(path).mkdir(parents=True)


class TestCollect(unittest.TestCase):
    def test_partial_results_and_redacted_errors(self):
        with tempfile.TemporaryDirectory() as d:
            failures = collect(Api(), d)
            data = json.loads((Path(d) / 'manifest.json').read_text())
            self.assertEqual(len(data['kernels']), 10)
            self.assertEqual(len(failures), 1)
            self.assertNotIn('sensitive message', json.dumps(data))
            self.assertEqual(data['kernels'][4]['output'], 'ok')
    def test_fewer_than_ten_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(collect(Api(2), d))


if __name__ == '__main__': unittest.main()
