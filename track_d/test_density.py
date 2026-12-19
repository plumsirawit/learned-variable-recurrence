import unittest
import torch
from .density_data import dense, packed, sparse, stream
from .train import PAD, SEP, END


class TestDensity(unittest.TestCase):
    def setUp(self):
        self.gen = torch.Generator().manual_seed(123)
        self.action = torch.tensor([[[1,SEP,3,PAD],[-100,3,END,-100]],
                                    [[2,5,SEP,4],[-100,-100,4,END]]])

    def test_goals(self):
        d = dense(self.action)
        self.assertTrue(torch.equal(d[:,0],self.action[:,0]))
        self.assertEqual(d[:,1].tolist(),[[SEP,3,END,-100],[5,SEP,4,END]])
        self.assertEqual(int(self.action[0,1,0]),-100)

    def test_packed(self):
        d, rows = packed(self.action,2,self.gen)
        tokens = []
        for i in rows.tolist():
            tokens.extend([x for x in self.action[i,0].tolist() if x!=PAD]+[END])
        self.assertEqual(tokens[:-1],d[:,0].flatten().tolist())
        self.assertEqual(tokens[1:],d[:,1].flatten().tolist())
        s = sparse(d.repeat(3,1,1),torch.tensor([1,5,8]),self.gen)
        self.assertTrue(torch.equal(s[:,0],d[:,0].repeat(3,1)))
        self.assertEqual(s[:,1].ne(-100).reshape(3,-1).sum(1).tolist(),[1,5,8])
        self.assertTrue(((s[:,1]==-100)|(s[:,1]==d[:,1].repeat(3,1))).all())

    def test_repeats(self):
        x = stream(11,26,self.gen)
        self.assertEqual(len(x),26)
        for chunk in x.split(11):
            self.assertEqual(chunk.unique().numel(),len(chunk))
