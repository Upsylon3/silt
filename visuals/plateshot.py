"""Export one plate of Silt-Plates.html as a PNG, the way the PDF annex expects it.

usage:  python plateshot.py <plate-id> [scale]
        plate ids: forms anatomy crossing sightline crops wax veirnith dareth
Renders the plate alone in headless Edge at 1600 x 1000 css px times scale
(default 2, giving the 3200 x 2000 files in plates/), writes
plates/Plate-<n>-<id>.png, and reports whether the page drew without errors.
Then run reference/revise_reference.py to put the plates into the PDF.
"""
import re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ['forms', 'anatomy', 'crossing', 'sightline', 'crops', 'wax', 'veirnith', 'dareth']
plate = sys.argv[1]
scale = sys.argv[2] if len(sys.argv) > 2 else '2'
out = HERE / 'plates' / f'Plate-{ORDER.index(plate) + 1}-{plate}.png'
src = (HERE / 'Silt-Plates.html').read_text(encoding='utf-8')
inject = ("<script>window.__solo=%r;window.addEventListener('error',e=>document.documentElement.setAttribute('data-err',e.message))</script>"
          "<style>figure{grid-template-columns:1fr!important}header,footer,figcaption{display:none!important}"
          "body{padding:0!important}main{gap:0!important}.wrap{max-width:none!important}</style>") % plate
page = Path(tempfile.gettempdir()) / f'silt-plate-{plate}.html'
page.write_text(inject + src, encoding='utf-8')
edge = r'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
url = 'file:///' + page.as_posix()
base = [edge, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--window-size=1600,1000', '--virtual-time-budget=30000']
subprocess.run(base + [f'--force-device-scale-factor={scale}', f'--screenshot={out}', url], capture_output=True)
dom = subprocess.run(base + ['--dump-dom', url], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
page.unlink(missing_ok=True)
err = re.search(r'data-error="([^"]*)"', dom) or re.search(r'data-err="([^"]*)"', dom)
print(out.name, 'drawn' if 'data-done="1"' in dom else 'NOT DRAWN', '- error: ' + err.group(1) if err else '- no errors')
