import unittest
from unittest.mock import patch
from . import paired90 as target


class InfoBindingTest(unittest.TestCase):
    def test_wrong_scope(self):
        for scope in [target.SCOPES[0],target.SCOPES[1],target.SCOPES[2][:-1]+["0"*40]]:
            with self.assertRaises(ValueError):
                target.info(None,None,scope,[])

    def test_reject_release_substitution(self):
        env = [{"release":"0"*64},{}]
        row = dict(project="InfoGeometry",origin="nickgou-nuke/info-geometry-lean",
                   source_revision="fe24e350b08fdea04f74c0748ef9fd9417c47529",
                   compiler=env[0],environment=env[1],network_isolated=True,source_read_only=True,uses=[])
        with patch.object(target.breadth, "read_inventory", return_value=dict(records=[row])):
            with self.assertRaises(ValueError):
                target.info(None,None,target.SCOPES[2],env)
