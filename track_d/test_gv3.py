"""Run with the pinned E16 CPU corpus environment."""
import unittest
from .gv3_audit import headers,interaction
from .gv3_windows import literal,candidate,edit


class InertTest(unittest.TestCase):
    def test_quoted(self):
        for s in ("cat > Main.lean <<'E'",'cat <<"E" > Main.lean'):
            self.assertEqual(literal(s+'\nx\nE\n'),'x')
            self.assertIsNone(literal(s+'\nx\nE\nunknown'))
            self.assertIsNone(literal(s+'\nx\nEND'))
        self.assertIsNone(literal('cat > Main.lean <<E\nx\nE'))

    def test_header(self):
        source='import Mathlib\ntheorem one : True := by\n  sorry'
        text=headers(source,'one')
        self.assertEqual(text,[': True'])
        self.assertIsNone(candidate(source,'one',text))
        self.assertEqual(candidate(source.replace('sorry','trivial'),'one',text),'trivial')
        self.assertIsNone(candidate(source.replace('True','False').replace('sorry','trivial'),'one',text))
        self.assertEqual(edit('a\nb\nc','a\nd\nc'),('b','d'))

    def test_unmatched(self):
        row=dict(messages=[dict(role='tool',content='{"output":"result"}',tool_call_id='unexpected')])
        self.assertEqual(list(interaction(row)),[None])
