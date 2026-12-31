import unittest
from propose_updates import general_rate, supporting_pages


class PriceTests(unittest.TestCase):
    def test_restricted_offers(self):
        for line in ('Free entry', 'Free entry for up to six children',
                     'Art Pass - Free entry', 'Free entry for the principal floor',
                     'Members enjoy free entry', 'Free entry with a group'):
            self.assertFalse(general_rate(line, '0'))
        self.assertFalse(general_rate('Cost £4 per child (accompanying adults free)', '4'))
        self.assertTrue(general_rate('General admission is free.', '0'))
        self.assertTrue(general_rate('Adult: £14.00', '14'))
        self.assertFalse(general_rate('Adult: £14.50', '14'))

    def test_exact_source(self):
        a = dict(url='https://a.example/visit', status='fetched', evidence=['Adult £12'])
        b = dict(a, url='https://b.example')
        row = dict(official_source=a['url'], sources=[a,b])
        self.assertEqual(len(supporting_pages(row, '12')), 2)
        b['evidence'] = ['Child £12 with an adult']
        self.assertFalse(supporting_pages(row, '12'))
        b['evidence'] = a['evidence']
        row['official_source'] = 'https://a.example/other'
        self.assertFalse(supporting_pages(row, '12'))
