"""Buksa som ekte plagg: fire mønsterdeler flates ut til flatt stoff, sys sammen og simuleres på en kropp
som bøyer hofter og knær og reiser seg igjen. Slik får stoffet sine egne folder."""
import numpy as np, numba as nb, os, time
from scipy.interpolate import PchipInterpolator as P, RectBivariateSpline as RBS
from scipy.ndimage import gaussian_filter as gf
import scipy.sparse as sp, scipy.sparse.linalg as sl
Ht=1.030; yc=-0.252; OFF=.036
f=lambda ts,vs:(lambda p:(lambda d:p(np.maximum(np.asarray(d)+OFF,0))))(P(np.array(ts)*1.07,np.array(vs)))
SNITT=os.environ.get('SNITT','chris')
if SNITT=='chris':                   # relaxed fit
    Xo=f([0,.03,.08,.15,.2,.3,.4,.5,.6,.7,.8,1.0],[.163,.168,.176,.186,.189,.187,.183,.178,.174,.172,.170,.168])
    Xi=f([0,.28,.3,.35,.4,.5,.6,.7,1.0],[0,.002,.006,.015,.025,.037,.043,.047,.049])
    Rz=f([.25,.3,.4,.5,.6,.7,.8,1.0],[.122,.117,.102,.090,.082,.078,.077,.076])
    Cz=f([.25,.3,.4,.5,.6,.7,1.0],[-.012,-.012,-.009,-.004,-.003,-.008,-.012])
else:                                # alex: baggy, vide og rette bein
    Xo=f([0,.03,.08,.15,.2,.3,.4,.5,.6,.7,.8,.9,1.0],[.163,.168,.177,.187,.192,.199,.204,.208,.212,.216,.221,.227,.232])
    Xi=f([0,.28,.3,.35,.4,.5,.6,.7,.8,1.0],[0,.001,.003,.009,.016,.028,.038,.046,.053,.060])
    Rz=f([.25,.3,.4,.5,.6,.7,.8,1.0],[.124,.121,.111,.102,.095,.090,.086,.083])
    Cz=f([.25,.3,.4,.5,.6,.7,1.0],[-.012,-.012,-.009,-.004,-.003,-.006,-.009])
Zf=f([0,.08,.15,.3],[.108,.113,.114,.108]); Zb=f([0,.05,.12,.19,.30],[-.112,-.128,-.146,-.152,-.128])
YF,YS,YB=-.016,.010,.018            # overkant av linningen: foran, side, bak
def se(c,n): return np.sign(c)*np.abs(c)**(2/n)
def leg(u,d,front):
    a=u*np.pi; cx=(Xo(d)+Xi(d))/2; rx=(Xo(d)-Xi(d))/2
    return cx-rx*se(np.cos(a),2.15), Cz(d)+(1 if front else -1)*Rz(d)*se(np.sin(a),2.15)
def pel(u,d,front):
    b=u*np.pi/2; return Xo(d)*se(np.sin(b),2.3),(Zf(d) if front else Zb(d))*se(np.cos(b),2.3)
class Net:                           # rutenett: rader ben/overdel, kolonner foran/bak
    def __init__(s,k): s.NL,s.NT,s.NF,s.NB=[int(v*k) for v in (190,68,64,76)]
def panel(N,front):
    n=N.NF if front else N.NB; U=np.linspace(0,1,n); G=np.zeros((N.NL+N.NT,n,3))
    for i,d in enumerate(np.linspace(Ht,-yc,N.NL)):
        x,z=leg(U,d,front); G[i]=np.c_[x,np.full(n,-d),z]
    top=YF if front else YB
    z0=Cz(-yc); a=(Zf(.2) if front else Zb(.2))-z0; b=.075 if front else .11
    q=np.linspace(0,np.pi/2,60); Jy=yc+b*(1-np.cos(q)); Jw=np.sin(q); ys=np.linspace(yc+b,top,60)[1:]; Jy=np.r_[Jy,ys]; Jw=np.r_[Jw,np.ones(59)]
    s=np.r_[0,np.cumsum(np.hypot(np.diff(Jy),np.diff(Jw)*abs(a)))]; sr=np.linspace(0,s[-1],N.NT+1)[1:]; jy=np.interp(sr,s,Jy); jw=np.interp(sr,s,Jw)
    oy=np.linspace(yc,YS,N.NT+1)[1:]; sm=(1-U)**2*(1+2*U); xl,zl=leg(U,np.full(n,-yc),front)
    for k in range(N.NT):
        y=oy[k]+(jy[k]-oy[k])*sm; d=np.maximum(-y,-.036); w=jw[k]
        X=Xo(d)*se(np.sin(U*np.pi/2),2.3); Z=(Zf(d) if front else Zb(d))*se(np.cos(U*np.pi/2),2.3)
        G[N.NL+k]=np.c_[xl*(1-w)+X*w,y,zl*(1-w)+Z*w]
    return G
def build(N):
    F=panel(N,True);B=panel(N,False); e=(F[:,-1]+B[:,-1])/2;F[:,-1]=e;B[:,-1]=e
    e=(F[:N.NL,0]+B[:N.NL,0])/2;F[:N.NL,0]=e;B[:N.NL,0]=e; m=np.array([-1,1,1.]); return [F,B,F*m,B*m]
def weld(Ps,L):
    ids=[];c=0
    for p in Ps: ids.append(np.arange(c,c+p.shape[0]*p.shape[1]).reshape(p.shape[:2])); c+=ids[-1].size
    par=np.arange(c)
    for a,b in((0,1),(2,3)): par[ids[b][:,-1]]=ids[a][:,-1]; par[ids[b][:L,0]]=ids[a][:L,0]
    par[ids[2][L:,0]]=ids[0][L:,0]; par[ids[3][L:,0]]=ids[1][L:,0]; r=ids[0][L-1,0]
    for i in range(1,4): par[ids[i][L-1,0]]=r
    while (par[par]!=par).any(): par=par[par]
    u,inv=np.unique(par,return_inverse=True); return [inv[i] for i in ids],len(u)
# ---- flat ut hver del til flatt stoff (så stiv som mulig)
def flat(p,it=40):
    r,c=p.shape[:2];n=r*c;i=np.arange(n).reshape(r,c);V=p.reshape(-1,3)
    F=np.r_[np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:]],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[1:,1:],i[1:,:-1]],-1).reshape(-1,3)]
    e1=V[F[:,1]]-V[F[:,0]];e2=V[F[:,2]]-V[F[:,0]];l=np.linalg.norm(e1,axis=1);x=e1/l[:,None];m=np.cross(e1,e2);A=np.linalg.norm(m,axis=1);y=np.cross(m/A[:,None],x)
    Q=np.zeros((len(F),3,2));Q[:,1,0]=l;Q[:,2,0]=(e2*x).sum(1);Q[:,2,1]=(e2*y).sum(1)
    ed=[(0,1,2),(1,2,0),(2,0,1)];co=[]
    for a,b,o in ed: s,t=Q[:,a]-Q[:,o],Q[:,b]-Q[:,o];co.append(np.clip((s*t).sum(1)/np.abs(s[:,0]*t[:,1]-s[:,1]*t[:,0]),-2,8))
    L=sp.lil_matrix((n,n)).tocsr()
    for (a,b,o),w in zip(ed,co):
        I,J=F[:,a],F[:,b];L=L+sp.csr_matrix((np.r_[w,w,-w,-w],(np.r_[I,J,I,J],np.r_[I,J,J,I])),shape=(n,n))
    L=L+sp.csr_matrix(([1.],([0],[0])),shape=(n,n));lu=sl.splu(L.tocsc())
    du=np.linalg.norm(np.diff(p,axis=1),axis=-1);U=np.c_[np.zeros(r),np.cumsum(du,1)];U-=U[:,c//2:c//2+1];dv=np.linalg.norm(np.diff(p,axis=0),axis=-1).mean(1);T=np.repeat(np.r_[0,np.cumsum(dv)][:,None],c,1)
    uv=np.stack([U,T],-1).reshape(-1,2);fl=1.
    q=uv[F];d=(q[:,1,0]-q[:,0,0])*(q[:,2,1]-q[:,0,1])-(q[:,1,1]-q[:,0,1])*(q[:,2,0]-q[:,0,0])
    if d.sum()<0: fl=-1.;uv[:,0]*=-1
    for _ in range(it):
        S=0
        for (a,b,o),w in zip(ed,co): S=S+w[:,None,None]*((uv[F[:,a]]-uv[F[:,b]])[:,:,None]*(Q[:,a]-Q[:,b])[:,None,:])
        an=np.arctan2(S[:,1,0]-S[:,0,1],S[:,0,0]+S[:,1,1]);cs,sn=np.cos(an),np.sin(an);b_=np.zeros((n,2))
        for (a,b,o),w in zip(ed,co):
            g=Q[:,a]-Q[:,b];h=w[:,None]*np.stack([cs*g[:,0]-sn*g[:,1],sn*g[:,0]+cs*g[:,1]],1)
            for k in range(2): b_[:,k]+=np.bincount(F[:,a],h[:,k],n)-np.bincount(F[:,b],h[:,k],n)
        b_[0]+=uv[0];uv=lu.solve(b_)
    uv[:,0]*=fl;uv=uv.reshape(r,c,2)
    # trådretning: midt på leggen skal stå loddrett
    t=uv[int(r*.42),c//2]-uv[int(r*.04),c//2];a=np.arctan2(t[0],t[1]);R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]);uv=uv@R.T
    return uv-uv.min((0,1))
# ---- kropp: rundt hoftestykke, lår og legger med ledd
@nb.njit(fastmath=True,inline='always')
def ell(x,y,z,cx,cy,cz,a,b,c,m):
    k=np.sqrt(((x-cx)/a)**2+((y-cy)/b)**2+((z-cz)/c)**2);return (k-1)*m
@nb.njit(fastmath=True,inline='always')
def smin(a,b,k):
    h=.5+.5*(b-a)/k;h=0. if h<0 else (1. if h>1 else h);return b+(a-b)*h-k*h*(1-h)
@nb.njit(fastmath=True,inline='always')
def cone(x,y,z,A,B,r1,r2,ks):
    bx=B[0]-A[0];by=B[1]-A[1];bz=B[2]-A[2];h=((x-A[0])*bx+(y-A[1])*by+(z-A[2])*bz)/(bx*bx+by*by+bz*bz);h=0. if h<0 else (1. if h>1 else h)
    return np.sqrt((x-A[0]-h*bx)**2+ks*ks*((y-A[1]-h*by)**2+(z-A[2]-h*bz)**2))-(r1+(r2-r1)*h),h   # ks<1: dypere enn bred
@nb.njit(fastmath=True)
def sdf(x,y,z,J):                    # J[side]: hofte, kne, ankel
    s=0 if x>=0 else 1
    d=ell(x,y,z,0.,.010,-.002,.152,.19,.096,.096); d=smin(d,ell(x,y,z,0.,-.085,-.006,.166,.130,.101,.101),.06)
    ax=abs(x); d=smin(d,ell(ax,y,z,.070,-.145,-.052,.078,.088,.081,.078),.09)
    t,h=cone(x,y,z,J[s,0],J[s,1],.081,.0615,.80); e,g=cone(x,y,z,J[s,1],J[s,2],.0520,.0510,.64)
    k=np.sqrt((x-J[s,1,0])**2+.64*((y-J[s,1,1])**2+(z-J[s,1,2])**2))-.0615
    part=0 if d<t and d<e else (1 if t<e else 2)
    d=smin(d,t,.05); d=smin(d,smin(e,k,.03),.03); return d,part,h,g
def pose(th,kn,out=0.):
    J=np.zeros((2,3,3))
    for s,m in((0,1),(1,-1)):
        a=np.radians(th[s]);b=np.radians(th[s]-kn[s]);H=np.array([m*.092,-.225,-.006]);K=H+.345*np.array([m*.035,-np.cos(a),np.sin(a)+.03]);A=K+.50*np.array([m*.006,-np.cos(b),np.sin(b)-.03])
        J[s]=H,K,A
    return J
@nb.njit(fastmath=True,parallel=True)
def steg(x,v,w,ch,chp,R,cc,ccp,Lij,Lr,La,Lp,Bij,Bc,Ba,Bp,J0,J1,dt,g,damp,xs,mu,lim,TH):
    n=len(x);prev=x.copy();dt2=dt*dt
    for i in nb.prange(n):
        if w[i]>0:
            v[i,1]-=g*dt
            for k in range(3): v[i,k]*=damp;x[i,k]+=v[i,k]*dt
    # loddrette tråder løses eksakt (stoffet strekker seg ikke av egen vekt)
    for c in range(len(ccp)-1):
        for q in nb.prange(ccp[c],ccp[c+1]):
            a=cc[q];s=chp[a];e=chp[a+1];m=e-s-1
            D=np.empty((m,3));lam=np.empty(m);up=np.empty(m)
            for k in range(m):
                i=ch[s+k];j=ch[s+k+1];dx=x[j,0]-x[i,0];dy=x[j,1]-x[i,1];dz=x[j,2]-x[i,2];l=np.sqrt(dx*dx+dy*dy+dz*dz)+1e-12
                D[k,0]=dx/l;D[k,1]=dy/l;D[k,2]=dz/l;b=-(l-R[s+k]);A=w[i]+w[j]+1.
                if k>0:
                    o=-w[i]*(D[k,0]*D[k-1,0]+D[k,1]*D[k-1,1]+D[k,2]*D[k-1,2]);z=A-o*up[k-1]
                    lam[k]=(b-o*lam[k-1])/z
                else: z=A;lam[k]=b/z
                if k<m-1:
                    i2=ch[s+k+2];d0=x[i2,0]-x[j,0];d1=x[i2,1]-x[j,1];d2=x[i2,2]-x[j,2];l2=np.sqrt(d0*d0+d1*d1+d2*d2)+1e-12
                    up[k]=-w[j]*(D[k,0]*d0+D[k,1]*d1+D[k,2]*d2)/l2/z
            for k in range(m-2,-1,-1): lam[k]-=up[k]*lam[k+1]
            for k in range(m):
                i=ch[s+k];j=ch[s+k+1]
                for r in range(3): x[i,r]-=w[i]*lam[k]*D[k,r];x[j,r]+=w[j]*lam[k]*D[k,r]
    for c in range(len(Lp)-1):
        for q in nb.prange(Lp[c],Lp[c+1]):
            i=Lij[q,0];j=Lij[q,1];ws=w[i]+w[j]
            if ws==0: continue
            a=x[i,0]-x[j,0];b=x[i,1]-x[j,1];e=x[i,2]-x[j,2];l=np.sqrt(a*a+b*b+e*e)+1e-12;s=-(l-Lr[q])/(ws+La[q]/dt2)/l
            x[i,0]+=a*s*w[i];x[i,1]+=b*s*w[i];x[i,2]+=e*s*w[i];x[j,0]-=a*s*w[j];x[j,1]-=b*s*w[j];x[j,2]-=e*s*w[j]
    for c in range(len(Bp)-1):
        for q in nb.prange(Bp[c],Bp[c+1]):
            a=Bij[q,0];b=Bij[q,1];e=Bij[q,2];d=Bij[q,3];h=Bij[q,4]
            ux=x[e,0]-x[a,0];uy=x[e,1]-x[a,1];uz=x[e,2]-x[a,2];vx=x[h,0]-x[d,0];vy=x[h,1]-x[d,1];vz=x[h,2]-x[d,2]
            nx=uy*vz-uz*vy;ny=uz*vx-ux*vz;nz=ux*vy-uy*vx;l=np.sqrt(nx*nx+ny*ny+nz*nz)+1e-15;nx/=l;ny/=l;nz/=l
            C=(x[a,0]+x[e,0]-2*x[b,0])*nx+(x[a,1]+x[e,1]-2*x[b,1])*ny+(x[a,2]+x[e,2]-2*x[b,2])*nz-Bc[q]
            s=-C/(w[a]+4*w[b]+w[e]+Ba[q]/dt2)
            x[a,0]+=w[a]*s*nx;x[a,1]+=w[a]*s*ny;x[a,2]+=w[a]*s*nz;x[e,0]+=w[e]*s*nx;x[e,1]+=w[e]*s*ny;x[e,2]+=w[e]*s*nz
            x[b,0]-=2*w[b]*s*nx;x[b,1]-=2*w[b]*s*ny;x[b,2]-=2*w[b]*s*nz
    for i in nb.prange(n):
        if w[i]==0:
            for k in range(3): v[i,k]=0
            continue
        if xs[i]!=0 and x[i,0]*xs[i]<.0012: x[i,0]=.0012*xs[i]
        d,p,h,q=sdf(x[i,0],x[i,1],x[i,2],J1)
        if d<TH:
            e=5e-4;gx=sdf(x[i,0]+e,x[i,1],x[i,2],J1)[0]-d;gy=sdf(x[i,0],x[i,1]+e,x[i,2],J1)[0]-d;gz=sdf(x[i,0],x[i,1],x[i,2]+e,J1)[0]-d
            l=np.sqrt(gx*gx+gy*gy+gz*gz)+1e-12;gx/=l;gy/=l;gz/=l;k=min(TH-d,.004)
            x[i,0]+=gx*k;x[i,1]+=gy*k;x[i,2]+=gz*k
            s=0 if x[i,0]>=0 else 1;m0=0.;m1=0.;m2=0.
            if p==1: m0=h*(J1[s,1,0]-J0[s,1,0]);m1=h*(J1[s,1,1]-J0[s,1,1]);m2=h*(J1[s,1,2]-J0[s,1,2])
            if p==2:
                m0=(1-q)*(J1[s,1,0]-J0[s,1,0])+q*(J1[s,2,0]-J0[s,2,0]);m1=(1-q)*(J1[s,1,1]-J0[s,1,1])+q*(J1[s,2,1]-J0[s,2,1]);m2=(1-q)*(J1[s,1,2]-J0[s,1,2])+q*(J1[s,2,2]-J0[s,2,2])
            a=x[i,0]-prev[i,0]-m0;b=x[i,1]-prev[i,1]-m1;c_=x[i,2]-prev[i,2]-m2;dn=a*gx+b*gy+c_*gz
            x[i,0]-=(a-dn*gx)*mu;x[i,1]-=(b-dn*gy)*mu;x[i,2]-=(c_-dn*gz)*mu
        for k in range(3): v[i,k]=min(max((x[i,k]-prev[i,k])/dt,-lim),lim)
@nb.njit(fastmath=True,parallel=True)
def plast(x,Bij,Bc,yl,rate,cap):
    for q in nb.prange(len(Bij)):
        a,b,e,d,h=Bij[q]
        n=np.cross(x[e]-x[a],x[h]-x[d]);n/=np.sqrt((n*n).sum())+1e-15;C=((x[a]+x[e]-2*x[b])*n).sum();s=C-Bc[q]
        if s>yl: Bc[q]+=(s-yl)*rate
        elif s<-yl: Bc[q]+=(s+yl)*rate
        Bc[q]=min(max(Bc[q],-cap),cap)
@nb.njit
def fargelegg(I,n,k):                # grupper av betingelser som ikke deler hjørner
    col=np.zeros(len(I),np.int64);bruk=np.zeros(n,np.int64)
    for q in range(len(I)):
        m=0
        for r in range(k): m|=bruk[I[q,r]]
        c=0
        while (m>>c)&1: c+=1
        col[q]=c
        for r in range(k): bruk[I[q,r]]|=(1<<c)
    return col
def grupper(I,n,k):
    c=fargelegg(I,n,k);o=np.argsort(c,kind='stable');return o,np.r_[0,np.cumsum(np.bincount(c))]
class Sim:
    def __init__(s,N,seed=5,x0=None,flex=1.):
        s.N=N;rng=np.random.default_rng(seed);s.Ps=build(N);ids,n=weld(s.Ps,N.NL);s.ids=ids;s.n=n;X=np.zeros((n,3))
        for p,i in zip(s.Ps,ids): X[i]=p
        F=flat(s.Ps[0]);B=flat(s.Ps[1]);s.UV=[F,B,F*[-1,1],B*[-1,1]]
        for u in s.UV: u-=u.min((0,1))
        NL=N.NL;L=[];A=[];T=[];Ty=[];ch=[];Rr=[];seen=set();rho=.42;mass=np.zeros(n)
        hs=[];Bi=[];Bk=[]
        for pi,(uv,i) in enumerate(zip(s.UV,ids)):
            front=pi%2==0;r,c=i.shape;y=s.Ps[pi][...,1];d=-y;ln=lambda a,b:np.linalg.norm(a-b,axis=-1)
            nz=gf(rng.standard_normal((r,c)),(9*N.NL/190,5*N.NL/190));nz/=nz.std();nz2=gf(rng.standard_normal((r,c)),(6*N.NL/190,14*N.NL/190));nz2/=nz2.std()
            G=lambda c0,w:np.exp(-((d-c0)/w)**2);e=np.minimum(np.arange(c),np.arange(c)[::-1])[None]*np.ones((r,1))*ln(uv[:,1:2],uv[:,:1]).mean()
            frei=np.clip((d-.05)/.06,0,1)
            # litt ekstra lengde i stoffet mellom sømmene, sømtråden trekker sammen; fald og linning krymper
            krymp=-.016*np.exp(-(e/.006)**2)*frei*np.clip((Ht-d-.05)/.10,.0,1)
            gv=1+frei*(.006*nz2*.6+.010*G(.60,.10)*(1. if front else 2.1)+.010*G(.34,.07)*(1.6 if not front else .6))+krymp
            gh=1+frei*(.006*nz+.006)-.020*np.exp(-((Ht-d)/.010)**2)
            # bærestykket og linningen er formsydd: der brukes lengdene fra kroppsformen, ikke fra flatt stoff
            p=s.Ps[pi];fs=1/(1+np.exp(-(y-(-.05 if front else -.115))/.012));l3=ln(p[:,1:],p[:,:-1])
            v3=ln(p[1:],p[:-1]);V=(ln(uv[1:],uv[:-1])*(1-fs[1:])+v3*fs[1:])*(gv[1:]+gv[:-1])/2;H=(ln(uv[:,1:],uv[:,:-1])*(1-fs[:,1:])+l3*fs[:,1:])*(gh[:,1:]+gh[:,:-1])/2
            ar=.5*(ln(uv[1:,1:],uv[:-1,1:])*ln(uv[1:,1:],uv[1:,:-1])+ln(uv[1:,:-1],uv[:-1,:-1])*ln(uv[:-1,1:],uv[:-1,:-1]))*rho/4
            for a in(i[1:,1:],i[1:,:-1],i[:-1,1:],i[:-1,:-1]): np.add.at(mass,a,ar)
            for j in range(c):
                k0=0;kj=i[:,j];rj=V[:,j]
                run=[kj[0]];rr=[]
                for q in range(r-1):
                    a,b=kj[q],kj[q+1];key=(min(a,b),max(a,b))
                    if key in seen:
                        if len(run)>1: ch.append((run,rr))
                        run=[b];rr=[];continue
                    seen.add(key);run.append(b);rr.append(rj[q])
                if len(run)>1: ch.append((run,rr))
            L.append(np.c_[i[:,:-1].ravel(),i[:,1:].ravel()]);A.append(H.ravel());T.append(np.full(H.size,1e-4))
            for a,b,ua,ub in((i[:-1,:-1],i[1:,1:],uv[:-1,:-1],uv[1:,1:]),(i[:-1,1:],i[1:,:-1],uv[:-1,1:],uv[1:,:-1])):
                L.append(np.c_[a.ravel(),b.ravel()]);A.append((ln(ua,ub)*(gv[:-1,:-1]+gh[:-1,:-1])/2).ravel());T.append(np.full(a.size,1.2e-2))
            s1=np.clip(1+3*np.exp(-(e/.006)**2)+3*np.exp(-((Ht-d)/.010)**2),1,5)
            # flere lag stoff er stivere: gylf, lommer, bærestykke
            xx=np.abs(s.Ps[pi][...,0]);kl=lambda v,a_,b_,m=.008:1/(1+np.exp((a_-v)/m*2))/(1+np.exp((v-b_)/m*2))
            s1=s1*(1+(9*kl(xx,-1,.044)*kl(y,-.205,1)+2.5*kl(y,-.17,1) if front else 5*kl(xx,.030,.178)*kl(y,-.262,-.085)+2*kl(y,-.09,1)))
            hv=np.zeros((r,c));hv[1:-1]=(V[1:]+V[:-1])/2;hh=np.zeros((r,c));hh[:,1:-1]=(H[:,1:]+H[:,:-1])/2
            Bi.append(np.stack([i[:-2,1:-1],i[1:-1,1:-1],i[2:,1:-1],i[1:-1,:-2],i[1:-1,2:]],-1).reshape(-1,5));Bk.append((hv[1:-1,1:-1]**2/s1[1:-1,1:-1]).ravel())
            Bi.append(np.stack([i[1:-1,:-2],i[1:-1,1:-1],i[1:-1,2:],i[2:,1:-1],i[:-2,1:-1]],-1).reshape(-1,5));Bk.append((hh[1:-1,1:-1]**2/s1[1:-1,1:-1]).ravel())
        sy=lambda a,b,cs,sl_:(Bi.append(np.stack([a[sl_][1:-1],b[sl_][1:-1],cs[sl_][1:-1],b[sl_][2:],b[sl_][:-2]],-1)),Bk.append(np.full(len(b[sl_])-2,(.0043*190/N.NL)**2/3)))
        for a,b in((0,1),(2,3)): sy(ids[a][:,-2],ids[a][:,-1],ids[b][:,-2],slice(None));sy(ids[a][:,1],ids[a][:,0],ids[b][:,1],slice(0,NL))
        for a,b in((0,2),(1,3)): sy(ids[a][:,1],ids[a][:,0],ids[b][:,1],slice(NL,None))
        L=np.concatenate(L);A=np.concatenate(A);T=np.concatenate(T);u,q=np.unique(np.sort(L,1),axis=0,return_index=True);L,A,T=L[q],A[q],T[q]
        o=rng.permutation(len(L));L,A,T=L[o],A[o],T[o];o,s.Lp=grupper(L,n,2);s.L,s.Lr,s.La=L[o],A[o],T[o]
        Bi=np.concatenate(Bi);Bk=np.concatenate(Bk);o=rng.permutation(len(Bi));Bi,Bk=Bi[o],Bk[o];o,s.Bp=grupper(Bi,n,5);s.B,s.Bk=Bi[o],Bk[o];s.Bc=np.zeros(len(s.B))
        s.ch=np.concatenate([a for a,_ in ch]);s.R=np.concatenate([np.r_[b,0] for _,b in ch]);s.chp=np.r_[0,np.cumsum([len(a) for a,_ in ch])]
        # tråder som deler hjørner tas etter hverandre
        bruk=[set() for _ in range(6)];cg=[[] for _ in range(6)]
        for k,(a,_) in enumerate(ch):
            for g in range(6):
                if bruk[g].isdisjoint(a): bruk[g].update(a);cg[g].append(k);break
        cg=[g for g in cg if g];s.cc=np.array(sum(cg,[]));s.ccp=np.r_[0,np.cumsum([len(g) for g in cg])]
        s.w=1/mass;
        for i in ids: s.w[i[-int(9*N.NT/68):]]=0
        s.xs=np.zeros(n);[s.xs.__setitem__(ids[k][:NL-1],m) for k,m in((0,1.),(1,1.),(2,-1.),(3,-1.))]
        s.x=X.copy() if x0 is None else x0(s);s.x[s.w==0]=X[s.w==0];s.x+=rng.standard_normal(X.shape)*1.5e-4*(s.w>0)[:,None];s.v=np.zeros_like(X);s.J=pose((0,0),(0,0));s.X0=X
    def kjor(s,T,sub,til=None,B=1.1e-4,g=9.81,damp=.9985,mu=.25,pl=None):
        fr=int(T*60);dt=1/60/sub;J0=s.J;a0=getattr(s,'ang',np.zeros(4));a1=a0 if til is None else np.array(til,float);Ba=s.Bk/B;hh=(.0043*190/s.N.NL)**2
        for k in range(fr):
            for q in range(sub):
                t=(k*sub+q+1)/(fr*sub);e=t*t*(3-2*t);a=a0+(a1-a0)*e;J1=pose(a[:2],a[2:])
                steg(s.x,s.v,s.w,s.ch,s.chp,s.R,s.cc,s.ccp,s.L,s.Lr,s.La,s.Lp,s.B,s.Bc,Ba,s.Bp,J0,J1,dt,g,damp,s.xs,mu,3.,.002);J0=J1
            if pl: plast(s.x,s.B,s.Bc,pl[0]*hh,pl[1],pl[2]*hh)
        s.J=J0;s.ang=a1;return s
    def lagre(s,fn): np.savez(fn,**{f'arr_{k}':s.x[i] for k,i in enumerate(s.ids)},**{f'r{k}':p for k,p in enumerate(s.Ps)},**{f'uv{k}':u for k,u in enumerate(s.UV)},NL=s.N.NL)
if __name__=='__main__':
    nb.set_num_threads(4);t=time.time();k=float(os.environ.get('K','.5'));S=Sim(Net(k));print('bygd',S.n,len(S.L),len(S.B),len(S.Bp),time.time()-t)
    uv=S.UV[0];p=S.Ps[0];print('mønster front',np.ptp(uv,(0,1)),'bak',np.ptp(S.UV[1],(0,1)))
    sub=int(os.environ.get('SUB','14'));pl=(26.,.14,80.)
    S.kjor(.6,sub,damp=.995);print('hvile',time.time()-t,np.abs(S.v).mean());S.lagre('h0.npz')
    if os.environ.get('POSE','1')=='1':
        S.kjor(.9,sub,(42,30,62,48),pl=pl);S.lagre('h1.npz');print('bøyd',time.time()-t,np.abs(S.v).mean())
        S.kjor(.25,sub,pl=pl);S.kjor(1.0,sub,(1,-1,2,0),pl=(30.,.02,60.))
    S.kjor(.8,sub,damp=.995);S.kjor(.4,sub,damp=.97);print('ferdig',time.time()-t,np.abs(S.v).mean());S.lagre(os.environ.get('UT','sim')+'.npz')
    y=S.x[:,1];print('høyde',y.max()-y.min(),'bredde',np.ptp(S.x[:,0]))
