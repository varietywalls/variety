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

import contextlib
import io
import logging
import os
import tempfile
import unittest

import variety
from variety.profile import get_profile_path, set_profile_path
from variety.VarietyOptionParser import parse_options


class TestLogLevelOption(unittest.TestCase):
    def test_parse_log_level(self):
        options, _ = parse_options(["--log-level", "error"])
        self.assertEqual("error", options.log_level)

    def test_parse_log_level_is_case_insensitive(self):
        options, _ = parse_options(["--log-level", "DEBUG"])
        self.assertEqual("debug", options.log_level)

    def test_log_level_defaults_to_none(self):
        options, _ = parse_options([])
        self.assertIsNone(options.log_level)

    def test_invalid_log_level_rejected(self):
        with self.assertRaises(ValueError):
            parse_options(["--log-level", "bogus"], report_errors=False)

    def test_log_level_and_verbose_are_mutually_exclusive(self):
        with self.assertRaises(ValueError):
            parse_options(["--log-level", "error", "-v"], report_errors=False)


class TestSetUpLogging(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        saved_profile = get_profile_path(expanded=False)
        set_profile_path(self.tmpdir.name)
        self.addCleanup(set_profile_path, saved_profile)

        self.loggers = [
            logging.getLogger(),
            logging.getLogger("variety"),
            logging.getLogger("variety_lib"),
        ]
        self.saved = [(lg, lg.level, list(lg.handlers)) for lg in self.loggers]
        for lg in self.loggers:
            lg.handlers = []
        for lg in self.loggers[1:]:
            lg.setLevel(logging.NOTSET)
        self.addCleanup(self._restore_loggers)

    def _restore_loggers(self):
        for lg, level, handlers in self.saved:
            for handler in lg.handlers:
                handler.close()
            lg.handlers = handlers
            lg.setLevel(level)

    def _setup_and_log(self, verbose=0, log_level=None):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            variety._set_up_logging(verbose, log_level)
            logger = logging.getLogger("variety")
            logger.debug("debug-message")
            logger.info("info-message")
            logger.warning("warning-message")
            logger.error("error-message")
            logger.critical("critical-message")
            logging.getLogger("variety_lib").debug("lib-debug-message")
        with open(os.path.join(self.tmpdir.name, "variety.log"), encoding="utf-8") as f:
            logfile = f.read()
        return stderr.getvalue(), logfile

    def test_default_console_shows_warnings_and_errors(self):
        stderr, logfile = self._setup_and_log()
        self.assertNotIn("debug-message", stderr)
        self.assertNotIn("info-message", stderr)
        self.assertIn("warning-message", stderr)
        self.assertIn("error-message", stderr)
        self.assertIn("info-message", logfile)
        self.assertNotIn("debug-message", logfile)

    def test_verbose_console_shows_info(self):
        stderr, logfile = self._setup_and_log(verbose=1)
        self.assertIn("info-message", stderr)
        self.assertNotIn("debug-message", stderr)
        self.assertIn("info-message", logfile)

    def test_double_verbose_shows_debug(self):
        stderr, logfile = self._setup_and_log(verbose=2)
        self.assertIn("debug-message", stderr)
        self.assertIn("debug-message", logfile)

    def test_log_level_debug(self):
        stderr, logfile = self._setup_and_log(log_level="debug")
        self.assertIn("debug-message", stderr)
        self.assertIn("lib-debug-message", stderr)
        self.assertIn("debug-message", logfile)

    def test_log_level_info(self):
        stderr, logfile = self._setup_and_log(log_level="info")
        self.assertIn("info-message", stderr)
        self.assertNotIn("debug-message", stderr)
        self.assertIn("info-message", logfile)
        self.assertNotIn("debug-message", logfile)

    def test_log_level_error(self):
        stderr, logfile = self._setup_and_log(log_level="error")
        self.assertNotIn("warning-message", stderr)
        self.assertNotIn("info-message", stderr)
        self.assertIn("error-message", stderr)
        self.assertIn("critical-message", stderr)
        self.assertNotIn("warning-message", logfile)
        self.assertIn("error-message", logfile)
        self.assertIn("critical-message", logfile)

    def test_log_level_critical(self):
        stderr, logfile = self._setup_and_log(log_level="critical")
        self.assertNotIn("error-message", stderr)
        self.assertIn("critical-message", stderr)
        self.assertNotIn("error-message", logfile)
        self.assertIn("critical-message", logfile)

    def test_log_level_none_suppresses_all_output(self):
        stderr, logfile = self._setup_and_log(log_level="none")
        self.assertEqual("", stderr)
        self.assertEqual("", logfile)


if __name__ == "__main__":
    unittest.main()
