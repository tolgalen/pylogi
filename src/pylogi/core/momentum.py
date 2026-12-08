# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 pyLogi contributors
"""Momentum ("glide") scrolling: every wheel notch adds distance that is then released along a decaying curve.

The mouse wheel is diverted to pyLogi (HIRES_WHEEL), whose notches arrive as ``feed()``; a small thread calls
``step()`` about 120 times a second and hands the resulting high-resolution units (120 = one notch) to ``emit``.
All the maths is in ``step()``, which takes the elapsed time as an argument so it is testable without a clock.
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass
from typing import Callable

UNITS_PER_NOTCH = 120          # the Linux high-resolution wheel convention (REL_WHEEL_HI_RES)
TICK = 1 / 120
STREAK_GAP = 0.18              # seconds between notches that still count as one fast spin


@dataclass
class Params:
    distance: float = 1.0      # multiplier of the distance one notch travels
    glide_ms: int = 250        # time constant of the slow-down: longer = the scroll coasts further
    max_speed: int = 40        # notches per second the glide never exceeds
    boost: int = 50            # percent extra distance for each notch of a fast spin (0 = none)

    @classmethod
    def from_dict(cls, d: dict | None) -> "Params":
        d = d or {}
        p = cls()
        for name, lo, hi, kind in (("distance", 0.25, 5.0, float), ("glide_ms", 30, 1500, int),
                                   ("max_speed", 2, 200, int), ("boost", 0, 200, int)):
            try:
                v = kind(d.get(name, getattr(p, name)))
            except (TypeError, ValueError):
                continue
            setattr(p, name, min(max(v, lo), hi))
        return p

    def to_dict(self) -> dict:
        return {"distance": self.distance, "glide_ms": self.glide_ms, "max_speed": self.max_speed, "boost": self.boost}


class Momentum:
    def __init__(self, emit: Callable[[int], None], params: Callable[[], Params] = Params,
                 clock: Callable[[], float] = time.monotonic):
        self.emit, self.params, self.clock = emit, params, clock
        self.remaining = 0.0                       # units still to be released
        self._frac = 0.0                           # fraction of a unit carried to the next step
        self._streak = 0
        self._last = -1e9
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # -- input ---------------------------------------------------------------------------
    def feed(self, units: float) -> None:
        """A wheel movement in high-resolution units (positive = up)."""
        if not units:
            return
        p, now = self.params(), self.clock()
        with self._lock:
            if self.remaining and (units > 0) != (self.remaining > 0):
                self.remaining = self._frac = 0.0                 # reversing: the old glide stops at once
                self._streak = 0
            fast = now - self._last < STREAK_GAP
            self._streak = min(self._streak + 1, 8) if fast else 0
            self._last = now
            gain = p.distance * (1 + p.boost / 100 * self._streak / 4)
            self.remaining += units * gain
        self._wake.set()

    # -- output --------------------------------------------------------------------------
    def step(self, dt: float) -> int:
        """Release one slice of the glide; returns the whole units emitted."""
        p = self.params()
        with self._lock:
            if not self.remaining:
                return 0
            out = self.remaining * (1 - math.exp(-dt * 1000 / max(p.glide_ms, 1)))
            cap = p.max_speed * UNITS_PER_NOTCH * dt
            out = math.copysign(min(abs(out), cap), out)
            self.remaining -= out
            self._frac += out
            n = int(self._frac)
            self._frac -= n
            if abs(self.remaining) < 0.5:                         # the tail is not worth more steps
                self.remaining = 0.0
                n += int(round(self._frac))
                self._frac = 0.0
        if n:
            self.emit(n)
        return n

    @property
    def idle(self) -> bool:
        return not self.remaining

    # -- thread --------------------------------------------------------------------------
    def start(self) -> None:
        if self._thread is None or not self._thread.is_alive():
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, daemon=True, name="momentum")
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        with self._lock:
            self.remaining = self._frac = 0.0

    def _run(self) -> None:
        last = self.clock()
        while not self._stop.is_set():
            if self.idle:
                self._wake.wait(1.0)
                self._wake.clear()
                last = self.clock()
                continue
            time.sleep(TICK)
            now = self.clock()
            try:
                self.step(now - last)
            except Exception as e:                  # a failed write must not kill the glide thread
                from . import debuglog
                debuglog.log("error", f"momentum scrolling: {e!r}")
                self.stop()
            last = now
