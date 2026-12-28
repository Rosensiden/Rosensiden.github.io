"""Klesmotor: mønsterdeler trianguleres, sys sammen og faller på en kropp som beveger seg.
Stoffet regnes med små tidssteg (XPBD): tråder som ikke strekker seg, stivhet mot bøying, kropp som avstandsfelt og lag som ikke går gjennom hverandre."""
import numpy as np, numba as nb, time
from scipy.spatial import Delaunay, cKDTree
import scipy.sparse as sp
def jevn(p,n):                           # n segmenter jevnt fordelt langs linja
    p=np.asarray(p,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];x=np.linspace(0,s[-1],n+1);return np.stack([np.interp(x,s,p[:,k]) for k in range(p.shape[1])],-1)
lengde=lambda p:float(np.linalg.norm(np.diff(np.asarray(p,float),axis=0),axis=1).sum())
@nb.njit
def inni(P,Q):
    o=np.zeros(len(P),np.bool_)
    for i in range(len(P)):
        x,y=P[i];c=False;j=len(Q)-1
        for k in range(len(Q)):
            if (Q[k,1]>y)!=(Q[j,1]>y) and x<(Q[j,0]-Q[k,0])*(y-Q[k,1])/(Q[j,1]-Q[k,1])+Q[k,0]: c=not c
            j=k
        o[i]=c
    return o
def triang(kant,h,ekstra=None,luft=.62):
    """nett inne i en lukket kant (punktene på kanten beholdes, i rekkefølge)"""
    lo,hi=kant.min(0),kant.max(0);x=np.arange(lo[0]+h*.3,hi[0],h);y=np.arange(lo[1]+h*.3,hi[1],h*.866);B=np.stack(np.meshgrid(x,y),-1);B[1::2,:,0]+=h/2;B=B.reshape(-1,2)
    if ekstra is not None and len(ekstra): B=B[cKDTree(ekstra).query(B)[0]>h*luft];B=np.r_[ekstra,B]
    B=B[inni(B,kant)];B=B[cKDTree(kant).query(B)[0]>h*luft*.95];P=np.r_[kant,B];F=Delaunay(P).simplices;F=F[inni(P[F].mean(1),kant)]
    a=(P[F[:,1],0]-P[F[:,0],0])*(P[F[:,2],1]-P[F[:,0],1])-(P[F[:,1],1]-P[F[:,0],1])*(P[F[:,2],0]-P[F[:,0],0]);k=np.abs(a)>h*h*1e-3;F,a=F[k],a[k];F[a<0]=F[a<0][:,::-1];return P,F
class Sydd:
    """deler: {navn: dict(kanter=[(navn, linje)...] mot klokka, plass=fn(uv)->xyz, sx=fn(uv), sy=fn(uv), bov=fn(uv), vekt=fn(uv))}
       somer: [((del,kant),(del,kant))]  motsatt retning; luker: [((del,kant),(del,kant),avstand,fra,til)] holdes i en fast avstand (glidelås)"""
    def __init__(s,deler,somer,h,luker=()):
        s.deler,s.somer,s.h=deler,somer,h;L={(d,k):lengde(p) for d,v in deler.items() for k,p in v['kanter']};nn={}
        for a,b in list(somer)+[(a,b) for a,b,*_ in luker]: n=max(2,int(round(max(L[a],L[b])/h)));nn[a]=nn[b]=max(n,nn.get(a,0),nn.get(b,0))
        for k,l in L.items(): nn.setdefault(k,max(1,int(round(l/h))))
        s.nn=nn;s.uv={};s.f={};s.kant={};s.off={};o=0
        for d,v in deler.items():
            P=[];i=0
            for k,p in v['kanter']: q=jevn(p,nn[d,k]);s.kant[d,k]=np.arange(i,i+len(q));P.append(q[:-1]);i+=len(q)-1
            n=i;kk=v['kanter'][-1][0];s.kant[d,kk]=s.kant[d,kk].copy();s.kant[d,kk][-1]=0;uv,f=triang(np.concatenate(P),h,None if 'linje' not in v else np.concatenate([jevn(l,max(1,int(round(lengde(l)/(h*.8))))) for l in v['linje']]));s.uv[d]=uv;s.f[d]=f;s.off[d]=o;o+=len(uv)
        s.N=o;s.navn=list(deler);s.F=np.concatenate([s.f[d]+s.off[d] for d in s.navn]);s.UV=np.concatenate([s.uv[d] for d in s.navn]);s.delnr=np.concatenate([np.full(len(s.uv[d]),i) for i,d in enumerate(s.navn)])
        g=lambda n,st:np.concatenate([np.broadcast_to(np.asarray(deler[d].get(n,lambda u:np.full(len(u),st))(s.uv[d]),float),len(s.uv[d])) for d in s.navn])
        s.sx,s.sy,s.bov,s.rho=g('sx',1.),g('sy',1.),g('bov',1.),g('vekt',1.)
        s.par=[];
        for a,b in somer: i=s.kant[a]+s.off[a[0]];j=(s.kant[b]+s.off[b[0]])[::-1];s.par.append(np.c_[i,j])
        s.par=np.concatenate(s.par) if s.par else np.zeros((0,2),int)
        s.luke=[]
        for a,b,av,t0,t1 in luker: i=s.kant[a]+s.off[a[0]];j=(s.kant[b]+s.off[b[0]])[::-1];t=np.linspace(0,1,len(i));m=(t>=t0)&(t<=t1);s.luke.append(np.c_[i[m],j[m],np.full(m.sum(),av)])
        s.luke=np.concatenate(s.luke) if s.luke else np.zeros((0,3))
        # sveisede hjørner
        r=np.arange(s.N)
        def finn(a):
            while r[a]!=a: r[a]=r[r[a]];a=r[a]
            return a
        for i,j in s.par:
            a,b=finn(i),finn(j)
            if a!=b: r[max(a,b)]=min(a,b)
        s.rot_=np.array([finn(i) for i in range(s.N)]);u,s.sv=np.unique(s.rot_,return_inverse=True);s.n=len(u)
    def plasser(s): return np.concatenate([s.deler[d]['plass'](s.uv[d]) for d in s.navn])
    def flat3(s):                          # hver trekant i flatt mål, med krymping i ribb
        F=s.F;q=s.UV[F];mx=s.sx[F].mean(1);my=s.sy[F].mean(1);q=q*np.stack([mx,my],-1)[:,None];return q
    def fjaerer(s,sveist):
        """kanter og hengsler. sveist: hjørner som er sydd sammen er ett punkt"""
        F=s.F;ix=s.sv if sveist else np.arange(s.N);G=ix[F];q=s.flat3();E=[];L=[];O=[];C=[]
        for a,b,c in((0,1,2),(1,2,0),(2,0,1)):
            E.append(np.c_[G[:,a],G[:,b]]);O.append(G[:,c]);e=q[:,b]-q[:,a];L.append(np.linalg.norm(e,axis=1));ar=np.abs(e[:,0]*(q[:,c]-q[:,a])[:,1]-e[:,1]*(q[:,c]-q[:,a])[:,0])
            C.append(np.c_[(e*(q[:,c]-q[:,a])).sum(1)/ar,(-e*(q[:,c]-q[:,b])).sum(1)/ar,ar/2])      # cot i a, cot i b, areal
        E,L,O,C=[np.concatenate(v) for v in(E,L,O,C)];sn=E[:,0]>E[:,1];Es=np.sort(E,1);C[sn]=C[sn][:,[1,0,2]];o=np.lexsort((Es[:,1],Es[:,0]));Es,L,O,C=Es[o],L[o],O[o],C[o]
        ny=np.r_[True,(np.diff(Es,axis=0)!=0).any(1)];g=np.cumsum(ny)-1;m=g.max()+1;ant=np.bincount(g);fo=np.nonzero(ny)[0];U=Es[fo];l=np.bincount(g,L)/ant
        t=fo[ant==2];K=np.stack([C[t,1]+C[t+1,1],C[t,0]+C[t+1,0],-C[t,0]-C[t,1],-C[t+1,0]-C[t+1,1]],1);H=np.c_[Es[t],O[t],O[t+1]];A=C[t,2]+C[t+1,2];ok=(H[:,2]!=H[:,3]);return U,l,H[ok],K[ok],A[ok]
    def masse(s,rho,sveist):
        q=s.flat3();a=np.abs((q[:,1,0]-q[:,0,0])*(q[:,2,1]-q[:,0,1])-(q[:,1,1]-q[:,0,1])*(q[:,2,0]-q[:,0,0]))/2*s.rho[s.F].mean(1)*rho/3;m=np.zeros(s.N)
        for k in range(3): np.add.at(m,s.F[:,k],a)
        return np.bincount(s.sv,m) if sveist else m
@nb.njit
def farge(I,n):
    k=I.shape[1];bruk=np.zeros((n,2),np.uint64);col=np.zeros(len(I),np.int64)
    for q in range(len(I)):
        for w in range(2):
            m=np.uint64(0)
            for r in range(k): m|=bruk[I[q,r],w]
            if m!=np.uint64(0xFFFFFFFFFFFFFFFF):
                c=0
                while (m>>np.uint64(c))&np.uint64(1): c+=1
                col[q]=w*64+c
                for r in range(k): bruk[I[q,r],w]|=np.uint64(1)<<np.uint64(c)
                break
    return col
def grupper(I,n): c=farge(I,n);o=np.argsort(c,kind='stable');return o,np.r_[0,np.cumsum(np.bincount(c))]
@nb.njit(fastmath=True,inline='always')
def smp(A,B,s,lx,ly,lz,ih,x,y,z):         # verdi og gradient av feltet (blandet mellom to stillinger)
    fx=(x-lx)*ih-.5;fy=(y-ly)*ih-.5;fz=(z-lz)*ih-.5;n0,n1,n2=A.shape
    if fx<0 or fy<0 or fz<0 or fx>=n0-1 or fy>=n1-1 or fz>=n2-1: return .04,0.,0.,0.
    i=int(fx);j=int(fy);k=int(fz);a=fx-i;b=fy-j;c=fz-k;t=1-s
    c000=t*A[i,j,k]+s*B[i,j,k];c001=t*A[i,j,k+1]+s*B[i,j,k+1];c010=t*A[i,j+1,k]+s*B[i,j+1,k];c011=t*A[i,j+1,k+1]+s*B[i,j+1,k+1]
    c100=t*A[i+1,j,k]+s*B[i+1,j,k];c101=t*A[i+1,j,k+1]+s*B[i+1,j,k+1];c110=t*A[i+1,j+1,k]+s*B[i+1,j+1,k];c111=t*A[i+1,j+1,k+1]+s*B[i+1,j+1,k+1]
    c00=c000*(1-c)+c001*c;c01=c010*(1-c)+c011*c;c10=c100*(1-c)+c101*c;c11=c110*(1-c)+c111*c;c0=c00*(1-b)+c01*b;c1=c10*(1-b)+c11*b
    v=c0*(1-a)+c1*a;gx=(c1-c0)*ih;gy=((c01-c00)*(1-a)+(c11-c10)*a)*ih;gz=(((c001-c000)*(1-b)+(c011-c010)*b)*(1-a)+((c101-c100)*(1-b)+(c111-c110)*b)*a)*ih
    return v,gx,gy,gz
@nb.njit(fastmath=True)
def naboer(x,r,cel,NP,NI,maks):           # par som er nærmere enn r, uten naboer i nettet
    n=len(x);ih=1/cel;lo=np.array([x[:,0].min(),x[:,1].min(),x[:,2].min()]);d=np.array([int((x[:,k].max()-lo[k])*ih)+1 for k in range(3)]);N=d[0]*d[1]*d[2];st=np.zeros(N+1,np.int64);c=np.empty(n,np.int64)
    for i in range(n): c[i]=(int((x[i,0]-lo[0])*ih)*d[1]+int((x[i,1]-lo[1])*ih))*d[2]+int((x[i,2]-lo[2])*ih);st[c[i]+1]+=1
    for k in range(N): st[k+1]+=st[k]
    q=np.empty(n,np.int64);p=st[:-1].copy()
    for i in range(n): q[p[c[i]]]=i;p[c[i]]+=1
    ut=np.empty((maks,2),np.int32);m=0;r2=r*r
    for i in range(n):
        a=int((x[i,0]-lo[0])*ih);b=int((x[i,1]-lo[1])*ih);e=int((x[i,2]-lo[2])*ih)
        for A in range(max(a-1,0),min(a+2,d[0])):
            for B in range(max(b-1,0),min(b+2,d[1])):
                for k in range((A*d[1]+B)*d[2]+max(e-1,0),(A*d[1]+B)*d[2]+min(e+2,d[2])):
                    for t in range(st[k],st[k+1]):
                        j=q[t]
                        if j<=i: continue
                        D=(x[i,0]-x[j,0])**2+(x[i,1]-x[j,1])**2+(x[i,2]-x[j,2])**2
                        if D<r2:
                            nab=False
                            for z in range(NP[i],NP[i+1]):
                                if NI[z]==j: nab=True;break
                            if not nab and m<maks: ut[m,0]=i;ut[m,1]=j;m+=1
    return ut[:m]
@nb.njit(parallel=True,fastmath=True)
def steg(x,v,w,E,L0,aE,Ep,maks,H,K,aH,Hp,C0,P,rp,S,aS,A,B,s0,s1,lx,ly,lz,ih,dt,g,damp,mu,TH,lim,yb,tak=9.):
    n=len(x);i2=1/(dt*dt);pr=x.copy()
    for i in nb.prange(n):
        if w[i]>0:
            v[i,1]-=g*dt
            for k in range(3): v[i,k]*=damp;x[i,k]+=v[i,k]*dt
    for q in range(len(S)):                # søm- og glidelåspar
        i=int(S[q,0]);j=int(S[q,1]);W=w[i]+w[j]
        if W==0: continue
        a=x[i,0]-x[j,0];b=x[i,1]-x[j,1];c=x[i,2]-x[j,2];l=np.sqrt(a*a+b*b+c*c)+1e-12;d=-(l-S[q,2])/(W+aS*i2)/l
        x[i,0]+=a*d*w[i];x[i,1]+=b*d*w[i];x[i,2]+=c*d*w[i];x[j,0]-=a*d*w[j];x[j,1]-=b*d*w[j];x[j,2]-=c*d*w[j]
    for c in range(len(Hp)-1):
        for q in nb.prange(Hp[c],Hp[c+1]):
            i0=H[q,0];i1=H[q,1];i2_=H[q,2];i3=H[q,3];k0=K[q,0];k1=K[q,1];k2=K[q,2];k3=K[q,3];W=w[i0]*k0*k0+w[i1]*k1*k1+w[i2_]*k2*k2+w[i3]*k3*k3+aH[q]*i2
            # hvilekrumning (bretter som har satt seg) ligger langs normalen
            sx=0.;sy=0.;sz=0.
            if C0[q]!=0:
                ax=x[i1,0]-x[i0,0];ay=x[i1,1]-x[i0,1];az=x[i1,2]-x[i0,2];bx=x[i2_,0]-x[i3,0];by=x[i2_,1]-x[i3,1];bz=x[i2_,2]-x[i3,2];sx=ay*bz-az*by;sy=az*bx-ax*bz;sz=ax*by-ay*bx;l=C0[q]/(np.sqrt(sx*sx+sy*sy+sz*sz)+1e-15);sx*=l;sy*=l;sz*=l
            c0=-(k0*x[i0,0]+k1*x[i1,0]+k2*x[i2_,0]+k3*x[i3,0]-sx)/W;c1=-(k0*x[i0,1]+k1*x[i1,1]+k2*x[i2_,1]+k3*x[i3,1]-sy)/W;c2=-(k0*x[i0,2]+k1*x[i1,2]+k2*x[i2_,2]+k3*x[i3,2]-sz)/W
            for i,k in((i0,k0),(i1,k1),(i2_,k2),(i3,k3)): u=w[i]*k;x[i,0]+=u*c0;x[i,1]+=u*c1;x[i,2]+=u*c2
    for c in range(len(Ep)-1):
        for q in nb.prange(Ep[c],Ep[c+1]):
            i=E[q,0];j=E[q,1];W=w[i]+w[j]
            if W==0: continue
            a=x[i,0]-x[j,0];b=x[i,1]-x[j,1];e=x[i,2]-x[j,2];l=np.sqrt(a*a+b*b+e*e)+1e-12;C=l-L0[q];al=aE[q]*i2
            if C>maks*L0[q]: C=C-maks*L0[q]*al/(W+al);al=0.             # stopper mot strekkgrensen
            d=-C/(W+al)/l;x[i,0]+=a*d*w[i];x[i,1]+=b*d*w[i];x[i,2]+=e*d*w[i];x[j,0]-=a*d*w[j];x[j,1]-=b*d*w[j];x[j,2]-=e*d*w[j]
    for q in range(len(P)):                # lag mot lag
        i=P[q,0];j=P[q,1];a=x[i,0]-x[j,0];b=x[i,1]-x[j,1];c=x[i,2]-x[j,2];l2=a*a+b*b+c*c
        if l2<rp*rp and l2>1e-14:
            W=w[i]+w[j]
            if W==0: continue
            l=np.sqrt(l2);d=(rp-l)/W/l*.8;x[i,0]+=a*d*w[i];x[i,1]+=b*d*w[i];x[i,2]+=c*d*w[i];x[j,0]-=a*d*w[j];x[j,1]-=b*d*w[j];x[j,2]-=c*d*w[j]
            # litt friksjon mellom lagene
            ux=(x[i,0]-pr[i,0])-(x[j,0]-pr[j,0]);uy=(x[i,1]-pr[i,1])-(x[j,1]-pr[j,1]);uz=(x[i,2]-pr[i,2])-(x[j,2]-pr[j,2]);nx=a/l;ny=b/l;nz=c/l;un=ux*nx+uy*ny+uz*nz;f=.12/W
            ux-=un*nx;uy-=un*ny;uz-=un*nz;x[i,0]-=ux*f*w[i];x[i,1]-=uy*f*w[i];x[i,2]-=uz*f*w[i];x[j,0]+=ux*f*w[j];x[j,1]+=uy*f*w[j];x[j,2]+=uz*f*w[j]
    for i in nb.prange(n):
        if w[i]==0:
            for k in range(3): v[i,k]=0
            continue
        d,gx,gy,gz=smp(A,B,s1,lx,ly,lz,ih,x[i,0],x[i,1],x[i,2]);th=TH[i]
        if d<th:
            l=np.sqrt(gx*gx+gy*gy+gz*gz)+1e-9;gx/=l;gy/=l;gz/=l;k=min(th-d,.006);x[i,0]+=gx*k;x[i,1]+=gy*k;x[i,2]+=gz*k
            # kroppens fart langs normalen
            d0=smp(A,B,s0,lx,ly,lz,ih,x[i,0],x[i,1],x[i,2])[0];d1=smp(A,B,s1,lx,ly,lz,ih,x[i,0],x[i,1],x[i,2])[0];vn=d0-d1
            a=x[i,0]-pr[i,0]-vn*gx;b=x[i,1]-pr[i,1]-vn*gy;c=x[i,2]-pr[i,2]-vn*gz;dn=a*gx+b*gy+c*gz;m=mu if x[i,1]>yb else mu*.6
            x[i,0]-=(a-dn*gx)*m;x[i,1]-=(b-dn*gy)*m;x[i,2]-=(c-dn*gz)*m
        elif tak<1. and d>tak:             # et annet plagg ligger utenpå og holder stoffet inntil
            l=np.sqrt(gx*gx+gy*gy+gz*gz)+1e-9;k=min(d-tak,.004)*.35/l;x[i,0]-=gx*k;x[i,1]-=gy*k;x[i,2]-=gz*k
        for k in range(3): v[i,k]=min(max((x[i,k]-pr[i,k])/dt,-lim),lim)
@nb.njit(parallel=True,fastmath=True)
def sett_seg(x,H,K,C0,yl,rate,cap):       # bretter som setter seg litt
    for q in nb.prange(len(H)):
        i0,i1,i2,i3=H[q];a=x[i1]-x[i0];b=x[i2]-x[i3];n0=a[1]*b[2]-a[2]*b[1];n1=a[2]*b[0]-a[0]*b[2];n2=a[0]*b[1]-a[1]*b[0];l=np.sqrt(n0*n0+n1*n1+n2*n2)+1e-15;C=0.
        for i,k in((i0,K[q,0]),(i1,K[q,1]),(i2,K[q,2]),(i3,K[q,3])): C+=k*(x[i,0]*n0+x[i,1]*n1+x[i,2]*n2)/l
        s=C-C0[q]
        if s>yl: C0[q]+=(s-yl)*rate
        elif s<-yl: C0[q]+=(s+yl)*rate
        C0[q]=min(max(C0[q],-cap),cap)
class Sim:
    def __init__(s,S,felt,lo,hf,rho=.45,Y=600.,B=4e-5,TH=.004,sveist=False,maks=.06,rp=None,x=None,seed=1,uro=.0):
        s.S=S;s.sveist=sveist;s.A=felt;s.lo=lo;s.ih=1/hf;U,l,H,K,A=S.fjaerer(sveist);s.n=S.n if sveist else S.N;rg=np.random.default_rng(seed)
        f=S.bov if not sveist else np.bincount(S.sv,S.bov)/np.bincount(S.sv);m=S.masse(rho,sveist);s.w=1/m
        if uro: l=l*(1+uro*rg.standard_normal(len(l)).clip(-2,2))
        o=rg.permutation(len(U));U,l=U[o],l[o];o,s.Ep=grupper(U,s.n);s.E,s.L0=U[o].astype(np.int32),l[o];s.aE=np.full(len(o),1/(.866*Y))
        o=rg.permutation(len(H));H,K,A=H[o],K[o],A[o];o,s.Hp=grupper(H,s.n);s.H,s.K=H[o].astype(np.int32),K[o];s.aH=A[o]/(3*B*f[s.H].mean(1));s.C0=np.zeros(len(o))
        s.TH=np.broadcast_to(np.asarray(TH,float),s.n).copy();s.maks=maks;s.x=S.plasser() if x is None else x;s.v=np.zeros_like(s.x);s.rp=rp or S.h*.62;s.P=np.zeros((0,2),np.int32)
        M=sp.csr_matrix((np.ones(2*len(U)),(np.r_[U[:,0],U[:,1]],np.r_[U[:,1],U[:,0]])),shape=(s.n,s.n));M3=(M@M+M+sp.eye(s.n)).tocsr();s.NP,s.NI=M3.indptr.astype(np.int64),M3.indices.astype(np.int64);s.t=0.
        s.sel=True
    def par(s,som=True):
        q=np.zeros((0,3))
        if som and not s.sveist: q=np.c_[s.S.par,np.zeros(len(s.S.par))]
        l=s.S.luke
        if len(l): l=l.copy();l[:,:2]=(s.S.sv[l[:,:2].astype(int)] if s.sveist else l[:,:2]);q=np.r_[q,l]
        return q
    def kjor(s,T,sub=20,til=None,g=9.81,damp=.999,mu=.3,aS=0.,somf=1.,fps=60,lim=3.,hver=6,pl=None,yb=1.30,glid=None,tak=9.):
        """T sekunder; til = hvor langt ut i kroppens bevegelse (0-1) det skal gå"""
        fr=max(1,int(round(T*fps)));dt=1/fps/sub;a=s.t;b=a if til is None else til;n=len(s.A)-1;q=s.par()
        for k in range(fr*sub):
            u0,u1=k/(fr*sub),(k+1)/(fr*sub);e=lambda u:a+(b-a)*(u*u*(3-2*u));p0,p1=e(u0)*n,e(u1)*n;i=min(int(p1),n-1)
            if s.sel and k%hver==0: s.P=naboer(s.x,s.rp*1.35,s.rp*1.36,s.NP,s.NI,60*s.n)
            G=g if not callable(g) else g(u1)
            steg(s.x,s.v,s.w,s.E,s.L0,s.aE,s.Ep,s.maks,s.H,s.K,s.aH,s.Hp,s.C0,s.P if s.sel else s.P[:0],s.rp,q,aS,s.A[i],s.A[i+1],p0-i,p1-i,s.lo[0],s.lo[1],s.lo[2],s.ih,dt,G,damp,mu,s.TH,lim,yb,tak)
            if pl and k%sub==sub-1: sett_seg(s.x,s.H,s.K,s.C0,pl[0],pl[1],pl[2])
        s.t=b;return s
    def sveis(s):                          # gjør sømmene til ett stykke
        S=s.S;k=np.bincount(S.sv);x=np.stack([np.bincount(S.sv,s.x[:,c])/k for c in range(3)],-1);return x
