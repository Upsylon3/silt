"""Assemble the GitHub Pages site for Silt into _site/.

    python site/build_site.py        # needs Python-Markdown: pip install markdown

The site is built from the repository as it stands: the atlas that
generators/build.py wrote, the master text reference/Silt.md, the science
annex PDF and the plates. Nothing here is canon; it only presents it.
"""
import html
import json
import re
import shutil
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SITE = Path(__file__).resolve().parent
OUT = ROOT/'_site'
PLATE_ORDER = ['forms', 'anatomy', 'crossing', 'sightline', 'crops', 'wax', 'veirnith', 'dareth']
ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X']


def page(title, body, active, description='', extra_head=''):
    nav = [('index.html', 'Home'), ('atlas/', 'Atlas'), ('reference.html', 'Reference'), ('plates.html', 'Plates'),
           ('Silt_Worldbuilding_Reference.pdf', 'Science annex (PDF)')]
    links = ''.join(f'<a href="{href}"{" aria-current=\"page\"" if name == active else ""}>{name}</a>' for href, name in nav)
    template = (SITE/'template.html').read_text(encoding='utf-8')
    return (template.replace('{{title}}', html.escape(title)).replace('{{description}}', html.escape(description))
            .replace('{{nav}}', links).replace('{{body}}', body).replace('{{head}}', extra_head))


def plate_titles():
    src = (ROOT/'visuals'/'Silt-Plates.html').read_text(encoding='utf-8')
    titles = {}
    for ident, title in re.findall(r"id:'([a-z]+)'\s*,(?:\s*num:'[^']*'\s*,)?\s*title:'([^']*)'", src):
        titles[ident] = title            # later definitions replace earlier ones, as in the plates page
    return titles


def facts():
    data = json.loads((ROOT/'generators'/'planet.json').read_text(encoding='utf-8'))
    c, m, e = data.get('culture', {}), data.get('measure', {}), data.get('economy', {})
    out = [
        (f"{data['census']['world']/1e6:.0f} million", 'Fahri, in three forms of one species'),
        (str(len(data['sites'])), 'named settlements'),
        (str(len(data['realms'])), 'states'),
    ]
    if c:
        out += [(str(len(c['languages'])), 'mapped languages'), (str(len(c['faiths'])), 'traditions')]
    if m:
        out.append((str(len(m['stations'])), 'stations of the Measure'))
    if e:
        out.append((f"{round(e['world']['energyGW'])} GW", 'of energy, a third of it from the never-setting star and the wind'))
    return out


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT/'atlas').mkdir(parents=True)
    (OUT/'plates').mkdir()
    shutil.copy(SITE/'site.css', OUT/'site.css')
    shutil.copy(ROOT/'reference'/'Silt-Atlas.html', OUT/'atlas'/'index.html')
    shutil.copy(ROOT/'reference'/'Silt_Worldbuilding_Reference.pdf', OUT/'Silt_Worldbuilding_Reference.pdf')
    (OUT/'.nojekyll').write_text('', encoding='utf-8')

    # The reference: Silt.md with a table of contents.
    text = (ROOT/'reference'/'Silt.md').read_text(encoding='utf-8')
    md = markdown.Markdown(extensions=['tables', 'sane_lists', 'toc'],
                           extension_configs={'toc': {'permalink': '#', 'toc_depth': '2-3'}})
    body = md.convert(text)
    body = re.sub(r'<table>', '<div class="table-wrap"><table>', body).replace('</table>', '</table></div>')
    reference = f'<div class="reference"><nav class="toc" aria-label="Contents"><h2>Contents</h2>{md.toc}</nav><article class="prose">{body}</article></div>'
    (OUT/'reference.html').write_text(page('Silt · Reference', reference, 'Reference',
                                           'The master text of the Silt setting.'), encoding='utf-8')

    # Plates.
    titles = plate_titles()
    cards = []
    for i, ident in enumerate(PLATE_ORDER):
        src = ROOT/'visuals'/'plates'/f'Plate-{i+1}-{ident}.png'
        if not src.exists():
            continue
        shutil.copy(src, OUT/'plates'/src.name)
        title = titles.get(ident, ident.title())
        cards.append(f'<figure class="plate"><a href="plates/{src.name}"><img src="plates/{src.name}" alt="Plate {ROMAN[i]}: {html.escape(title)}" loading="lazy"></a>'
                     f'<figcaption><span>Plate {ROMAN[i]}</span>{html.escape(title)}</figcaption></figure>')
    plates = ('<section class="intro narrow"><h1>Plates</h1><p>The illustrated plates of the science annex. Each follows the setting’s physics: '
              'the low, fixed star, the lightward wind and the bodies of the Fahri. Select a plate for the full image.</p></section>'
              f'<section class="gallery">{"".join(cards)}</section>')
    (OUT/'plates.html').write_text(page('Silt · Plates', plates, 'Plates', 'The illustrated plates of the Silt science annex.'), encoding='utf-8')

    # Home.
    first = re.search(r'^# Silt\s*\n+(.+?)\n\n', text, re.S).group(1)
    lead = markdown.markdown(first)
    stats = ''.join(f'<div class="stat"><b>{html.escape(v)}</b><span>{html.escape(k)}</span></div>' for v, k in facts())
    cover = f'plates/Plate-7-veirnith.png' if (OUT/'plates'/'Plate-7-veirnith.png').exists() else ''
    home = f'''<section class="hero">
  <div class="hero-text">
    <p class="eyebrow">A worldbuilding setting</p>
    <h1>Silt</h1>
    <div class="lead">{lead}</div>
    <p class="actions"><a class="button primary" href="atlas/">Open the atlas</a><a class="button" href="reference.html">Read the reference</a></p>
  </div>
  {f'<a class="hero-plate" href="plates.html"><img src="{cover}" alt="Plate VII: Veirnith, in section"></a>' if cover else ''}
</section>
<section class="stats">{stats}</section>
<section class="cards">
  <a class="card" href="atlas/"><h2>The planetary atlas</h2><p>A zoomable atlas on the Fahri belt chart: relief, climate, ecology and tectonics; states, cultures, languages and traditions; the economy and its freight; history and the 590-year circuit; the hidden network of the Measure; and surveys of the Inner Sea, Veirnith, Lake Varesh and Dareth.</p><span>Open the atlas →</span></a>
  <a class="card" href="reference.html"><h2>The reference</h2><p>The master text: the planet and its tidal lock, the biosphere and the Fahri, settlement and migration, peoples, languages and belief, economy and trade, the Measure, and Cahleth’s story.</p><span>Read the reference →</span></a>
  <a class="card" href="Silt_Worldbuilding_Reference.pdf"><h2>The science annex</h2><p>The illustrated PDF behind the figures: the orbit and its 590-year swing, the climate, the living systems and Fahri ancestry, with worked calculations and plates.</p><span>Download the PDF →</span></a>
  <a class="card" href="plates.html"><h2>Plates</h2><p>Eight illustrated plates, from the three forms of the Fahri to Veirnith in section and the heated benches of Dareth.</p><span>See the plates →</span></a>
</section>'''
    (OUT/'index.html').write_text(page('Silt', home, 'Home', 'Silt, a tidally locked world, its atlas and its reference.'), encoding='utf-8')
    size = sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
    print(f'Built _site/: {len(list(OUT.rglob("*")))} entries, {size/1e6:.1f} MB')


if __name__ == '__main__':
    build()
