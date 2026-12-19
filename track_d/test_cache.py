import torch
import unittest
from .model import Decoder,Config
from .cached import Cache
from .train import PAD


class Cached(unittest.TestCase):
    @torch.inference_mode()
    def test_variable_lengths(self):
        torch.manual_seed(29)
        model=Decoder(Config(width=32,heads=4,depth=3,hidden=96,context=15)).eval()
        ids=torch.randint(0,255,(4,9))
        lengths=torch.tensor([1,9,5,8])
        prompts=[x[:n] for x,n in zip(ids,lengths)]
        for padding in (42,PAD):
            c=Cache(model)
            padded=torch.where(torch.arange(9)[None,:]<lengths[:,None],ids,padding)
            logits=c.forward(padded,lengths)
            rows=prompts[:]
            for i in range(7):
                expected=torch.cat([model(r[None,:],last=True) for r in rows])
                torch.testing.assert_close(logits,expected,rtol=1e-5,atol=1e-6)
                if i==6:
                    break
                sampled=torch.randint(0,255,(len(rows),1))
                rows=[torch.cat([r,y]) for r,y in zip(rows,sampled)]
                logits=c.forward(sampled)
            with self.assertRaises(ValueError):
                c.forward(sampled)

    def test_empty(self):
        c=Cache(Decoder(Config(width=16,heads=2,depth=1,hidden=32)))
        with self.assertRaises(ValueError):
            c.forward(torch.zeros((1,2),dtype=torch.long),torch.tensor([0]))

    @torch.inference_mode()
    def test_slate(self):
        from .decode import decode
        from .chars import Alphabet
        alpha=Alphabet('ℝ')
        torch.manual_seed(6)
        m=Decoder(Config(vocab=alpha.size,width=16,heads=2,depth=1,hidden=32)).eval()
        goals=['a','x : ℝ']
        first,n=decode(m,alpha,goals,1,lambda:False,limit=9)
        second,_=decode(m,alpha,goals,1,lambda:False,limit=9)
        self.assertEqual(first,second)
        self.assertEqual([len(r['steps']) for r in first],[8,8])
        for g,r in zip(goals,first):
            greedy=r['steps'][0]
            ids=alpha.encode(g)+[257]
            nxt=int(m(torch.tensor([ids]),last=True).argmax(-1))
            if nxt in [256,257,258]:
                self.assertEqual(greedy['tokens'],1)

    @torch.inference_mode()
    def test_student_inference(self):
        from .chars import Alphabet
        from .supply_generate import student
        from .train import SEP,END
        alpha=Alphabet('ℝ')
        model=Decoder(Config(vocab=alpha.size,width=16,heads=2,depth=1,hidden=32)).eval()
        guard=type('G',(),{'stop':lambda self:False})()
        goals=['a','longer','x : ℝ']
        res=student(model,alpha,guard,goals)
        for g,r in zip(goals,res,strict=True):
            ids=alpha.encode(g)+[SEP]
            answer=[]
            for i in range(128):
                tok=int(model(torch.tensor([ids+answer]),last=True).argmax(-1))
                if tok in (PAD,SEP,END):
                    break
                answer.append(tok)
            self.assertEqual(i+1,r['tokens'])
            self.assertEqual(alpha.decode(answer) if tok==END else '',r['text'])
