# Changelog

Notable changes to the Silt setting, its atlas and its site. Dates are when a change reached `main`.

## Unreleased

### Setting

- **The shade prints of Veyr Wells.** Under a fixed star a wall prints its shadow on the tinted plaster of its yard, and the proportion between the print’s two edges shows which part of the 590-year swing the house stood in. The section covers print readers, ground cords, covering the shade on departure, first call on proven ground, and the open claim over Dellen’s workshop. New subsection under “Why the Fahri settled where they did”; “Circuits and paired roads” now says that a minority of households still keep to the land road.
- **The standing hearths of the seam.** The seam well towns cook on fixed mirrors focused on a rail of pots. Under a star that never sets they need only twelve notch settings a year from the loop table, and the road pot is kept hot for anyone off the bench road. The section covers the frill-down rule at the line, dry-brushed mirrors as the hearth’s form of the Returning rite, and the hearth book’s cold marks. New subsection under “Energy”; the starlight bullet now says that only focusing mirrors need resetting.
- **The watch knock.** Veirnith marks each change of watch with a pressure pulse struck into its water mains and felt through the pads: the low and rising knocks of the rest watch, knock stones, the knock breath, ward knock tables of arrival lags, and the strikers’ knock book, which shows when the water has changed its road. New subsection under “Veirnith”.
- **Light deeds.** A household can own a strip of direct light that crosses another property, and the Archive keeps the deeds; a one-brick parapet and the net-menders’ cellar. New subsection under “Veirnith”, replacing the standalone weekly proposal section.
- **The cold receiving room.** Documents from the cold reaches warm in a sealed room before they are opened, and the stains that rule makes readable show that someone has been using an abandoned escarpment tower. New subsection under “Veirnith”.
- **Decks that travelled.** Mobile communities lifted their crossing decks and took the planks with them, leaving the posts; such posts under a Veirnith lane, the Last Plank. New subsection under “The Inner Sea and the Shore of Return”.
- **The Thesir seed court.** Households bank their grain line for one circuit, about 540 years, and the graders keep it alive with sowings, notching the turned ones. New subsection under “Industry and biotechnology”.
- **Nereth Heat Steps and the long floors.** Shared nurseries heated by the return water of the terrace heat loops: a floor warm at one end and cool at the other, where young of all three forms meet on the middle floor, and the cold floor call that puts a nursery ahead of every workshop on the loop. New subsection under “Darkward settlement networks”.
- **The dust line at Sarn Exchange.** The salt works’ fixed dust plume and the boundary the town drew once, the rinse court and salt-wheeze, the recess-tender’s rod and the raise-pipe that silences a crew, and the open quarrel over rinse water with the cistern council. New subsection under “Salt, ore and fuel”; the anatomy paragraph now gives the height of the breathing recesses.

### Atlas

- **The port ranking no longer changes between runs.** `generate.py` summed each port's throughput in an order that changed with every Python run, so regenerating the planet could reorder ports with equal totals and break the port-table check. Ports are now summed in a fixed order, and ports with the same total rank by name, so Avar Quays now comes before Veirnith Outer Quays in the port table. Three throughputs that sat on a rounding edge are now fixed at Tavren 39.51, Ashren 36.53 and Veirnith 32.01 Mt.

## 2026-12-01 · First publication

The project moves into a repository and onto GitHub Pages at https://upsylon3.github.io/silt/.

### Setting and atlas

- **Economy and trade.** A modelled economy: markets for all 300 million people, food from grain, dark beds and catch, salt, ore and fuel, energy by state, manufacturing and biotechnology, and freight on every line. New Silt.md chapter and Economy layer modes (freight, food, energy, works), with an economic register.
- **Veirnith.** A ward register (17 wards, 4.6 million residents, 2.8 million in the core), an Old city inset with institutions, bridges, tram lines, upper routes and story places, and a vertical section with buried layers and the days the star clears each horizon.
- **The Measure.** The full network: 38 stations, the shelf junction, its lines and reserve, four sources of record and four periods, on the planet, the Inner Sea chart and under Veirnith.
- **Peoples, languages and belief.** Fourteen cultural spheres, nineteen languages in five families and three isolates, seven traditions, sixteen sacred sites, fifteen states and ten disputed borders, with a place-name glossary.

### Repository

- The site: a landing page, the atlas, the reference rendered from Silt.md, the science annex and the plates.
- CI runs the canon checks, verifies that the committed atlas matches its sources and builds the site; pull-request titles follow Conventional Commits.
