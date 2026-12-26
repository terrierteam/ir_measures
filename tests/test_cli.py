import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from ir_measures.__main__ import main_cli


class TestCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.qrels = Path(tmp.name) / 'qrels'
        self.run_file = Path(tmp.name) / 'run'
        self.qrels.write_text('q 0 a 0\nq 0 b 3\n')
        self.run_file.write_text('q Q0 a 1 2 run\nq Q0 b 2 1 run\n')

    def cli(self, *args):
        argv = ['ir_measures', str(self.qrels), str(self.run_file), *args]
        with patch.object(sys, 'argv', argv), redirect_stdout(io.StringIO()) as output:
            main_cli()
        return output.getvalue()

    def test_default_cutoff_preserves_parameters_and_explicit_depths(self):
        expected = ['nDCG@1000', 'nDCG@20', 'P@5', 'AP@1000', 'P(rel=3)@1000', 'AP(rel=3)@1000']
        result = self.cli('-M', '1000', 'nDCG nDCG@20 P@5', 'AP', 'P(rel=3)', 'AP(rel=3)')
        self.assertEqual([row.split('\t')[0] for row in result.splitlines()], expected)
        self.assertEqual(result, self.cli(*expected))

    def test_default_cutoff_does_not_truncate_the_run(self):
        result = self.cli('-M', '1', '-q', '-n', '-o', 'jsonl',
                          'AP', 'P(cutoff=2)', 'SetR', 'NumRet', 'IPrec@0.5')
        rows = [json.loads(line) for line in result.splitlines()]
        self.assertEqual({row['query_id'] for row in rows}, {'q'})
        self.assertEqual({row['measure']: row['value'] for row in rows}, {
            'AP@1': 0., 'P@2': 0.5, 'SetR': 1., 'NumRet': 2., 'IPrec@0.5': 0.5,
        })

    def test_deduplicate_after_applying_default(self):
        self.assertEqual(self.cli('-M', '2', 'MAP', 'AP@2', 'P', 'P@2'), self.cli('AP@2', 'P@2'))

    def test_without_default_cutoff(self):
        self.assertEqual(self.cli('AP', 'SetR'), 'AP\t0.5000\nSetR\t1.0000\n')

    def test_invalid_default_cutoff(self):
        for value in ('0', '-1'):
            with self.subTest(value=value):
                with redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as ex:
                    self.cli('-M', value, 'AP')
                self.assertEqual(ex.exception.code, 2)
                self.assertIn('positive', err.getvalue())
