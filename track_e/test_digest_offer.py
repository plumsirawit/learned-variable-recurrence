import gzip
import unittest
from .digest_offer import validate, encode, pin


def key(n):
    return "%064x" % n


def member(n):
    return dict(
        handle=key(n),
        name_hash=key(n),
        role="proof_supervision" if n == 1 else "context_only",
        surface=key(10),
        structural=key(11),
        family=key(12),
        source_review=key(13),
        environment=key(14),
        binding=key(n + 20),
        origins=[key(5), key(6)],
        windows=[key(7)],
        subtrees=[],
        dependencies=[],
    )


def run(rows, extra=b""):
    data = b"".join(encode(x) + b"\n" for x in rows)
    raw = gzip.compress(data) + extra
    m = dict(
        batch_id="fixture",
        kind="digest_only",
        schema="zahedi-screen/2",
        uses=[],
        screening_only=True,
        training_authorization=False,
        staging_sha256=key(1),
        projection_sha256=key(2),
        source_revisions={"fixture": "1" * 40},
        producer_commit="2" * 40,
        distinct_structural=1,
        roles=dict(proof_supervision=1, context_only=1),
        files=[
            dict(
                path="screen.jsonl.gz",
                rows=2,
                bytes=len(raw),
                sha256=pin(raw),
                uncompressed_bytes=len(data),
                uncompressed_sha256=pin(data),
            )
        ],
    )
    return validate(m, raw)


class Delivery(unittest.TestCase):
    def test_only_immutable_linked_digests(self):
        rows = [member(1), member(2)]
        self.assertEqual(run(rows), rows)
        for bad in [
            dict(name="text"),
            dict(proof="rfl"),
            dict(role="proof_supervision"),
            dict(family=key(0)),
            dict(structural=key(0)),
            dict(handle=key(1)),
            dict(windows=[]),
            dict(subtrees=[key(1)] * 2),
            dict(dependencies=["raw"]),
        ]:
            with self.assertRaises(ValueError):
                run([member(1), {**member(2), **bad}])
        with self.assertRaises(ValueError):
            run(rows, gzip.compress(b"extra"))

    def test_no_context_or_duplicate_in_return(self):
        from .screen_subset import join

        rows = [member(1), member(2)]
        valid = [key(1), key(21), key(12), "proof_supervision"]
        self.assertEqual(join(rows, [valid]), {key(1): key(21)})
        for bad in [
            valid,
            [key(2), key(22), key(12), "proof_supervision"],
            [key(2), key(22), key(12), "context_only"],
            [key(1), key(22), key(12), "proof_supervision"],
        ]:
            with self.assertRaises(ValueError):
                join(rows, [valid, bad])
