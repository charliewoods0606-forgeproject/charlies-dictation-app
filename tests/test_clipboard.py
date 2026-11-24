"""Clipboard rules, checked on a private clipboard (never Charlie's real one)."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from AppKit import NSPasteboard, NSPasteboardTypeString, NSPasteboardTypePNG, NSBitmapImageRep
from dictation.clipboard import paste_text

pb = NSPasteboard.pasteboardWithUniqueName()
def png():
    rep = NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(None, 8, 8, 8, 4, True, False, "NSDeviceRGBColorSpace", 0, 0)
    return bytes(rep.representationUsingType_properties_(4, None))

ok = True
# 1. an image (plus a file-ish second format) survives a dictation
img = png()
pb.clearContents(); pb.setData_forType_(img, NSPasteboardTypePNG); pb.setString_forType_("caption", NSPasteboardTypeString)
seen = []
paste_text("hello", restore_after=0.2, press=lambda: seen.append(pb.stringForType_(NSPasteboardTypeString)), pb=pb).join()
r1 = seen == ["hello"] and bytes(pb.dataForType_(NSPasteboardTypePNG)) == img and pb.stringForType_(NSPasteboardTypeString) == "caption"
print("image + text restored after paste:", r1); ok &= r1
# 2. a copy made during the paste is kept
pb.clearContents(); pb.setString_forType_("old", NSPasteboardTypeString)
t = paste_text("dictated", restore_after=0.3, press=lambda: None, pb=pb)
time.sleep(0.1); pb.clearContents(); pb.setString_forType_("copied meanwhile", NSPasteboardTypeString)
t.join()
r2 = pb.stringForType_(NSPasteboardTypeString) == "copied meanwhile"
print("copy made mid-paste kept:", r2); ok &= r2
# 3. empty clipboard stays empty
pb.clearContents()
paste_text("x", restore_after=0.1, press=lambda: None, pb=pb).join()
r3 = not pb.pasteboardItems()
print("empty clipboard restored as empty:", r3); ok &= r3
pb.releaseGlobally()
sys.exit(0 if ok else 1)
