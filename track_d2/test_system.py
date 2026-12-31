import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import torch

from track_d.model import Config, Decoder, parameter_count
from .allowlist import inputs
from .audit import tier
from .corpus import pairs
from .pack import BOS, EOS, RESPONSE
from .pipeline import run_one, submit
from .screen import near, signature
from .select import FLAGS
from .train import publish, stream, supervise, shape
from .sft import read


class Checks(unittest.TestCase):
    def test_cap_before_allocating(self):
        cfg = Config(16384, 768, 12, 16, 2048, 4096)
        self.assertEqual(parameter_count(cfg), 125854464)
        self.assertEqual(parameter_count(shape(4096)), 46346752)
        with patch('torch.arange', side_effect=AssertionError('allocated')):
            with self.assertRaisesRegex(ValueError, '50M'):
                Decoder(cfg)

    def test_rank_partition(self):
        data = np.arange(49, dtype='<u2')
        for rank in range(3):
            x, y = stream(data, 24, rank, 2, 4, 'cpu')
            self.assertTrue(torch.equal(x+1, y))
            self.assertEqual(x[0,0].item(), 24+8*rank)
        with self.assertRaises(ValueError):
            stream(data, 48, 0, 2, 4, 'cpu')

    def test_supervision(self):
        for ids in ([BOS, 1, RESPONSE, 8, 9, EOS], [BOS, 1, 2, RESPONSE, 9, EOS]):
            x, y = supervise([ids], 8)
            self.assertEqual(tuple(x.shape), (1, 8))
            self.assertEqual(y[0].tolist(), [-100]*ids.index(RESPONSE)+ids[ids.index(RESPONSE)+1:]+[-100]*3)
        for invalid in ([], [BOS, RESPONSE, EOS], [BOS, 1, EOS], [BOS, RESPONSE, 1, 2, 3, EOS]):
            with self.assertRaises(ValueError):
                supervise([invalid], 4)

    def test_partial_and_corrupt_save(self):
        with TemporaryDirectory() as d:
            path = Path(d)/'next.pt'
            def interrupt(payload, f):
                f.write(b'incomplete')
                raise InterruptedError()
            with patch('torch.save', interrupt):
                with self.assertRaises(InterruptedError):
                    publish(path, {})
            self.assertFalse(path.exists())
            with self.assertRaises(FileNotFoundError):
                read(path)
            old = Path(d)/'previous.pt'
            publish(old, {'step':3})
            self.assertEqual(read(old)['step'], 3)
            with self.assertRaises(FileExistsError):
                publish(old, {'step':99})
            old.write_bytes(b'bad')
            with self.assertRaises(ValueError):
                read(old)

    def test_bad_sources(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'unknown'
            p.write_text('[]')
            for fn in (pairs, inputs):
                with self.assertRaises(ValueError):
                    fn(p)

    def test_screen(self):
        raw = np.random.default_rng(7).bytes(6000)
        a = set(signature(raw))
        self.assertTrue(near(a, set(signature(raw+b'edit'))))
        self.assertFalse(near(a, set(signature(raw[::-1]))))
        self.assertTrue(FLAGS.search(b'see MiniF2F.'))
        self.assertEqual(tier(b'theorem proof '*8), 'proof_cues')

    def test_no_generated_code(self):
        with TemporaryDirectory() as d:
            db = Path(d)/'q'
            submit(db, dict(action='sorry'))
            with patch('subprocess.run', side_effect=AssertionError('executed')):
                with self.assertRaises(ValueError):
                    run_one(db, Path('unused'))

    def test_record_accounting(self):
        root = Path(__file__).resolve().parents[1]/'reports/track_d2/evidence'
        raw = json.loads((root/'audit.json').read_text())
        selection = json.loads((root/'selection.json').read_text())
        self.assertEqual(raw['proof_cues_tokens'], sum(selection[k] for k in
                         ('tokens', 'marker_tokens','duplicate_doc_tokens')))
        self.assertLessEqual(selection['full_blocks']*2048, selection['tokens'])


if __name__ == '__main__':
    unittest.main()
