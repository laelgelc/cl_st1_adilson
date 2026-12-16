import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from openpyxl import load_workbook

from cl_st1_ph1_adilson import inventory_dialogs as inventory


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'sources'
        self.source.mkdir()

    def test_inventory_all_files_and_validation(self):
        files = {'ESP_CL_L001_D001.txt': b'\xef\xbb\xbfHello\tworld\r\n',
                 'ESP_CL_L001_D002.txt': b'hello world',
                 'ESP_CL_L001_D003.txt': b'hello world',
                 'bad.bin': b'\xff', 'empty': b'', 'spaces': b'  \n',
                 'odd.txt': 'x\u200by\ufffd\u00a0'.encode()}
        for name, data in files.items():
            (self.source / name).write_bytes(data)
        rows = inventory.build_inventory(self.source, self.root)
        by_name = {row['filename']: row for row in rows}
        self.assertEqual(len(rows), len(files))
        self.assertEqual([row['path'] for row in rows], sorted(row['path'] for row in rows))
        first = by_name['ESP_CL_L001_D001.txt']
        self.assertTrue(first['bom'])
        self.assertEqual(first['filename_identifiers_unverified'], ['ESP', 'CL', 'L001', 'D001'])
        self.assertEqual(first['word_count'], 2)
        self.assertIn('normalized_duplicate', first['flags'])
        self.assertNotIn('exact_duplicate', first['flags'])
        self.assertEqual(len(by_name['ESP_CL_L001_D002.txt']['exact_duplicate_paths']), 2)
        self.assertIn('invalid_utf8', by_name['bad.bin']['flags'])
        self.assertIsNone(by_name['bad.bin']['word_count'])
        self.assertIn('empty_file', by_name['empty']['flags'])
        self.assertIn('whitespace_only', by_name['spaces']['flags'])
        self.assertEqual(by_name['odd.txt']['unusual_characters'], {'U+00A0': 1, 'U+200B': 1, 'U+FFFD': 1})
        self.assertTrue(all(row['eligibility'] == 'undecided' for row in rows))
        self.assertEqual({name: (self.source / name).read_bytes() for name in files}, files)

    def test_exports_deterministic_and_no_overwrite(self):
        for name in ['a', 'b', 'c']:
            (self.source / name).write_text(name, encoding='utf-8')
        rows = inventory.build_inventory(self.source, self.root)
        a, b = self.root / 'a', self.root / 'b'
        inventory.export(rows, a, 2, 'seed', root=self.root)
        inventory.export(rows, b, 2, 'seed', root=self.root)
        for name in ('manifest.jsonl', 'report.json', 'review_sample.jsonl', 'flagged.jsonl'):
            self.assertEqual((a / name).read_bytes(), (b / name).read_bytes())
        self.assertEqual(len((a / 'review_sample.jsonl').read_text().splitlines()), 2)
        self.assertEqual(json.loads((a / 'report.json').read_text())['file_count'], 3)
        with self.assertRaises(ValueError):
            inventory.export(rows, a, root=self.root)
        with self.assertRaises(ValueError):
            inventory.export(rows, self.root / 'negative', -1, root=self.root)

    def test_group_reporting_sampling_and_review_signals(self):
        for group in ('dialogos_didacticos', 'dialogos_espontaneos', 'other'):
            (self.source / group).mkdir()
            (self.source / group / 'ESP_CL_L001_D001.txt').write_text(
                '\ufeff' + 'word ' * 10 + '\n', encoding='utf-8')
        (self.source / 'dialogos_didacticos' / 'ESP_CL_L001_D002.txt').write_text('short', encoding='utf-8')
        rows = inventory.build_inventory(self.source, self.root)
        short = next(row for row in rows if row['word_count'] == 1)
        self.assertIn('short_text', short['flags'])
        self.assertEqual(short['source_group'], 'dialogos_didacticos')
        normal = next(row for row in rows if row['word_count'] == 10)
        self.assertNotIn('utf8_bom', normal['flags'])
        self.assertNotIn('whitespace_review', normal['flags'])
        report = inventory.export(rows, self.root / 'out', 1, root=self.root)
        self.assertEqual(report['sources']['dialogos_didacticos']['expected_count'], 3907)
        self.assertEqual(report['sources']['dialogos_didacticos']['count_difference'], -3905)
        self.assertEqual(report['sources']['dialogos_espontaneos']['expected_count'], 1960)
        self.assertEqual(report['sources']['dialogos_espontaneos']['count_difference'], -1959)
        self.assertEqual(report['sources']['dialogos_didacticos']['length_distributions']['word_count'], {'1': 1, '10': 1})
        self.assertEqual(report['observations']['bom_files'], 3)
        self.assertEqual(report['observations']['trailing_whitespace_files'], 3)
        self.assertEqual(report['sources']['unexpected']['file_count'], 1)
        sample = (self.root / 'out' / 'review_sample.jsonl').read_text().splitlines()
        self.assertEqual(len(sample), 3)

    def test_output_must_be_inside_root(self):
        with self.assertRaises(ValueError):
            inventory.export([], self.root / '..' / 'outside-inventory', root=self.root)
        result = subprocess.run([sys.executable, str(Path(inventory.__file__)),
                                 '--output', '../outside-inventory'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('inside', result.stderr)

    def test_flagged_tables_preserve_fields_and_empty_output(self):
        (self.source / 'bad.bin').write_bytes(b'\xff')
        (self.source / '=formula').write_text('short', encoding='utf-8')
        rows = inventory.build_inventory(self.source, self.root)
        output = self.root / 'out'
        inventory.export(rows, output, root=self.root)
        with (output / 'flagged.tsv').open(encoding='utf-8', newline='') as stream:
            tsv = list(csv.DictReader(stream, delimiter='\t'))
        workbook = load_workbook(output / 'flagged.xlsx', data_only=False)
        sheet = workbook['flagged']
        values = list(sheet.values)
        self.assertEqual(list(values[0]), list(inventory.FLAGGED_COLUMNS))
        self.assertEqual(len(tsv), len(rows))
        for record, original, excel in zip(tsv, rows, values[1:]):
            self.assertEqual(record['path'], original['path'])
            self.assertEqual(json.loads(record['flags']), original['flags'])
            self.assertEqual(json.loads(record['flags']), json.loads(excel[inventory.FLAGGED_COLUMNS.index('flags')]))
        self.assertEqual(sheet.cell(2, 2).value, '=formula')
        self.assertEqual(sheet.cell(2, 2).data_type, 's')
        workbook.close()
        with self.assertRaises(ValueError):
            inventory.export_flagged_tables(rows, output)
        empty = self.root / 'empty'
        inventory.export([], empty, root=self.root)
        with (empty / 'flagged.tsv').open(encoding='utf-8', newline='') as stream:
            self.assertEqual(len(list(csv.reader(stream, delimiter='\t'))), 1)

    def test_symlinks_are_not_silently_skipped(self):
        (self.source / 'link').symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            inventory.build_inventory(self.source, self.root)

    def test_cli_rejects_source_output_overlap(self):
        result = subprocess.run([sys.executable, str(Path(inventory.__file__)),
                                 '--output', str(inventory.DEFAULT_SOURCE / 'output')],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('must not overlap', result.stderr)


if __name__ == '__main__':
    unittest.main()