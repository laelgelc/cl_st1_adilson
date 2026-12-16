import json
from pathlib import Path
import tempfile
import unittest

from cl_st1_ph1_adilson import repair_unusual_characters as repair


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'sources' / 'dialogos_didacticos'
        self.source.mkdir(parents=True)

    def add(self, name, text):
        data = b'\xef\xbb\xbf' + text.encode('utf-8')
        path = self.source / name
        path.write_bytes(data)
        return {'path': path.relative_to(self.root).as_posix(), 'source_group': 'dialogos_didacticos',
                'sha256': repair.sha256(data), 'flags': ['unusual_characters']}

    def test_strict_codecs_and_bom(self):
        rows = [self.add('one.txt', 'tÃ­a Â¿'), self.add('two.txt', 'â€¦'),
                self.add('three.txt', 'Ã\x81')]
        original = [(self.root / r['path']).read_bytes() for r in rows]
        out = self.root / 'out'
        result = repair.prepare(rows, self.root / 'sources', out, self.root)
        self.assertEqual([r['method'] for r in result], ['latin-1', 'cp1252', 'latin-1'])
        self.assertEqual([(out / r['copy_path']).read_bytes().decode('utf-8-sig') for r in result],
                         ['tía ¿', '…', 'Á'])
        self.assertEqual([(self.root / r['path']).read_bytes() for r in rows], original)
        self.assertTrue(all(r['review_status'] == 'pending' for r in result))
        self.assertEqual(len((out / 'repairs.jsonl').read_text().splitlines()), 3)
        self.assertTrue((out / 'changes.diff').exists())
        with self.assertRaises(ValueError):
            repair.prepare(rows, self.root / 'sources', out, self.root)

    def test_unrepairable_and_stale_fail_without_output(self):
        row = self.add('one.txt', 'mixed á and Ã­')
        with self.assertRaises(ValueError):
            repair.prepare([row], self.root / 'sources', self.root / 'out', self.root)
        self.assertFalse((self.root / 'out').exists())
        row['sha256'] = 'bad'
        with self.assertRaises(ValueError):
            repair.prepare([row], self.root / 'sources', self.root / 'out', self.root)

    def test_reject_unsafe_paths_and_duplicates(self):
        row = self.add('one.txt', 'tÃ­a')
        with self.assertRaises(ValueError):
            repair.prepare([row, row], self.root / 'sources', self.root / 'out', self.root)
        row['path'] = '../outside'
        with self.assertRaises(ValueError):
            repair.prepare([row], self.root / 'sources', self.root / 'out', self.root)


if __name__ == '__main__':
    unittest.main()