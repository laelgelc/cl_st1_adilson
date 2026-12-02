import csv
import json
from pathlib import Path
import tempfile
import unittest

from openpyxl import load_workbook

import inventory_dialogs
import prepare_candidates as candidates


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / candidates.SOURCE
        self.inventory = self.root / candidates.INVENTORY
        self.inventory.mkdir(parents=True)

    def add(self, group, name, data):
        path = self.source / group / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def manifest(self, rows):
        (self.inventory / 'manifest.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')

    def test_components_overlap_and_flag_precedence(self):
        rows = {
            'a': dict(sha256='x', normalized_sha256='1', flags=['invalid_utf8']),
            'b': dict(sha256='x', normalized_sha256='2', flags=[]),
            'c': dict(sha256='y', normalized_sha256='2', flags=[]),
            'd': dict(sha256='z', normalized_sha256='3', flags=['whitespace_only']),
            'e': dict(sha256='z', normalized_sha256='3', flags=['unusual_characters']),
        }
        result = candidates.classify(rows)
        self.assertEqual(result['a'], ('for_rejection', 'invalid_utf8', 'b'))
        self.assertEqual(result['b'], ('for_eligibility', 'provisional', 'b'))
        self.assertEqual(result['c'], ('for_rejection', 'duplicate', 'b'))
        self.assertEqual(result['e'], ('for_rejection', 'unusual_characters', 'd'))
        self.assertEqual(result, candidates.classify(dict(reversed(list(rows.items())))))

    def test_copies_register_and_no_overwrite(self):
        a = self.add('dialogos_didacticos', 'a.txt', b'Hello world\r\n')
        b = self.add('dialogos_espontaneos', 'b.txt', b'hello   world\n')
        c = self.add('dialogos_didacticos', 'c.txt', b'\xff\x00')
        originals = {p: p.read_bytes() for p in (a, b, c)}
        self.manifest(inventory_dialogs.build_inventory(self.source, self.root))
        counts = candidates.prepare(root=self.root)
        self.assertEqual(counts, {'for_eligibility': 1, 'for_rejection': 2})
        output = self.root / candidates.OUTPUT
        with (output / 'review.tsv').open(encoding='utf-8', newline='') as stream:
            rows = list(csv.DictReader(stream, delimiter='\t'))
        self.assertEqual([r['original_path'] for r in rows], sorted(r['original_path'] for r in rows))
        for row in rows:
            original = self.root / row['original_path']
            self.assertEqual((self.root / row['copy_path']).read_bytes(), originals[original])
            self.assertEqual(original.read_bytes(), originals[original])
            self.assertEqual(row['eligibility'], 'undecided')
        self.assertEqual(load_workbook(output / 'review.xlsx').active.max_row, 4)
        with self.assertRaises(FileExistsError):
            candidates.prepare(root=self.root)

    def test_invalid_manifest_fails_before_output(self):
        self.add('dialogos_didacticos', 'a.txt', b'hello')
        rows = inventory_dialogs.build_inventory(self.source, self.root)
        bad = [dict(rows[0], flags=['empty_file']), dict(rows[0], flags=['unreadable_file']),
               dict(rows[0], source_group='unexpected'), dict(rows[0], sha256='0' * 64),
               dict(rows[0], path='../bad')]
        for row in bad:
            with self.subTest(row=row):
                self.manifest([row])
                with self.assertRaises(ValueError):
                    candidates.prepare(root=self.root)
                self.assertFalse((self.root / candidates.OUTPUT).exists())
        self.manifest([])
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            candidates.prepare(root=self.root)
        self.manifest(rows * 2)
        with self.assertRaisesRegex(ValueError, 'Duplicate manifest'):
            candidates.prepare(root=self.root)


if __name__ == '__main__':
    unittest.main()