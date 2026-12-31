import unittest
from checkpoint import review_lists


class EditorialQueueTests(unittest.TestCase):
    def test_boundaries_and_missing_files(self):
        rows = [dict(id=str(n), detail='a ' * n) for n in (249, 250, 350, 351)]
        rows[0]['photo'] = {'src': 'photos/249.jpg'}
        queue = {r['id']: 'compare_sources' for r in rows}
        queue['250'] = 'missing_primary'
        tasks = review_lists(rows, queue, {'249': ['need_other_domain'],
                                          '351': ['review_source_change']})
        self.assertEqual(tasks['short_detail'], ['249'])
        self.assertEqual(tasks['long_detail'], ['351'])
        self.assertEqual(tasks['missing_cover'], ['250', '350', '351'])
        self.assertEqual(tasks['cover_needs_review'], ['249'])
        self.assertEqual(tasks['visit_sources_needed'], ['249', '250'])
        self.assertEqual(tasks['visit_changes'], ['351'])
        with self.assertRaises(ValueError):
            review_lists(rows[:-1], queue, {})
