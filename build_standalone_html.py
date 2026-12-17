from __future__ import annotations

from base64 import b64encode
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
MAIN = ROOT / "galaxy.html"
OUTPUT = ROOT / "Megazone_Galaxy_M365Copilot_Standalone.html"
PUBLIC_BASE = "https://minajin-megazone.github.io/Megazone-Galaxy-M365Copilot/"
DEMOS = {
    "ClickThrough_All/CopilotOutlook_Demo_v1.html": ("s1", ROOT / "ClickThrough_All" / "CopilotOutlook_Demo_v1.html"),
    "ClickThrough_All/CopilotCowork_Office_Demo_v1.html": ("scw", ROOT / "ClickThrough_All" / "CopilotCowork_Office_Demo_v1.html"),
    "ClickThrough_All/CopilotCode_GIS_Demo_v1.html": ("s2", ROOT / "ClickThrough_All" / "CopilotCode_GIS_Demo_v1.html"),
    "ClickThrough_All/Scout_Trip_Demo_v1.html": ("s3", ROOT / "ClickThrough_All" / "Scout_Trip_Demo_v1.html"),
}


def encode_demo(path: Path, target: str) -> str:
    html = path.read_text(encoding="utf-8")
    html = re.sub(
        r'href="\.\./galaxy\.html#(?:s1|scw|s2|s3)" onclick="this\.classList\.add\(\'leaving\'\)"',
        f'href="#" onclick="parent.postMessage({{type:\'closeDemo\',target:\'{target}\'}},\'*\');return false;"',
        html,
    )
    return b64encode(html.encode("utf-8")).decode("ascii")


main_html = MAIN.read_text(encoding="utf-8")
encoded = {key: encode_demo(path, target) for key, (target, path) in DEMOS.items()}
bootstrap = r'''
<style>
#standaloneDemoFrame{position:fixed;inset:0;z-index:500;width:100vw;height:100dvh;border:0;background:#060a19;opacity:0;visibility:hidden;transform:scale(.98);transition:opacity .24s ease,transform .24s ease,visibility .24s}
#standaloneDemoFrame.open{opacity:1;visibility:visible;transform:scale(1)}
</style>
<iframe id="standaloneDemoFrame" title="Megazone interactive demo" allow="fullscreen; clipboard-write"></iframe>
<script>
window.__standaloneDemoDocs = __STANDALONE_DATA__;
const __standaloneDemoFrame = document.getElementById('standaloneDemoFrame');
window.addEventListener('message', event => {
  if (!event.data || event.data.type !== 'closeDemo') return;
  __standaloneDemoFrame.classList.remove('open');
  __standaloneDemoFrame.srcdoc = '';
  document.body.classList.remove('demo-transition');
  const target = document.getElementById(event.data.target);
  if (target) requestAnimationFrame(() => target.scrollIntoView({block:'start'}));
});
</script>
'''.replace("__STANDALONE_DATA__", repr(encoded))

old_navigation = "document.body.classList.add('demo-transition');setTimeout(()=>location.href=b.dataset.demo,RM?30:320);"
new_navigation = """document.body.classList.add('demo-transition');setTimeout(()=>{
  const standalone = window.__standaloneDemoDocs && window.__standaloneDemoDocs[b.dataset.demo];
  if(standalone){ __standaloneDemoFrame.srcdoc=decodeURIComponent(escape(atob(standalone))); __standaloneDemoFrame.classList.add('open'); return; }
  location.href=b.dataset.demo;
},RM?30:320);"""
main_html = main_html.replace(old_navigation, new_navigation)
main_html = main_html.replace("</body>", bootstrap + "\n</body>")
main_html = main_html.replace("<title>", "<meta name=\"description\" content=\"Megazone Galaxy M365 Copilot offline standalone package\">\n<title>", 1)

OUTPUT.write_text(main_html, encoding="utf-8")
print(f"Created: {OUTPUT}")
print(f"Size: {OUTPUT.stat().st_size / 1024 / 1024:.2f} MB")
print(f"Embedded demos: {len(encoded)}")
