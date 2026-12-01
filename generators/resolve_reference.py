from pathlib import Path
p=Path('outputs/Silt.md')
s=p.read_text(encoding='utf-8-sig')
resolved=Path('work/resolved-continuity.md').read_text(encoding='utf-8-sig').strip()
darkward=Path('work/darkward-reference.md').read_text(encoding='utf-8-sig').strip()
s=s.replace('| Known sapient species | Fahri |','| Sapient species | Central Fahri (80%), Ashal or warmward Fahri (10%), Keth or darkward Fahri (10%) |')
s=s.replace('The exact position of the city relative to the terminator and its local horizon remain open.','Veirnith stands just inside the illuminated side. Direct light reaches exposed high terraces through a few fixed sightlines, while cloud and local topography keep much of the city under diffuse light.')
s=s.replace('The manuscript’s time-of-day vocabulary still needs a consistent in-world convention.','Veirnith divides its fixed civic day into four watches.')
s=s.replace('The Fahri descend from native microscopic organisms through an ancient multicellular lineage with aquatic ancestry.','The three Fahri species share an ancient Siltian multicellular lineage with aquatic ancestry.')
a=s.index('The design brief calls for a distinct terrestrial body plan')
b=s.index('## From mobile settlements',a)
s=s[:a]+'''The three Fahri species share a nonhuman body plan. Four pad-footed walking limbs carry a central trunk. Two smaller ventral manipulators handle fine objects. A forward arc of light receptors, paired flank vents, and localized luminous channels complement posture and spoken language. The exact scene-level vocabulary appears in the continuity decisions below.

| Species | Share of Silt’s people | Typical adaptations |
| --- | --- | --- |
| **Central Fahri** | **80%** | Versatile thermal regulation and moderate insulation around the Twilight Belt. The largest population in Veirnith and many other mixed cities. |
| **Ashal**, or warmward Fahri | **10%** | Thin insulation and exposed heat-dissipation structures. They can have more visibly exposed luminous structures while emitting a weaker resting signal. |
| **Keth**, or darkward Fahri | **10%** | Compact build, thicker insulation, lower resting metabolic demand, greater energy storage, and light receptors sensitive to dim conditions. |

Ashal, Keth and Central Fahri are distinct, closely related species. Older field-guide language treated them as regional forms. This reference uses the three-species division and retains geographic variation within each species. The shares apply to the global population. Cities can have overlapping communities and different local proportions.

'''+s[b:]
s=s.replace('about 8,000 years before the modern Veirnith calendar','about 8,000 years before Cahleth’s story')
s=s.replace('| Darkward fringe | Sea ice and exposed cold separate catchments, even when a geothermal site can stay warm enough to inhabit. | Dareth stays a concentrated enclave. Heat and stored supplies define the settlement footprint. Khiren and related service towns remain small despite having routes through the engineering network. |','| Darkward fringe | Sea ice and exposed cold separate catchments. Ice-edge access, freight and power favor certain coasts and sheltered sites. | Several coast networks develop distinct economies. Dareth remains the exceptional deep geothermal enclave. |')
s=s.replace('### Veirnith',darkward+'\n\n### Veirnith',1)
s=s.replace('The crisis draft describes millions of residents. A larger figure in an earlier migration-route passage has an unclear scope and should not be used as the city’s census.','The modern metro has about 4.6 million residents in the working census. The core wards account for about 2.8 million. A much larger figure in early route notes refers to people farther along the belt.')
s=s.replace('An early reveal about Sera’s mother also uses the name Sera and needs a continuity decision before reuse.','Sera’s mother is Halen, a retired survey technician. She is a source for an old station-record convention.')
s=s.replace('Her distinct domestic or social scenes can be reviewed on their own, while investigation duties assigned to a second colleague need reconciliation with the merge.','Mira keeps the domestic, social and archive-contact scenes. Sera takes the investigative duties.')
s=s.replace('The author suggested recovering it later and using its origin to carry the story forward. Its location and full capabilities are open.','The instrument resurfaces after the protagonists identify the submerged shelf junction. Its portable reference baseline reveals the discrepancy in the official reserve account.')
s=s.replace('Earlier versions of their roles need the merge applied across scenes.','Sera is the field and technical partner throughout.')
s=s.replace('The building’s stairs suggest a different gait or way of carrying weight. Sera suspects it predates the network.','The building’s wide stairway records an older method of moving a low survey sledge. The chamber predates the charter’s citywide network.')
s=s.replace('The mechanism and destination remain open.','The Keeper message describes the active front moving toward the affected coast. The characters still have to learn what that entails.')
a=s.index('## Continuity to resolve')
b=s.index('## Weekly proposal',a)
s=s[:a]+resolved+'\n\n'+s[b:]
s=s.replace('The scene needs an unobstructed horizon or a deed that specifies when direct light reaches the workshop.','The scene is placed on a high outlying terrace with the necessary fixed sightline.')
p.write_text(s,encoding='utf-8')
