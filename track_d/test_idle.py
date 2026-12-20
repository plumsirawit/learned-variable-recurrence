import unittest
from unittest.mock import patch
from . import idle


class TestIdle(unittest.TestCase):
    @patch.object(idle,'start')
    @patch.object(idle,'blocked',return_value=False)
    def test_wait(self,blocked,start):
        events=iter([True,False,True,False,False])
        sleeps=[]
        idle.wait(lambda: next(events),sleeps.append)
        self.assertEqual(sleeps,[120,10,120,10])

    @patch.object(idle,'start')
    @patch.object(idle,'blocked',return_value=True)
    def test_pause(self,blocked,start):
        with self.assertRaises(SystemExit):
            idle.wait(lambda: False)

    @patch.object(idle.time,'sleep')
    @patch.object(idle.subprocess,'check_output')
    def test_lag(self,query,sleep):
        query.side_effect=['','95','','0']
        self.assertFalse(idle.busy())
        sleep.assert_called_once_with(3)
        query.side_effect=['','95','1234']
        self.assertTrue(idle.busy())
        query.side_effect=['1234']
        self.assertTrue(idle.busy())
