import unittest

from cl_st1_ph1_adilson import move_duplicates


class MoveDuplicatesTest(unittest.TestCase):
    def test_overlap_and_separate_sources(self):
        base = 'cl_st1_ph1_adilson/corpus/00_sources/'
        def row(group, name, digest):
            return dict(path=base + group + '/' + name, source_group=group,
                        utf8_valid=True, sha256=digest, normalized_sha256='same')
        rows = [row('dialogos_didacticos', 'c.txt', 'b'),
                row('dialogos_didacticos', 'a.txt', 'a'),
                row('dialogos_didacticos', 'b.txt', 'b'),
                row('dialogos_espontaneos', 'a.txt', 'a')]
        moves = move_duplicates.plan(rows)
        self.assertEqual([m['kind'] for m in moves], ['normalized_duplicate', 'exact_duplicate'])
        self.assertTrue(all(m['representative'].endswith('dialogos_didacticos/a.txt') for m in moves))
        self.assertTrue(moves[1]['matching_path'].endswith('dialogos_didacticos/b.txt'))


if __name__ == '__main__':
    unittest.main()