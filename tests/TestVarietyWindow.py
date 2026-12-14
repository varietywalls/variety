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

    def test_filter_placeholders_cannot_inject_args(self):
        w = SimpleNamespace(filters=["-blur 0x10 -set comment %FILENAME%"])
        w.get_magick_cmd = lambda: "magick"
        evil = "/p/a -write /tmp/evil.jpg 'x.jpg"
        with mock.patch(
            "variety.VarietyWindow.Util.get_primary_display_size", return_value=(10, 20)
        ):
            args = VarietyWindow.build_imagemagick_filter_cmd(w, evil, "/out.jpg")
        self.assertEqual(
            [
                "magick",
                evil,
                "-scale",
                "10x20^",
                "-blur",
                "0x10",
                "-set",
                "comment",
                os.path.basename(evil),
                "/out.jpg",
            ],
            args,
        )


if __name__ == "__main__":
    unittest.main()
