# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 pyLogi contributors
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pylogi.core import layouts  # noqa: E402


class LayoutTests(unittest.TestCase):
    def test_us_is_the_baseline(self):
        self.assertEqual(layouts.keys("a"), [(30, 0, 0)])
        self.assertEqual(layouts.keys("?"), [(53, 1, 0)])
        self.assertIsNone(layouts.keys("€"))
        self.assertEqual(layouts.keys("\n"), [(28, 0, 0)])

    def test_spanish(self):
        self.assertEqual(layouts.keys("ñ", "es"), [(39, 0, 0)])
        self.assertEqual(layouts.keys("@", "es"), [(3, 0, 1)])           # AltGr + 2
        self.assertEqual(layouts.keys("?", "es"), [(12, 1, 0)])
        self.assertEqual(layouts.keys("é", "es"), [(40, 0, 0), (18, 0, 0)])    # dead acute + e
        self.assertEqual(layouts.keys("Ü", "es"), [(40, 1, 0), (22, 1, 0)])
        self.assertEqual(layouts.keys("^", "es"), [(26, 1, 0), (57, 0, 0)])    # dead key + space

    def test_other_layouts(self):
        self.assertEqual(layouts.keys("z", "de"), [(21, 0, 0)])
        self.assertEqual(layouts.keys("y", "de"), [(44, 0, 0)])
        self.assertEqual(layouts.keys("a", "fr"), [(16, 0, 0)])
        self.assertEqual(layouts.keys("1", "fr"), [(2, 1, 0)])
        self.assertEqual(layouts.keys("£", "gb"), [(4, 1, 0)])
        self.assertEqual(layouts.keys('"', "gb"), [(3, 1, 0)])
        self.assertEqual(layouts.keys("a", "gb"), [(30, 0, 0)])           # unchanged from US
        self.assertEqual(layouts.keys("a", "unknown"), layouts.keys("a", "us"))

    def test_every_character_is_reachable_once(self):
        for lay in layouts.SUPPORTED:
            table = layouts._table(lay)
            steps = list(table.values())
            self.assertEqual(len(steps), len(set(steps)), lay)            # two characters on one key press

    def test_detection(self):
        with mock.patch.dict(os.environ, {"PYLOGI_LAYOUT": "es"}):
            self.assertEqual(layouts.detect(), "es")
        env = {k: v for k, v in os.environ.items() if k != "PYLOGI_LAYOUT"}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(layouts, "_run", side_effect=lambda c: "[('xkb', 'es+cat')]" if c[0] == "gsettings" else ""):
            self.assertEqual(layouts.detect(), "es")
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(layouts, "_run", side_effect=lambda c: "layout:     gb\\n" if c[0] == "setxkbmap" else ""):
            self.assertEqual(layouts.detect(), "gb")


if __name__ == "__main__":
    unittest.main()
