from __future__ import annotations

from pathlib import Path
from typing import Iterable

from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent
ASSET_DIR = ROOT / "ppt_assets"
OUTPUT = ROOT / "Megazone_Galaxy_M365Copilot_ClickThrough.pptx"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
VIEWPORT = {"width": 1920, "height": 1080}

NAVY = RGBColor(7, 11, 20)
PANEL = RGBColor(11, 18, 36)
SKY = RGBColor(143, 211, 255)
LAVENDER = RGBColor(185, 166, 255)
WHITE = RGBColor(242, 246, 255)
MUTED = RGBColor(177, 187, 218)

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
DEMO_RETURN = {"Outlook": 2, "Cowork": 3, "Code": 4, "Scout": 5}
DEMO_LABELS = {
    "Outlook": "M365 Copilot in Outlook",
    "Cowork": "M365 Copilot Cowork",
    "Code": "Copilot Code GIS",
    "Scout": "Scout Autopilot",
}


def select_evenly(total: int, count: int = 20) -> list[int]:
    if total <= count:
        return list(range(total))
    return [round(index * (total - 1) / (count - 1)) for index in range(count)]


def capture_assets() -> tuple[list[Path], list[Path], dict[str, list[Path]]]:
    ASSET_DIR.mkdir(exist_ok=True)
    intro_dir = ASSET_DIR / "intro"
    main_dir = ASSET_DIR / "main"
    intro_dir.mkdir(exist_ok=True)
    main_dir.mkdir(exist_ok=True)
    intro_cached = sorted(intro_dir.glob("intro_*.png"))
    main_cached = sorted(main_dir.glob("main_*.png"))
    demo_cached = {
        name: sorted((ASSET_DIR / "demos" / name.lower()).glob(f"{name.lower()}_*.png"))
        for name in DEMO_FILES
    }
    if len(intro_cached) == 5 and len(main_cached) == 7 and all(len(paths) == 20 for paths in demo_cached.values()):
        return intro_cached, main_cached, demo_cached

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=str(EDGE),
            args=["--disable-gpu", "--force-device-scale-factor=1"],
        )
        page = browser.new_page(viewport=VIEWPORT, device_scale_factor=1)

        page.goto(GALAXY_FILE.as_uri(), wait_until="load")
        page.wait_for_timeout(900)
        intro_paths: list[Path] = []
        for index in range(5):
            if index:
                page.locator("#igNext").click(force=True)
                page.wait_for_timeout(2550)
            path = intro_dir / f"intro_{index + 1:02d}.png"
            page.screenshot(path=str(path), animations="disabled")
            intro_paths.append(path)

        main_paths: list[Path] = []
        for index, (label, section_id) in enumerate(MAIN_SECTIONS, start=1):
            page.goto(GALAXY_FILE.as_uri(), wait_until="load")
            page.wait_for_timeout(250)
            page.evaluate(
                """([id]) => {
                    const intro = document.getElementById('intro');
                    intro.classList.add('gone');
                    intro.style.transition = 'none';
                    document.body.classList.remove('intro-lock');
                    const root = document.documentElement;
                    const old = root.style.scrollBehavior;
                    root.style.scrollBehavior = 'auto';
                    document.getElementById(id).scrollIntoView({block:'start'});
                    root.style.scrollBehavior = old;
                    window.dispatchEvent(new Event('scroll'));
                }""",
                [section_id],
            )
            page.wait_for_timeout(750)
            path = main_dir / f"main_{index:02d}_{section_id}.png"
            page.screenshot(path=str(path), animations="disabled")
            main_paths.append(path)

        demo_paths: dict[str, list[Path]] = {}
        for demo_name, demo_file in DEMO_FILES.items():
            demo_dir = ASSET_DIR / "demos" / demo_name.lower()
            demo_dir.mkdir(parents=True, exist_ok=True)
            page.goto(demo_file.as_uri(), wait_until="load")
            page.wait_for_timeout(700)
            total = int(page.evaluate("STEPS.length"))
            selected = select_evenly(total, 20)
            paths: list[Path] = []
            for cut, step_index in enumerate(selected, start=1):
                page.evaluate(
                    """(index) => {
                        if (typeof clearTransitions === 'function') clearTransitions();
                        renderStep(index, true);
                        const slide = document.getElementById('card-slide');
                        const feature = document.getElementById('feature-card');
                        if (slide) slide.classList.remove('instant-swap');
                        if (feature) feature.classList.remove('instant-swap');
                    }""",
                    step_index,
                )
                page.wait_for_timeout(220)
                path = demo_dir / f"{demo_name.lower()}_{cut:02d}_step_{step_index + 1:02d}.png"
                page.screenshot(path=str(path), animations="disabled")
                paths.append(path)
            demo_paths[demo_name] = paths
        browser.close()

    return intro_paths, main_paths, demo_paths


def set_slide_transition(slide) -> None:
    slide_el = slide._element
    for old in slide_el.findall("{http://schemas.openxmlformats.org/presentationml/2006/main}transition"):
        slide_el.remove(old)
    transition = OxmlElement("p:transition")
    transition.set("spd", "fast")
    fade = OxmlElement("p:fade")
    transition.append(fade)
    insert_at = 2 if len(slide_el) > 2 else len(slide_el)
    slide_el.insert(insert_at, transition)


def add_full_image(slide, image_path: Path) -> None:
    slide.shapes.add_picture(str(image_path), 0, 0, width=Inches(13.333333), height=Inches(7.5))


def add_text_overlay(slide, text: str, left: float, top: float, width: float, height: float, *, align=PP_ALIGN.CENTER) -> object:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = PANEL
    shape.fill.transparency = 18
    shape.line.color.rgb = SKY
    shape.line.transparency = 35
    frame = shape.text_frame
    frame.clear()
    frame.margin_left = Inches(0.08)
    frame.margin_right = Inches(0.08)
    frame.margin_top = Inches(0.03)
    frame.margin_bottom = Inches(0.02)
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraph = frame.paragraphs[0]
    paragraph.text = text
    paragraph.alignment = align
    paragraph.font.name = "Malgun Gothic"
    paragraph.font.bold = True
    paragraph.font.size = Pt(11)
    paragraph.font.color.rgb = WHITE
    return shape


def add_nav(slide, previous_slide=None, next_slide=None, return_slide=None, label: str = "") -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(4.25), Inches(7.03), Inches(4.83), Inches(0.34))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.fill.transparency = 8
    bar.line.color.rgb = LAVENDER
    bar.line.transparency = 55

    previous = add_text_overlay(slide, "◀ 이전", 4.43, 7.07, 1.08, 0.26)
    if previous_slide is not None:
        previous.click_action.target_slide = previous_slide
    else:
        previous.text_frame.paragraphs[0].font.color.rgb = MUTED

    counter = add_text_overlay(slide, label, 5.57, 7.07, 2.13, 0.26)
    counter.line.transparency = 100

    next_button = add_text_overlay(slide, "다음 ▶", 7.76, 7.07, 1.08, 0.26)
    if next_slide is not None:
        next_button.click_action.target_slide = next_slide
    else:
        next_button.text_frame.paragraphs[0].font.color.rgb = MUTED

    if return_slide is not None:
        home = add_text_overlay(slide, "Megazone AI 소개로 돌아가기", 10.42, 0.18, 2.58, 0.36)
        home.text_frame.paragraphs[0].font.size = Pt(9)
        home.click_action.target_slide = return_slide


def add_main_demo_button(slide, label: str, target_slide) -> None:
    button = add_text_overlay(slide, f"✦ {label} 데모보기", 9.75, 6.40, 3.10, 0.48)
    button.fill.fore_color.rgb = LAVENDER
    button.fill.transparency = 5
    button.line.color.rgb = SKY
    button.text_frame.paragraphs[0].font.size = Pt(13)
    button.click_action.target_slide = target_slide


def build_presentation(intro_paths: list[Path], main_paths: list[Path], demo_paths: dict[str, list[Path]]) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    slides = []
    slide_meta: list[tuple[str, int]] = []
    for index, image in enumerate(intro_paths, start=1):
        slide = prs.slides.add_slide(blank)
        add_full_image(slide, image)
        slides.append(slide)
        slide_meta.append(("intro", index))
    main_start = len(slides)
    for index, image in enumerate(main_paths, start=1):
        slide = prs.slides.add_slide(blank)
        add_full_image(slide, image)
        slides.append(slide)
        slide_meta.append(("main", index))

    demo_starts: dict[str, int] = {}
    for demo_name in ("Outlook", "Cowork", "Code", "Scout"):
        demo_starts[demo_name] = len(slides)
        for cut, image in enumerate(demo_paths[demo_name], start=1):
            slide = prs.slides.add_slide(blank)
            add_full_image(slide, image)
            slides.append(slide)
            slide_meta.append((demo_name, cut))

    for index, slide in enumerate(slides):
        set_slide_transition(slide)
        kind, number = slide_meta[index]
        previous = slides[index - 1] if index > 0 else None
        next_slide = slides[index + 1] if index + 1 < len(slides) else slides[main_start]

        if kind == "intro":
            label = f"은하 인트로 {number}/{len(intro_paths)}"
            add_nav(slide, previous, next_slide, None, label)
        elif kind == "main":
            label = f"{MAIN_SECTIONS[number - 1][0]}"
            add_nav(slide, previous, next_slide, slides[main_start], label)
            section_demo = {
                2: "Outlook",
                3: "Cowork",
                4: "Code",
                5: "Scout",
            }.get(number)
            if section_demo:
                add_main_demo_button(slide, DEMO_LABELS[section_demo], slides[demo_starts[section_demo]])
        else:
            demo_name = kind
            start = demo_starts[demo_name]
            count = len(demo_paths[demo_name])
            end = start + count - 1
            previous_demo = slides[index - 1] if index > start else slides[main_start + DEMO_RETURN[demo_name] - 1]
            next_demo = slides[index + 1] if index < end else slides[main_start + DEMO_RETURN[demo_name] - 1]
            add_nav(
                slide,
                previous_demo,
                next_demo,
                slides[main_start + DEMO_RETURN[demo_name] - 1],
                f"{DEMO_LABELS[demo_name]} {number}/{count}",
            )

    prs.core_properties.title = "Megazone Galaxy M365 Copilot Click-Through"
    prs.core_properties.subject = "Interactive presentation version of the Megazone Galaxy website"
    prs.core_properties.author = "Megazone Cloud"
    prs.core_properties.keywords = "Megazone, Galaxy, Copilot, Cowork, Code, Scout, PPT"
    prs.save(OUTPUT)


def validate_output() -> None:
    prs = Presentation(OUTPUT)
    if len(prs.slides) < 80:
        raise RuntimeError(f"Unexpected slide count: {len(prs.slides)}")
    if not OUTPUT.exists() or OUTPUT.stat().st_size < 1_000_000:
        raise RuntimeError("Presentation output is missing or unexpectedly small")
    print(f"Created: {OUTPUT}")
    print(f"Slides: {len(prs.slides)}")
    print(f"Size: {OUTPUT.stat().st_size / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    intro_assets, main_assets, demos_assets = capture_assets()
    build_presentation(intro_assets, main_assets, demos_assets)
    validate_output()
