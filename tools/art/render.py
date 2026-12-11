"""Renders each artwork HTML page to PNG with Edge headless (local only, nothing downloaded)."""
import subprocess
from pathlib import Path
here = Path(__file__).resolve().parent
edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
sizes = {"cover": (600, 900), "wide": (920, 430), "hero": (1920, 620), "logo": (1280, 360), "icon": (256, 256)}

for name, (w, h) in sizes.items():
    out = here / f"{name}.png"
    out.unlink(missing_ok=True)
    subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                    f"--user-data-dir={here / 'edgeprof'}", "--default-background-color=00000000",
                    f"--window-size={w},{h}", f"--screenshot={out}", (here / f"{name}.html").as_uri()],
                   capture_output=True, timeout=60)
    print(name, out.stat().st_size if out.exists() else "MISSING")
