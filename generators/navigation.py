"""Trace atlas transport and dock approaches on the rendered terrain grid."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from inner_sea import SHORE_PORTS


# Preferred navigable waters preserve the established side of a strait or bay.
OPEN_PORTS = {
    'Avar Quays': (21.5, 36.5), 'Veirnith Outer Quays': (20.5, 24.5),
    'Keth Landing': (22.5, 39.5), 'Varan Hook': (42.5, 65.5), 'Inlet Watch': (41.9, 67.8),
    'Sethri Skerries': (-176.5, 66.5), 'Mareth Roadstead': (-177.5, 63.5),
    'Ildren Beacon Port': (-157.5, 52.5), 'Ildren': (-159.5, 47.5),
    'Ashren': (-150.5, 24.5), 'Tharven Quays': (-156.5, -14.5),
    'Tharel Harbor': (-159.5, -12.5), 'Ruveth Quays': (-160.5, -27.5),
    'Old Ruveth Landing': (-160.5, -23.5), 'Serev': (-154.5, -60.5),
    'Eshvar': (24.5, -62.5), 'Shelen': (8.5, -56.5), 'Varethi': (33.5, -61.5),
    'Hesh': None, 'Vesh': (-124.5, 65.5), 'Sovar': (-147.5, -14.5), **SHORE_PORTS,
}
ICE_PORTS = {'Thesir Ice Quays', 'Varan Iceharbor', 'Orresh Icegate'}


class Navigation:
    def __init__(self, lon, lat, land, liquid, ice, height, temp, rain, stellar):
        self.lon, self.lat = lon, lat
        self.land, self.liquid = land, liquid
        self.shelf = ice & (height > -1600)
        self.height, self.temp, self.rain, self.stellar = height, temp, rain, stellar
        self.h, self.w = land.shape
        self.y, self.x = np.indices(land.shape)
        self.grid = self.y*self.w+self.x
        self.scale = 360/self.w
        self.graphs = {}
        self.connections = {}
        self.port_edges = {}
        _, self.sea_ids = connected_components(self.graph('ocean'), directed=False)
        _, self.land_ids = connected_components(self.graph('land'), directed=False)
        self.open_edges = self.shore_edges(liquid)
        self.ice_edges = self.shore_edges(ice)

    def graph(self, mode):
        if mode in self.graphs:
            return self.graphs[mode]
        access = {'land':self.land, 'foot':self.land, 'rim':self.land,
                  'ocean':self.liquid, 'ice':self.land|self.shelf,
                  'travel':self.land|self.liquid}[mode]
        discomfort = (np.maximum(0, -6-self.temp)+np.maximum(0,self.temp-27))*.052
        gap = np.clip((340-self.rain)/340,0,1)*1.26
        sources, destinations, weights = [], [], []
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
            ny, nx = (self.y+dy).clip(0,self.h-1),(self.x+dx)%self.w
            allowed = (self.grid!=self.grid[ny,nx]) & access & access[ny,nx]
            if dx and dy:
                allowed &= access[ny,self.x] & access[self.y,nx]
            distance = np.hypot(dy, dx*np.cos(np.radians(self.lat[:,None]-dy*self.scale*.5)))
            grade = np.abs(self.height-self.height[ny,nx])/self.scale
            if mode == 'ocean':
                cost = 1+np.maximum(0,-8-self.temp)*.15
            elif mode == 'ice':
                cost = 1+grade/850+np.maximum(-self.temp-19,0)*.065+self.shelf*1.4
            elif mode in ('foot','rim'):
                cost = 1+grade/415+gap+discomfort*1.8+np.maximum(0,self.temp-35)*.125
                # Silt.md: heavy traffic "favors the foot or shoulder of the pass",
                # so walkers and caravans avoid crossing the highest ground.
                cost = cost+np.maximum(0,self.height-2500)/900
                if mode == 'rim':
                    cost += (self.stellar<5)*3.2
            else:
                cost = 1+grade/660+discomfort+np.where(self.land&self.land[ny,nx],0,9)
            sources.append(self.grid[allowed])
            destinations.append(self.grid[ny,nx][allowed])
            weights.append((distance*cost)[allowed])
        size = self.w*self.h
        self.graphs[mode] = coo_matrix((np.concatenate(weights),
            (np.concatenate(sources),np.concatenate(destinations))),shape=(size,size)).tocsr()
        return self.graphs[mode]

    def cell(self, lon, lat):
        x = int((lon+180)/self.scale)%self.w
        y = max(0,min(self.h-1,int((90-lat)/self.scale)))
        return y*self.w+x

    def point(self, cell):
        y,x = divmod(int(cell),self.w)
        return [round(float(self.lon[x]),5),round(float(self.lat[y]),5)]

    def nearest(self, point, mask):
        x,y = point
        if mask.ravel()[self.cell(x,y)]:
            return self.cell(x,y)
        j,i = np.where(mask)
        distance = self.distance(self.lon[i],self.lat[j],point)
        best = np.argmin(distance)
        return int(j[best]*self.w+i[best])

    @staticmethod
    def distance(lon, lat, point):
        x,y = point
        return np.hypot(((lon-x+180)%360-180)*np.cos(np.radians(y)), lat-y)

    def shore_edges(self, water):
        edges = []
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            ny,nx = (self.y+dy).clip(0,self.h-1),(self.x+dx)%self.w
            mask = self.land&water[ny,nx]
            edges.extend(zip(self.grid[mask], self.grid[ny,nx][mask]))
        cells = np.asarray(edges)
        return cells, self.lon[cells[:,0]%self.w], self.lat[cells[:,0]//self.w]

    def dock_point(self, edge, inland=0):
        x,y = self.point(edge[0]); u,v = self.point(edge[1])
        lon = (x+((u-x+180)%360-180)*(.5-inland)+180)%360-180
        return [round(lon,5),round(y+(v-y)*(.5-inland),5)]

    def ports_for(self, site, frozen=False, radius=3.2):
        point = [site['lon'],site['lat']]
        cells,x,y = self.ice_edges if frozen else self.open_edges
        distance = self.distance(x,y,point)
        origin = self.nearest(point,self.land)
        local = (distance<=radius)&(self.land_ids[cells[:,0]]==self.land_ids[origin])
        options = np.flatnonzero(local)
        ordered = options[np.argsort(distance[options])]
        ports = {}
        for i in ordered:
            shore,water = map(int,cells[i])
            basin = -1 if frozen else self.sea_ids[water]
            ports.setdefault(basin,((shore,water),float(distance[i])))
        return ports

    def survey(self, sites, fields):
        for site in sites:
            name = site['name']
            point = [site['lon'],site['lat']]
            if name in OPEN_PORTS or name in ICE_PORTS:
                options = self.ports_for(site,frozen=name in ICE_PORTS)
                if not options and name in ICE_PORTS:
                    nearby = self.ports_for(site,frozen=True,radius=12)
                    options = nearby or self.ports_for(site,radius=12)
                if not options:
                    raise ValueError(f'No mapped coast on the landmass occupied by {name}')
                hint = OPEN_PORTS.get(name)
                basin = self.sea_ids[self.nearest(hint,self.liquid)] if hint else None
                if basin is not None and basin not in options:
                    raise ValueError(f'{name} cannot reach its designated harbor basin')
                edge,_ = options[basin] if basin is not None else min(options.values(),key=lambda item:item[1])
                self.port_edges[name] = edge
                site['lon'],site['lat'] = self.dock_point(edge,inland=.04)
                site['dock'] = self.dock_point(edge)
                site['portType'] = 'ice' if name in ICE_PORTS else 'sea'
            elif not self.land.ravel()[self.cell(*point)]:
                site['lon'],site['lat'] = self.point(self.nearest(point,self.land))
            else:
                continue
            cell = self.cell(site['lon'],site['lat'])
            for key,field in fields.items():
                site[key] = field.ravel()[cell].item()

    def trace(self, mode, start, end):
        if start == end:
            return [self.point(start)]
        _, previous = dijkstra(self.graph(mode),indices=start,return_predecessors=True)
        if previous[end] < 0:
            return None
        chain = [end]
        while chain[-1] != start:
            chain.append(previous[chain[-1]])
        return [self.point(cell) for cell in reversed(chain)]

    def surface_route(self, mode, a, b):
        start, end = self.nearest(a,self.land),self.nearest(b,self.land)
        path = self.trace(mode,start,end)
        return [a,*path,b] if path else None

    def ocean_route(self, a, b):
        def options(site):
            if site.get('portType') == 'sea':
                edge = self.port_edges[site['name']]
                return {self.sea_ids[edge[1]]:(edge,0.)}
            return self.ports_for(site)

        left,right = options(a),options(b)
        basins = left.keys()&right.keys()
        if not basins:
            return None
        basin = min(basins,key=lambda key:left[key][1]+right[key][1])
        edges = [left[basin][0],right[basin][0]]
        path = self.trace('ocean',edges[0][1],edges[1][1])
        if not path:
            return None
        docks,approaches = [],[]
        for site,edge in zip((a,b),edges):
            dock = self.dock_point(edge)
            docks.append(dock)
            point = [site['lon'],site['lat']]
            if point != dock:
                access = self.trace('land',self.nearest(point,self.land),edge[0])
                if not access:
                    raise ValueError(f'Broken harbor approach for {site["name"]}')
                approaches.append([point,*access,dock] if len(access)>1 else [point,dock])
        return dict(points=[docks[0],*path,docks[1]], docks=docks, approaches=approaches)
