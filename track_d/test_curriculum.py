import unittest
from unittest.mock import patch
from .curriculum_draws import specs,plans
from .curriculum_search import contrasts


class TestCurriculum(unittest.TestCase):
    def test_arms(self):
        keys={s+'-'+m for s,m in specs()}
        self.assertEqual(len(keys),11)
        self.assertNotIn('large-long',keys)
        pairs=set(contrasts())
        self.assertEqual(len(pairs),21)
        self.assertEqual({k for a,b in pairs for k in (a,b)},keys|{'pilot-C','large-C'})
        self.assertIn(('pilot-long','large-broad'),pairs)
        self.assertIn(('large-expanded','large-fixed'),pairs)
        with self.assertRaises(ValueError):
            plans(17,0)
        with self.assertRaises(ValueError):
            plans(29,2)

    def test_distinct_tags(self):
        with patch('track_d.curriculum_draws.read',return_value={'sha256':'digest'}), \
             patch('pathlib.Path.read_text',return_value='digest'), \
             patch('track_d.joint_fit.check'), patch('track_d.kernel_fit.check'):
            seq=[item for seed in (29,41) for j in (0,1) for item in plans(seed,j)]
        plans.cache_clear()
        self.assertEqual(len({a for a,r,b in seq}),44)
        self.assertEqual(len({r for a,r,b in seq}),22)
        self.assertEqual(len({b for a,r,b in seq}),2)
