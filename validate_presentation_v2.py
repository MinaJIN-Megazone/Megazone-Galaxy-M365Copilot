from pathlib import Path
import re
import zipfile

from pptx import Presentation

OUTPUT = Path(__file__).resolve().parent / "Megazone_Galaxy_M365Copilot_ClickThrough_V2.pptx"
prs = Presentation(OUTPUT)
with zipfile.ZipFile(OUTPUT) as archive:
    slide_names = [name for name in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)]
    image_names = [name for name in archive.namelist() if name.startswith("ppt/media/")]
    fade_count = sum(b"<p:fade" in archive.read(name) for name in slide_names)
    gif_count = sum(name.lower().endswith(".gif") for name in image_names)
    overlay_text = b"".join(archive.read(name) for name in slide_names if name.endswith(".xml"))

if len(prs.slides) != 50:
    raise RuntimeError(f"Expected 50 slides, found {len(prs.slides)}")
if fade_count != 50:
    raise RuntimeError(f"Expected 50 fade transitions, found {fade_count}")
if gif_count < 30:
    raise RuntimeError(f"Expected at least 30 animated GIF highlights, found {gif_count}")
for forbidden in ("Megazone AI 소개로 돌아가기".encode(), "◀ 이전".encode(), "다음 ▶".encode()):
    if forbidden in overlay_text:
        raise RuntimeError(f"Forbidden overlay text found: {forbidden!r}")

print(f"File: {OUTPUT}")
print(f"Slides: {len(prs.slides)}")
print(f"Size: {OUTPUT.stat().st_size / 1024 / 1024:.2f} MB")
print(f"Fade transitions: {fade_count}")
print(f"Animated GIF highlights: {gif_count}")
print("Removed UI overlays: verified")
print(f"Widescreen: {prs.slide_width / 914400:.3f} x {prs.slide_height / 914400:.3f} in")
