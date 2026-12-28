"""Dukkens overflate: kroppen gjøres om til et avstandsfelt som jevnes, så ansikt, hender og føtter blir enkle former."""
from dukke2 import *
import trimesh, time
from trimesh.ray.ray_pyembree import RayMeshIntersector as RMI
from scipy.ndimage import gaussian_filter, binary_dilation
from scipy.spatial import cKDTree
gf=lambda a,s:gaussian_filter(a,s,truncate=3.,mode='nearest')
EX='expression/units/%s/'
FORM=[('torso/measure-waist-circ-incr',.35),('torso/torso-vshape-decr',.3),('neck/neck-scale-vert-incr',.15),('nose/nose-flaring-decr',.6),('nose/nose-scale-horiz-decr',.4),('ears/l-ear-scale-decr',.2),('ears/r-ear-scale-decr',.2),('ears/l-ear-wing-decr',.6),('ears/r-ear-wing-decr',.6)]
for e in('caucasian','asian','african'): FORM+=[(EX%e+n,1/3) for n in('eye-left-closure','eye-right-closure')]
def cc(V,Q):                             # Catmull-Clark: en runde finere og rundere nett
    Q=np.asarray(Q);n=len(V);fp=V[Q].mean(1);E=np.stack([Q,np.roll(Q,-1,1)],-1).reshape(-1,2);S=np.sort(E,1);u,inv,cnt=np.unique(S,axis=0,return_inverse=True,return_counts=True);inv=inv.ravel();fi=np.repeat(np.arange(len(Q)),4)
    sf=np.zeros((len(u),3));np.add.at(sf,inv,fp[fi]);em=V[u].mean(1);ep=np.where((cnt==2)[:,None],(V[u].sum(1)+sf)/4,em)
    F_=np.zeros((n,3));k=np.zeros(n);np.add.at(F_,Q.ravel(),np.repeat(fp,4,0));np.add.at(k,Q.ravel(),1);R_=np.zeros((n,3));m=np.zeros(n);np.add.at(R_,u.ravel(),np.repeat(em,2,0));np.add.at(m,u.ravel(),1);k_=np.maximum(k,1)[:,None];m_=np.maximum(m,1)[:,None]
    P=np.where((k>0)[:,None],(F_/k_+2*R_/m_+(k_-3)*V)/k_,V);b=np.zeros(n,bool);b[u[cnt==1].ravel()]=True;P[b]=V[b]
    e=(n+len(Q)+inv).reshape(-1,4);c=n+np.arange(len(Q));return np.r_[P,fp,ep],np.stack([Q,e,np.repeat(c[:,None],4,1),np.roll(e,1,1)],-1).reshape(-1,4)
def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
def inne(X,f,lo,n,h):                    # hvilke voksler er inne (stråler langs z, fortegn på hvert treff)
    x=lo[0]+(np.arange(n[0])+.5)*h+1e-6;y=lo[1]+(np.arange(n[1])+.5)*h+1e-6;XX,YY=np.meshgrid(x,y,indexing='ij');O=np.c_[XX.ravel(),YY.ravel(),np.full(XX.size,lo[2]-.05)];D=np.tile([0,0,1.],(len(O),1));tm=trimesh.Trimesh(X,f,process=False)
    loc,ri,ti=RMI(tm).intersects_location(O,D,multiple_hits=True);sg=np.where(tm.face_normals[ti][:,2]<0,1,-1).astype(np.int8);k=np.clip(np.ceil((loc[:,2]-lo[2])/h-.5).astype(int),0,n[2])
    G=np.zeros((n[0]*n[1],n[2]+1),np.int8);np.add.at(G,(ri,k),sg);return (np.cumsum(G,1,dtype=np.int8)[:,:n[2]]>0).reshape(n)
def fyll_groper(I,X,f,lo,h,grense=.30,nr=40):
    """nesebor, munn og ører: luft som nesten ikke ser ut i det fri, regnes som fylt"""
    from scipy.ndimage import binary_dilation as bd
    a=[max(0,int(v)) for v in((-.10-lo[0])/h,(1.50-lo[1])/h,0)];sl=(slice(a[0],int((.10-lo[0])/h)),slice(a[1],None),slice(0,None));J=I[sl];B=bd(J,iterations=int(np.ceil(.013/h)))&~J;q=np.argwhere(B);p=lo+(q+a+.5)*h;p[:,2]+=0
    it=RMI(trimesh.Trimesh(X,f,process=False));k=np.arange(nr)+.5;ph=np.arccos(1-2*k/nr);th=np.pi*(1+5**.5)*k;D=np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)];fri=np.zeros(len(p))
    for d in D: fri+=~it.intersects_any(p,np.tile(d,(len(p),1)))
    U=np.zeros(J.shape,np.float32);U[tuple(q.T)]=1-fri/nr;m=np.zeros(J.shape,bool);m[tuple(q.T)]=fri/nr<grense;I[sl]|=m;return I,int(m.sum())
def avstand(X,f,lo,n,h,bånd=.014,tett=.0016,groper=False):
    """avstandsfelt med fortegn (minus inne), klippet til +/- bånd"""
    I=inne(X,f,lo,n,h);I0=I.copy()
    if groper: I,k=fyll_groper(I,X,f,lo,h);print('fylt',k)
    tm=trimesh.Trimesh(X,f,process=False);np.random.seed(1);N=int(tm.area/tett**2);P,ti=trimesh.sample.sample_surface(tm,N,seed=1);nn=tm.face_normals[ti];t=cKDTree(P)
    kant=I^np.roll(I,1,0)|I^np.roll(I,1,1)|I^np.roll(I,1,2);B=binary_dilation(kant,iterations=int(np.ceil(bånd/h))+1);q=np.argwhere(B);p=lo+(q+.5)*h;d,i=t.query(p,workers=4,distance_upper_bound=bånd*1.5);ok=np.isfinite(d);i=np.where(ok,i,0)
    e=p-P[i];pl=np.abs((e*nn[i]).sum(1));d=np.where(ok&(d<2.5*tett+pl),np.minimum(d,np.maximum(pl,d-tett*.5)),np.where(ok,d,bånd));F=np.where(I,-bånd,bånd).astype(np.float32);s=np.where(I[tuple(q.T)],-1,1);F[tuple(q.T)]=s*np.minimum(d,bånd)
    if groper:                           # der groper er fylt, regnes avstanden fra vokslene
        from scipy.ndimage import distance_transform_edt as edt
        a=int((1.50-lo[1])/h);J=I[:,a:];ny=J&~I0[:,a:];nar=binary_dilation(ny,iterations=int(bånd/h));e=(np.where(J,-edt(J),edt(~J))+np.where(J,.5,-.5))*h;K=F[:,a:];K[nar]=np.clip(e,-bånd,bånd)[nar].astype(np.float32)
    return F
def dukke(h=.0025,p=HVILE):
    t=time.time();V,G=figur(ekstra=FORM);R=Rigg(V,G);A=still(R,V,p);y0=A[:13380,1].min();A[:,1]-=y0;X=A[:13380];f=vis.tri(G['body']);print('høyde',np.ptp(X[:,1]))
    A,Q=cc(A,np.array(G['body']+G['helper-l-eye']+G['helper-r-eye']));fo=vis.tri(Q)
    lo=np.array([-.36,-.012,-.15]);hi=np.array([.36,1.835,.21]);n=np.round((hi-lo)/h).astype(int);F=avstand(A,fo,lo,n,h,groper=True);print('felt',round(time.time()-t,1))
    yy=(lo[1]+(np.arange(n[1])+.5)*h)[None,:,None];xx=(lo[0]+(np.arange(n[0])+.5)*h)[:,None,None];s=lambda a:gf(F,a*1e-3/h).astype(np.float32)
    hand=((np.abs(xx)>.20)*ss(.99,.94,yy)).astype(np.float32);fot=ss(.14,.09,yy).astype(np.float32);w=np.clip(hand+fot,0,1);kr=(ss(.10,.16,yy)*ss(1.50,1.42,yy)*(1-hand)).astype(np.float32)
    ore=((np.abs(xx)>.066)*ss(1.50,1.54,yy)).astype(np.float32);U=s(3.4);U=U*(1-ore)+s(2.2)*ore;U=U*(1-w)+s(1.5)*w;U=U*(1-kr)+s(9.)*kr
    from skimage.measure import marching_cubes
    v,fc,_,_=marching_cubes(U,0.);v=(v+.5)*h+lo;print('flate',len(v),len(fc),round(time.time()-t,1),'s');return v,fc,A,fo
if __name__=='__main__':
    import sys
    v,f,X,f0=dukke(float(sys.argv[1]) if len(sys.argv)>1 else .0025);np.savez('dukke_ra.npz',v=v,f=f,X=X,f0=f0);c=(.82,.80,.77)
    J=[(a,(0,.92,0),2.0,(420,800),5) for a in(0,40,90,180)]+[(a,(0,1.64,.02),.40,(500,560),5) for a in(0,40,90)]+[(0,(.27,.86,.05),.42,(420,420),5),(90,(.27,.86,.05),.42,(420,420),5),(25,(.1,.06,.05),.42,(600,420),25)]
    r=vis.mange([([(v,f,c)],dict(az=a,maal=m,hoyde=H,st=s,el=e,ao=6)) for a,m,H,s,e in J]);vis.rad(r[:4],'e1.png');vis.rad(r[4:7],'e1h.png');vis.rad(r[7:],'e1f.png')
