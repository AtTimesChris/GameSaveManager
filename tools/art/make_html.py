"""Writes one HTML page per artwork piece (rendered to PNG by Edge headless)."""
from pathlib import Path
here = Path(__file__).parent

GLYPH = """
<svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" class="glyph">
  <defs>
    <linearGradient id="disk" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#5eead4"/><stop offset="1" stop-color="#0ea5e9"/>
    </linearGradient>
    <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#fbbf24"/><stop offset="1" stop-color="#f97316"/>
    </linearGradient>
  </defs>
  <!-- sync ring -->
  <path d="M100 18 A82 82 0 0 1 178 76" fill="none" stroke="url(#ring)" stroke-width="13" stroke-linecap="round"/>
  <polygon points="186,58 182,96 156,72" fill="#f97316"/>
  <path d="M100 182 A82 82 0 0 1 22 124" fill="none" stroke="url(#ring)" stroke-width="13" stroke-linecap="round"/>
  <polygon points="14,142 18,104 44,128" fill="#fbbf24"/>
  <!-- save disk -->
  <rect x="50" y="48" width="100" height="104" rx="14" fill="url(#disk)"/>
  <rect x="68" y="48" width="58" height="34" rx="4" fill="#0b1e33"/>
  <rect x="106" y="54" width="12" height="22" rx="2" fill="#5eead4"/>
  <rect x="64" y="100" width="72" height="44" rx="6" fill="#e6fffb"/>
  <rect x="74" y="112" width="52" height="5" rx="2.5" fill="#94a3b8"/>
  <rect x="74" y="124" width="38" height="5" rx="2.5" fill="#94a3b8"/>
</svg>"""

BASE_CSS = """
html,body{margin:0;padding:0;width:100%;height:100%;overflow:hidden;font-family:'Segoe UI',system-ui,sans-serif}
.bg{position:absolute;inset:0;background:radial-gradient(circle at 25% 20%,#1d4e89 0%,#0b1e33 55%,#060d18 100%)}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(94,234,212,.06) 1px,transparent 1px),
linear-gradient(90deg,rgba(94,234,212,.06) 1px,transparent 1px);background-size:48px 48px}
.title{color:#f1f5f9;font-weight:800;letter-spacing:.5px;line-height:1.02}
.title b{color:#5eead4;font-weight:800}
.sub{color:#94a3b8;font-weight:600;letter-spacing:3px;text-transform:uppercase}
.glyph{filter:drop-shadow(0 10px 30px rgba(14,165,233,.35))}
"""

PAGES = {
    # Steam library capsule (portrait) 600x900
    "cover": (600, 900, """<div class="bg"></div><div class="grid"></div>
      <div style="position:absolute;top:150px;left:0;right:0;text-align:center">
        <div style="width:330px;height:330px;margin:0 auto">{glyph}</div>
        <div class="title" style="font-size:70px;margin-top:40px">Game<br><b>Save</b><br>Manager</div>
        <div class="sub" style="font-size:20px;margin-top:30px">PC &middot; Steam Deck &middot; NAS</div>
      </div>"""),
    # Steam wide capsule 920x430
    "wide": (920, 430, """<div class="bg"></div><div class="grid"></div>
      <div style="position:absolute;top:65px;left:60px;width:300px;height:300px">{glyph}</div>
      <div style="position:absolute;top:110px;left:400px">
        <div class="title" style="font-size:66px">Game <b>Save</b><br>Manager</div>
        <div class="sub" style="font-size:19px;margin-top:22px">PC &middot; Steam Deck &middot; NAS</div>
      </div>"""),
    # Steam hero (library header) 1920x620 - no text (the logo goes on top)
    "hero": (1920, 620, """<div class="bg"></div><div class="grid"></div>
      <div style="position:absolute;right:140px;top:60px;width:500px;height:500px;opacity:.9">{glyph}</div>
      <div style="position:absolute;left:0;top:0;bottom:0;width:60%;background:linear-gradient(90deg,rgba(6,13,24,.85),transparent)"></div>"""),
    # Steam logo (transparent) 1280x360
    "logo": (1280, 360, """<div style="position:absolute;top:40px;left:40px;width:280px;height:280px">{glyph}</div>
      <div style="position:absolute;top:110px;left:345px">
        <div class="title" style="font-size:80px;white-space:nowrap;text-shadow:0 6px 24px rgba(0,0,0,.6)">Game <b>Save</b> Manager</div>
        <div class="sub" style="font-size:26px;margin-top:14px;text-shadow:0 4px 14px rgba(0,0,0,.7)">PC &middot; Steam Deck &middot; NAS</div>
      </div>"""),
    # icon (transparent) 256x256
    "icon": (256, 256, """<div style="position:absolute;inset:8px;border-radius:52px;background:radial-gradient(circle at 30% 25%,#1d4e89,#0b1e33 70%)"></div>
      <div style="position:absolute;inset:22px">{glyph}</div>"""),
}

for name, (w, h, body) in PAGES.items():
    html = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{BASE_CSS}"
            f"html,body{{width:{w}px;height:{h}px;background:transparent}}.glyph{{width:100%;height:100%}}</style></head>"
            f"<body><div style='position:relative;width:{w}px;height:{h}px;overflow:hidden'>{body.replace('{glyph}', GLYPH)}</div></body></html>")
    (here / f"{name}.html").write_text(html, encoding="utf-8")
    print(name, w, h)
