import unittest
import torch
from . import graphs
from .data import overlap_index
from .formal import batchify, inputs, SIZES
from .kimina import messages
from .model import Decoder
from .train import END, SEP
from .verify import extract

SRC = 'import Mathlib\ntheorem ex : 1 = 1 := by sorry'


class Checks(unittest.TestCase):
    def test_protocol(self):
        for kind in ('Distill','RL'):
            system, user = messages(kind,SRC)
            self.assertEqual(system['role'],'system')
            self.assertNotIn('sorry',user['content'])
            self.assertTrue(user['content'].endswith('by\n\n```\n'))

    def test_extract(self):
        def fenced(code):
            return '```lean4\n'+code+'\n```'
        good = SRC.replace('sorry','rfl')
        self.assertEqual(extract(fenced(good),SRC),('candidate','rfl'))
        for bad in ('-- theorem ex : 1 = 1 := by rfl\nexample : True := by trivial',
                    good.replace('1 = 1','1 = 2'),good+'\naxiom cheat : False',SRC,
                    good.replace('rfl','native_decide'), good.replace('rfl','run_tac skip')):
            self.assertIsNone(extract(fenced(good)+'\n'+fenced(bad),SRC)[1])

    def test_axioms(self):
        from .dev import axiom_ok
        log = "'Int.odd_sub'' depends on axioms: [propext, Classical.choice, Quot.sound]\n"
        self.assertTrue(axiom_ok(log,"odd_sub'",0))
        self.assertFalse(axiom_ok(log,"odd_sub",0))
        self.assertFalse(axiom_ok(log.replace("propext","untrusted"),"odd_sub'",0))
        self.assertFalse(axiom_ok(log,"odd_sub'",1))

    def test_causal(self):
        m = Decoder(SIZES['small'])
        self.assertEqual(sum(p.numel() for p in m.parameters()),2263680)
        x = torch.tensor([[1,2,3],[1,2,4]])
        y = m(x)
        torch.testing.assert_close(y[0,:2],y[1,:2])
        torch.testing.assert_close(y[:,-1],m(x,last=True))

    def test_mask(self):
        x,y = batchify(inputs([('abc','xy'),('b','x')],2))
        self.assertEqual(x[0].tolist(),[98,99,SEP,120,121])
        self.assertEqual(y[0].tolist(),[-100,-100,120,121,END])
        self.assertEqual(y[1].tolist(),[-100,120,END,-100,-100])

    def test_overlap(self):
        overlap = overlap_index([dict(goal='a b c d e f g h i')])
        self.assertTrue(overlap('a b c d e f g h i j'))
        self.assertFalse(overlap('a b c d e f g h i j k'))

    def test_graph(self):
        train,dev = graphs.generate()
        self.assertFalse(set(dict(train)) & set(dict(dev)))
        self.assertTrue(all(graphs.solve(s)==t for s,t in train+dev))


if __name__ == '__main__':
    unittest.main()
