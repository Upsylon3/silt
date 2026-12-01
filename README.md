# Silt

Silt is a tidally locked world orbiting a cool K-type star. Open seas lie around the uneven Twilight Belt, salt basins mark the exposed lightward seabeds, and ice covers the darkward basins. The Fahri evolved in the belt. Their early settlements moved when the land and water could no longer support them; the city of Veirnith learned to stay by changing its surroundings. Cahleth’s story begins when the city’s old machinery starts responding to conditions that once would have told its inhabitants to leave.

**Site:** https://upsylon3.github.io/silt/
- [Planetary atlas](https://upsylon3.github.io/silt/atlas/): relief, climate, ecology, tectonics, states, cultures, the economy and its freight, history and the 590-year circuit, the hidden network of the Measure, and surveys of the Inner Sea, Veirnith, Lake Varesh and Dareth.
- [Reference](https://upsylon3.github.io/silt/reference.html): the master text, [`reference/Silt.md`](reference/Silt.md).
- [Science annex](https://upsylon3.github.io/silt/Silt_Worldbuilding_Reference.pdf): the illustrated PDF behind the figures.
- [Plates](https://upsylon3.github.io/silt/plates.html).

## What is here

| Folder | Contents |
| --- | --- |
| `reference/` | `Silt.md`, the master text; the science-annex PDF and `revise_reference.py`, which rebuilds it; `Silt-Atlas.html`, the built atlas; earlier map exports. |
| `generators/` | The models behind the atlas (`generate.py` and the modules it imports), the atlas code and template, `build.py`, and `check_canon.py`. |
| `visuals/` | The plates (`Silt-Plates.html`) and `plateshot.py`, which exports them. |
| `site/` | `build_site.py`, which assembles the GitHub Pages site. |

## Canon

`reference/Silt.md` is the master text. The PDF annex follows it, and the atlas is generated to match it. `generators/check_canon.py` compares the atlas with every figure, name and table the master text quotes. When a model change makes a check fail, fix the model, not the text, unless the text itself is changing.

Silt is tidally locked: there is no day, night or daily tide; the star stands still in the sky; the surface wind blows lightward. Directions are lightward and darkward.

## Rebuilding

Python 3.11 or newer.

```sh
pip install -r requirements.txt
python generators/generate.py       # the planet, about 90 seconds -> generators/planet.json
python generators/build.py          # the atlas -> reference/Silt-Atlas.html
python generators/check_canon.py    # every figure the master text quotes
python site/build_site.py           # the Pages site -> _site/
```

`generate.py` is deterministic: the same code gives the same planet.

## Rights

All rights reserved. The setting, its text, maps and plates may not be reused without permission.
