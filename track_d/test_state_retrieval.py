import unittest
from .state_retrieval import unique,continuations


class TestStateRetrieval(unittest.TestCase):
    def test_unique(self):
        states={'x':['⊢ True'],'y':['⊢ True'],'z':['⊢ A','⊢ B'],'w':['⊢ A\n⊢ B'],'t':'timeout'}
        self.assertEqual(list(unique([None,'x','y','z','w','t'],states)),[(1,'⊢ True')])

    def test_ranking(self):
        models={'name':{'coef':[0]*8},'full':{'coef':[0]*18}}
        prefix='lemma oldest : True := by trivial\nlemma prior : True := by trivial\ntheorem target : True := by\n  '
        r=dict(decl_line=3,decl='target',goal='⊢ oldest')
        v=continuations(r,prefix,models)
        self.assertEqual(v['mixed'][:2],['apply prior','simp [prior]'])
        self.assertEqual(v['group'][0],'simp [oldest, prior]')
