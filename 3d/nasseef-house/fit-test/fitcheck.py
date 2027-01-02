import trimesh,numpy as np,itertools,manifold3d as m3
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity
N=['plinth','core_0','walls_0','portal','band_1','walls_1','core_1','band_2','walls_2','core_2','cornice','roshan','roof','screen','room']
M={n:trimesh.load(f'viewer/nas/p_{n}.stl') for n in N}
def man(t):
    return m3.Manifold(m3.Mesh(t.vertices.astype('f4'),t.faces.astype('u4')))
A={n:man(M[n]) for n in N}
print({n:str(A[n].status()).split('.')[-1] for n in N if 'NoError' not in str(A[n].status())})
def sec(n,z):
    c=A[n].slice(z); return unary_union([Polygon(p) for p in []]) if c.is_empty() else c
def sh(c):
    r=None
    for p in c.to_polygons():
        g=Polygon(p).buffer(0); r=g if r is None else r.symmetric_difference(g)
    return r
for a,b in itertools.combinations(N,2):
    (l1,h1),(l2,h2)=[(M[x].bounds[0][2],M[x].bounds[1][2]) for x in(a,b)]
    lo,hi=max(l1,l2),min(h1,h2)
    if hi-lo<0.3: continue
    res=[]
    for z in np.linspace(lo+.15,hi-.15,25):
        p,q=[sh(A[x].slice(float(z))) for x in(a,b)]
        if p is None or q is None or p.is_empty or q.is_empty: continue
        d=p.distance(q)
        if d>2: continue
        # free play: shift b in x,y until touching
        pl=[]
        for dx,dy in((1,0),(-1,0),(0,1),(0,-1)):
            t=0
            while t<2 and not affinity.translate(q,dx*t,dy*t).intersects(p): t+=.05
            pl.append(round(t,2))
        res.append((d,z,pl))
    if res:
        w=min(res,key=lambda r:r[0]); P=np.min([r[2] for r in res],0)
        print(f'{a:8}{b:8} engage {hi-lo:6.1f}mm  min gap {w[0]:.2f} @z{w[1]:.0f}  play +x{P[0]:.2f} -x{P[1]:.2f} +y{P[2]:.2f} -y{P[3]:.2f}')
