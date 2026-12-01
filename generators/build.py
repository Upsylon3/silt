from pathlib import Path
import json
root=Path(__file__).resolve().parent
template=(root/'atlas-template.html').read_text(encoding='utf-8-sig')
js=(root/'atlas.js').read_text(encoding='utf-8-sig')
surveys='\n\n'.join((root/name).read_text(encoding='utf-8-sig')
                    for name in ('inner-sea-survey.js','inner-sea-journeys.js','dareth-survey.js','measure-survey.js','veirnith-survey.js','economy-survey.js'))
js=js.replace('__REGIONAL_SURVEYS__',surveys)
data=(root/'planet.json').read_text(encoding='utf-8-sig')
json.loads(data)
output=template.replace('__ATLAS_CODE__',js).replace('__PLANET_DATA__',data.replace('<','\\u003c'))
(root.parent/'reference'/'Silt-Atlas.html').write_text(output,encoding='utf-8')
