import unittest
from unittest.mock import patch, Mock
from . import gpu_watch as w


class GPUWatch(unittest.TestCase):
    def test_once_per_arrival(self):
        with patch.object(
            w,
            "observed",
            side_effect=[
                set(),
                {(0, 12)},
                {(0, 12)},
                {(0, 12), (1, 15)},
                set(),
                {(0, 12)},
            ],
        ), patch.object(w, "notify") as mail, patch.object(
            w.time, "sleep"
        ), patch.object(
            w.time, "time", return_value=w.CUTOFF - 500
        ):
            with self.assertRaises(StopIteration):
                w.run("test")
            self.assertEqual(
                [x.args[0] for x in mail.call_args_list],
                [{(0, 12)}, {(1, 15)}, {(0, 12)}],
            )

    def test_filter(self):
        with patch.object(w, "check"), patch.object(
            w.Path, "exists", return_value=False
        ), patch.object(
            w.subprocess,
            "check_output",
            side_effect=["a,0\nb,1\nc,2", "a,123\nb,124\nc,125"],
        ), patch.object(
            w.os, "stat", side_effect=[Mock(st_uid=i) for i in (1, 2, 3)]
        ), patch.object(
            w.os, "getuid", return_value=1
        ), patch.object(
            w.pwd,
            "getpwuid",
            side_effect=[Mock(pw_name=s) for s in ("own", "dquell", "other")],
        ):
            self.assertEqual(w.observed(), {(2, 3)})
