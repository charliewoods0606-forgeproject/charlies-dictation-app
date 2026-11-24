"""Paste text at the cursor while borrowing the clipboard, not trashing it.

1. Save every item on the clipboard in every format (text, images, files...).
2. Put our text on it and press Cmd+V.
3. Put the old clipboard back, but only if nothing else has changed it since
   (macOS's clipboard change count). A copy Charlie makes meanwhile is kept.
"""
import threading
import time

from AppKit import NSPasteboard, NSPasteboardItem, NSPasteboardTypeString
import Quartz

V_KEY = 9


def snapshot(pb=None):
    pb = pb or NSPasteboard.generalPasteboard()
    saved = []
    for item in pb.pasteboardItems() or []:
        reps = {}
        for t in item.types():
            d = item.dataForType_(t)
            if d is not None:
                reps[t] = d
        saved.append(reps)
    return saved


def restore(saved, pb=None):
    pb = pb or NSPasteboard.generalPasteboard()
    pb.clearContents()
    if not saved:
        return pb.changeCount()
    items = []
    for reps in saved:
        it = NSPasteboardItem.alloc().init()
        for t, d in reps.items():
            it.setData_forType_(d, t)
        items.append(it)
    pb.writeObjects_(items)
    return pb.changeCount()


def press_cmd_v():
    src = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
    down = Quartz.CGEventCreateKeyboardEvent(src, V_KEY, True)
    up = Quartz.CGEventCreateKeyboardEvent(src, V_KEY, False)
    Quartz.CGEventSetFlags(down, Quartz.kCGEventFlagMaskCommand)
    Quartz.CGEventSetFlags(up, Quartz.kCGEventFlagMaskCommand)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)


def paste_text(text: str, restore_after: float = 0.6, press=press_cmd_v, on_restored=None, pb=None):
    """Paste `text`; restore the old clipboard in the background.

    Returns as soon as Cmd+V is sent, so the text appears without waiting.
    """
    pb = pb or NSPasteboard.generalPasteboard()
    saved = snapshot(pb)
    pb.clearContents()
    pb.setString_forType_(text, NSPasteboardTypeString)
    ours = pb.changeCount()
    press()

    def _later():
        time.sleep(restore_after)
        restored = False
        if pb.changeCount() == ours:   # nobody copied anything meanwhile
            restore(saved, pb)
            restored = True
        if on_restored:
            on_restored(restored)

    t = threading.Thread(target=_later, daemon=True)
    t.start()
    return t
