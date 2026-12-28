"""Setter sammen modellen: tett nett langs sømmene med ekte høyde, linning, hemper, metall, lapp, sting som egne bånd, og skygge i hver krok."""
from sew import *
import trimesh, time, sys
from scipy.spatial import Delaunay
from scipy.interpolate import LinearNDInterpolator as LI
import numba as nb
@nb.njit(parallel=True)
def inni_(P,Q):
    o=np.zeros(len(P),np.bool_)
    for i in nb.prange(len(P)):
        x,y=P[i];c=False;j=len(Q)-1
        for k in range(len(Q)):
            if (Q[k,1]>y)!=(Q[j,1]>y) and x<(Q[j,0]-Q[k,0])*(y-Q[k,1])/(Q[j,1]-Q[k,1])+Q[k,0]: c=not c
            j=k
        o[i]=c
    return o
class MP:
    def __init__(s,q): s.q=np.ascontiguousarray(q)
    def contains_points(s,p): return inni_(np.ascontiguousarray(p),s.q)
from trimesh.ray.ray_pyembree import RayMeshIntersector as RMI
t0=time.time();HM=np.load('H.npy');rng=np.random.default_rng(4)
def Hv(uv):                               # høyde (m) i atlaspunkt
    x=np.clip(uv[:,0]/AW*HM.shape[1]-.5,0,HM.shape[1]-1.01);y=np.clip((AH-uv[:,1])/AH*HM.shape[0]-.5,0,HM.shape[0]-1.01);i=x.astype(int);j=y.astype(int);f=x-i;g=y-j
    return ((HM[j,i]*(1-f)+HM[j,i+1]*f)*(1-g)+(HM[j+1,i]*(1-f)+HM[j+1,i+1]*f)*g)*1e-3
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
class Flate:                              # glatt flate X(i,j) for ett panel
    def __init__(s,k):
        r,c,_=G[k].shape;s.r,s.c=r,c;I=np.arange(r);J=np.arange(c);s.f=[RBS(I,J,G[k][...,a]) for a in range(3)];s.t=[RBS(I,J,T[k][...,a]) for a in range(2)];s.sgn=1.;m=s.nrm(np.array([r*.3]),np.array([c*.5]))[0];s.sgn=1. if m[2]*(1 if k%2==0 else -1)>0 else -1.
    def X(s,i,j): return np.stack([f.ev(i,j) for f in s.f],-1)
    def nrm(s,i,j): a=np.stack([f.ev(i,j,dx=1) for f in s.f],-1);b=np.stack([f.ev(i,j,dy=1) for f in s.f],-1);return nz(np.cross(a,b))*s.sgn
FL=[Flate(k) for k in range(4)]
kd=np.load('kanter.npz');ke=np.split(kd['p'],np.cumsum(kd['n'])[:-1])
CUT=int(np.argmin(np.abs(np.cumsum(np.r_[0,np.linalg.norm(np.diff(T[0][::-1,20],axis=0),axis=1)])-.022)));r=G[0].shape[0];rc=r-1-CUT
h0=float(__import__('os').environ.get('H0','5.2'))*mm
rows=np.unique(np.r_[np.linspace(0,NL-1,int(.77/.0036)),np.linspace(NL-1,rc,int((rc-NL+1)*.0042/.0034))])
den=dict(v=[],n=[],t=[],f=[]);PV=[]
def addd(M,v,n,t,f): o=sum(len(a) for a in M['v']);M['v'].append(np.asarray(v,float));M['n'].append(np.asarray(n,float));M['t'].append(np.asarray(t,float));M['f'].append(np.asarray(f,int)+o)
pan=[]
for k in range(4):
    S=FL[k];c=S.c;ed=[(rows,np.zeros(len(rows))),(rows,np.full(len(rows),c-1.))];nh=int(np.linalg.norm(np.diff(T[k][0],axis=0),axis=1).sum()/.0032);J=np.linspace(0,c-1,nh)[1:-1];ed+=[(np.zeros(nh-2),J),(np.full(nh-2,float(rc)),J)]
    bi=np.concatenate([a for a,_ in ed]);bj=np.concatenate([b for _,b in ed]);uvb=np.stack([f.ev(bi,bj) for f in S.t],-1)
    pol=np.concatenate([T[k][:rc+1,0],T[k][rc,1:],T[k][:rc,-1][::-1],T[k][0,1:-1][::-1]]);A=MP(pol)
    ln=[]                                  # ekstra rader langs kanter, tettest der stoffet går opp et trinn
    def rader(p,ts,sp):
        for t_,s_ in zip(ts,sp): q=res(p,s_);ln.append(off(q,t_))
    lay=((-3.,-1.1,-.42,.38,1.2,3.2,6.,9.4,12.),(4.,3.,2.2,2.2,3.,3.6,4,4,4.6))
    for p,kk,sd in zip(ke,kd['k'],kd['s']):
        if kk==k: rader(p,[sd*t_ for t_ in lay[0]],lay[1])
    for rr,col in((slice(0,NL),0),(slice(NL-1,rc+1),0),(slice(0,rc+1),-1)):
        p=res(T[k][rr,col],.5);_,inn=innover(k,p,1);rader(p,[inn*t_ for t_ in(.5,1.4,3.4,6.,9.4,12.)],(2.4,3.,3.6,4,4,4.6))
    h=T[k][0];h=h[np.argsort(h[:,0])];rader(h,(.6,2.4,5.,8.,11.2,12.6,14.6,18.),(3.2,3.2,3.4,3.4,3.4,3.4,3.8,4.6))
    L=np.concatenate(ln);x_=np.arange(pol[:,0].min(),pol[:,0].max(),h0);y_=np.arange(pol[:,1].min(),pol[:,1].max(),h0*.866);B=np.stack(np.meshgrid(x_,y_),-1);B[1::2,:,0]+=h0/2;B=B.reshape(-1,2)
    cb=cKDTree(uvb);L=L[A.contains_points(L)];L=L[cb.query(L)[0]>.00042]
    tr=cKDTree(L);keep=np.ones(len(L),bool);                             # tynn ut punkter som ligger oppå hverandre
    for i,j in tr.query_pairs(.00062,output_type='ndarray'):
        if keep[i] and keep[j]: keep[j]=False
    L=L[keep];B=B[A.contains_points(B)];B=B[(cb.query(B)[0]>.0024)&(cKDTree(L).query(B)[0]>.0030)]
    P=np.concatenate([uvb,L,B]);D=Delaunay(P);F=D.simplices;m=P[F].mean(1);F=F[A.contains_points(m)]
    ar=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]) if False else (P[F[:,1],0]-P[F[:,0],0])*(P[F[:,2],1]-P[F[:,0],1])-(P[F[:,1],1]-P[F[:,0],1])*(P[F[:,2],0]-P[F[:,0],0]);F=F[np.abs(ar)>1e-10];ar=ar[np.abs(ar)>1e-10];F[ar<0]=F[ar<0][:,::-1]
    I,Jm=np.meshgrid(np.arange(r),np.arange(c),indexing='ij');ij=LI(T[k].reshape(-1,2),np.stack([I,Jm],-1).reshape(-1,2).astype(float))(P);ij[:len(bi)]=np.c_[bi,bj];bad=np.isnan(ij[:,0]);
    if bad.any(): _,q=cKDTree(T[k].reshape(-1,2)).query(P[bad]);ij[bad]=np.stack([I,Jm],-1).reshape(-1,2)[q]
    X=S.X(*ij.T);N=S.nrm(*ij.T)
    # små vrenger i simuleringen glattes, ellers får enkelte punkter normal feil vei
    E_=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0);deg=np.bincount(E_.ravel(),minlength=len(P))
    def nabo(a): o=np.zeros_like(a);np.add.at(o,E_[:,0],a[E_[:,1]]);np.add.at(o,E_[:,1],a[E_[:,0]]);return o/np.maximum(deg,1)[:,None]
    def nm_(X): g=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]);o=np.zeros_like(X);[np.add.at(o,F[:,q],g) for q in range(3)];o=nz(o);return o if (o*N).sum()>0 else -o
    M_=nm_(X);bad=(M_*N).sum(1)<.93;bad[:len(bi)]=False;b0=bad.sum()
    if b0:
        w=bad.astype(float)[:,None]
        for _ in range(3): w=np.maximum(w,nabo(w)*1.6)
        w=np.clip(w,0,1);w[:len(bi)]=0
        for _ in range(14): X=X+(nabo(X)-X)*w*.6
        M_=nm_(X)
        for _ in range(3): M_=nz(M_+nabo(M_))
        N=nz(N*(1-w)+M_*w);q=(N*M_).sum(1)<.5;N[q]=M_[q]
    print('panel',k,'punkter',len(P),'glattet',b0);pan.append(dict(P=P,F=F,X=X,N=N,H=Hv(P),nb=len(bi),nr=len(rows),ij=ij))
# felles kanter: snitt av normal og høyde, så sømmene er tette
def par(a,ia,b,ib):
    n=nz(a['N'][ia]+b['N'][ib]);a['N'][ia]=n;b['N'][ib]=n;h=(a['H'][ia]+b['H'][ib])/2;a['H'][ia]=h;b['H'][ib]=h;x=(a['X'][ia]+b['X'][ib])/2;a['X'][ia]=x;b['X'][ib]=x
R_=np.arange(len(rows));nr=len(rows);lg=R_[rows<=NL-1];tp=R_[rows>=NL-1]
for a,b in((0,1),(2,3)): par(pan[a],nr+R_,pan[b],nr+R_);par(pan[a],lg,pan[b],lg)
for a,b in((0,2),(1,3)): par(pan[a],tp,pan[b],tp)
def tri(q): return np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
def grid(r,c): i=np.arange(r*c).reshape(r,c);return tri(np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4))
def vend(v,n,f):                          # hele delen vendes samlet, så enkelte trekanter ikke havner på vranga
    g=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);return f if (g*n[f].mean(1)).sum()>=0 else f[:,::-1]
def sm(v,f):
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);N=np.zeros_like(v);[np.add.at(N,f[:,k],n) for k in range(3)];return nz(N)
uvtri=[]                                  # utsiden av alt denim, i atlaset: brukes til å legge tråden oppå stoffet
for p in pan:
    v=p['X']+p['N']*p['H'][:,None];f=vend(v,p['N'],p['F']);addd(den,v,p['N'],p['P'],f);uvtri.append((p['P'],f,v,p['N']))
    k=len(uvtri)-1;S=FL[k];J=np.r_[0,np.linspace(0,S.c-1,90)[1:-1],S.c-1];rw=[];uw=[];nw=[]
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(T[k][:8],axis=0),axis=-1).mean(1))]
    for s_ in(.0125,.008,.004,.0008):
        i=np.full(len(J),np.interp(s_,arc,np.arange(8)));u=np.stack([f_.ev(i,J) for f_ in S.t],-1);n=S.nrm(i,J);rw.append(S.X(i,J)+n*(Hv(u)[:,None]*.6-.0021));uw.append(u);nw.append(-n)
    i=np.zeros(len(J));u=np.stack([f_.ev(i,J) for f_ in S.t],-1);n=S.nrm(i,J);dn=np.array([0,-1.,0]);x=S.X(i,J);h_=Hv(u)[:,None]
    rw.append(x-n*(.0010-h_*.5)+dn*.0012);uw.append(u);nw.append(np.tile(dn,(len(J),1)));rw.append(x+n*h_);uw.append(u);nw.append(nz(n*.6+dn*.8))
    v=np.concatenate(rw);n=np.concatenate(nw);addd(den,v,n,np.concatenate(uw),vend(v,n,grid(6,len(J))))
# ======== linning
print('linning',LEN,'midt bak',AB)
cols=[]
for k,j in C:
    q=G[k][-30:,j][::-1];a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];n=FL[k].nrm(np.arange(r-30,r,dtype=float),np.full(30,float(j)))[::-1];cols.append((a,q,n))
def ned(i,s): a,q,n=cols[i];return np.array([np.interp(s,a,q[:,c]) for c in range(3)]),nz(np.array([np.interp(s,a,n[:,c]) for c in range(3)]))
As=np.unique(np.r_[np.arange(0,LEN,.0032),LEN])                        # tett inndeling rundt livet
def ring(s):
    P_=np.array([ned(i,s)[0] for i in range(len(C))]);N_=np.array([ned(i,s)[1] for i in range(len(C))]);P_=g1(P_[:-1],1.2,axis=0,mode='wrap');N_=g1(N_[:-1],2.5,axis=0,mode='wrap');P_=np.r_[P_,P_[:1]];N_=np.r_[N_,N_[:1]]
    return np.stack([np.interp(As,A_,P_[:,c]) for c in range(3)],-1),nz(np.stack([np.interp(As,A_,N_[:,c]) for c in range(3)],-1))
# profil: (avstand ned fra overkant, ut fra panelet, u i remsa mm fra underkant)
und=.0002;ut=[(Bh-.0002,.0006,1.2),(Bh+.0003,.0014,1.9),(Bh-.0004,.0022,2.6)]+[(x,.0023,2+(Bh-x)/mm) for x in np.linspace(Bh-.0022,.0016,13)]+[(.0005,.0019,40.6),(0,.0010,41.6),(-.0001,.0001,42.4),(.0004,-.0009,43.2)]
inn=[(x,-.0014,41.-x/mm) for x in np.linspace(.0016,Bh-.001,9)]+[(Bh,-.0004,1.6)]
ov=np.exp(-(As/.020)**2)*.0030;                                          # overlapp foran, under knappen
wv=.0009*g1(rng.standard_normal(len(As)),9,mode='nearest')/.17+.0005*g1(rng.standard_normal(len(As)),3.5,mode='nearest')/.28   # linningen er litt bølgete
rowsv=[];rn=[];ru=[]
for q,(s,o,u) in enumerate(ut+inn):
    p,n=ring(max(s,0));uv=np.c_[np.full(len(As),BX+u*mm),.006+As];h=Hv(uv) if q<len(ut) else Hv(uv)*.8*-1;u_=o+wv+h;u_=np.maximum(u_,min(o,.0011)) if q<len(ut) else np.minimum(u_,-.0011);rowsv.append(p+n*(u_+ov)[:,None]+np.array([0,max(-s,0),0]));ru.append(uv);rn.append(n)
BND=np.stack(rowsv);U_=np.stack(ru);RN=np.stack(rn);midt=np.stack([ring(max(s,0))[0]+ring(max(s,0))[1]*((ov+wv)[:,None]+.0004) for s,_,_ in ut+inn])
def ende(d):                              # tykkelsen rundes av mot den brettede kanten, d = avstand fra enden
    x=np.clip(d/.0016,0,1);return np.sqrt(np.maximum(1-(1-x)**2,0))
t0_=nz(BND[:,1]-BND[:,0]);D_=np.array([0,.00012,.0004,.0008,.0013,.0018]);k_=ende(D_)[None,:,None]
fr=(midt[:,:1]+(BND[:,:1]-midt[:,:1])*k_)+t0_[:,None]*(D_-.0004)[None,:,None];uf=np.stack([np.c_[U_[:,0,0],np.full(len(U_),.006+d-.0004)] for d in D_],1)
m1=As>.0022
dk=np.array([.003,.006,.010,.014]);ik=[int(np.argmin(np.abs(As-d))) for d in dk];un=np.stack([midt[:,i_]+(BND[:,i_]-midt[:,i_])*.55-RN[:,i_]*(ov[i_]+.0010) for i_ in ik],1);uu=np.stack([U_[:,-1]+[0,d] for d in dk],1)
BND=np.concatenate([fr,BND[:,m1],un],1);U_=np.concatenate([uf,U_[:,m1],uu],1);RN=np.concatenate([np.repeat(RN[:,:1],len(D_),1),RN[:,m1],np.repeat(RN[:,-1:],len(dk),1)],1)
def lukk(BND,U_,RN,no,smo=1.0):
    r_,c_=BND.shape[:2];v=BND.reshape(-1,3);B0=np.stack([p-0*p for p in BND]);f=grid(r_,c_);n=sm(v,f).reshape(r_,c_,3)
    if (n[no]*RN[no]).sum()<0: n=-n
    n=np.stack([g1(n[...,a],smo,axis=1,mode='nearest') for a in range(3)],-1);n=nz(n).reshape(-1,3);return v,n,U_.reshape(-1,2),vend(v,n,f)
v,n,u,f=lukk(BND,U_,RN,9,1.6);addd(den,v,n,u,f);no=len(ut);c_=BND.shape[1];fo=f[(f//c_).max(1)<no];uvtri.append((u,fo,v,n));band=(v,n,u,f)
def ramme(a,s):                           # punkt, normal og retning på linningen: a m rundt fra midt foran, s ned fra overkant
    i=int(np.clip(np.searchsorted(A_,a),1,len(A_)-1));w=(a-A_[i-1])/(A_[i]-A_[i-1]);p0,n0=ned(i-1,s);p1,n1=ned(i,s);p=p0*(1-w)+p1*w;n=nz(n0*(1-w)+n1*w);t=cl[min(i+2,len(cl)-1)]-cl[max(i-3,0)];t=t-n*(t@n);return p,n,nz(t)
# ======== hemper
def hempe(q,a0,skra=0.):
    L=.0690;x0,y0=LP[q];ss_=np.r_[.0002,.0007,np.linspace(.0015,L-.0014,30),L-.0004,L];R_v=[];R_u=[];R_n=[]
    for s in ss_:
        p,n,t=ramme(a0,max(s,0));p=p+t*skra*(s/L)+[0,max(-s,0)*.8,0];z=np.clip((s-.003)/(L-.010),0,1);b=.0032+.0021*np.sin(np.pi*z)**.8;b=b if s<L-.0072 else .0032-.0006*ss(L-.0072,L-.004,s);b=b*(ss(-.0006,.0030,s)*.30+.70)*(1-.55*ss(L-.0012,L+.0002,s))
        pr=((-.0062,-.0012),(-.00668,-.0004),(-.0063,.0005),(-.0050,.0009),(-.0030,.00085),(0,.0008),(.0030,.00085),(.0050,.0009),(.0063,.0005),(.00668,-.0004),(.0062,-.0012));u=[]
        rr=[];
        for wx,hh in pr: uu=[x0+.002+(L-s)*(LLEN-.004)/(L+.001),y0+LWID/2+wx*1.0];u.append(uu);rr.append(p+t*wx+n*(b+hh))
        h=Hv(np.array(u));rr=np.array(rr)+n*h[:,None]*.8;R_v.append(rr);R_u.append(u);R_n.append(np.tile(n,(len(pr),1)))
    v,n,u,f=lukk(np.array(R_v),np.array(R_u),np.array(R_n),12,.6);addd(den,v,n,u,f);uvtri.append((u,f,v,n))
    # hempa er brettet dobbelt, så den har rette på begge sider; kantene lukkes oppe og nede
    m=len(pr);vi=v-n*.0011;addd(den,vi,-n,u,f[:,::-1])
    for e,d in((slice(0,m),1.),(slice(-m,None),-1.)): w=np.r_[v[e],vi[e]];nn=np.tile([0,d,0],(2*m,1));addd(den,w,nn,np.tile(u[e],(2,1)),vend(w,nn,grid(2,m)))
for q,(a0,sk) in enumerate(HEMPER): hempe(q,a0,sk)
# ======== metall: dreide profiler
met,cop,lea,lab,kna=[dict(v=[],n=[],t=[],f=[]) for _ in range(5)]
def dreie(M,p,n,t,prof,seg=36):
    b=np.cross(n,t);th=np.linspace(0,2*np.pi,seg+1);S=np.array([[p+n*h+r_*(np.cos(a)*t+np.sin(a)*b) for a in th] for r_,h in prof]);f=grid(len(prof),seg+1);v=S.reshape(-1,3);N=sm(v,f).reshape(S.shape);m=nz(N[:,0]+N[:,-1]);N[:,0]=N[:,-1]=m
    c=S.mean((0,1));ut_=nz(S-c)
    if (N[-2]@n).mean()<0: N=-N
    N[-1]=n;R0=max(r_ for r_,_ in prof);uv=np.array([[(.5+.5*r_/R0*np.cos(a),.5+.5*r_/R0*np.sin(a)) for a in th] for r_,_ in prof]);N=N.reshape(-1,3);addd(M,v,N,uv.reshape(-1,2),vend(v,N,f))
btn=[(.0068,-.0006),(.0086,.0),(.0091,.0008),(.0091,.0016),(.0087,.0023),(.0082,.0026),(.0077,.0026),(.0073,.0023),(.0070,.0021),(.0060,.0021),(.0052,.0021),(.0048,.0024),(.0044,.0029),(.0036,.0032),(.0024,.0033),(.0012,.00335),(.00001,.0034)]
p,n,t=ramme(.0176,.0190);n=nz(n+t*.05+np.array([0,.03,0]));dreie(kna,p+n*.0058,n,t,btn,64);dreie(met,p+n*.0020,n,t,[(.0030,0),(.0030,.0050)],20)
riv=[(.0043,-.0003),(.0046,.0002),(.0046,.0007),(.0042,.0010),(.0034,.0011),(.0026,.00095),(.0021,.0009),(.0018,.0012),(.0017,.0019),(.0013,.0024),(.0007,.0026),(.00001,.0026)]
def finn(k,a,b):                          # punkt på stoffet fra (a,b)
    uv=OV[k]([(a,b)])[0];return paa(uv[None])
UV=np.concatenate([a for a,_,_,_ in uvtri]);UF=np.concatenate([f+o for (_,f,_,_),o in zip(uvtri,np.r_[0,np.cumsum([len(a[0]) for a in uvtri])[:-1]])]);UX=np.concatenate([a for _,_,a,_ in uvtri]);UN=np.concatenate([a for _,_,_,a in uvtri])
g=(UV[UF[:,1],0]-UV[UF[:,0],0])*(UV[UF[:,2],1]-UV[UF[:,0],1])-(UV[UF[:,1],1]-UV[UF[:,0],1])*(UV[UF[:,2],0]-UV[UF[:,0],0]);UF2=UF[np.abs(g)>1e-12]
SC=100.;fl=trimesh.Trimesh(np.c_[UV*SC,np.zeros(len(UV))],UF2,process=False);fi=RMI(fl)
def paa(uv):                              # atlaspunkt -> 3D på det ferdige nettet
    uv=np.asarray(uv,float);O=np.c_[uv*SC,np.full(len(uv),1.)];ti=fi.intersects_first(O,np.tile([0,0,-1.],(len(uv),1)));ok=ti>=0;F=UF2[np.maximum(ti,0)];a,b,c=UV[F[:,0]],UV[F[:,1]],UV[F[:,2]];d=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
    l1=((b[:,0]-uv[:,0])*(c[:,1]-uv[:,1])-(b[:,1]-uv[:,1])*(c[:,0]-uv[:,0]))/d;l2=((c[:,0]-uv[:,0])*(a[:,1]-uv[:,1])-(c[:,1]-uv[:,1])*(a[:,0]-uv[:,0]))/d;l3=1-l1-l2
    return UX[F[:,0]]*l1[:,None]+UX[F[:,1]]*l2[:,None]+UX[F[:,2]]*l3[:,None],nz(UN[F[:,0]]*l1[:,None]+UN[F[:,1]]*l2[:,None]+UN[F[:,2]]*l3[:,None]),ok
W=lambda k,b:float(OV[k].bredde(b))
kx=lambda k,navn:[p for p,kk,nn in zip(ke,kd['k'],kd['navn']) if kk==k and nn==navn]
def nagle(M,uv,sc=1.):
    p,n,ok=paa(np.array([uv]));n=n[0];t=nz(np.cross([0,1,0],n));a=rng.uniform(0,6);b=np.cross(n,t);dreie(M,p[0]+n*.0003,n,t*np.cos(a)+b*np.sin(a),[(r_*sc,h) for r_,h in riv],32)
for k in(2,0):
    p=kx(k,'lomme')[0];sd=[s for q,kk,nn,s in zip(ke,kd['k'],kd['navn'],kd['s']) if kk==k and nn=='lomme'][0];q=off(p,sd*6.6);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
    b0=np.array([OV[k]([(0,3)])[0]]);i0=int(np.searchsorted(L,.0125));i1=int(np.searchsorted(L,L[-1]-.0085)) ;nagle(met,q[i0]);nagle(met,q[i1])
top=kx(2,'mynt')[0];sd=[s for q,kk,nn,s in zip(ke,kd['k'],kd['navn'],kd['s']) if nn=='mynt'][0];q=off(top,sd*5.2);nagle(cop,q[-int(5.5/.3)]);nagle(cop,q[int(30/.3)])
# ======== lærlapp bak og vevd merke inni
def lapp(M,a0,wid,s0,s1,h,inni=False,th=.0012,nu=22,nv=16,bul=0.):
    V=[];N_=[];U=[]
    for y in np.linspace(0,1,nv):
        for x in np.linspace(0,1,nu):
            a=a0+(x-.5)*wid;s=s0+(s1-s0)*y;p,n,_=ramme(a,max(s,0));hh=h if s<Bh+.002 else h-.0012*ss(Bh+.002,Bh+.008,s);hh=hh+bul*np.sin(3.1*x+1)*np.sin(4*y+.5);V.append(p+n*hh+[0,max(-s,0),0]);N_.append(n);U.append([x,1-y])
    V=np.array(V);N_=np.array(N_);U=np.array(U);f=grid(nv,nu);nn=sm(V,f);nn=nn if (nn*N_).sum()>0 else -nn;nn=-nn if inni else nn
    S=V.reshape(nv,nu,3);rt=np.cross([0,1,0],nn[len(nn)//2])
    if (S[nv//2,-1]-S[nv//2,0])@rt<0: U[:,0]=1-U[:,0]
    addd(M,V,nn,U,vend(V,nn,f));q=np.arange(nu*nv).reshape(nv,nu);per=np.r_[q[0],q[1:,-1],q[-1,::-1][1:],q[::-1,0][1:]];pv=V[per];pn=nn[per];c=V.mean(0);S2=np.r_[pv,pv-pn*th];sn=pv-c;sn=nz(sn-pn*(sn*pn).sum(1,keepdims=True));sn=np.r_[sn,sn];addd(M,S2,sn,np.tile(U[per],(2,1)),vend(S2,sn,grid(2,len(per))))
lapp(lea,vedx(-.124,True),.064,.0016,.0600,.0040,bul=.0003)
lapp(lab,vedx(0.,True),.050,.0066,.0236,-.0032,inni=True,th=-.0004)
# ======== tråden: smale bånd oppå stoffet
sd_=np.load('sting.npz');SP=np.split(sd_['p'],np.cumsum(sd_['n'])[:-1]);TR=[dict(v=[],n=[],t=[],f=[]) for _ in range(2)];tap=0
for p,w,kind in zip(SP,sd_['w'],sd_['k']):
    p=res(p,1.5 if kind==0 else .8);n2=np.c_[-tang(p)[:,1],tang(p)[:,0]];hw=(w*1.5 if kind==0 else w*.62)*mm;s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]/mm
    a,na,o1=paa(p+n2*hw);b,nb_,o2=paa(p-n2*hw);c,nc,o3=paa(p);ok=o1&o2&o3
    if ok.sum()<3: tap+=1;continue
    # samme høyde på begge sider av tråden, løftet så vidt over stoffet
    lf=.00016 if kind==0 else .0003;a=a+nc*lf;b=b+nc*lf;off0=rng.uniform(0,40)
    v=np.stack([a,b],1).reshape(-1,3);n=np.stack([nc,nc],1).reshape(-1,3);t=np.stack([np.c_[s+off0,np.zeros(len(s))],np.c_[s+off0,np.ones(len(s))]],1).reshape(-1,2);i=np.nonzero(ok[:-1]&ok[1:])[0]
    f=np.concatenate([np.stack([2*i,2*i+1,2*i+3],1),np.stack([2*i,2*i+3,2*i+2],1)]);M=TR[0 if kind==0 else 1];addd(M,v,n,t,vend(v,n,f))
for s_,w_i in((.0034,.00052),(.0262,.00052),(.0345,.00052)):
    pi,ni=ring(s_);pi=np.stack([g1(pi[:,c],2,mode='nearest') for c in range(3)],-1);hi=.0014+.0017;q=(As>.004)&(As<LEN-.004);c=(pi+ni*(wv+ov)[:,None]-ni*hi)[q];nn=-ni[q];dn_=np.array([0,1.,0]);dn_=nz(dn_-nn*(nn@dn_)[:,None])
    v=np.stack([c+dn_*w_i,c-dn_*w_i],1).reshape(-1,3);s=As[q]/mm;t=np.stack([np.c_[s,np.zeros(len(s))],np.c_[s,np.ones(len(s))]],1).reshape(-1,2);i=np.arange(len(c)-1);f=np.concatenate([np.stack([2*i,2*i+1,2*i+3],1),np.stack([2*i,2*i+3,2*i+2],1)]);n=np.stack([nn,nn],1).reshape(-1,3);addd(TR[1],v,n,t,vend(v,n,f))
print('tråder uten feste',tap,'av',len(SP))
Ms={n:{k:np.concatenate(v) for k,v in M.items()} for n,M in(('denim',den),('metall',met),('kobber',cop),('laer',lea),('merke',lab),('knapp',kna),('sting',TR[0]),('trens',TR[1]))}
for n,M in Ms.items(): print(n,len(M['v']),len(M['f']))
# ======== skygge i kroker (stråler ut fra hvert punkt)
occ=[n for n in Ms if n not in('sting','trens')];allv=np.concatenate([Ms[n]['v'] for n in occ]);o=0;af=[]
for n in occ: af.append(Ms[n]['f']+o);o+=len(Ms[n]['v'])
tm=trimesh.Trimesh(allv,np.concatenate(af),process=False)
def ao(a):
    v,n,seed=a;it=ao.it;nr_=64;gold=np.pi*(3-5**.5);i=np.arange(nr_)+.5;r_=np.sqrt(i/nr_);sph=np.c_[r_*np.cos(gold*i),r_*np.sin(gold*i),np.sqrt(1-i/nr_)]
    t=nz(np.cross(np.where(np.abs(n[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]),n));b=np.cross(n,t);out=np.zeros(len(v));ro=np.random.default_rng(seed).uniform(0,6.28,len(v))[:,None];t,b=t*np.cos(ro)+b*np.sin(ro),-t*np.sin(ro)+b*np.cos(ro)
    for s in sph:
        d_=t*s[0]+b*s[1]+n*s[2];O=v+n*.0007;loc,ri,_=it.intersects_location(O,d_,multiple_hits=False);d=np.full(len(v),9.);d[ri]=np.linalg.norm(loc-O[ri],axis=1);out+=np.clip(d/.35,0,1)**.45
    return out/nr_
ao.it=RMI(tm)
import multiprocessing as mp
job=[];ix=[]
for n,M in Ms.items():
    M['c']=np.ones((len(M['v']),2));ch=np.array_split(np.arange(len(M['v'])),max(1,len(M['v'])//9000))
    for q in ch:
        job.append((M['v'][q],M['n'][q],1));ix.append((n,0,q))
        if n=='denim': job.append((M['v'][q],-M['n'][q],2));ix.append((n,1,q))
with mp.get_context('fork').Pool(4) as po:
    for (n,c,q),a in zip(ix,po.map(ao,job,chunksize=1)): Ms[n]['c'][q,c]=a
np.savez('deler.npz',**{f'{n}_{k}':v for n,M in Ms.items() for k,v in M.items()});print('nett',round(time.time()-t0,1),'s')
