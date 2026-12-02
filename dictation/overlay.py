"""The little pill at the bottom of the screen while Charlie talks.

Flat dots = key noticed, mic opening. Moving bars = it hears you. Soft pulse =
writing. It never takes focus, never catches clicks, and goes away by itself.
"""
import math
import time

import objc
from AppKit import (NSBackingStoreBuffered, NSBezierPath, NSColor, NSEvent, NSPanel, NSScreen,
                    NSView, NSWindowCollectionBehaviorCanJoinAllSpaces,
                    NSWindowCollectionBehaviorFullScreenAuxiliary, NSWindowCollectionBehaviorStationary,
                    NSWindowStyleMaskBorderless, NSWindowStyleMaskNonactivatingPanel, NSStatusWindowLevel)
from Foundation import NSMakeRect, NSPointInRect, NSTimer

W, H, BARS = 92, 30, 11


class PillView(NSView):
    def initWithFrame_(self, frame):
        self = objc.super(PillView, self).initWithFrame_(frame)
        if self is not None:
            self.mode, self.levels, self.locked = "open", [0.0] * BARS, False
        return self

    def isOpaque(self):
        return False

    def drawRect_(self, _):
        owner = getattr(self, "owner", None)
        if owner is not None and owner.drawn_at is None:
            owner.drawn_at = time.monotonic()   # stopwatch: when the pill was really drawn
        pill = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(NSMakeRect(1, 1, W - 2, H - 2), H / 2 - 1, H / 2 - 1)
        NSColor.colorWithWhite_alpha_(0.07, 0.94).set(); pill.fill()
        NSColor.colorWithWhite_alpha_(1, 0.16).set(); pill.setLineWidth_(1); pill.stroke()
        t, gap, bw = time.time(), 6.0, 3.0
        x0 = (W - ((BARS - 1) * gap + bw)) / 2
        for i, lv in enumerate(self.levels):
            if self.mode == "work":
                h, a = 3.0, 0.35 + 0.5 * (0.5 + 0.5 * math.sin(t * 7 - i * 0.55))
            elif self.mode == "open":
                h, a = 3.0, 0.45
            else:
                h, a = 3.0 + 15.0 * lv, 0.95
            (NSColor.colorWithSRGBRed_green_blue_alpha_(1, .72, .25, a) if self.locked else NSColor.colorWithWhite_alpha_(1, a)).set()
            NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
                NSMakeRect(x0 + i * gap, (H - h) / 2, bw, h), bw / 2, bw / 2).fill()


class Overlay:
    """Call everything here on the main thread."""

    def __init__(self, level=lambda: 0.0):
        self.level, self.timer, self.smooth = level, None, 0.0
        self.drawn_at = None
        self.panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(0, 0, W, H), NSWindowStyleMaskBorderless | NSWindowStyleMaskNonactivatingPanel,
            NSBackingStoreBuffered, False)
        p = self.panel
        p.setOpaque_(False); p.setBackgroundColor_(NSColor.clearColor()); p.setHasShadow_(True)
        p.setLevel_(NSStatusWindowLevel); p.setIgnoresMouseEvents_(True); p.setHidesOnDeactivate_(False)
        p.setCollectionBehavior_(NSWindowCollectionBehaviorCanJoinAllSpaces
                                 | NSWindowCollectionBehaviorFullScreenAuxiliary | NSWindowCollectionBehaviorStationary)
        self.view = PillView.alloc().initWithFrame_(NSMakeRect(0, 0, W, H))
        p.setContentView_(self.view)
        self.view.owner = self

    def show(self):
        m = NSEvent.mouseLocation()
        scr = next((s for s in NSScreen.screens() if NSPointInRect(m, s.frame())), NSScreen.mainScreen())
        f = scr.visibleFrame()
        self.panel.setFrameOrigin_((f.origin.x + (f.size.width - W) / 2, f.origin.y + 14))
        self.drawn_at = None
        self.view.locked = False
        self.view.mode, self.view.levels, self.smooth = "open", [0.0] * BARS, 0.0
        self.panel.orderFrontRegardless()
        self._tick(True)

    def listening(self):
        if self.panel.isVisible() and self.view.mode == "open":
            self.view.mode = "rec"

    def lock(self):
        """Hands-free: amber bars."""
        self.view.locked = True

    def working(self):
        if self.panel.isVisible():
            self.view.mode = "work"

    def hide(self):
        self._tick(False)
        self.panel.orderOut_(None)

    def _tick(self, on):
        if self.timer is not None:
            self.timer.invalidate(); self.timer = None
        if on:
            self.timer = NSTimer.scheduledTimerWithTimeInterval_repeats_block_(1 / 30.0, True, lambda _: self.step())

    def step(self):
        if self.view.mode == "rec":
            # quiet room ~0.001, normal speech ~0.01-0.1: use a loudness-like scale
            rms = max(self.level(), 1e-5)
            lv = min(1.0, max(0.0, (math.log10(rms) + 2.7) / 1.7))
            self.smooth += (lv - self.smooth) * (0.6 if lv > self.smooth else 0.25)
            t, mid = time.time(), (BARS - 1) / 2
            self.view.levels = [self.smooth * (1 - 0.55 * abs(i - mid) / mid) * (0.65 + 0.35 * math.sin(t * 11 + i * 1.7))
                                for i in range(BARS)]
        self.view.setNeedsDisplay_(True)
