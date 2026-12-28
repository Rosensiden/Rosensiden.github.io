"""Rask forhåndsvisning med strålesporing (kun til utvikling)."""
import numpy as np, trimesh, cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RMI
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def normaler(v,f):
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);N=np.zeros_like(v)
    for k in range(3): np.add.at(N,f[:,k],n)
    return nz(N)
def tri(q): q=np.asarray(q);return q if q.shape[1]==3 else np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
def bilde(deler,az=0.,el=5.,maal=(0,.9,0),hoyde=1.95,st=(520,900),ao=12,fn=None,ortho=False,seed=0,flat=False):
    """deler: [(v,f,farge)] eller [(v,f,farge,n)]; az i grader (0 = forfra, 90 = figurens venstre side)"""
    V=[];F=[];C=[];N=[];o=0
    for d in deler:
        v,f,c=d[:3];n=d[3] if len(d)>3 and d[3] is not None else normaler(v,f);c=np.asarray(c,float);C.append(np.broadcast_to(c,(len(v),3)) if c.ndim==1 else c);V.append(v);F.append(np.asarray(f)+o);N.append(n);o+=len(v)
    V=np.concatenate(V);F=np.concatenate(F);C=np.concatenate(C);N=np.concatenate(N);tm=trimesh.Trimesh(V,F,process=False);it=RMI(tm)
    W,H=st;a,e=np.radians(az),np.radians(el);d=np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)]);m=np.array(maal,float);r=nz(np.cross([0,1,0],d));u=np.cross(d,r)
    x=(np.arange(W)+.5-W/2)/H*hoyde;y=-(np.arange(H)+.5-H/2)/H*hoyde;X,Y=np.meshgrid(x,y);P=m+X[...,None]*r+Y[...,None]*u
    if ortho: O=P+d*4;D=np.broadcast_to(-d,O.shape)
    else: E=m+d*4.6;O=np.broadcast_to(E,P.shape);D=nz(P-E)
    O=O.reshape(-1,3).copy();D=D.reshape(-1,3).copy();ti=it.intersects_first(O,D);ok=ti>=0;img=np.ones((W*H,3))*.93
    f=F[ti[ok]];A,B_,C_=V[f[:,0]],V[f[:,1]],V[f[:,2]];o_,d_=O[ok],D[ok];e1,e2=B_-A,C_-A;h=np.cross(d_,e2);dt=(e1*h).sum(1);s=o_-A;b1=(s*h).sum(1)/dt;q=np.cross(s,e1);b2=(d_*q).sum(1)/dt;t=(e2*q).sum(1)/dt;b0=1-b1-b2
    p=o_+d_*t[:,None];n=nz(N[f[:,0]]*b0[:,None]+N[f[:,1]]*b1[:,None]+N[f[:,2]]*b2[:,None]);g=nz(np.cross(e1,e2));
    if flat: n=g
    sn=np.where((g*d_).sum(1)>0,-1.,1.);n=n*sn[:,None];bak=(n*d_).sum(1)>0;c=C[f[:,0]]*b0[:,None]+C[f[:,1]]*b1[:,None]+C[f[:,2]]*b2[:,None]
    L=nz(r*-.55+u*.75+d*.9);g2=g*np.where((g*d_).sum(1)>0,-1.,1.)[:,None];O2=p+g2*4e-4;sk=1.-.75*it.intersects_any(O2,np.broadcast_to(L,O2.shape).copy());k=np.clip((n*L).sum(1),0,1)*sk
    am=np.ones(len(p))
    if ao:
        rg=np.random.default_rng(seed);am=np.zeros(len(p))
        for _ in range(ao): z=nz(rg.standard_normal((len(p),3)));w=nz(n+z*.999);loc=it.intersects_first(O2,w);am+=(loc<0)
        am/=ao
    amb=(.55+.25*n@u+.12*n@r)*am;img[ok]=np.clip(c*(k[:,None]*.72+amb[:,None]*.75),0,1)**(1/1.0);img=(np.clip(img,0,1).reshape(H,W,3)*255).astype(np.uint8)
    if fn: cv2.imwrite(fn,img[...,::-1])
    return img
def rad(ims,fn): cv2.imwrite(fn,np.concatenate(ims,1)[...,::-1])
def _jobb(a): d,k=a;return bilde(d,**k)
def mange(jobber):
    """flere bilder samtidig: [(deler, dict(...))]"""
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as p: return p.map(_jobb,jobber,chunksize=1)
