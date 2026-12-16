import hashlib
import tempfile
import unittest
from pathlib import Path

from cl_st1_ph2_adilson import select_dialogues as select_dialogs


class SelectDialogsTest(unittest.TestCase):
    def test_default_paths(self):
        self.assertEqual(select_dialogs.DEFAULT_SOURCES,
                         select_dialogs.REPO_ROOT / 'cl_st1_ph1_adilson/corpus/00_sources')
        self.assertEqual(select_dialogs.DEFAULT_OUTPUT,
                         select_dialogs.REPO_ROOT / 'cl_st1_ph2_adilson/corpus/01_dialogues')

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=select_dialogs.REPO_ROOT)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.sources = self.root / 'sources'
        for group, number in [('dialogos_didacticos', 7), ('dialogos_espontaneos', 4)]:
            for index in range(number):
                path = self.sources / group / ('nested' if index % 2 else 'other') / f'{index}.txt'
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(f'{group} {index}'.encode())

    def test_reproducible_complete_and_verified(self):
        first = self.root / 'first'
        second = self.root / 'second'
        manifest = select_dialogs.select(self.sources, first, count=3, seed=42)
        other = select_dialogs.select(self.sources, second, count=3, seed=42)
        records = manifest['records']
        self.assertEqual([(r['source'], r['sha256'],
                           Path(r['destination']).relative_to(first.relative_to(select_dialogs.REPO_ROOT)).as_posix()
                           if r['destination'] else None) for r in records],
                         [(r['source'], r['sha256'],
                           Path(r['destination']).relative_to(second.relative_to(select_dialogs.REPO_ROOT)).as_posix()
                           if r['destination'] else None) for r in other['records']])
        self.assertEqual(len(records), 11)
        self.assertEqual(sum(r['destination'] is None for r in records), 2)
        for target in ('didactic_1', 'didactic_2', 'spontaneous'):
            prefix = (first / target).relative_to(select_dialogs.REPO_ROOT).as_posix() + '/'
            self.assertEqual(sum(bool(r['destination']) and r['destination'].startswith(prefix) for r in records), 3)
        for record in records:
            self.assertFalse(Path(record['source']).is_absolute())
            data = (select_dialogs.REPO_ROOT / record['source']).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), record['sha256'])
            if record['destination']:
                self.assertFalse(Path(record['destination']).is_absolute())
                self.assertEqual((select_dialogs.REPO_ROOT / record['destination']).read_bytes(), data)

    def test_refuses_paths_outside_repository(self):
        with tempfile.TemporaryDirectory() as outside:
            with self.assertRaises(ValueError):
                select_dialogs.select(self.sources, Path(outside) / 'out', count=3)
            with self.assertRaises(ValueError):
                select_dialogs.select(Path(outside), self.root / 'out', count=3)

    def test_refuses_existing_or_overlapping_output(self):
        output = self.root / 'existing'
        output.mkdir()
        (output / 'keep').write_text('keep')
        with self.assertRaises(FileExistsError):
            select_dialogs.select(self.sources, output, count=3)
        self.assertEqual((output / 'keep').read_text(), 'keep')
        with self.assertRaises(ValueError):
            select_dialogs.select(self.sources, self.sources / 'output', count=3)

    def test_insufficient_and_unexpected_sources(self):
        with self.assertRaises(ValueError):
            select_dialogs.select(self.sources, self.root / 'out', count=4)
        self.assertFalse((self.root / 'out').exists())
        (self.sources / 'unexpected').mkdir()
        with self.assertRaises(ValueError):
            select_dialogs.select(self.sources, self.root / 'out', count=3)

    def test_symlinks_rejected(self):
        (self.sources / 'dialogos_didacticos' / 'link.txt').symlink_to('/etc/passwd')
        with self.assertRaises(ValueError):
            select_dialogs.select(self.sources, self.root / 'out', count=3)
        self.assertFalse((self.root / 'out').exists())


if __name__ == '__main__':
    unittest.main()