# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 pyLogi contributors
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from pylogi.core.momentum import UNITS_PER_NOTCH, Momentum, Params  # noqa: E402
from pylogi.hidpp import features as ft  # noqa: E402


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def make(**kw):
    out, clock = [], Clock()
    m = Momentum(out.append, lambda: Params(**kw), clock)
    return m, out, clock


def run(m, seconds=3.0, dt=1 / 120):
    for _ in range(int(seconds / dt)):
        m.step(dt)


class MomentumTests(unittest.TestCase):
    def test_a_notch_is_released_in_full_and_then_stops(self):
        m, out, _ = make()
        m.feed(UNITS_PER_NOTCH)
        run(m)
        self.assertEqual(sum(out), UNITS_PER_NOTCH)                 # nothing lost to rounding
        self.assertTrue(m.idle)
        n = len(out)
        run(m, 0.5)
        self.assertEqual(len(out), n)

    def test_it_glides_over_several_steps_not_one_jump(self):
        m, out, _ = make(glide_ms=300)
        m.feed(UNITS_PER_NOTCH * 3)
        run(m)
        self.assertGreater(len(out), 10)
        self.assertTrue(all(n > 0 for n in out))
        self.assertGreater(out[0], out[-1])                          # it slows down

    def test_longer_glide_takes_longer(self):
        def steps(glide):
            m, out, _ = make(glide_ms=glide)
            m.feed(UNITS_PER_NOTCH * 2)
            run(m, 5)
            return len(out)
        self.assertGreater(steps(800), steps(100))

    def test_distance_scales_the_total(self):
        m, out, _ = make(distance=2.0, boost=0)
        m.feed(UNITS_PER_NOTCH)
        run(m)
        self.assertEqual(sum(out), 2 * UNITS_PER_NOTCH)

    def test_speed_is_capped(self):
        m, out, _ = make(max_speed=10)
        m.feed(UNITS_PER_NOTCH * 50)
        out.clear()
        for _ in range(120):                                         # one second
            m.step(1 / 120)
        self.assertLessEqual(sum(out), 10 * UNITS_PER_NOTCH + 1)

    def test_reversing_cancels_the_glide(self):
        m, out, _ = make(boost=0)
        m.feed(UNITS_PER_NOTCH * 5)
        run(m, 0.05)
        m.feed(-UNITS_PER_NOTCH)
        out.clear()
        run(m)
        self.assertEqual(sum(out), -UNITS_PER_NOTCH)

    def test_spinning_fast_travels_further(self):
        slow, out_slow, c1 = make(boost=100)
        fast, out_fast, c2 = make(boost=100)
        for _ in range(6):
            slow.feed(UNITS_PER_NOTCH); c1.t += 1.0                    # one notch a second
            fast.feed(UNITS_PER_NOTCH); c2.t += 0.05                   # a flick
        run(slow, 8); run(fast, 8)
        self.assertGreater(sum(out_fast), sum(out_slow))

    def test_params_are_clamped_and_survive_junk(self):
        p = Params.from_dict({"distance": 99, "glide_ms": "x", "max_speed": -4, "boost": 50})
        self.assertEqual((p.distance, p.glide_ms, p.max_speed, p.boost), (5.0, 250, 2, 50))
        self.assertEqual(Params.from_dict(None), Params())

    def test_a_failing_writer_stops_the_thread_quietly(self):
        calls = []
        m = Momentum(lambda n: (calls.append(n), 1 / 0), Params)
        m.start()
        m.feed(UNITS_PER_NOTCH)
        for _ in range(100):
            if m.idle and calls:
                break
            import time; time.sleep(0.02)
        self.assertEqual(len(calls), 1)
        self.assertTrue(m.idle)
        m.stop()


class WheelProtocolTests(unittest.TestCase):
    @staticmethod
    def report(flags, delta, idx=5):
        return bytes([0x11, 1, idx, 0x00, flags]) + struct.pack(">h", delta) + bytes(13)

    def test_parse_wheel(self):
        self.assertEqual(ft.parse_wheel(self.report(0x10, 8), 5, 8), 1.0)       # high resolution: 8 steps = a notch
        self.assertEqual(ft.parse_wheel(self.report(0x10, -4), 5, 8), -0.5)
        self.assertEqual(ft.parse_wheel(self.report(0x00, -2), 5, 8), -2.0)     # low resolution: whole notches
        self.assertIsNone(ft.parse_wheel(self.report(0x10, 8, idx=6), 5, 8))    # another feature
        self.assertIsNone(ft.parse_wheel(bytes([0x11, 1, 5, 0x10, 0x10]) + bytes(15), 5, 8))   # another function
        self.assertIsNone(ft.parse_wheel(b"\x10\x01\x05\x00", 5))


if __name__ == "__main__":
    unittest.main()
