from collections import Counter
from unittest import TestCase

from .supply_live import reconcile_visible


class CrossOfferTests(TestCase):
    def test_distinct_roles(self):
        proof = dict(admitted=Counter(records=3, input=10, answer=8))
        source = dict(admitted=Counter(records=3, input=18, answer=0))
        packed = Counter(records=2, duplicates=1, content=13)
        reconcile_visible(proof, packed + Counter(labels=7), True)
        reconcile_visible(source, packed, False)
        self.assertEqual(proof["cross_offer_duplicate"], Counter(records=1, input=2, answer=3))
        self.assertEqual(source["cross_offer_duplicate"], Counter(records=1, input=5))
        self.assertEqual(proof["admitted"]["answer"], 5)

    def test_count_or_token_drift(self):
        for records, content, duplicates in [(2, 13, 0), (3, 17, 0), (2, 25, 1)]:
            with self.assertRaises(ValueError):
                reconcile_visible(
                    dict(admitted=Counter(records=3, input=18)),
                    Counter(records=records, content=content, duplicates=duplicates),
                    False,
                )
