import varesh_geography as v
import numpy as np
for name,x,y,k,txt in v.FEATURES:
 print(name, y, np.interp(x,v.X,v.SOUTH),np.interp(x,v.X,v.NORTH),np.interp(x,v.RIM_X,v.CREST))
