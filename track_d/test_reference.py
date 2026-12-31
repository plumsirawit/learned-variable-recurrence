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

    def test_script(self):
        from .replay_mixed import body
        def run(t):
            return body('```lean4\n'+SRC.replace('sorry',t)+'\n```',SRC)
        self.assertEqual(run('\n  have h : 1 = 1 := by rfl\n  exact h')[0],'candidate')
        for t in ('native_decide','sorry','exact sorryAx','run_tac skip','rfl\n#eval 0',
                  'rfl\nset_option maxHeartbeats 0','rfl\naxiom falsehood : False'):
            self.assertIsNone(run(t)[1])

    def test_valid(self):
        from .valid import candidate
        def run(t):
            return candidate('```lean4\n'+SRC.replace('sorry',t)+'\n```',SRC)
        self.assertEqual(run('have hx1 : 1 = 1 := by rfl\n  exact hx1')[0],'candidate')
        for t in ('native_decide','sorry','admit','exact sorryAx','run_tac skip','rfl\n#eval 1',
                  'rfl\nset_option maxHeartbeats 0','rfl\naxiom falsehood : False','rfl\nend'):
            self.assertIsNone(run(t)[1])

    def test_axioms(self):
        from .dev import axiom_ok
        log = "'Int.odd_sub'' depends on axioms: [propext, Classical.choice, Quot.sound]\n"
        self.assertTrue(axiom_ok(log,"odd_sub'",0))
        self.assertTrue(axiom_ok(log.replace(", ",",\n ")+"lint message\n","_root_.Int.odd_sub'",0))
        self.assertFalse(axiom_ok(log+log,"odd_sub'",0))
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

    def test_packed(self):
        from .gpu_fit import pack
        rows = inputs([('x'*1000,'t'*63),('abc','d'),('λ','lemma')],704)
        data,lens = pack(rows)
        self.assertEqual(lens.tolist(),[768,5,8])
        idx = torch.tensor([2,1])
        a,b = data[idx,:,:int(lens[idx].max())].long().unbind(1)
        x,y = batchify([rows[2],rows[1]])
        self.assertTrue(torch.equal(a,x) and torch.equal(b,y))

    def test_characters(self):
        from .chars import Alphabet
        a = Alphabet('ℤλ')
        s = 'ℤλ∈α -> test'
        self.assertEqual(a.decode(a.encode(s)),s)
        self.assertIsNone(a.example('x','a'*128))
        self.assertEqual(a.example('λ','a'),([260,SEP,97],[-100,97,END]))

    def test_joint(self):
        from .gpu_fit import losses
        x,y = batchify(inputs([('abc','xy'),('b','x')],3))
        logits = torch.randn(*x.shape,259)
        j,raw,n = losses(logits,x,y,True)
        t,base,m = losses(logits,x,y,False)
        torch.testing.assert_close(raw,base)
        self.assertEqual(int(n),5)
        self.assertEqual(n,m)
        lm = torch.nn.functional.cross_entropy(logits[0,:2],x[0,1:3])
        torch.testing.assert_close(j,t+.25*lm)

    def test_mask(self):
        x,y = batchify(inputs([('abc','xy'),('b','x')],2))
        self.assertEqual(x[0].tolist(),[98,99,SEP,120,121])
        self.assertEqual(y[0].tolist(),[-100,-100,120,121,END])
        self.assertEqual(y[1].tolist(),[-100,120,END,-100,-100])

    def test_objective(self):
        from .formal import objective
        x = torch.randn(2,3,5)
        y = torch.tensor([[1,2,3],[4,-100,-100]])
        for mode in ('byte','action'):
            full, _ = objective(x,y,4,2,mode)
            pieces = sum(objective(x[i:i+1],y[i:i+1],4,2,mode)[0] for i in range(2))
            torch.testing.assert_close(full, pieces)
            if mode=='byte':
                torch.testing.assert_close(full,torch.nn.functional.cross_entropy(x.flatten(0,1),y.flatten()))

    def test_demo_match(self):
        import json
        from unittest.mock import patch, MagicMock
        from . import demos
        fake = MagicMock()
        fake.read_text.return_value = json.dumps(dict(pool=[(str(i),['rfl','simp']) for i in range(64)]))
        fake.read_bytes.return_value = b'fixture'
        data = [('left','rfl'), ('right','simp')]
        with patch.object(demos,'PATH',fake), patch.object(demos,'ROOT',MagicMock()), patch.object(demos,'sha',lambda x: 'x'):
            m,sm = demos.build('M',17,data,inputs)
            s,ss = demos.build('S',17,data,inputs)
        self.assertEqual(sm['action_counts'],ss['action_counts'])
        self.assertEqual(sm['unique_replacements'],2)
        self.assertEqual(ss['unique_replacements'],64)
        self.assertEqual([list(v for v in y if v>=0) for x,y in m],
                         [list(v for v in y if v>=0) for x,y in s])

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
