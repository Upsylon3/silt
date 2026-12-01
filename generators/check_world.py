from pathlib import Path
s=Path('work/generate.py').read_text(encoding='utf-8-sig')
s=s.replace("Path(__file__).parent/'deps'","Path(r'D:\Silt-Atlas-work-20261119\deps')")
s=s[:s.index('# Coarser routing')]
exec(compile(s,'work/generate.py','exec'),{'__file__':'work/generate.py'})
g={'__file__':'work/generate.py'}
exec(compile(s,'work/generate.py','exec'),g)
np=g['np']; nd=g['nd']; shadow=g['shadow']; iy,ix=np.where(shadow)
print('shade cells',len(ix))
for y,x in zip(iy[::3],ix[::3]):
 print(tuple(round(float(v),2) for v in (g['L'][y,x],g['P'][y,x],g['stellar'][y,x],g['horizon'][y,x],g['temp'][y,x],g['rain'][y,x],g['flow'][y,x],g['navigation_distance'][y,x])))
