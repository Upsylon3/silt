"""Bring planet.json (and the generator sources) in line with reference/Silt.md.

The text is canon. Each entry below quotes the passage of Silt.md it follows.
The script is idempotent and stdlib-only, so it runs without numpy/scipy.
Run it, then build.py.
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parent

SITE_TEXT = {
    # "Veirnith lies on the illuminated edge of the geometric terminator."
    # "About 2,100 years ago it became the first city to stay through a complete swing,
    # when its charter joined three settlements." / "the largest city on Silt, a megalopolis"
    'Veirnith': (
        'Largest known Fahri city. Its successive settlements held a difficult boundary by linking reservoirs, terraces, drains and ventilation. The city survey follows those systems into the buried districts.',
        'Largest city on Silt, a megalopolis on the illuminated edge of the terminator. About 2,100 years ago it became the first city to stay through a complete swing, when its charter joined three earlier settlements. Their successors held a difficult boundary by linking reservoirs, terraces, drains and ventilation. The city survey follows those systems into the buried districts.'),
    # "Havreth kept the spring basins" / "The upstream release town gets leverage over a much larger city."
    'Havreth': (
        'Upland reservoir keeper and inspection town. Water here feeds the lower city under a negotiated release schedule.',
        'Upstream release town that has kept the spring basins since the early gatherings. Water here feeds Veirnith under a negotiated release schedule, which gives the town leverage over a much larger city. A landing below the basins keeps a ferry link around the head of the sound.'),
    # "Tavren grows into a secondary market and ferry city" / assembly terraces, clay quay workshops.
    'Tavren': (
        'Terrace market at the foot of older roadworks. Its upper neighborhood has an abandoned stair intake.',
        'Secondary market and ferry city below the old assembly terraces. Clay quay workshops build and repair boats, and the upper neighborhood keeps an abandoned stair intake.'),
    # "Nereth reaches about 270,000 around heat services and repair yards."
    'Nereth': (
        'Reservoir roads survive as property lines. Thermal pipes run beside the early embankment.',
        'Cold-shore city grown around heat distribution, sidings and repair yards on the Inner Sound Line. Reservoir roads survive as property lines, and thermal pipes run beside the early embankment.'),
    # "Khiren itself is offshore and has a sea link to Keth Landing."
    'Khiren': (
        'Small coldward station with an insulated link to the pass stores.',
        'Small offshore coldward station. Its sea link to Keth Landing carries crews and stores. Mainland traffic for the ice stores goes through Khiren Relay.'),
    # "Mainland traffic reaches the ice stores via Khiren Relay."
    'Khiren Relay': (
        'The early detour favored the hotter flank. Modern service towns on the colder side stayed small, even when engineering made the road passable.',
        'The early detour favored the hotter flank. Modern service towns on the colder side stayed small, even when engineering made the road passable. Mainland traffic for the Khiren Ice Stores leaves the road here.'),
    # "Keth Landing and Varan Hook provide outfitting and a last chance to turn back."
    # "...a railway across the Varan headland to Varan Hook, where traffic boards a ship for Keth Landing."
    'Varan Hook': (
        'The darkward tip of the long headland offers a shorter departure line than the inner shore. Crews pool stores here before the longest open-water leg.',
        'The darkward tip of the long headland shortens the first exposed passage from Keth Landing. Outfitters and the western terminal of the Varan portage give crews a last chance to provision or turn back.'),
    # "ocean vessels call at Ildren and Inlet Watch. From there the old portage is a railway across the Varan headland"
    'Inlet Watch': (
        'A nearshore lookout marks the final chance to turn back or take a protected approach around the headland. Most crews camped here without forming a large town.',
        'Ocean-side terminal of the Varan portage. Ships from Ildren call in the sheltered inlet, and the headland railway carries through passengers and sealed freight across to Varan Hook. The old lookout still watches crews leave on the offshore leg to the Sethri Skerries. When the head of the inlet freezes, ice boats keep a channel open to the quay.'),
}

# Realm 10. Silt.md places Dareth in "848 × 530 km highlands" with "frozen uplands",
# heated benches, production wells and the Old Spring Court; nothing there is a fjord.
REALM = (10, 'Dareth Fjords', 'Dareth Highlands',
         'Settlement depends on thermal refuges and a chain of maintained reservoirs. Districts share repair crews and stored fuel.',
         'Settlement depends on a deep geothermal field in the frozen highlands. The Old Spring Court adjudicates heat shares, and the freight benches share repair crews and stored fuel.')

# "As water drains from the southern quarter, ancient terraces and a small,
# pressure-sealed building emerge. The public gives the terraces their name."
MARKER = ('South Terrace', 'Buried Gardens',
          'Veirnith’s buried agricultural system. The manuscript puts the newly exposed building inside the lower terraces.',
          'Ancient terraces under Veirnith’s southern quarter. When the flood drains, the public names them the Buried Gardens. The newly exposed pressure-sealed building stands inside the lower terraces.')


def patch_data():
    path = root / 'planet.json'
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    sites = {s['name']: s for s in data['sites']}
    for name, (old, new) in SITE_TEXT.items():
        site = sites[name]
        if site['text'] not in (old, new):
            raise SystemExit(f'{name}: unexpected text, refusing to overwrite:\n{site["text"]}')
        site['text'] = new
    index, old_name, new_name, old_text, new_text = REALM
    realm = data['realms'][index]
    if realm[0] not in (old_name, new_name):
        raise SystemExit(f'realm {index} is {realm[0]!r}')
    realm[0], realm[3] = new_name, new_text
    for marker in data['markers']:
        if marker['name'] in (MARKER[0], MARKER[1]):
            marker['name'], marker['text'] = MARKER[1], MARKER[3]
            break
    else:
        raise SystemExit('Buried Gardens marker not found')
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def patch_sources():
    """Keep the upstream generators in step so a full rerun reproduces the fix."""
    pairs = [pair for pair in SITE_TEXT.values()]
    pairs += [(REALM[1], REALM[2]), (REALM[3], REALM[4]),
              (f'["{MARKER[0]}","ruin"', f'["{MARKER[1]}","ruin"'), (MARKER[2], MARKER[3])]
    for name in ('generate.py', 'settlement_geography.py'):
        path = root / name
        text = path.read_text(encoding='utf-8', newline='')
        updated = text
        for old, new in pairs:
            # Skip pairs already applied: some new texts extend the old ones,
            # and replacing again would repeat the added sentence.
            if new not in updated:
                updated = updated.replace(old, new)
        if updated != text:
            path.write_text(updated, encoding='utf-8', newline='')


if __name__ == '__main__':
    patch_data()
    patch_sources()
    print('planet.json and generator sources reconciled with Silt.md')
