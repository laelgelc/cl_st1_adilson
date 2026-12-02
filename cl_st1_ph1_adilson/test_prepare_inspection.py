import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from openpyxl import load_workbook

import prepare_inspection as inspection


class PrepareInspectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.inventory = self.root / inspection.INVENTORY
        self.inventory.mkdir(parents=True)
        self.path = inspection.SOURCE / 'dialogos_didacticos' / 'nested' / 'a.txt'
        original = self.root / self.path
        original.parent.mkdir(parents=True)
        original.write_bytes(b'\xff\x00test\r\n')
        self.record = dict(path=self.path.as_posix(), source_group='dialogos_didacticos',
                           sha256=hashlib.sha256(original.read_bytes()).hexdigest(), flags=['invalid_utf8'])

    def write_inventory(self, flagged, sample):
        for name, rows in (('flagged.jsonl', flagged), ('review_sample.jsonl', sample)):
            (self.inventory / name).write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')

    def test_union_binary_copy_and_review_tables_no_overwrite(self):
        self.write_inventory([self.record, self.record], [self.record])
        self.assertEqual(inspection.prepare(root=self.root), (1, 1))
        output = self.root / inspection.OUTPUT
        copy = output / 'dialogos_didacticos/nested/a.txt'
        self.assertEqual(copy.read_bytes(), (self.root / self.path).read_bytes())
        with (output / 'review.tsv').open(encoding='utf-8', newline='') as stream:
            rows = list(csv.DictReader(stream, delimiter='\t'))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['sampled'], 'True')
        self.assertEqual(rows[0]['copy_path'], copy.relative_to(self.root).as_posix())
        self.assertEqual(rows[0]['eligibility'], 'undecided')
        self.assertEqual(rows[0]['notes'], '')
        sheet = load_workbook(output / 'review.xlsx').active
        self.assertEqual(sheet.max_row, 2)
        self.assertEqual(sheet['E2'].value, True)
        (output / 'review.tsv').write_text('decision', encoding='utf-8')
        with self.assertRaises(FileExistsError):
            inspection.prepare(root=self.root)
        self.assertEqual((output / 'review.tsv').read_text(), 'decision')

    def test_bad_records_fail_before_output(self):
        bad_rows = [dict(self.record, sha256='0' * 64),
                    dict(self.record, source_group='dialogos_espontaneos'),
                    dict(self.record, path='../outside'),
                    dict(self.record, path=self.path.as_posix().replace('/nested/', '/../'))]
        for bad in bad_rows:
            with self.subTest(bad=bad):
                self.write_inventory([bad], [])
                with self.assertRaises(ValueError):
                    inspection.prepare(root=self.root)
                self.assertFalse((self.root / inspection.OUTPUT).exists())
        self.write_inventory([self.record], [dict(self.record, flags=['different'])])
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            inspection.prepare(root=self.root)

    def test_reject_symlink_and_unsafe_output(self):
        self.write_inventory([self.record], [])
        original = self.root / self.path
        original.unlink()
        original.symlink_to(self.inventory / 'flagged.jsonl')
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            inspection.prepare(root=self.root)
        with self.assertRaises(ValueError):
            inspection.prepare(root=self.root, output=inspection.SOURCE / 'output')


if __name__ == '__main__':
    unittest.main()