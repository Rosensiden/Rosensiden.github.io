import numpy as np, shape, cv2, json
from scipy.interpolate import RectBivariateSpline as RBS, LinearNDInterpolator as LI, NearestNDInterpolator as NI
from scipy.ndimage import gaussian_filter as gf, map_coordinates as mc
NL=shape.NL
d=np.load('sim.npz');G=[d[f'arr_{i}'] for i in range(4)];R=[d[f'r{i}'] for i in range(4)]
# --- mønsterkoordinater (meter) av hvileformen
def pat(p,front):
    r,c,_=p.shape;du=np.linalg.norm(np.diff(p,axis=1),axis=-1);U=np.c_[np.zeros(r),np.cumsum(du,1)];m=c//2;U-=U[:,m:m+1]
    dv=np.linalg.norm(np.diff(p,axis=0),axis=-1);dv=gf(dv,(0,4),mode='nearest');V=np.r_[np.zeros((1,c)),np.cumsum(dv,0)]
    U=gf(U,(3,0),mode='nearest');return U,V
UVm=[pat(p,i%2==0) for i,p in enumerate(R)]
# U skal øke mot høyre sett utenfra: front høyre(+x): u øker utover => ok; bak +x: sett bakfra er +x til venstre => snu
sg=[1,-1,-1,1]
PX=4096;PY=3328;AW=1.452;PPM=PX/AW
x0=.006;org=[]
for (U,V),s in zip(UVm,sg):
    U=U*s;org.append((x0-U.min(),.008));x0+=U.max()-U.min()+.012
W0=x0; print('bredde m',x0,'maks',PX/PPM,'høyde',max(v.max() for _,v in UVm))
PUV=[np.stack([U*s+o[0],V+o[1]],-1) for (U,V),s,o in zip(UVm,sg,org)]     # atlas i meter, v opp
# --- oppsampling
FU,FV=1.45,1.45
def up(a,nr,nc):
    r,c=a.shape[:2];a=a.reshape(r,c,-1);x=np.linspace(0,r-1,nr);y=np.linspace(0,c-1,nc)
    return np.stack([RBS(np.arange(r),np.arange(c),a[...,k])(x,y) for k in range(a.shape[-1])],-1)
L2=int((NL-1)*FV);T2=int(shape.NT*FV)
def up2(a,nc): # behold skrittraden nøyaktig
    lo=up(a[:NL],L2+1,nc);r=a.shape[0]
    xs=np.r_[np.linspace(0,NL-1,L2+1),np.linspace(NL-1,r-1,T2+1)[1:]];b=a.reshape(r,a.shape[1],-1);y=np.linspace(0,a.shape[1]-1,nc)
    return np.stack([RBS(np.arange(r),np.arange(a.shape[1]),b[...,k])(xs,y) for k in range(b.shape[-1])],-1)
NC=[int(shape.NF*FU),int(shape.NB*FU)]*2
P=[up2(g,n) for g,n in zip(G,NC)];Q=[up2(r,n) for r,n in zip(R,NC)];T=[up2(t,n) for t,n in zip(PUV,NC)]
shape.NLc=L2+1
ids,nv=shape.weld(P)
def quads(i,flip):
    q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4);return q[:,::-1] if flip else q
FL=(False,True,True,False)
Fw=np.concatenate([quads(i,f) for i,f in zip(ids,FL)])
def normals(X,F):
    n=np.cross(X[F[:,2]]-X[F[:,0]],X[F[:,3]]-X[F[:,1]]);N=np.zeros_like(X)
    for k in range(4): np.add.at(N,F[:,k],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def pack(L):
    X=np.zeros((nv,)+L[0].shape[2:]);
    for p,i in zip(L,ids): X[i]=p
    return X
X=pack(P);N=normals(X,Fw)
# --- foto-koordinater (fra utsnittet 655x695) -> meter
def ph(cx,cy): return (cx-327)*.000596,-(cy-72)*.000586
class Panel:
    def __init__(s,k):
        s.k=k;q=Q[k];s.back=k%2==1;x=q[...,0].ravel();y=q[...,1].ravel()
        s.xe=lambda yy:np.interp(yy,q[:,-1,1],np.abs(q[:,-1,0]))
        pts=np.c_[x,y];s.l=LI(pts,T[k].reshape(-1,2));s.n=NI(pts,T[k].reshape(-1,2))
    def uv(s,c):
        o=[]
        for cx,cy in c:
            x,y=ph(cx,cy)
            if s.back:x=-x
            e=s.xe(y);x=np.clip(x,-e*.999,e*.999)
            r=s.l(x,y)[0] if s.l(x,y).ndim>1 else s.l(x,y)
            if np.isnan(r).any(): r=s.n(x,y); r=r[0] if r.ndim>1 else r
            o.append(r)
        return np.array(o)
PN=[Panel(k) for k in range(4)]
def curve(p,n=160):
    from scipy.interpolate import PchipInterpolator,CubicSpline
    p=np.array(p,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return CubicSpline(t,p)(np.linspace(0,t[-1],n)) if len(p)>2 else PchipInterpolator(t,p)(np.linspace(0,t[-1],n))
