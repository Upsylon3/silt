"""Peoples, languages and belief on Silt: the canonical tables and the cultural model.

Silt.md, "Peoples, languages and belief", is the master text. These tables are
the atlas's copy of it, and check_canon.py compares the two. Change a name or an
assignment in Silt.md first, then here, then regenerate.

The model is deliberately independent of the political map. Each named
settlement records its own cultural sphere, first and second language, and
leading and second tradition. Unnamed inhabited ground takes the group whose
settlements it can reach most cheaply over the same land, sea and shelf-ice
travel graph that assigns political affiliation, with a head start for larger
towns. Language, sphere and faith regions therefore follow travel, and they
cross the political borders wherever the settlements on either side do.
Contact zones, where a second language or tradition is also in everyday use, come
from two sources: ground that two groups reach at nearly equal cost, and the
hinterland of a settlement that records a second language or tradition.
"""
import base64, io, math

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.sparse import csr_matrix, hstack, vstack
from scipy.sparse.csgraph import dijkstra

from settlement_census import WORLD_RESIDENTS

VEIRNITH = 4_600_000
# Travel-cost head start per tenfold of size below Veirnith. One unit is about
# one degree of easy land travel on the affiliation graph.
SIZE_HEAD_START = 3.0
# Traditions are kept more locally than languages: a big city's leading
# tradition does not override the shrines and courts of the towns around it.
FAITH_HEAD_START = 1.2
# An isolate is spoken in its own towns and within this travel cost of them,
# no farther: the countryside beyond speaks a neighbouring family's language.
ISOLATE_REACH = 3.0
# Ground two groups reach within this cost of each other is a contact zone.
CONTACT_MARGIN = 2.2
# A settlement's recorded second language or tradition is in everyday use within
# this travel cost of it.
SECOND_REACH = 5.0

# ---------------------------------------------------------------------------
# Languages
# ---------------------------------------------------------------------------
# Five families and three isolates. "label" is the route-register label of the
# worldbuilding reference PDF (p. 24) that the family is named after, if any.
# Route labels name regions and peoples loosely; a language family is a
# separate fact about a person, as are form, descent, route and citizenship.
FAMILIES = [
    dict(id='veyric', name='Veyric', kind='family', label='Veyri',
         text='The languages of the Inner Sea hearth and the lightward rim road. Their speakers carried one vocabulary of deposits, water accounts and repair to every shore the old courts served. Light patterns stay short and private; public business is spoken and written.'),
    dict(id='thesiric', name='Thesiric', kind='family', label=None,
         text='The south-belt family of the Thesiri fan and Eshvar Sound. River gauging, granary grading and release audits give it a precise technical vocabulary, and Eshvari carries the same roots to sea.'),
    dict(id='selnic', name='Selnic', kind='family', label=None,
         text='The family of the warm edge and Lake Varesh. Its speakers have long lived in glare, so sound and frill posture carry more of the grammar than light, and every statement marks whether its evidence was seen in shade or in direct light.'),
    dict(id='orrathic', name='Orrathic', kind='family', label='Orrathi',
         text='The family of the Outer Continent’s wet belt and its harbors. Pitch and timing carry meaning, a habit attributed to calling across wind and fog. Speakers say “heat-hand” and “cold-hand” for left and right, the bearings of the old road.'),
    dict(id='dren', name='Dren', kind='family', label='Dren',
         text='The cold-margin family, spoken along the darkward coasts of both continents and in the Dareth highlands. Every Dren language keeps a full lamp register: slow light patterns that large dim-light receptors read across ice where sound fails.'),
    dict(id='tirreshi', name='Tirreshi', kind='isolate', label=None,
         text='An isolate of the Varren Cut. The circuit has passed through the Cut for millennia; Tirreshi took Road Tongue words for water, stores and travel without changing its grammar.'),
    dict(id='khireni', name='Khireni', kind='isolate', label=None,
         text='An isolate of offshore Khiren and its relay. Its counting and kin words match nothing on either shore of the sound.'),
    dict(id='erevani', name='Erevani', kind='isolate', label=None,
         text='An isolate of the Erevan uplands, spoken by households who quarried and kept wells there before the shelf charters.'),
]

# Mapped languages, in legend order. Colours share a hue within a family.
LANGUAGES = [
    dict(id='veirni', name='Veirni', family='veyric', color='#e6b768',
         text='The civic language of Veirnith and its shore, and the modern standard of the family. Its charter register is the working language of utilities, rail timetables and the Office of Measure across the belt.'),
    dict(id='avari', name='Avari', family='veyric', color='#c98f52',
         text='The language of the two Avar cities and the cold shore of the sound. Most of its speakers in Keth Avar are Keth and most in Avar Quays are Central: language and form are separate facts.'),
    dict(id='narethi', name='Narethi', family='veyric', color='#f0d696',
         text='The terrace and assembly language of the Nareth Uplands, from Tavren’s quays to the high pass. Marked paths between springs keep local memory routes.'),
    dict(id='veyri', name='Rim Veyri', family='veyric', color='#d99a76',
         text='The well-road speech of the lightward rim. Its terms for queue order, tank capacity and inherited water shares pass from town to town along the same dry road.'),
    dict(id='veshi', name='Veshi', family='veyric', color='#b8875c',
         text='The Veyric language at the far end of the rim road. Pass and port households share transit law, and its trade register borrows freely from Ildreni.'),
    dict(id='thesiri', name='Thesiri', family='thesiric', color='#95c27c',
         text='The river language of the Thesiri fan and the junction markets north of it. Its numerals and flow terms are the basin’s audit language.'),
    dict(id='eshvari', name='Eshvari', family='thesiric', color='#6cb39f',
         text='The language of Eshvar Sound and its port wards, with a coastal register for wind, depth and safe turns. It reaches the seam well towns on the far side of the sound.'),
    dict(id='seln', name='Seln', family='selnic', color='#e57f60',
         text='The language of Lake Varesh and the inland road. Its name means “shade”; its evidential suffixes record whether something was seen in the cliff’s shadow or under the star.'),
    dict(id='varri', name='Varri', family='selnic', color='#f4ad86',
         text='The orchard-and-waterworks language of Ashal Var and the shaded markets of the warm belt edge, spoken by Ashal and Central households alike.'),
    dict(id='orrathi', name='Orrathi', family='orrathic', color='#a893d4',
         text='The lagoon language of Orresh and its transfer ports. Customs, insurance and cargo law are written in it from Tharel Harbor to Ashren.'),
    dict(id='ruvethi', name='Ruvethi', family='orrathic', color='#c48fbe',
         text='The rail-compact language of Ruveth, Sovar, Velan and Serev. Station charters made it the language of land title across the Outer Continent’s interior.'),
    dict(id='ildreni', name='Ildreni', family='orrathic', color='#8ea2e3',
         text='The island language of the Ildren Shoals and the ocean portage. Port dialects overlap across the straits, and most pilots also speak Seri.'),
    dict(id='varani', name='Varani', family='dren', color='#7ec7e6',
         text='The shelf language of the Varan commons and the outer ice stores. Families compare ice thickness, current and landing shelters in a shared spoken record.'),
    dict(id='kethreni', name='Kethreni', family='dren', color='#a3d8d6',
         text='The darkward coast language of the home continent, from the Thesir ice quays to Selven Sound. Its name is the Road Tongue for “dim landing”.'),
    dict(id='halveri', name='Halveri', family='dren', color='#6aa7da',
         text='The Dren language of the Icegate coasts and the Outer Continent’s cold depots. Ice-margin vocabulary spreads along the fishing coast; the lagoon’s cargo terms are borrowed from Orrathi.'),
    dict(id='darethi', name='Darethi', family='dren', color='#b0bfec',
         text='The heat-court language of Dareth and its benches. Heat-share contracts shape its kin terms, and supply crews have brought loanwords from several unrelated languages.'),
    dict(id='tirreshi', name='Tirreshi', family='tirreshi', color='#e9d55f',
         text='The language of Tirresh and the Varren High Camp. Its speakers call their city Oqqun, “the cool cut”; Tirresh is the Road Tongue name.'),
    dict(id='khireni', name='Khireni', family='khireni', color='#5fd2aa',
         text='The language of Khiren and Khiren Relay, a few tens of thousands of speakers, nearly all of them also fluent in Avari.'),
    dict(id='erevani', name='Erevani', family='erevani', color='#d46e93',
         text='The language of Erevan and its ore spur. Most children learn Ruvethi at school and Erevani at home.'),
]

# Languages that are not mapped as areas: trade, contact and liturgical
# languages, and the two scripts every Fahri community can read.
CONTACT = [
    dict(id='tavathi', name='Road Tongue', endonym='Tavathi', role='Trade language of the circuit',
         text='The koine of the circuit, “the speech of the meeting road”. Travelling households carried it round the whole migration road, so most belt place-names are Road Tongue whatever language is spoken in the town today. It survives as a second language on the road and in hostels and as the language of route markers.'),
    dict(id='seri', name='Seri', endonym='Seri', role='Pilots’ cant',
         text='The pilots’ cant, from Eshvar to the Sethri Skerries. A shared vocabulary of depths, bearings and turns lets island pilots work across jurisdictions, and its hull-knock code carries it through the planking in fog.'),
    dict(id='havethi', name='Old Shore', endonym='Havethi', role='Liturgical language',
         text='The archaic Veyric of the first spring courts, kept in Elemental Path and Returning rites and in the fixed formulas of water tallies. Few speak it; many can recite it.'),
    dict(id='charter', name='Charter Veirni', endonym='Veirni', role='Administrative and technical register',
         text='The register of charters, utilities and the Office of Measure, learned as a second language by engineers and clerks across the belt. The manuscript’s translated technical heading is in modern Veirni.'),
    dict(id='relief', name='Relief script', endonym=None, role='Tactile writing',
         text='Raised and cut marks read by touch. Every refuge, store and public shelter carries them, so a stranger can read the terms of a shelter in darkness or glare without speaking the local language.'),
    dict(id='lamp', name='Lamp signs', endonym=None, role='Public light code',
         text='A small public code of steady and pulsed lamps that marks open refuge, closed passages and calls for help at crossings and harbors. It is distinct from the private body light used between kin.'),
]

# ---------------------------------------------------------------------------
# Cultural spheres
# ---------------------------------------------------------------------------
SPHERES = [
    dict(id='shore', name='Shore of Return', color='#d9a861',
         text='The Inner Sea hearth, shared by three states. Spring courts, deposit ledgers and the promise of water, shelter and a hearing to a returning traveler shape law and hospitality. Houses face inward on cistern courts; guests wait for the interior shade to lift before a bright greeting.'),
    dict(id='terrace', name='Terrace Highlands', color='#b9a274',
         text='The Nareth uplands above the humid shore. Terrace communes keep spring lines, stone arrays and shared stores, and a household’s standing follows the terraces it maintains rather than the land it owns.'),
    dict(id='middle', name='Middle Road', color='#cfc08d',
         text='The junction markets between the Inner Sea and the south belt. Neutral courts, bonded depots and bilingual clerks make this the home ground of the Middle Doctrine; a trader can be heard here by judges from neither side.'),
    dict(id='fan', name='Thesiri Fan', color='#8fb98a',
         text='The river compact’s fan and headwaters. Raised granaries, gauge houses and release audits order the year, and a family’s field trials, failed ones included, are kept in the granary record.'),
    dict(id='lake', name='Lake and Shade', color='#de866a',
         text='Lake Varesh, the inland road and the warm belt edge. Life is arranged around shade: houses, workshops and markets under cliffs and in cellars, fields and drying ground in the light, and a charter that shares water, catch and outlet flow.'),
    dict(id='sound', name='Eshvar Sound', color='#79b2ac',
         text='The harbors of Eshvar Sound. Port councils, quarantine rules and pilot families run a sea-facing society that earns more from finance and onward shipping than from growing food.'),
    dict(id='seam', name='The Seam', color='#e8cd6a',
         text='The hot benches and salt troughs where the circuit closes between Ruveth and Eshvar. Well towns keep stores for travelling households who are not counted as residents, and a departing party leaves the trough clean for the next.'),
    dict(id='rim', name='Rim and Stair', color='#cfa176',
         text='The lightward well road from Salt Gate to the Vesh Rain Stair. Cistern councils, receiving rolls and right-of-way law matter more than ownership of the dry ground between stops.'),
    dict(id='dimcoast', name='Dim Coast', color='#8cc0d6',
         text='The darkward coast of the home continent, from the Thesir ice quays to the Varan shelf and Khiren. Heat obligations govern hospitality, stores are marked in relief, and speech gives way to lamp signs on the ice.'),
    dict(id='benches', name='Heated Benches', color='#9aa5d6',
         text='Dareth and its geothermal benches deep in the dark. Heat shares are inherited and adjudicated at the Old Spring Court, and the refuge obligation now has an engineering limit the court can measure.'),
    dict(id='straits', name='Straits', color='#7fa9d9',
         text='The Ildren Shoals and the ocean portage. Soundings, pilotage and sheltered anchorages matter more than land, and channel rights are performed through an oral pilot tradition.'),
    dict(id='lagoon', name='Lagoon', color='#ad9bd0',
         text='Orresh and its transfer ports. Customs houses, insurance and transshipment families form an old mercantile society facing the belt across the ocean.'),
    dict(id='charter', name='Charter Country', color='#c495b4',
         text='The Outer Continent’s interior, settled at scale under rail and reservoir charters. Surveyed parcels, station land and water connections define belonging, and older route families contest the grants through pilot registers and well records.'),
    dict(id='icegate', name='Icegate Coasts', color='#86b3d0',
         text='The Outer Continent’s darkward coasts and depots. Ice routes and open-water routes have different operators, and preserved fish pays for the food and fuel that inland carriers bring.'),
]

# ---------------------------------------------------------------------------
# Traditions
# ---------------------------------------------------------------------------
# The seven traditions of Silt.md: the Elemental Path, Polar Creed and Middle
# Doctrine of the manuscript, and Returning, the Lantern Faiths, Deep Silence
# and Old Balance from the reference PDF (p. 17).
FAITHS = [
    dict(id='path', name='Elemental Path', color='#e8c578',
         text='The oldest public tradition of the Inner Sea. Light, water and movement are obligations held in balance; its rites ask what a person took, what they left, and who can still return after them.'),
    dict(id='returning', name='Returning', color='#f08f68',
         text='The faith of the travelling households. A departure is incomplete until the next keepers of a site can use it: a family repeats the names of those who repaired the road, and the rite ends at the far bank, where the departing party leaves the trough clean.'),
    dict(id='lantern', name='Lantern Faiths', color='#f3e889',
         text='Lamps at crossings and harbors publicly mark open refuge. The body light used to greet kin is private, and a travelling child learns when a ceremonial reply is welcome and when it is a breach of privacy.'),
    dict(id='silence', name='Deep Silence', color='#7b86c2',
         text='Darkness and the decision to withhold a display have ritual value. Practitioners keep stores whose signs are relief marks that anyone can read by touch.'),
    dict(id='polar', name='Polar Creed', color='#d77eb2',
         text='Named for the two poles of the gradient, the point under the star and the point opposite it, not the geographic poles, which lie on the terminator. It holds that Veirnith breaks the old obligations by engineering away the limits of place. A gathering opens by reading whether the next passage has enough water and shelter.'),
    dict(id='middle', name='Middle Doctrine', color='#7fcbbb',
         text='Neutral passage and shared adjudication at junctions. It defends a city’s right to negotiate and engineer a stable compromise; Veirnith invokes it for the repair depots that first let it stay.'),
    dict(id='balance', name='Old Balance', color='#a3c873',
         text='Grew around weather records and the sharing of failure as well as abundance. Its keepers preserve unsuccessful field trials, because optimistic records make a bad guide to departure.'),
]

# ---------------------------------------------------------------------------
# Every named settlement: sphere, first language, second language, leading
# tradition, second tradition. None means no second in everyday use.
# ---------------------------------------------------------------------------
SITE_CULTURE = {
    # Veirnith
    'Veirnith': ('shore', 'veirni', None, 'middle', 'path'),
    'Salen Reach': ('shore', 'veirni', 'avari', 'path', 'middle'),
    'Esth Bank': ('shore', 'veirni', None, 'middle', 'path'),
    'Senreth Crossing': ('middle', 'thesiri', 'veirni', 'middle', 'balance'),
    'Havreth': ('shore', 'veirni', None, 'path', 'balance'),
    'Veirnith Outer Quays': ('shore', 'veirni', 'avari', 'middle', 'lantern'),
    'Edrin Fields': ('shore', 'veirni', 'narethi', 'path', 'balance'),
    'Lethren Gate': ('shore', 'veirni', 'narethi', 'path', 'middle'),
    'Maren Cloisters': ('shore', 'veirni', None, 'path', None),
    'Esrath Confluence': ('middle', 'veirni', 'thesiri', 'middle', 'path'),
    'Poren Flats': ('shore', 'veirni', None, 'path', 'middle'),
    'Rashe Underwall': ('shore', 'veirni', None, 'middle', None),
    'Selven Sound': ('dimcoast', 'kethreni', 'veirni', 'silence', 'path'),
    'Esrath': ('middle', 'thesiri', 'varri', 'middle', 'polar'),
    # Ashal Reach
    'Varesh': ('lake', 'seln', None, 'polar', 'balance'),
    'Varesh Gate': ('middle', 'thesiri', 'seln', 'middle', 'polar'),
    'Ashal Var': ('lake', 'varri', 'thesiri', 'polar', 'path'),
    'Ashal Shade Market': ('middle', 'varri', 'thesiri', 'middle', 'polar'),
    'Selven Foot': ('middle', 'thesiri', 'varri', 'balance', 'middle'),
    'Seln Wells': ('lake', 'seln', None, 'polar', None),
    'Upper Varesh': ('lake', 'seln', 'varri', 'polar', 'returning'),
    'Selath': ('lake', 'seln', None, 'polar', 'balance'),
    'Westwater': ('lake', 'seln', None, 'polar', 'middle'),
    'Seln Terrace': ('lake', 'seln', None, 'balance', 'polar'),
    'East Spill': ('lake', 'seln', None, 'polar', None),
    # Thesiri Basin
    'Thesir': ('fan', 'thesiri', None, 'balance', 'middle'),
    'Meresh Intake': ('fan', 'thesiri', None, 'balance', None),
    'Meresh': ('fan', 'thesiri', None, 'balance', None),
    'Irith': ('fan', 'thesiri', None, 'balance', 'path'),
    'Avern Ledge': ('fan', 'thesiri', None, 'balance', None),
    'Lower Thesiri Fan': ('fan', 'thesiri', 'eshvari', 'balance', None),
    'Thesir Ice Quays': ('dimcoast', 'kethreni', 'thesiri', 'silence', 'polar'),
    'Meresh Outer Lead': ('dimcoast', 'kethreni', 'thesiri', 'silence', None),
    'Ashal Icefoot': ('dimcoast', 'kethreni', None, 'polar', 'silence'),
    # Nareth Uplands
    'Tavren': ('shore', 'narethi', 'veirni', 'path', None),
    'Nareth': ('terrace', 'narethi', None, 'balance', 'path'),
    'Avedh Ford': ('shore', 'narethi', None, 'path', 'balance'),
    'Othar Granaries': ('shore', 'narethi', None, 'balance', 'path'),
    'Seldra Steps': ('shore', 'narethi', 'veirni', 'path', None),
    'Taresh Orchards': ('shore', 'narethi', None, 'path', 'balance'),
    'Nareth Gate': ('terrace', 'narethi', 'veyri', 'balance', 'polar'),
    'Karreth Steps': ('terrace', 'narethi', None, 'balance', None),
    'Rashen': ('terrace', 'narethi', 'avari', 'lantern', 'balance'),
    # Eshvar Sound
    'Eshvar': ('sound', 'eshvari', None, 'lantern', 'middle'),
    'Eshvar Outer Well': ('seam', 'eshvari', 'tirreshi', 'returning', 'lantern'),
    'Eshvar Cut': ('seam', 'eshvari', 'tirreshi', 'returning', None),
    'Shelen': ('sound', 'eshvari', 'thesiri', 'lantern', 'balance'),
    'Shelen Portage': ('sound', 'eshvari', 'thesiri', 'middle', 'lantern'),
    'Varethi': ('sound', 'eshvari', None, 'lantern', None),
    # Keth Marches
    'Keth Avar': ('shore', 'avari', None, 'path', 'silence'),
    'Avar Quays': ('shore', 'avari', 'veirni', 'path', 'middle'),
    'Nereth': ('shore', 'avari', 'veirni', 'middle', 'path'),
    'Keth Landing': ('shore', 'avari', None, 'middle', 'lantern'),
    'Ithren Head': ('shore', 'avari', None, 'path', 'silence'),
    'North Basin Yards': ('shore', 'avari', None, 'middle', None),
    'Hulven Reach': ('shore', 'avari', 'narethi', 'path', None),
    'Varan Hook': ('straits', 'avari', 'varani', 'lantern', 'middle'),
    'Inlet Watch': ('straits', 'ildreni', 'varani', 'lantern', None),
    'Nereth Heat Steps': ('shore', 'avari', None, 'middle', 'path'),
    'Lower Nereth': ('dimcoast', 'kethreni', 'avari', 'silence', 'path'),
    'Khiren': ('dimcoast', 'khireni', 'avari', 'silence', 'lantern'),
    'Khiren Relay': ('dimcoast', 'khireni', 'avari', 'silence', None),
    'Torven Pumphouses': ('shore', 'avari', None, 'middle', None),
    'Khiren Ice Stores': ('dimcoast', 'varani', 'khireni', 'silence', 'polar'),
    'Baren Bench': ('shore', 'avari', None, 'path', None),
    # Orresh Coil
    'Orresh': ('lagoon', 'orrathi', None, 'middle', 'lantern'),
    'Tharel Harbor': ('lagoon', 'orrathi', 'ruvethi', 'lantern', 'middle'),
    'Voren Basin': ('lagoon', 'orrathi', None, 'middle', None),
    'Ashren': ('lagoon', 'orrathi', None, 'lantern', 'middle'),
    'Orresh Transshipment': ('lagoon', 'orrathi', None, 'middle', None),
    'Tharel': ('lagoon', 'orrathi', None, 'middle', 'lantern'),
    'Ternbank': ('lagoon', 'orrathi', None, 'lantern', None),
    'Ashren Freshwater Neck': ('lagoon', 'orrathi', None, 'lantern', None),
    'Ashren Toll': ('rim', 'orrathi', 'veshi', 'polar', 'returning'),
    # Ruveth Corridor
    'Ruveth': ('charter', 'ruvethi', None, 'middle', 'returning'),
    'Serev': ('charter', 'ruvethi', None, 'lantern', 'middle'),
    'Tirresh': ('seam', 'tirreshi', 'ruvethi', 'returning', 'polar'),
    'Ruveth Quays': ('charter', 'ruvethi', 'orrathi', 'middle', 'lantern'),
    'Ruveth Narrows': ('charter', 'ruvethi', None, 'middle', None),
    'Iresh': ('charter', 'ruvethi', None, 'middle', 'returning'),
    'Iresh Store Banks': ('charter', 'ruvethi', None, 'returning', 'middle'),
    'Velan': ('charter', 'ruvethi', None, 'middle', None),
    'Varren High Camp': ('seam', 'tirreshi', None, 'returning', 'polar'),
    'Old Ruveth Landing': ('charter', 'ruvethi', 'orrathi', 'returning', 'lantern'),
    'Outer Ruveth Bench': ('seam', 'ruvethi', 'tirreshi', 'returning', 'middle'),
    'Velan Iceworks': ('icegate', 'halveri', 'ruvethi', 'polar', 'silence'),
    'Iresh Snowbank': ('icegate', 'halveri', 'ruvethi', 'polar', None),
    # Ildren Shoals
    'Ildren': ('straits', 'ildreni', None, 'lantern', 'middle'),
    'Ildren Beacon Port': ('straits', 'ildreni', None, 'lantern', None),
    'Hesh Causeway': ('straits', 'ildreni', 'veshi', 'lantern', 'polar'),
    'Hesh': ('straits', 'ildreni', None, 'lantern', None),
    'Mareth Roadstead': ('straits', 'ildreni', 'halveri', 'lantern', 'silence'),
    'Sethri Skerries': ('straits', 'ildreni', None, 'lantern', None),
    # Sovar Shelf
    'Sovar': ('charter', 'ruvethi', None, 'middle', 'polar'),
    'Tharven Quays': ('lagoon', 'orrathi', 'ruvethi', 'middle', 'lantern'),
    'Sovar Salt Road': ('charter', 'ruvethi', None, 'middle', 'returning'),
    'Erevan Ore Spur': ('charter', 'erevani', 'ruvethi', 'polar', 'middle'),
    'Erevan': ('charter', 'erevani', 'ruvethi', 'polar', None),
    # Dareth Highlands
    'Dareth': ('benches', 'darethi', 'avari', 'silence', 'polar'),
    'Kelvar': ('benches', 'darethi', None, 'silence', None),
    'Dareth Outer Bench': ('benches', 'darethi', None, 'silence', 'polar'),
    'Dareth Heat Anchor': ('benches', 'darethi', None, 'silence', None),
    # Vesh Coast
    'Vesh': ('rim', 'veshi', 'ildreni', 'polar', 'lantern'),
    'Vesh Rain Stair': ('rim', 'veshi', None, 'polar', 'returning'),
    'High Vesh Wells': ('rim', 'veshi', 'veyri', 'polar', None),
    'Arven': ('rim', 'veshi', None, 'polar', None),
    # Veyr Water Compact
    'Veyr Wells': ('rim', 'veyri', None, 'polar', 'returning'),
    'Rim Steps': ('rim', 'veyri', None, 'polar', None),
    'Twin Cisterns': ('rim', 'veyri', None, 'polar', 'returning'),
    'Sarn Exchange': ('rim', 'veyri', 'veshi', 'polar', 'middle'),
    'Salt Gate': ('rim', 'veyri', 'narethi', 'polar', 'returning'),
    # Varan Shelf Commons
    'Varan Iceharbor': ('dimcoast', 'varani', None, 'polar', 'silence'),
    'Sarn Coldbank': ('dimcoast', 'varani', 'avari', 'silence', None),
    'Varan Outer Stores': ('dimcoast', 'varani', None, 'silence', 'polar'),
    # Orresh Icegate League
    'Orresh Icegate': ('icegate', 'halveri', 'orrathi', 'polar', 'silence'),
    'Tharel Drift Station': ('icegate', 'halveri', 'orrathi', 'polar', 'lantern'),
    'Mareth South Banks': ('icegate', 'halveri', None, 'polar', 'silence'),
}

# ---------------------------------------------------------------------------
# Sacred and ceremonial sites
# ---------------------------------------------------------------------------
SACRED = [
    dict(name='Havreth spring basins', lon=21.06, lat=27.54, faith='path',
         text='The spring basins kept since the earliest gatherings. Elemental Path pilgrims begin the Shore of Return here by reading a water tally aloud in Old Shore.'),
    dict(name='First Stores', lon=21.78, lat=39.06, faith='path',
         text='The protected cold-shore stores of Keth Avar. Families renew their claim by helping keep them supplied; the oldest vaults are marked in relief and kept by Deep Silence custodians.'),
    dict(name='Assembly Terraces', lon=14.22, lat=35.10, faith='path',
         text='Tavren’s terraces above the working shore, where households once exchanged food and arranged marriages. The Elemental Path’s accounting rite is held here before each pilgrimage season.'),
    dict(name='Nareth Stone Array', lon=10.5, lat=45.5, faith='balance',
         text='An old field of standing stones and gauge marks above the terraces. Old Balance keepers read it as the first weather record of the uplands and keep its failed readings with the good ones.'),
    dict(name='Meresh gauge house', lon=20.34, lat=-26.46, faith='balance',
         text='The gauge house that audits releases from the Meresh headwaters. Its archive of failed harvests and false forecasts is the Old Balance’s most visited record.'),
    dict(name='Three Banks', lon=16.5, lat=-36.5, faith='balance',
         text='Spoil banks below Thesir whose layers record a long sequence of floods. Thesiri households visit them to set a field trial against the flood it failed in.'),
    dict(name='First Irrigation Steps', lon=1.5, lat=-20.5, faith='polar',
         text='Abandoned irrigation steps on the warm edge. Polar Creed pilgrims read them as proof that the warm margin was left when it should have been, and that leaving was right.'),
    dict(name='Veyr receiving roll', lon=-18.9, lat=63.9, faith='polar',
         text='The cistern court at Veyr Wells where the receiving roll is read. A caller repeats the names of arriving parties in the other strand’s dialect before the Polar Creed opens a gathering.'),
    dict(name='Varan ice assembly', lon=53.1, lat=56.17, faith='polar',
         text='The darkward branch of the Polar Creed meets on the grounded shelf at Varan Iceharbor, where a passage is judged by its ice, shelter and stored heat.'),
    dict(name='Esrath neutral court', lon=14.22, lat=10.98, faith='middle',
         text='The junction court at Esrath Confluence, where disputes between the Inner Sea and the south belt are heard by judges from neither side. The Middle Doctrine counts it its first seat.'),
    dict(name='Ildren beacon', lon=-156.95, lat=51.30, faith='lantern',
         text='The great harbor light of the Ildren Shoals. Its lamp keepers mark open refuge for every ship in the straits; the Lantern Faiths treat the beacon port as their oldest house.'),
    dict(name='Old Ashren Ford lamps', lon=-144.5, lat=18.5, faith='lantern',
         text='A crossing on the old overland detour where lamps have marked open refuge for as long as records go back.'),
    dict(name='Varren Cut trough', lon=-122.58, lat=-61.02, faith='returning',
         text='The far bank of the Varren Cut. Departing households leave the trough clean here and repeat the names of the people who repaired the seam road for them.'),
    dict(name='Varren Stores', lon=-161.5, lat=-37.5, faith='returning',
         text='Stores left by earlier parties for expected arrivals. Returning families still restock them before they move on.'),
    dict(name='Old Spring Court', lon=107.1, lat=-48.06, faith='silence',
         text='Dareth’s first spring and the court that adjudicates heat shares. Its records are kept in relief in an unlit hall, where no display is allowed.'),
    dict(name='Khiren relief vaults', lon=52.38, lat=41.58, faith='silence',
         text='Unlit ice stores whose contents and terms are cut in relief. Deep Silence custodians keep them open to anyone who can read by touch.'),
]

# ---------------------------------------------------------------------------
# Disputed borders. Realm names are the political groupings of generate.py.
# ---------------------------------------------------------------------------
DISPUTES = [
    dict(id='lethren', name='Lethren valley water deeds', realms=('Veirnith', 'Nareth Uplands'),
         anchors=['Lethren Gate', 'Maren Cloisters', 'Edrin Fields', 'Avedh Ford'], status='In hearing',
         text='Veirnith administers the Lethren valley, but Avedh’s spring court holds older water deeds for its fields. Each drought, the court accepts claims that the city’s inspectors refuse.'),
    dict(id='nereth', name='Nereth heat corridor', realms=('Veirnith', 'Keth Marches'),
         anchors=['Nereth', 'Nereth Heat Steps', 'Torven Pumphouses', 'Salen Reach'], status='Treaty, contested',
         text='The heat loops and sidings between Salen Reach and Nereth are run by the Keth Marches but serve Veirnith’s shore. The city claims the right to inspect them; heat crews claim the right to halt the city’s trains.'),
    dict(id='gates', name='Gate-town tolls', realms=('Ashal Reach', 'Thesiri Basin'),
         anchors=['Varesh Gate', 'Ashal Shade Market', 'Selven Foot', 'Meresh'], status='Open',
         text='The Ashal Reach holds the belt-side gate towns that open the road to Varesh, while their markets supply and are audited by the Thesiri river compact. Both levy tolls on the same carts.'),
    dict(id='saltgate', name='Salt Gate pass', realms=('Veyr Water Compact', 'Nareth Uplands'),
         anchors=['Salt Gate', 'Nareth Gate'], status='Arbitrated',
         text='The compact’s well council at Salt Gate and the pass commune at Nareth Gate both claim the approach where the rim road leaves the uplands. An Esrath arbitration splits the toll by season of the swing.'),
    dict(id='sarn', name='Sarn cistern tariff', realms=('Veyr Water Compact', 'Vesh Coast'),
         anchors=['Sarn Exchange', 'High Vesh Wells'], status='Open',
         text='Port shippers at Vesh and the well councils of the compact disagree over who pays to keep the emergency cisterns open between major stops.'),
    dict(id='varan', name='Varan headland', realms=('Keth Marches', 'Varan Shelf Commons'),
         anchors=['Varan Hook', 'Inlet Watch', 'Sarn Coldbank'], status='Open',
         text='The portage railway across the Varan headland belongs to the Keth Marches’ port authority, but its landings sit on the commons’ fishing approaches. Shelf families claim a right of first passage the railway does not recognize.'),
    dict(id='tharel', name='Tharel drift approaches', realms=('Orresh Coil', 'Orresh Icegate League'),
         anchors=['Tharel Drift Station', 'Tharel', 'Voren Basin'], status='Treaty, contested',
         text='The lagoon republic and the Icegate League run different operators on ice and open water. Each claims the transfer ground at Tharel’s drift approaches where the two meet.'),
    dict(id='ruvethbay', name='Ruveth Bay', realms=('Ruveth Corridor', 'Orresh Coil'),
         anchors=['Old Ruveth Landing', 'Tharel Harbor', 'Ruveth Quays'], status='Enclave',
         text='Old Ruveth Landing is a Ruveth enclave on the detached shore across the bay from Orresh’s Tharel Harbor. Its families keep transit rights the bay ferry and the harbor authority both dispute.'),
    dict(id='seam', name='The seam troughs', realms=('Eshvar Sound', 'Ruveth Corridor'),
         anchors=['Eshvar Cut', 'Eshvar Outer Well', 'Varren High Camp'], status='Open',
         text='Eshvar Sound holds the well towns on its side of the seam and Ruveth holds the Varren Cut. Both claim the salt troughs between, and the circuit’s travelling households claim a right of passage over both.'),
    dict(id='erevan', name='Erevan ore water', realms=('Sovar Shelf', 'Ruveth Corridor'),
         anchors=['Erevan', 'Erevan Ore Spur', 'Outer Ruveth Bench'], status='In hearing',
         text='The Sovar industrial charter draws upland water for its ore spur; Erevani households and the Ruveth compact’s bench depots say the springs were theirs before the charter.'),
]

# ---------------------------------------------------------------------------
# States: the institutions behind each political grouping
# ---------------------------------------------------------------------------
STATES = {
    'Veirnith': 'The Water Board, the Office of Measure and delegates of the three founding wards share power with an elected city council and the utility guilds.',
    'Ashal Reach': 'A lake charter council at Varesh. The upland inflow councils can veto withdrawals, and the gate towns sit as junior members.',
    'Thesiri Basin': 'A river compact of floodplain towns. The headwater councils audit releases from the Meresh gauge house, and a granary board at Thesir grades the crop.',
    'Nareth Uplands': 'Terraced communes federated through pass assemblies. Tavren is the largest city; Nareth keeps the seat, and Avedh’s spring court hears water claims.',
    'Eshvar Sound': 'A federation of port councils with a shared quarantine board. Pilot families hold hereditary seats on the harbor bench.',
    'Keth Marches': 'A heat-rights confederacy. Keth Avar and Avar Quays share a port authority; the First Stores ledger records who belongs.',
    'Orresh Coil': 'A coastal republic run from its customs and insurance houses, with a navigators’ guild in the senate.',
    'Ruveth Corridor': 'A rail compact of station towns. Old transit rights survive as enclaves, and route councils sit beside the station boards.',
    'Ildren Shoals': 'Island assemblies bound by pilot registers. Channel rights are argued in an oral pilot tradition before any written court.',
    'Sovar Shelf': 'An industrial charter governed by works boards. Older communities dispute its water rights.',
    'Dareth Highlands': 'Utility districts. The Old Spring Court adjudicates heat shares, and families with inherited seats on the heat boards argue with the crews who keep the city supplied.',
    'Vesh Coast': 'Pass-and-port councils that share little beyond tariff agreements.',
    'Veyr Water Compact': 'A league of well councils along a thin, discontinuous road. Crossing and water rights outrank territory.',
    'Varan Shelf Commons': 'An ice-harbor commons. Access rights attach to safe approaches and maintained shelters rather than to land.',
    'Orresh Icegate League': 'A league of coastal councils that keeps access to the grounded shelf and trades preserved fish with the lagoon cities.',
}

# ---------------------------------------------------------------------------
# The Road Tongue naming glossary
# ---------------------------------------------------------------------------
# Most belt place-names are Road Tongue whatever language a town now speaks.
# A name is a root, sometimes two, and a place-class ending. Names that do not
# parse are older than the Road Tongue or belong to a local language.
ROOTS = [
    (('ashal', 'ash'), 'bright, warm; the lightward side'),
    (('keth',), 'dim, cold; the darkward side'),
    (('avar', 'var'), 'store, held stock'),
    (('esh', 'es'), 'water, a spring'),
    (('veir', 'veyr'), 'keeping, mending'),
    (('seln', 'sel'), 'shade'),
    (('hav',), 'spring basin'),
    (('tav',), 'meeting, exchange'),
    (('mer', 'mar'), 'reckoning, measure'),
    (('nar', 'ner'), 'step, terrace'),
    (('ruv',), 'narrows'),
    (('thes', 'thar', 'tar'), 'fan, spread ground'),
    (('orr',), 'enclosed water, lagoon'),
    (('ild',), 'beacon'),
    (('dar',), 'ground heat'),
    (('tirr',), 'cut, trough'),
    (('ser', 'sethr'), 'pilot'),
    (('vesh',), 'rain'),
    (('sarn', 'sal'), 'salt'),
    (('khir',), 'ice'),
    (('kel',), 'kiln, worked heat'),
    (('leth',), 'bridge, span'),
    (('sen',), 'crossing'),
]
ENDINGS = [
    (('nith', 'reth', 'eth', 'ith'), 'court, where claims are heard'),
    (('ren', 'ven', 'en'), 'landing, shore'),
    (('rath', 'ath'), 'road'),
    (('dra',), 'stair'),
    (('ir',), 'town'),
    (('an',), 'ground, country'),
    (('el',), 'lesser'),
    (('ev',), 'stop'),
    (('i',), 'of; the people or speech of'),
]


def etymology(name):
    """Road Tongue reading of a name: [[word, [[morph, gloss], ...]], ...] or None.

    English words ("Gate", "Upper") and pre-Road Tongue names do not parse."""
    words = [[word, _parse(word.lower())] for word in name.split()]
    return [w for w in words if w[1]] or None


def _parse(word):
    roots = [(f, g) for forms, g in ROOTS for f in forms]
    endings = [(f, g) for forms, g in ENDINGS for f in forms]
    best = None

    def walk(rest, parts, had_root):
        nonlocal best
        if not rest:
            if had_root and (best is None or len(parts) < len(best)):
                best = list(parts)
            return
        for form, gloss in roots:
            if rest.startswith(form) and len(parts) < 3:
                walk(rest[len(form):], parts + [[form, gloss]], True)
        if had_root:
            for form, gloss in endings:
                if rest.startswith(form):
                    walk(rest[len(form):], parts + [['-' + form, gloss]], True)

    walk(word, [], False)
    return best


# ---------------------------------------------------------------------------
# The model
# ---------------------------------------------------------------------------
def _index(table):
    return {row['id']: i for i, row in enumerate(table)}


def head_start(site, per_decade=SIZE_HEAD_START):
    return per_decade * math.log10(VEIRNITH / max(site['residents'], 1000))


def _group_costs(graph, sources):
    """Least travel cost from a group's settlements, each with its own head start."""
    n = graph.shape[0]
    best = {}
    for cell, offset in sources:
        best[cell] = min(best.get(cell, np.inf), offset)
    cols = np.fromiter(best, int)
    weights = np.fromiter(best.values(), float) + 1e-3
    source = csr_matrix((weights, (np.zeros(len(cols), int), cols)), shape=(1, n + 1))
    padded = vstack([hstack([graph, csr_matrix((n, 1))]), source]).tocsr()
    return dijkstra(padded, indices=n)[:n]


def _assign(graph, sites, cells, inhabited, slot, ids, second_slot=None, reach=None, per_decade=SIZE_HEAD_START):
    """First and second group of every inhabited cell, -1 elsewhere.

    `reach` caps how far some groups spread: {group id: travel cost from the
    nearest of its settlements}."""
    index = {gid: i for i, gid in enumerate(ids)}
    costs = np.full((len(ids), graph.shape[0]), np.inf)
    for gid, i in index.items():
        sources = [(cells[s['name']], head_start(s, per_decade)) for s in sites if SITE_CULTURE[s['name']][slot] == gid]
        if sources:
            costs[i] = _group_costs(graph, sources)
            if reach and gid in reach:
                plain = dijkstra(graph, indices=[c for c, _ in sources], min_only=True)
                costs[i][plain > reach[gid]] = np.inf
    # Every inhabited cell reaches some settlement; generate.py already gives
    # stranded islets a coastal affiliation, so a miss here is an error.
    lost = inhabited.ravel() & ~np.isfinite(costs.min(axis=0))
    if lost.any():
        raise ValueError(f'{int(lost.sum())} inhabited cells cannot reach any settlement')
    costs[~np.isfinite(costs)] = 1e9
    order = np.argsort(costs, axis=0)
    flat = np.arange(costs.shape[1])
    first = order[0].copy()
    best = costs[first, flat]
    first = np.where(inhabited.ravel(), first, -1)
    if second_slot is None:
        return first.reshape(inhabited.shape), None
    runner = order[1]
    near = (costs[runner, flat] - best) < CONTACT_MARGIN
    second = np.where(inhabited.ravel() & near, runner, -1)
    # A settlement's recorded second group is in everyday use around it.
    named = [s for s in sites if SITE_CULTURE[s['name']][second_slot]]
    if named:
        reach = dijkstra(graph, indices=[cells[s['name']] for s in named], limit=SECOND_REACH)
        for row, s in zip(reach, named):
            own = index[SITE_CULTURE[s['name']][slot]]
            other = index[SITE_CULTURE[s['name']][second_slot]]
            take = np.isfinite(row) & (first == own) & (second < 0) & inhabited.ravel()
            second[take] = other
    second[second == first] = -1
    return first.reshape(inhabited.shape), second.reshape(inhabited.shape)


def _census(sites, site_group, cell_group, count, people, species, latitude, worldwide):
    """World and named-register residents of each group, split by form, as civilization_census does."""
    populated = people > 0
    groups = cell_group[populated]
    if np.any(groups < 0):
        raise ValueError('Every populated cell needs a group')
    mapped = np.zeros((count, len(worldwide)))
    for s in sites:
        mapped[site_group(s)] += s['residents'] * np.asarray(s['species'])
    weighted = people * np.cos(np.radians(latitude[:, None]))
    weights = np.column_stack([np.bincount(groups, weights=(weighted * share)[populated], minlength=count)
                               for share in species])
    outside = WORLD_RESIDENTS * np.asarray(worldwide) - mapped.sum(axis=0)
    world = mapped + weights / np.maximum(weights.sum(axis=0), 1e-12) * outside
    return mapped, world


def _label_points(groups, people, lon, lat, count):
    """A well-inside point of each group's most populous region, for its map label."""
    points = []
    for g in range(count):
        mask = groups == g
        if not mask.any():
            points.append(None)
            continue
        parts, n = nd.label(mask, structure=np.ones((3, 3)))
        weight = nd.sum(people, parts, index=np.arange(1, n + 1))
        main = parts == (int(np.argmax(weight)) + 1)
        depth = nd.distance_transform_edt(np.pad(main, 1))[1:-1, 1:-1]
        iy, ix = np.unravel_index(int(np.argmax(depth + people / max(people.max(), 1e-9) * .5)), main.shape)
        points.append([round(float(lon[ix]), 2), round(float(lat[iy]), 2)])
    return points


def build_culture(sites, realmap, realms, people, species, glat, glon, global_species, graph, node):
    """Map spheres, languages and traditions; return (cells, atlas data)."""
    missing = sorted({s['name'] for s in sites} - set(SITE_CULTURE))
    stale = sorted(set(SITE_CULTURE) - {s['name'] for s in sites})
    if missing or stale:
        raise ValueError(f'SITE_CULTURE is out of date: missing {missing}, stale {stale}')
    sphere_ids = [r['id'] for r in SPHERES]
    lang_ids = [r['id'] for r in LANGUAGES]
    faith_ids = [r['id'] for r in FAITHS]
    cells = {s['name']: node(s['lon'], s['lat'], True) for s in sites}
    inhabited = realmap >= 0

    sphere, _ = _assign(graph, sites, cells, inhabited, 0, sphere_ids)
    isolates = {f['id']: ISOLATE_REACH for f in FAMILIES if f['kind'] == 'isolate'}
    lang1, lang2 = _assign(graph, sites, cells, inhabited, 1, lang_ids, 2, reach=isolates)
    faith1, faith2 = _assign(graph, sites, cells, inhabited, 3, faith_ids, 4, per_decade=FAITH_HEAD_START)

    # Disputed borders: ground of either claimant within reach of the other's
    # territory, near the settlements the dispute is about.
    by_realm = {r[0]: i for i, r in enumerate(realms)}
    by_name = {s['name']: s for s in sites}
    dispute = np.full(realmap.shape, -1, dtype=int)
    disputes = []
    for k, d in enumerate(DISPUTES):
        a, b = (by_realm[r] for r in d['realms'])
        for anchor in d['anchors']:
            if by_name[anchor]['realm'] not in (a, b):
                raise ValueError(f'{anchor} is not held by either party to {d["name"]}')
        near = dijkstra(graph, indices=[cells[n] for n in d['anchors']], min_only=True).reshape(realmap.shape)
        to_a = dijkstra(graph, indices=np.flatnonzero(realmap == a), min_only=True).reshape(realmap.shape)
        to_b = dijkstra(graph, indices=np.flatnonzero(realmap == b), min_only=True).reshape(realmap.shape)
        # Where the claimants share a border near the disputed settlements, the
        # dispute is a band along it; across water it is the district around them.
        zone = inhabited & (near <= 7) & (((realmap == a) & (to_b <= 4)) | ((realmap == b) & (to_a <= 4)))
        shape = 'border'
        if zone.sum() < 6:
            zone, shape = inhabited & np.isin(realmap, [a, b]) & (near <= 4.5), 'district'
        if not zone.any():
            raise ValueError(f'{d["name"]}: no contested ground near its settlements')
        dispute[zone & (dispute < 0)] = k
        lon = float(np.mean([by_name[n]['lon'] for n in d['anchors']]))
        lat = float(np.mean([by_name[n]['lat'] for n in d['anchors']]))
        disputes.append(dict(id=d['id'], name=d['name'], realms=[a, b], anchors=d['anchors'],
                             status=d['status'], text=d['text'], shape=shape, lon=round(lon, 2), lat=round(lat, 2),
                             cells=int(zone.sum())))

    args = (people, species, glat, global_species)
    s_map, s_world = _census(sites, lambda s: sphere_ids.index(SITE_CULTURE[s['name']][0]), sphere, len(SPHERES), *args)
    l_map, l_world = _census(sites, lambda s: lang_ids.index(SITE_CULTURE[s['name']][1]), lang1, len(LANGUAGES), *args)
    f_map, f_world = _census(sites, lambda s: faith_ids.index(SITE_CULTURE[s['name']][3]), faith1, len(FAITHS), *args)
    nr = len(realms)
    _, rl_world = _census(sites, lambda s: s['realm'] * len(LANGUAGES) + lang_ids.index(SITE_CULTURE[s['name']][1]),
                          np.where(inhabited, realmap * len(LANGUAGES) + lang1, -1), nr * len(LANGUAGES), *args)
    _, rf_world = _census(sites, lambda s: s['realm'] * len(FAITHS) + faith_ids.index(SITE_CULTURE[s['name']][3]),
                          np.where(inhabited, realmap * len(FAITHS) + faith1, -1), nr * len(FAITHS), *args)
    rl = rl_world.sum(axis=1).reshape(nr, len(LANGUAGES))
    rf = rf_world.sum(axis=1).reshape(nr, len(FAITHS))

    def shares(row, ids, floor=.05):
        total = row.sum()
        ranked = sorted(((v / total, ids[i]) for i, v in enumerate(row) if v / total >= floor), reverse=True)
        return [[gid, round(float(v), 3)] for v, gid in ranked]

    def realms_of(groups, g):
        held = np.bincount(realmap[(groups == g) & inhabited], minlength=nr)
        return [int(i) for i in np.flatnonzero(held >= 2)]

    def rows(table, mapped, world, groups):
        return [dict(row, mapped=mapped[i].tolist(), world=world[i].tolist(), realms=realms_of(groups, i))
                for i, row in enumerate(table)]

    for s in sites:
        sp, l1, l2, f1, f2 = SITE_CULTURE[s['name']]
        s['sphere'] = sphere_ids.index(sp)
        s['language'] = lang_ids.index(l1)
        s['language2'] = lang_ids.index(l2) if l2 else -1
        s['faith'] = faith_ids.index(f1)
        s['faith2'] = faith_ids.index(f2) if f2 else -1
        s['etymology'] = etymology(s['name'])

    data = dict(
        families=FAMILIES, contact=CONTACT,
        languages=rows(LANGUAGES, l_map, l_world, lang1),
        spheres=rows(SPHERES, s_map, s_world, sphere),
        faiths=rows(FAITHS, f_map, f_world, faith1),
        sacred=SACRED, disputes=disputes,
        states=[dict(realm=i, institutions=STATES[r[0]], languages=shares(rl[i], lang_ids),
                     faiths=shares(rf[i], faith_ids)) for i, r in enumerate(realms)],
        roots=[[list(forms), gloss] for forms, gloss in ROOTS],
        endings=[[list(forms), gloss] for forms, gloss in ENDINGS],
        labels=dict(spheres=_label_points(sphere, people, glon, glat, len(SPHERES)),
                    languages=_label_points(lang1, people, glon, glat, len(LANGUAGES)),
                    faiths=_label_points(faith1, people, glon, glat, len(FAITHS))),
        contactCells=dict(languages=int((lang2 >= 0).sum()), faiths=int((faith2 >= 0).sum())),
    )
    grid = dict(sphere=sphere, lang1=lang1, lang2=lang2, faith1=faith1, faith2=faith2, dispute=dispute)
    return grid, data


def _rgb(table):
    return np.array([tuple(bytes.fromhex(row['color'][1:])) for row in table], dtype=float)


def culture_rasters(grid, paint, pj_y, pj_x, land_px, coast_px):
    """Belt-chart rasters: spheres, languages and traditions (RGB), disputes (RGBA)."""
    py, px = np.indices(paint.shape[:2])
    stripe = ((px + py) % 10) < 4

    def area(first, colors, second=None, strength=.64):
        f = first[pj_y, pj_x]
        has = (f >= 0) & land_px
        col = colors[np.maximum(f, 0)]
        if second is not None:
            s = second[pj_y, pj_x]
            col = np.where(((s >= 0) & stripe)[..., None], colors[np.maximum(s, 0)], col)
        img = np.where(has[..., None], paint * (1 - strength) + col * strength, paint * .70)
        edge = (f != np.roll(f, 1, axis=0)) | (f != np.roll(f, 1, axis=1))
        return np.where((edge & has & ~coast_px)[..., None], img * .45 + np.array([235, 226, 206]) * .55, img)

    out = dict(spheres=area(grid['sphere'], _rgb(SPHERES)),
               languages=area(grid['lang1'], _rgb(LANGUAGES), grid['lang2']),
               faiths=area(grid['faith1'], _rgb(FAITHS), grid['faith2']))
    d = grid['dispute'][pj_y, pj_x]
    zone = (d >= 0) & land_px
    hatch = zone & ((((px - py) % 9) < 3))
    edge = zone & ((d != np.roll(d, 1, axis=0)) | (d != np.roll(d, 1, axis=1)) |
                   (d != np.roll(d, -1, axis=0)) | (d != np.roll(d, -1, axis=1)))
    rgba = np.zeros(paint.shape[:2] + (4,), dtype=np.uint8)
    rgba[zone] = (255, 236, 196, 46)
    rgba[hatch] = (255, 232, 180, 205)
    rgba[edge] = (255, 214, 150, 235)
    return out, rgba


def webp_rgba(rgba):
    buffer = io.BytesIO()
    Image.fromarray(rgba, 'RGBA').save(buffer, format='WEBP', lossless=True, method=4)
    return 'data:image/webp;base64,' + base64.b64encode(buffer.getvalue()).decode()


def report(data, realms):
    """Console summary for the generator log."""
    m = 1e6
    print('Languages:', ', '.join(f"{r['name']} {sum(r['world']) / m:.1f}M" for r in data['languages']))
    print('Spheres:', ', '.join(f"{r['name']} {sum(r['world']) / m:.1f}M" for r in data['spheres']))
    print('Traditions lead:', ', '.join(f"{r['name']} {sum(r['world']) / m:.1f}M" for r in data['faiths']))
    print('Disputes:', ', '.join(f"{d['name']} {d['cells']}" for d in data['disputes']))
    print('Contact cells:', data['contactCells'])
