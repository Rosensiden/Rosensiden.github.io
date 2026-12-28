import numpy as np, numba as nb
from scipy.interpolate import PchipInterpolator as P, RectBivariateSpline as RBS
from scipy.ndimage import gaussian_filter
rng=np.random.default_rng(7)
Ht=1.034; yc=-0.257; OFF=.036           # skritt
f=lambda ts,vs:(lambda p:(lambda d:p(np.maximum(np.asarray(d)+OFF,0))))(P(np.array(ts)*1.07,np.array(vs)))   # t -> verdi, argument = dybde d=-y
Xo=f([0,.03,.08,.15,.2,.3,.4,.5,.6,.7,.8,1.0],[.160,.166,.174,.183,.187,.186,.183,.178,.173,.170,.168,.167])
Xi=f([0,.28,.3,.35,.4,.5,.6,.7,1.0],[0,.002,.006,.015,.025,.037,.042,.045,.048])
Rz=f([.25,.3,.4,.5,.6,.7,.8,1.0],[.122,.117,.102,.088,.080,.077,.076,.074])
Cz=f([.25,.3,.4,.5,.6,.7,1.0],[-.012,-.012,-.009,-.004,-.003,-.008,-.010])
Zf=f([0,.08,.15,.3],[.108,.113,.114,.108]); Zb=f([0,.05,.12,.19,.30],[-.112,-.128,-.146,-.152,-.128])
BC=float(__import__('os').environ.get('BC','4e-5')); NF,NB=45,53; NL,NT=112,57   # kolonner foran/bak, rader ben/overdel
wf=lambda x:0.0             # linning foran y=0, bak +.022
def se(c,n): return np.sign(c)*np.abs(c)**(2/n)
def leg(u,d,front):
    a=u*np.pi; cx=(Xo(d)+Xi(d))/2; rx=(Xo(d)-Xi(d))/2
    return cx-rx*se(np.cos(a),2.15), Cz(d)+(1 if front else -1)*Rz(d)*se(np.sin(a),2.15)
def pel(u,d,front):
    b=u*np.pi/2
    return Xo(d)*se(np.sin(b),2.3),(Zf(d) if front else Zb(d))*se(np.cos(b),2.3)
def panel(front):
    n=NF if front else NB; U=np.linspace(0,1,n); G=np.zeros((NL+NT,n,3))
    dl=np.linspace(Ht,-yc,NL)
    for i,d in enumerate(dl):
        x,z=leg(U,d,front); G[i]=np.c_[x,np.full(n,-d),z]
    top=0. if front else .030
    # J-kurve
    z0=Cz(-yc); a=(Zf(.2) if front else Zb(.2))-z0; b=.075 if front else .11
    q=np.linspace(0,np.pi/2,60); Jy=yc+b*(1-np.cos(q)); Jw=np.sin(q)
    ys=np.linspace(yc+b,top,60)[1:]; Jy=np.r_[Jy,ys]; Jw=np.r_[Jw,np.ones(59)]
    s=np.r_[0,np.cumsum(np.hypot(np.diff(Jy),np.diff(Jw)*abs(a)))]
    sr=np.linspace(0,s[-1],NT+1)[1:]; jy=np.interp(sr,s,Jy); jw=np.interp(sr,s,Jw)
    otop=.014
    oy=np.linspace(yc,otop,NT+1)[1:]
    sm=(1-U)**2*(1+2*U)
    for k in range(NT):
        y=oy[k]+(jy[k]-oy[k])*sm; d=np.maximum(-y,-.03)
        xl,zl=leg(U,np.full(n,-yc),front); w=jw[k]
        # ytterkanten går raskt over til bekkenformen
        W=w+(min(1,(k+1)/14)-w)*0
        xp=np.array([pel(u,dd,front)[0] for u,dd in zip(U,d)]);zp=np.array([pel(u,dd,front)[1] for u,dd in zip(U,d)])
        G[NL+k]=np.c_[xl*(1-W)+xp*W,y,zl*(1-W)+zp*W]
    return G
def build():
    F=panel(True);B=panel(False); e=(F[:,-1]+B[:,-1])/2;F[:,-1]=e;B[:,-1]=e
    e=(F[:NL,0]+B[:NL,0])/2;F[:NL,0]=e;B[:NL,0]=e
    m=np.array([-1,1,1.]); return [F,B,F*m,B*m]
def weld(Ps):
    """felles hjørneindeks for de fire panelene (F,B høyre x>0; F,B x<0)"""
    ids=[];c=0
    for p in Ps: ids.append(np.arange(c,c+p.shape[0]*p.shape[1]).reshape(p.shape[:2])); c+=ids[-1].size
    par=np.arange(c)
    nl=[k for k in range(ids[0].shape[0])]
    L=globals().get('NLc',NL)
    for a,b in((0,1),(2,3)):
        par[ids[b][:,-1]]=ids[a][:,-1]; par[ids[b][:L,0]]=ids[a][:L,0]
    par[ids[2][L:,0]]=ids[0][L:,0]; par[ids[3][L:,0]]=ids[1][L:,0]
    r=ids[0][L-1,0]
    for i in range(1,4): par[ids[i][L-1,0]]=r
    while (par[par]!=par).any(): par=par[par]
    u,inv=np.unique(par,return_inverse=True)
    return [inv[i] for i in ids],len(u)
# ---- kropp som avstandsfelt
def rc(p,a,b,r1,r2):
    a=np.array(a);b=np.array(b);ba=b-a;h=np.clip(((p-a)@ba)/(ba@ba),0,1)
    return np.linalg.norm(p-a-h[...,None]*ba,axis=-1)-(r1+(r2-r1)*h)
def ell(p,c,r):
    q=(p-np.array(c))/np.array(r);k=np.linalg.norm(q,axis=-1);return (k-1)*min(r)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
lo=np.array([-.26,-1.16,-.24]);dx=.006;shp=(88,204,82)
def body():
    g=np.stack(np.meshgrid(*[lo[i]+dx*np.arange(shp[i]) for i in range(3)],indexing='ij'),-1)
    q=g.copy();q[...,1]-=.046;q[...,0]=np.abs(q[...,0])
    d=ell(q,(0,-.03,-.002),(.152,.17,.094)); d=smin(d,ell(q,(0,-.17,-.012),(.174,.13,.103)),.05)
    d=smin(d,ell(q,(.072,-.205,-.062),(.078,.085,.078)),.03)
    d=smin(d,rc(q,(.093,-.30,-.008),(.103,-.60,.004),.080,.056),.03)
    d=smin(d,ell(q,(.103,-.595,.018),(.05,.065,.05)),.03)
    d=smin(d,rc(q,(.103,-.60,.002),(.106,-.74,-.014),.054,.056),.03)
    d=smin(d,rc(q,(.106,-.74,-.014),(.106,-1.05,-.01),.054,.040),.03)
    return d.astype(np.float64)
@nb.njit(fastmath=True)
def solve(x,vel,w,I,J,R,C,S,lo,dx,frames,sub,damp,g,xside,seedf):
    dt=1/60/sub;n=len(x);m=len(I);prev=x.copy()
    for fr in range(frames):
        for _ in range(sub):
            for i in range(n):
                if w[i]==0: 
                    prev[i]=x[i];continue
                vel[i,1]-=g*dt
                for k in range(3):
                    vel[i,k]*=damp; prev[i,k]=x[i,k]; x[i,k]+=vel[i,k]*dt
            for c in range(m):
                i=I[c];j=J[c];ws=w[i]+w[j]
                if ws==0: continue
                a=x[i,0]-x[j,0];b=x[i,1]-x[j,1];e=x[i,2]-x[j,2];l=np.sqrt(a*a+b*b+e*e)+1e-12
                s=-(l-R[c])/(ws+C[c]/(dt*dt))/l
                x[i,0]+=a*s*w[i];x[i,1]+=b*s*w[i];x[i,2]+=e*s*w[i]
                x[j,0]-=a*s*w[j];x[j,1]-=b*s*w[j];x[j,2]-=e*s*w[j]
            for i in range(n):
                if w[i]==0: continue
                if xside[i]!=0 and x[i,0]*xside[i]<.0015: x[i,0]=.0015*xside[i]
                p=(x[i]-lo)/dx; a=int(p[0]);b=int(p[1]);c=int(p[2])
                if a<1 or b<1 or c<1 or a>S.shape[0]-3 or b>S.shape[1]-3 or c>S.shape[2]-3: continue
                fx=p[0]-a;fy=p[1]-b;fz=p[2]-c
                def_=0.;gx=0.;gy=0.;gz=0.
                for da in range(2):
                    for db in range(2):
                        for dc in range(2):
                            s=S[a+da,b+db,c+dc]
                            wa=fx if da else 1-fx;wb=fy if db else 1-fy;wc=fz if dc else 1-fz
                            def_+=s*wa*wb*wc
                            gx+=(1 if da else -1)*s*wb*wc;gy+=(1 if db else -1)*s*wa*wc;gz+=(1 if dc else -1)*s*wa*wb
                if def_<.003:
                    l=np.sqrt(gx*gx+gy*gy+gz*gz)+1e-12;k=(.003-def_)/l
                    x[i,0]+=gx*k;x[i,1]+=gy*k;x[i,2]+=gz*k
                    for k2 in range(3): x[i,k2]-=(x[i,k2]-prev[i,k2])*.35  # friksjon
            for i in range(n):
                if w[i]==0: continue
                for k in range(3): vel[i,k]=(x[i,k]-prev[i,k])/dt
def simulate(frames=150,sub=14,grow=1.0):
    Ps=build();ids,n=weld(Ps);X=np.zeros((n,3))
    for p,i in zip(Ps,ids): X[i]=p
    con={}
    def add(a,b,A,Bm,comp,scale=1.,inv=False):
        for i,j,r in zip(A.ravel(),Bm.ravel(),np.broadcast_to(scale,A.shape).ravel()):
            if i==j: continue
            k=(min(i,j),max(i,j))
            l=np.linalg.norm(X[i]-X[j])
            if k not in con: con[k]=(l*r,comp)
    for pi,(p,i) in enumerate(zip(Ps,ids)):
        front=pi%2==0; r,c=i.shape; d=-p[...,1]; u=np.linspace(0,1,c)[None]
        nz=gaussian_filter(rng.standard_normal((r,c)),(5,3));nz/=nz.std()
        nz2=gaussian_filter(rng.standard_normal((r,c)),(3,7));nz2/=nz2.std()
        G=lambda c0,s:np.exp(-((d-c0)/s)**2)
        # lengde: litt ekstra stoff i kne og over oppbrett. bredde: jevnt, litt ekstra i lår
        gv=1+grow*(.012*G(.62,.07)*(1.5 if not front else .6)+.022*G(.97,.07)+.012*G(.36,.06)+.004*nz2)
        gh=1+grow*(.008*G(.40,.10)+.004*nz)
        gv=np.where(d<.04,1,gv);gh=np.where(d<.04,1,gh)
        add(0,0,i[:-1],i[1:],2e-8,gv[:-1]); add(0,0,i[:,:-1],i[:,1:],2e-8,gh[:,:-1])
        s=(gv+gh)/2
        add(0,0,i[:-1,:-1],i[1:,1:],2e-6,s[:-1,:-1]);add(0,0,i[:-1,1:],i[1:,:-1],2e-6,s[:-1,1:])
        sp=lambda k:(lambda e:sum(e[a:len(e)-k+1+a] for a in range(k)))(np.linalg.norm(np.diff(p,axis=0),axis=-1))
        ch=lambda k:np.linalg.norm(p[k:]-p[:-k],axis=-1)
        add(0,0,i[:-2],i[2:],BC,sp(2)/ch(2));add(0,0,i[:,:-2],i[:,2:],BC,1.);add(0,0,i[:-5],i[5:],BC*4,.7+.3*sp(5)/ch(5));add(0,0,i[:,:-5],i[:,5:],BC*4,1.)
    # bøyestivhet over sømmene
    for A,B in((0,1),(2,3)): add(0,0,ids[A][:,-2],ids[B][:,-2],BC);add(0,0,ids[A][:NL,1],ids[B][:NL,1],BC);add(0,0,ids[A][:,-4],ids[B][:,-4],BC*3);add(0,0,ids[A][:NL,3],ids[B][:NL,3],BC*3)
    for A,B in((0,2),(1,3)): add(0,0,ids[A][NL:,1],ids[B][NL:,1],BC)
    K=np.array(list(con.keys()));V=np.array(list(con.values()));o=rng.permutation(len(K));K=K[o];V=V[o]
    w=np.ones(n);
    for i in ids: w[i[-7:]]=0                # linningen holdes
    xs=np.zeros(n)
    xs[ids[0][:NL-1]]=1;xs[ids[1][:NL-1]]=1;xs[ids[2][:NL-1]]=-1;xs[ids[3][:NL-1]]=-1
    S=body();vel=np.zeros((n,3));x=X.copy();x+=rng.standard_normal(x.shape)*2e-4*w[:,None]
    solve(x,vel,w,K[:,0],K[:,1],V[:,0],V[:,1],S,lo,dx,frames,sub,.997,2.6,xs,0)
    solve(x,vel,w,K[:,0],K[:,1],V[:,0],V[:,1],S,lo,dx,30,sub,.95,2.6,xs,0)
    print('fart',np.abs(vel).mean(),'flytt',np.abs(x-X).max(0))
    return [x[i] for i in ids],Ps
if __name__=='__main__':
    import time;t=time.time();G,R=simulate();print(time.time()-t)
    np.savez(__import__('os').environ.get('UT','sim')+'.npz',*G,**{'r%d'%i:r for i,r in enumerate(R)})
