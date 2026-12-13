#!/usr/bin/python3
# -*- Mode: Python; coding: utf-8; indent-tabs-mode: nil; tab-width: 4 -*-
### BEGIN LICENSE
# Copyright (c) 2012, Peter Levi <peterlevi@peterlevi.com>
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License version 3, as published
# by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranties of
# MERCHANTABILITY, SATISFACTORY QUALITY, or FITNESS FOR A PARTICULAR
# PURPOSE.  See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program.  If not, see <http://www.gnu.org/licenses/>.
### END LICENSE

import os
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from variety.VarietyWindow import VarietyWindow


class TestVarietyWindow(unittest.TestCase):
    def test_replace_clock_filter_offsets(self):
        f = "-fill '#DDDDDD' -annotate 0x0+[%HOFFSET+100]+[%VOFFSET+150] '%H:%M' -pointsize 50 -annotate 0x0+[%HOFFSET+100]+[%VOFFSET+100] '%A, %B %d'"
        ff = VarietyWindow.replace_clock_filter_offsets(f, 200, 3)
        expected = "-fill '#DDDDDD' -annotate 0x0+300+153 '%H:%M' -pointsize 50 -annotate 0x0+300+103 '%A, %B %d'"
        self.assertEqual(expected, ff)


class TestExcludedImages(unittest.TestCase):
    """Runs the real VarietyWindow exclusion methods on a lightweight stand-in object."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dl = mock.Mock()
        self.dl.state = {"unseen_downloads": ["/p/b.jpg", "/p/z.jpg"]}
        self.w = SimpleNamespace(
            config_folder=self.tmp.name,
            excluded=frozenset(),
            used=["/p/a.jpg", "/p/b.jpg", "/p/c.jpg"],
            position=2,
            prepared=["/p/b.jpg", "/p/d.jpg"],
            prepared_lock=threading.Lock(),
            downloaders=[self.dl],
            prepare_event=mock.Mock(),
        )
        self.w._normalize_excluded_path = VarietyWindow._normalize_excluded_path
        for name in (
            "load_excluded",
            "save_excluded",
            "is_excluded",
            "get_excluded",
            "set_excluded",
            "remove_excluded_from_queues",
        ):
            setattr(self.w, name, getattr(VarietyWindow, name).__get__(self.w))

    def test_set_excluded_purges_queues_and_persists(self):
        self.w.set_excluded(["/p/b.jpg", "/p//d.jpg", "  "])
        self.assertEqual(["/p/b.jpg", "/p/d.jpg"], self.w.get_excluded())
        self.assertEqual(["/p/a.jpg", "/p/c.jpg"], self.w.used)
        self.assertEqual(1, self.w.position)  # b.jpg was before the current position
        self.assertEqual([], self.w.prepared)
        self.assertEqual(["/p/z.jpg"], self.dl.state["unseen_downloads"])
        self.w.prepare_event.set.assert_called()

        with open(os.path.join(self.tmp.name, "excluded.txt"), encoding="utf8") as f:
            self.assertEqual(["/p/b.jpg", "/p/d.jpg"], f.read().split())

    def test_load_excluded(self):
        with open(os.path.join(self.tmp.name, "excluded.txt"), "w", encoding="utf8") as f:
            f.write("/p/c.jpg\n\n/p/./d.jpg\n")
        self.w.load_excluded()
        self.assertTrue(self.w.is_excluded("/p/c.jpg"))
        self.assertTrue(self.w.is_excluded("/p/d.jpg"))
        self.assertFalse(self.w.is_excluded("/p/a.jpg"))
        self.assertFalse(self.w.is_excluded(None))
        self.assertEqual(["/p/a.jpg", "/p/b.jpg"], self.w.used)
        self.assertEqual(["/p/b.jpg"], self.w.prepared)

    def test_load_excluded_missing_file(self):
        self.w.load_excluded()
        self.assertEqual([], self.w.get_excluded())
        self.assertEqual(3, len(self.w.used))


if __name__ == "__main__":
    unittest.main()
