import unittest
from .novel_generate import pass_screen


class Screens(unittest.TestCase):
    def test_scratch(self):
        report={'S':dict(eligible=50,distinct_targets=5)}
        self.assertTrue(pass_screen('S17',report))
        self.assertTrue(pass_screen('S29',report))
        report['S']['eligible']=49
        self.assertFalse(pass_screen('S17',report))

    def test_teacher(self):
        report={'B':dict(eligible=50,distinct_targets=20,beyond_fixed=10)}
        self.assertTrue(pass_screen('B',report))
        for k in list(report['B']):
            report['B'][k]-=1
            self.assertFalse(pass_screen('B',report))
            report['B'][k]+=1
