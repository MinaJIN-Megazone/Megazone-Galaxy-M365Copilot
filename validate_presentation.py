from pathlib import Path
import re
import zipfile

from pptx import Presentation

OUTPUT = Path(__file__).resolve().parent / "Megazone_Galaxy_M365Copilot_ClickThrough.pptx"
prs = Presentation(OUTPUT)
with zipfile.ZipFile(OUTPUT) as archive:
    slide_names = [name for name in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)]
    rel_names = [name for name in archive.namelist() if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml.rels", name)]
    fade_count = sum(b"<p:fade" in archive.read(name) for name in slide_names)
    link_count = sum(archive.read(name).count(b"Target=\"slide") for name in rel_names)

if len(prs.slides) != 92:
    raise RuntimeError(f"Expected 92 slides, found {len(prs.slides)}")
if fade_count != 92:
    raise RuntimeError(f"Expected 92 fade transitions, found {fade_count}")
if link_count < 250:
    raise RuntimeError(f"Expected internal click-through links, found {link_count}")

print(f"File: {OUTPUT}")
print(f"Slides: {len(prs.slides)}")
print(f"Size: {OUTPUT.stat().st_size / 1024 / 1024:.2f} MB")
print(f"Fade transitions: {fade_count}")
print(f"Internal slide links: {link_count}")
print(f"Widescreen: {prs.slide_width / 914400:.3f} x {prs.slide_height / 914400:.3f} in")
