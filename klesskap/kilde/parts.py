from sew import *
import trimesh,struct
at=json.load(open('atlas.json'));BX,BWID,LX,LWID,LLEN=[at[k] for k in('BX','BWID','LX','LWID','LLEN')]
# --- skulpterte folder oppå simuleringen (meter), tegnet i foto-koordinater
rng=np.random.default_rng(11)
def folds():
    D=[]
    for k in range(4):
        q=Q[k];x=q[...,0]*(1 if k%2==0 else -1);y=q[...,1];d=np.zeros(x.shape);sgn=1 if (k in(0,3)) else -1
        def ridge(a,b,amp,w,bend=0):
            nonlocal d
            a=np.array(a,float);b=np.array(b,float);t=b-a;l=np.hypot(*t);t/=l;n=np.array([-t[1],t[0]])
            s=((x-a[0])*t[0]+(y-a[1])*t[1])/l;h=(x-a[0])*n[0]+(y-a[1])*n[1]-bend*4*s*(1-s)
            env=np.clip(s/.25,0,1)*np.clip((1-s)/.45,0,1);env=np.where((s>0)&(s<1),env,0);env=env*env*(3-2*env)
            d+=amp*env*(np.exp(-(h/w)**2)-.22*np.exp(-((h-1.9*w)/w)**2))
        jj=lambda s=.01:rng.normal(0,s,2)
        m=sgn
        if k%2==0:
            for i in range(3): ridge(np.array([.012*m,-.235-.028*i])+jj(.004),np.array([(.10+.02*i)*m,-.215-.055*i])+jj(),rng.uniform(.0022,.0032),.0085+.002*i,-.012)
            ridge((.05*m,-.40),(.10*m,-.62),.0022,.015);ridge((.13*m,-.36),(.10*m,-.56),.0018,.013)
            for i in range(4): yy=-.60-.035*i+rng.normal(0,.008);ridge((.05*m,yy+rng.normal(0,.012)),(.165*m,yy+rng.normal(0,.02)),rng.uniform(.0012,.0022),.009,rng.normal(0,.01))
            for i in range(3): yy=-.945-.026*i;ridge((.045*m,yy+rng.normal(0,.012)),(.17*m,yy+rng.normal(0,.015)),rng.uniform(.0012,.0022),.008,rng.normal(0,.008))
        else:
            for i in range(4): ridge(np.array([(.012+.006*i)*m,-.262-.030*i])+jj(.004),np.array([(.15-.008*i)*m,-.335-.075*i])+jj(.012),rng.uniform(.0030,.0046),.011+.0015*i,.012)
            for i in range(5): yy=-.53-.032*i;ridge((.045*m,yy+rng.normal(0,.01)),(.168*m,yy+rng.normal(0,.03)),rng.uniform(.002,.0034),.0095,rng.normal(0,.012))
            for i in range(3): yy=-.93-.03*i;ridge((.045*m,yy),(.17*m,yy+rng.normal(0,.02)),rng.uniform(.0014,.0026),.009,rng.normal(0,.008))
        u=np.linspace(0,1,x.shape[1])[None];e=np.clip(np.minimum(u,1-u)/.10,0,1);e=e*e*(3-2*e)
        nz=gf(rng.standard_normal(x.shape),(9,5));nz/=nz.std();nz2=gf(rng.standard_normal(x.shape),(3,3));nz2/=nz2.std()
        top=np.clip((-.05-y)/.05,0,1)
        D.append(((d+.0009*nz+.00028*nz2)*e*top)[...,None])
    return pack(D)
X=X+N*folds();N=normals(X,Fw)
Pn=[X[i] for i in ids];Nn=[N[i] for i in ids]
meshes=[] # (navn, v,n,uv,f)
def tri(q): return np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
def grid(S,uv,flip=False,close=False):
    r,c=S.shape[:2];i=np.arange(r*c).reshape(r,c);return S.reshape(-1,3),uv.reshape(-1,2),tri(quads(i,flip))
def sm(v,f):
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);N=np.zeros_like(v);[np.add.at(N,f[:,k],n) for k in range(3)];return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
den=dict(v=[],n=[],t=[],f=[]);off_=0
def addd(M,v,n,t,f):
    o=sum(len(a) for a in M['v']);M['v'].append(v);M['n'].append(n);M['t'].append(t);M['f'].append(f+o)
CUT=.018 # panelet slutter skjult under linningen
topY=[]
for k in range(4):
    S,Nk,t=Pn[k],Nn[k],T[k]
    # fold inn falden: rader innvendig + rund bunn
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S[:12],axis=0),axis=-1).mean(1))]
    rows=[];uvr=[];nr=[]
    for s in(.0145,.010,.005,.001):
        P0=np.array([[np.interp(s,arc,S[:12,j,c]) for c in range(3)] for j in range(S.shape[1])]);rows.append(P0-Nk[0]*.0019);uvr.append(t[0]+[0,s]);nr.append(-Nk[0])
    dn=np.array([0,-1,0.]);rows.append(S[0]-Nk[0]*.00095+dn*.0011);uvr.append(t[0]);nr.append(np.tile(dn,(S.shape[1],1)))
    v,uv,f=grid(np.stack(rows+[S[0]]),np.stack(uvr+[t[0]]),FL[k]);addd(den,v,np.concatenate(nr+[Nk[0]*.6+dn*.8]),uv,f)
    v,uv,f=grid(S[:-3],t[:-3],FL[k]);addd(den,v,Nk[:-3].reshape(-1,3),uv,f)
# --- linning: følger øvre kant
def ring():
    seq=[(0,1),(1,-1),(3,1),(2,-1)];cols=[]
    for k,dr in seq: # fra midt foran (+x) rundt ryggen til midt foran (-x)
        c=list(range(Pn[k].shape[1]));cols+= [(k,j) for j in (c if dr==1 else c[::-1])]
    out=[];last=None
    for k,j in cols:
        p=Pn[k][-1,j]
        if last is not None and np.linalg.norm(p-last)<1e-6: continue
        out.append((k,j));last=p
    return out
C=ring()
def down(k,j,s): # punkt s meter ned langs panelet
    c=Pn[k][-30:,j][::-1];a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];n=Nn[k][-30:,j][::-1]
    q=np.array([np.interp(s,a,c[:,i]) for i in range(3)]);m=np.array([np.interp(s,a,n[:,i]) for i in range(3)]);return q,m/np.linalg.norm(m)
Bh=.0355;prof=[(Bh,.0004),(Bh+.0002,.0012)]+[(s,.0017) for s in np.linspace(Bh-.0012,.0016,9)]+[(.0005,.0014),(0,.0006),(-.0002,-.0002),(.0003,-.0012)]+[(s,-.0016) for s in np.linspace(.002,Bh+.001,6)]
cl=np.array([Pn[k][-1,j] for k,j in C]);A=np.r_[0,np.cumsum(np.linalg.norm(np.diff(cl,axis=0),axis=1))];LEN=A[-1];print('linning',LEN)
def smooth(a,s): return gf(a,(s,0),mode='nearest')
rowsB=[]
ov=np.exp(-(A/.022)**2)*.0024   # overlapp foran
for s,o in prof:
    pq=[down(k,j,max(s,0)) for k,j in C];p=np.array([a for a,_ in pq]);n=smooth(np.array([b for _,b in pq]),2);n/=np.linalg.norm(n,axis=1,keepdims=True)
    p=p+n*(o+ov)[:,None];p[:,1]+=max(-s,0);rowsB.append(p)
BND=np.stack(rowsB) # profil x lengde
# forleng fremre ende litt over midten
ext=BND[:,0]+(BND[:,0]-BND[:,1])/np.linalg.norm(BND[:,0]-BND[:,1],axis=1,keepdims=True)*.004
BND=np.concatenate([ext[:,None],BND],1);A2=np.r_[-.004,A]
uvB=np.stack([np.stack([np.full(len(A2),BX+np.clip(Bh-s,0,BWID)),.010+(A2+.004)],-1) for s,_ in prof])
v,uv,f=grid(BND,uvB,False);n=sm(v,f)
if (n.reshape(BND.shape)[6]*np.array([Nn[k][-5,j] for k,j in [C[0]]+C])).sum()<0: f=f[:,::-1];n=-n
addd(den,v,n,uv,f)
for e,rev in((0,0),(-1,1)): # endelokk
    q=BND[:,e];m=len(q);c=q.mean(0);v=np.r_[q,[c]];ff=np.array([[i,(i+1)%m,m] for i in range(m)]);nn=np.cross(v[ff[:,1]]-c,v[ff[:,0]]-c).sum(0);nn/=np.linalg.norm(nn);w=(BND[:,0]-BND[:,1]).mean(0) if e==0 else (BND[:,-1]-BND[:,-2]).mean(0)
    if nn@w<0: ff=ff[:,::-1];nn=-nn
    # rekkefølge skal stemme med normalen
    g=np.cross(v[ff[:,1]]-v[ff[:,0]],v[ff[:,2]]-v[ff[:,0]]).sum(0)
    if g@nn<0: ff=ff[:,::-1]
    addd(den,v,np.tile(nn,(m+1,1)),np.tile([[BX+.018,.012]],(m+1,1))+np.c_[(prof+[(Bh/2,0)])][:,:1]*[[1,0]]*.3,ff)
def surf_at(xc,back): # finn kolonneindeks i ringen for gitt x
    best=min(range(len(C)),key=lambda i:abs(cl[i,0]-xc)+(10 if (cl[i,2]<0)!=back else 0));return best
def frame(i,s):
    k,j=C[i];p,n=down(k,j,s);a=max(i-2,0);b=min(i+2,len(C)-1);t=cl[b]-cl[a];t-=n*(t@n);t/=np.linalg.norm(t);return p,n,t
def loop(i,slant=0):
    L=.056;ss=np.linspace(.0012,L,22);R_=[];U_=[]
    for s in ss:
        p,n,t=frame(i,max(s,0));p=p+[0,max(-s,0),0]+t*slant*(s/L);h=.0022+.0040*np.sin(np.pi*np.clip((s-.002)/(L-.006),0,1))**.8;h=h if s<L-.004 else .0012+.0012
        if s<0: h=.0012
        for o,w in(): pass
        r=[];u=[]
        for wx,hh in((-.0062,-.0008),(-.0066,.0),(-.0060,.0008),(-.0035,.0012),(0,.0013),(.0035,.0012),(.0060,.0008),(.0066,.0),(.0062,-.0008)):
            r.append(p+t*wx+n*(h+hh));u.append([LX+.0065+wx*.95,.004+(L-s)*(LLEN-.004)/(L+.0015)*.985])
        R_.append(r);U_.append(u)
    S=np.array(R_);v,uv,f=grid(S,np.array(U_));n=sm(v,f);c=np.array([Nn[C[i][0]][-5,C[i][1]]])
    if (n.reshape(S.shape)[10,4]@c[0])<0:f=f[:,::-1];n=-n
    addd(den,v,n,uv,f)
hx=lambda cx:(cx-327)*.000596
loops=[(surf_at(hx(182),0),0.010),(surf_at(hx(464),0),0.006),(surf_at(0,1),0),(surf_at(.128,1),0),(surf_at(-.128,1),0)]
for i,s in loops: loop(i,s if i<len(C)/2 else -s*-1)
# --- metall: dreide profiler
met=dict(v=[],n=[],t=[],f=[]);cop=dict(v=[],n=[],t=[],f=[]);lea=dict(v=[],n=[],t=[],f=[]);lab=dict(v=[],n=[],t=[],f=[])
def lathe(M,p,n,t,prof,seg=36):
    b=np.cross(n,t);th=np.linspace(0,2*np.pi,seg+1);S=np.array([[p+n*h+r*(np.cos(a)*t+np.sin(a)*b) for a in th] for r,h in prof])
    v,uv,f=grid(S,np.zeros(S.shape[:2]+(2,)));N=sm(v,f).reshape(S.shape);m=N[:,0]+N[:,-1];m/=np.linalg.norm(m,axis=1,keepdims=True)+1e-9;N[:,0]=N[:,-1]=m
    if N[len(prof)//2].dot(n).mean()+N[-2].dot(n).mean()<0: f=f[:,::-1];N=-N
    N[-1]=n;a=np.stack(np.meshgrid(th,np.arange(len(prof)),indexing='ij'))
    addd(M,v,N.reshape(-1,3),uv,f)
def onsurf(k,cx,cy):
    x,y=ph(cx,cy);X0=Pn[k].reshape(-1,3);R0=Q[k];ex=np.interp(y,R0[:,-1,1],np.abs(R0[:,-1,0]));x=np.clip(x,-ex*.985,ex*.985)
    r=Q[k].reshape(-1,3);i=np.argmin((r[:,0]-x)**2+(r[:,1]-y)**2+(100 if 0 else 0));n=Nn[k].reshape(-1,3)[i];t=np.cross([0,1,0],n);t/=np.linalg.norm(t);return X0[i],n,t
bi=int(np.argmin(np.abs(A-.0135)));p,n,t=frame(bi,.0175);
btn=[(.0070,-.0004),(.0088,.0004),(.0092,.0016),(.0088,.0025),(.0079,.0029),(.0072,.0027),(.0066,.0022),(.0062,.0022),(.0058,.0027),(.0050,.0031),(.0036,.0033),(.0018,.0034),(.00001,.0034)]
lathe(met,p+n*.0042,n,t,btn,48);lathe(met,p+n*.0010,n,t,[(.003,0),(.003,.004)],16)
riv=[(.0044,-.0002),(.0046,.0005),(.0043,.0010),(.0034,.0012),(.0021,.0011),(.0017,.0013),(.0016,.0021),(.0010,.0026),(.00001,.0027)]
for k,cx,cy,M in((2,150,132,met),(0,491,126,met),(2,30,139,cop),(2,91,146,cop),(2,20,227,met),(0,634,220,met)):
    p,n,t=onsurf(k,cx,cy);lathe(M,p+n*.0004,n,t,riv,24)
# --- lærlapp bak til høyre (sett bakfra) og vevd merke inni
def slab(M,cxr,wid,s0,s1,h,back,th=.0011,nu=14,nv=10,ins=False):
    ic=surf_at(cxr,back);a0=A[ic];S=[];N_=[];U_=[]
    for v_ in np.linspace(0,1,nv):
        r=[];n_=[];uu=[]
        for u_ in np.linspace(0,1,nu):
            a=a0+(u_-.5)*wid;i=int(np.clip(np.searchsorted(A,a),1,len(A)-1));w=(a-A[i-1])/(A[i]-A[i-1]);s=s0+(s1-s0)*v_
            p0,n0,_=frame(i-1,max(s,0));p1,n1,_=frame(i,max(s,0));p=p0*(1-w)+p1*w;n=n0*(1-w)+n1*w;n/=np.linalg.norm(n)
            hh=h if s<Bh else max(h-.0012,.0014)
            r.append(p+n*(hh)+[0,max(-s,0),0]);n_.append(n if not ins else -n);uu.append([u_,1-v_])
        S.append(r);N_.append(n_);U_.append(uu)
    S=np.array(S);N_=np.array(N_);U_=np.array(U_)
    q=np.arange(nu*nv).reshape(nv,nu);f=tri(quads(q,False));v=S.reshape(-1,3);nn=N_.reshape(-1,3)
    g=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    if (g*nn[f[:,0]]).sum()<0: f=f[:,::-1]
    # u skal gå mot høyre for den som ser flaten: høyre = opp x normal
    rt=np.cross([0,1,0],nn[len(nn)//2]);
    if (S[nv//2,-1]-S[nv//2,0])@rt<0: U_[...,0]=1-U_[...,0]
    addd(M,v,nn,U_.reshape(-1,2),f)
    per=np.r_[q[0],q[1:,-1],q[-1,::-1][1:],q[::-1,0][1:]];pv=v[per];pn=nn[per];c=v.mean(0)
    S2=np.stack([pv,pv-pn*th]);i=np.arange(2*len(per)).reshape(2,-1);f=tri(quads(i,False));sn=pv-c;sn-=pn*(sn*pn).sum(1,keepdims=True);sn/=np.linalg.norm(sn,axis=1,keepdims=True)
    g=np.cross(S2.reshape(-1,3)[f[:,1]]-S2.reshape(-1,3)[f[:,0]],S2.reshape(-1,3)[f[:,2]]-S2.reshape(-1,3)[f[:,0]])
    if (g*np.r_[sn,sn][f[:,0]]).sum()<0: f=f[:,::-1]
    addd(M,S2.reshape(-1,3),np.r_[sn,sn],np.tile(U_.reshape(-1,2)[per],(2,1)),f)
slab(lea,-.103,.072,.001,.058,.0034,True)
slab(lab,.0,.062,.004,.030,-.0032,True,ins=True,th=-.0004)
# --- samle og AO
Ms={n:{k:np.concatenate(v) for k,v in M.items()} for n,M in(('denim',den),('metall',met),('kobber',cop),('laer',lea),('merke',lab))}
for n,M in Ms.items(): print(n,len(M['v']),len(M['f']))
allv=np.concatenate([M['v'] for M in Ms.values()]);o=0;af=[]
for M in Ms.values(): af.append(M['f']+o);o+=len(M['v'])
tm=trimesh.Trimesh(allv,np.concatenate(af),process=False)
from trimesh.ray.ray_pyembree import RayMeshIntersector
it=RayMeshIntersector(tm)
nray=72;gold=np.pi*(3-5**.5);i=np.arange(nray)+.5;r=np.sqrt(i/nray);sph=np.c_[r*np.cos(gold*i),r*np.sin(gold*i),np.sqrt(1-i/nray)]
def ao(v,n,dist=.35):
    a=np.where(np.abs(n[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]);t=np.cross(a,n);t/=np.linalg.norm(t,axis=1,keepdims=True);b=np.cross(n,t);out=np.zeros(len(v))
    for s in sph:
        dr=t*s[0]+b*s[1]+n*s[2];loc,ri,_=it.intersects_location(v+n*.0012,dr,multiple_hits=False);d=np.full(len(v),9.);d[ri]=np.linalg.norm(loc-(v+n*.0012)[ri],axis=1);out+=np.clip(d/dist,0,1)**.5
    return out/len(sph)
for n,M in Ms.items():
    M['c']=np.stack([ao(M['v'],M['n']),ao(M['v'],-M['n']) if n=='denim' else np.ones(len(M['v'])),np.ones(len(M['v']))],-1)
np.savez('parts.npz',**{f'{n}_{k}':v for n,M in Ms.items() for k,v in M.items()})
