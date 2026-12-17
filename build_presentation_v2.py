from __future__ import annotations

from pathlib import Path
import json

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches

ROOT = Path(__file__).resolve().parent
ASSET_DIR = ROOT / "ppt_assets_v2"
OUTPUT = ROOT / "Megazone_Galaxy_M365Copilot_ClickThrough_V2.pptx"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
VIEWPORT = {"width": 1920, "height": 1080}

GALAXY_FILE = ROOT / "galaxy.html"
DEMO_FILES = {
    "Outlook": ROOT / "ClickThrough_All" / "CopilotOutlook_Demo_v1.html",
    "Cowork": ROOT / "ClickThrough_All" / "CopilotCowork_Office_Demo_v1.html",
    "Code": ROOT / "ClickThrough_All" / "CopilotCode_GIS_Demo_v1.html",
    "Scout": ROOT / "ClickThrough_All" / "Scout_Trip_Demo_v1.html",
}
MAIN_SECTIONS = [
    ("Frontier Ecosystem", "s0"),
    ("M365 Copilot", "s1"),
    ("Cowork", "scw"),
    ("Copilot Code", "s2"),
    ("Autopilot Scout", "s3"),
    ("AI 업무 라우팅", "s4"),
    ("Ignite 2026", "s5"),
]


def select_evenly(total: int, count: int = 10) -> list[int]:
    if total <= count:
        return list(range(total))
    return [round(index * (total - 1) / (count - 1)) for index in range(count)]


def rounded_rectangle(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], outline: tuple[int, int, int], width: int) -> None:
    radius = max(8, min(box[2] - box[0], box[3] - box[1]) // 18)
    draw.rounded_rectangle(box, radius=radius, outline=outline, width=width)


def make_animated_highlight(png_path: Path, gif_path: Path, boxes: list[dict]) -> None:
    base = Image.open(png_path).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    frames: list[Image.Image] = []
    pulse_widths = [3, 4, 6, 8, 6, 4]
    pulse_alpha = [90, 125, 170, 220, 170, 125]
    for frame_index, line_width in enumerate(pulse_widths):
        frame = base.convert("RGBA")
        overlay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        for item in boxes:
            x = float(item.get("x", 0)) * 12.8
            y = float(item.get("y", 0)) * 7.2
            width = float(item.get("w", 0)) * 12.8
            height = float(item.get("h", 0)) * 7.2
            pad = 3 + frame_index
            box = (round(x - pad), round(y - pad), round(x + width + pad), round(y + height + pad))
            rounded_rectangle(draw, box, (37, 99, 235, pulse_alpha[frame_index]), line_width)
            rounded_rectangle(draw, box, (56, 189, 248, min(255, pulse_alpha[frame_index] + 20)), max(1, line_width - 2))
        frame = Image.alpha_composite(frame, overlay).convert("RGB")
        frames.append(frame)
    frames[0].save(gif_path, save_all=True, append_images=frames[1:], optimize=True, duration=130, loop=0, disposal=2)


def capture_v2_assets() -> tuple[list[Path], list[Path], dict[str, list[Path]]]:
    intro_dir = ASSET_DIR / "intro"
    main_dir = ASSET_DIR / "main"
    intro_dir.mkdir(parents=True, exist_ok=True)
    main_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=str(EDGE),
            args=["--disable-gpu", "--force-device-scale-factor=1"],
        )
        page = browser.new_page(viewport=VIEWPORT, device_scale_factor=1)

        intro_paths: list[Path] = []
        for intro_index, target_chapter in enumerate((0, 2, 4), start=1):
            page.goto(GALAXY_FILE.as_uri(), wait_until="load")
            page.wait_for_timeout(800)
            for _ in range(target_chapter):
                page.locator("#igNext").click(force=True)
                page.wait_for_timeout(2450)
            path = intro_dir / f"intro_{intro_index:02d}.png"
            page.screenshot(path=str(path), animations="disabled")
            intro_paths.append(path)

        main_paths: list[Path] = []
        for main_index, (_, section_id) in enumerate(MAIN_SECTIONS, start=1):
            page.goto(f"{GALAXY_FILE.as_uri()}#{section_id}", wait_until="load")
            page.wait_for_timeout(850)
            path = main_dir / f"main_{main_index:02d}_{section_id}.png"
            page.screenshot(path=str(path), animations="disabled")
            main_paths.append(path)

        demo_paths: dict[str, list[Path]] = {}
        for demo_name, demo_file in DEMO_FILES.items():
            demo_dir = ASSET_DIR / "demos" / demo_name.lower()
            demo_dir.mkdir(parents=True, exist_ok=True)
            page.goto(demo_file.as_uri(), wait_until="load")
            page.wait_for_timeout(650)
            total = int(page.evaluate("STEPS.length"))
            selected = select_evenly(total, 10)
            paths: list[Path] = []
            for cut, step_index in enumerate(selected, start=1):
                page.evaluate(
                    """(index) => {
                        if (typeof clearTransitions === 'function') clearTransitions();
                        renderStep(index, true);
                        const s = STEPS[index];
                        if (s.type === 'shot') {
                            if (s.callouts && s.callouts.length && typeof showCalloutsPhase === 'function') showCalloutsPhase(true);
                            else if (s.hotspots && s.hotspots.length && typeof showHotspotPhase === 'function') showHotspotPhase(false);
                        }
                        return {
                            callouts: (s.callouts || []).map(x => ({x:x.x,y:x.y,w:x.w,h:x.h,label:x.label || ''})),
                            hotspots: (s.hotspots || []).map(x => ({x:x.x,y:x.y,w:x.w,h:x.h,label:x.label || ''}))
                        };
                    }""",
                    step_index,
                )
                page.wait_for_timeout(330)
                metadata = page.evaluate("() => { const s = STEPS[current]; return {callouts:s.callouts || [], hotspots:s.hotspots || []}; }")
                png_path = demo_dir / f"{demo_name.lower()}_{cut:02d}_step_{step_index + 1:02d}.png"
                page.screenshot(path=str(png_path), animations="disabled")
                boxes = metadata.get("callouts") or metadata.get("hotspots") or []
                if boxes:
                    gif_path = png_path.with_suffix(".gif")
                    make_animated_highlight(png_path, gif_path, boxes)
                    paths.append(gif_path)
                else:
                    paths.append(png_path)
            demo_paths[demo_name] = paths
        browser.close()

    return intro_paths, main_paths, demo_paths


def set_slide_transition(slide) -> None:
    slide_el = slide._element
    for old in slide_el.findall("{http://schemas.openxmlformats.org/presentationml/2006/main}transition"):
        slide_el.remove(old)
    transition = OxmlElement("p:transition")
    transition.set("spd", "fast")
    transition.set("advClick", "1")
    transition.append(OxmlElement("p:fade"))
    slide_el.insert(2 if len(slide_el) > 2 else len(slide_el), transition)


def add_full_image(slide, image_path: Path) -> None:
    slide.shapes.add_picture(str(image_path), 0, 0, width=Inches(13.333333), height=Inches(7.5))


def build_v2(intro_paths: list[Path], main_paths: list[Path], demo_paths: dict[str, list[Path]]) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    ordered = [("Intro", path) for path in intro_paths]
    ordered.extend(("Main", path) for path in main_paths)
    for demo_name in ("Outlook", "Cowork", "Code", "Scout"):
        ordered.extend((demo_name, path) for path in demo_paths[demo_name])

    for _, image_path in ordered:
        slide = prs.slides.add_slide(blank)
        add_full_image(slide, image_path)
        set_slide_transition(slide)

    prs.core_properties.title = "Megazone Galaxy M365 Copilot Click-Through V2"
    prs.core_properties.subject = "50-slide presentation with animated demo highlights"
    prs.core_properties.author = "Megazone Cloud"
    prs.core_properties.keywords = "Megazone, Galaxy, Copilot, Cowork, Code, Scout, interactive, presentation"
    prs.save(OUTPUT)

    if len(prs.slides) != 50:
        raise RuntimeError(f"Expected 50 slides, created {len(prs.slides)}")
    print(f"Created: {OUTPUT}")
    print(f"Slides: {len(prs.slides)}")
    print(f"Animated GIF highlights: {sum(path.suffix.lower() == '.gif' for _, path in ordered)}")
    print(f"Size: {OUTPUT.stat().st_size / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    intro, main, demos = capture_v2_assets()
    build_v2(intro, main, demos)
