import unittest
from .definition_pool import extract


class TestDefinitions(unittest.TestCase):
    def test_docs(self):
        src=['/-- Group units. -/\n','def α := 1\n']
        item=dict(decl='X.α',kind='def',range=[1,0,2,10],nameSpan=[2,4,2,5])
        self.assertEqual(extract(src,item),('def','α','def α := 1','Group units.'))
        for change in (dict(kind='inductive'),dict(decl='X.α.eq'),dict(nameSpan=[2,3,2,5]),
                       dict(range=[2,5,2,10])):
            self.assertIsNone(extract(src,{**item,**change}))
        self.assertIsNone(extract(['/-- /- text -/ -/\n',src[1]],item))

    def test_single_line(self):
        row='  structure Foo where x : Nat'
        r=dict(decl='Foo',kind='inductive',range=[1,2,1,len(row)],nameSpan=[1,12,1,15])
        self.assertEqual(extract([row],r),('structure','Foo',row.strip(),''))
