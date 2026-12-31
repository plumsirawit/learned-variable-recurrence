from collections import Counter
from unittest import TestCase
from .custody.reuse import classify, dispositions


class Reuse(TestCase):
    row = dict(names=["self", "lib"], family=1, role="proof_supervision")

    def test_only_citations(self):
        for location in "SPB":
            target, first = classify(self.row, location, Counter(type=8), {"lib"})
            self.assertEqual(first, location == "P")
            self.assertFalse(any(target.values()))

    def test_no_self_or_similarity_bypass(self):
        for name, surface, types in ((True,0,8),(False,1,8),(False,2,8),(False,4,8),
                                     (False,0,9),(False,0,10),(False,0,12)):
            flags = Counter(surface=surface, type=types)
            target, _ = classify(self.row, "P", flags, {"self","lib"} if name else {"lib"})
            expected = "target_overlap" if types & 4 else "hold"
            self.assertEqual(dispositions([self.row]*2, [target,Counter()]), [expected]*2)

    def test_bad_attribution(self):
        for tags, hits in (("",{"lib"}),("X",{"lib"}),("P",{"other"}),("P",set())):
            with self.assertRaises(ValueError):
                classify(self.row, tags, Counter(type=8), hits)

    def test_reviewed_scope_only(self):
        from .custody.external import INDEX, POLICY, targets
        old = [self.row]
        cand = dict(manifest="a", source_revisions={"lib":"rev"},
                    loader="69f33021363ef1105bec540a25009e03149f9e3dcd14da8ec0644b0151b07b98")
        approved = {"a":cand["source_revisions"]}
        self.assertEqual(targets(cand, old, INDEX, {}), (old,{}))
        out, meta = targets(cand, old, INDEX, approved)
        self.assertEqual(out[0]["names"], ["self"])
        self.assertEqual(old[0]["names"], ["self","lib"])
        self.assertEqual(meta["reference_policy"], POLICY)
        for rows, index, approvals in ((old, "wrong", approved), (old,INDEX,{"a":{}}),
                                       ([dict(self.row,names=[])],INDEX,approved)):
            with self.assertRaises(ValueError):
                targets(cand, rows, index, approvals)
