"""Mønsteret: atlas i meter, sømlinjer i ekte mål (mm fra midten og ned fra linningen), sømmer som koordinatsystem."""
import numpy as np, cv2, json, shape
from scipy.spatial import cKDTree
from scipy.interpolate import RectBivariateSpline as RBS, CubicSpline
from scipy.ndimage import gaussian_filter as gf, gaussian_filter1d as g1
d=np.load('sim.npz');NL=int(d['NL']);G=[d[f'arr_{i}'] for i in range(4)];R=[d[f'r{i}'] for i in range(4)];U0=[d['uv0'],d['uv1'],d['uv0'],d['uv1']]
# rett under linningen holdes stoffet inntil: simuleringen toner inn over 7 cm, så det ikke blir en kant der
for _k in range(4):
    _t=R[_k][NL-1:][::-1];_L=np.concatenate([np.zeros((1,_t.shape[1])),np.cumsum(np.linalg.norm(np.diff(_t,axis=0),axis=-1),0)])
    _w=np.clip((_L-.036)/.072,0,1)[::-1][...,None];_w=_w*_w*(3-2*_w);G[_k]=G[_k].copy();G[_k][NL-1:]=R[_k][NL-1:]*(1-_w)+G[_k][NL-1:]*_w
# knærne har dyttet litt mye på stoffet: halve utbulingen tas bort, uten at foldene forsvinner
KNE=float(__import__('os').environ.get('KNE','.55'));KF=[]
for _k in range(4):
    _y=R[_k][...,1].mean(1);_f=1-KNE*np.exp(-((_y+.60)/.17)**4);KF.append(_f);G[_k]=R[_k]+(G[_k]-R[_k])*_f[:,None,None]
# foldene gjøres litt dypere enn simuleringen ga: avviket fra den glatte formen forsterkes, men ikke ved sømmene
FOLD=float(__import__('os').environ.get('FOLD','.9'))
for _k in range(4):
    _d=G[_k]-R[_k];_D=_d-np.stack([gf(_d[...,_c],(9,11)) for _c in range(3)],-1);_D=np.stack([gf(_D[...,_c],1.) for _c in range(3)],-1);_n,_m=_d.shape[:2]
    _e=np.minimum(np.arange(_m),np.arange(_m)[::-1])/7.;_f=np.clip(_e,0,1)[None,:]*np.clip(np.arange(_n)/12.,0,1)[:,None]*np.clip((_n-22-np.arange(_n))/14.,0,1)[:,None];_f=_f*_f*(3-2*_f);G[_k]=G[_k]+(FOLD/KF[_k]+(1/KF[_k]-1))[:,None,None]*_D*_f[...,None]
    print('fold',_k,'mm',np.round(np.percentile(np.linalg.norm(_D*_f[...,None],axis=-1)*1000,[50,90,99,100]),1)) if __name__=='__main__' else None
# linja rundt livet: (panel, kolonne) i rekkefølge fra midt foran mot +x, A_ = lengde
C=[]
for _k,_d in((0,1),(1,-1),(3,1),(2,-1)):
    for _j in(range(G[_k].shape[1]) if _d==1 else range(G[_k].shape[1])[::-1]):
        if C and np.linalg.norm(G[_k][-1,_j]-G[C[-1][0]][-1,C[-1][1]])<1e-6: continue
        C.append((_k,_j))
cl=np.array([G[k][-1,j] for k,j in C]);A_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(cl,axis=0),axis=1))];LEN=A_[-1]
def vedx(x,bak): i=min(range(len(C)),key=lambda i:abs(cl[i,0]-x)+(10 if (cl[i,2]<0)!=bak else 0));return A_[i]
AB=float(A_[next(i for i,(k,_) in enumerate(C) if k==3)])   # midt bak
import os
if os.environ.get('PAA'):               # på figuren: samme mål langs linningen som på buksa i skapet, så teksturene passer
    _l=json.load(open(os.environ['PAA']));A_=A_*(_l['LEN']/LEN);LEN,AB,HEMPER,LAPP,MERKE=_l['LEN'],_l['AB'],_l['HEMPER'],_l['LAPP'],_l['MERKE']
else:
    HEMPER=[(vedx(-.0940,False),.015),(vedx(.0890,False),-.011),(AB,0.),(vedx(.156,True),.004),(vedx(-.156,True),-.004)];LAPP,MERKE=vedx(-.124,True),vedx(0.,True)
    if __name__=='__main__': json.dump(dict(LEN=float(LEN),AB=AB,HEMPER=[[float(a),b] for a,b in HEMPER],LAPP=float(LAPP),MERKE=float(MERKE)),open('liv.json','w'))
SG=[1,-1,-1,1]                          # u øker mot høyre sett utenfra. 0 foran høyre(+x), 1 bak +x, 2 foran -x, 3 bak -x
PX,PY=4096,3072;AH=float(os.environ.get("AH","1.112"));AW=AH*PX/PY    # atlas i meter
T=[];x0=.006
for u,s in zip(U0,SG):
    q=u*[s,1];q=q-[q[...,0].min(),q[...,1].min()]+[x0,.007];T.append(q);x0+=np.ptp(q[...,0])+.012
Bh=.039;BWID=.044;BX=x0;BLEN=1.04;LWID=.0135;LLEN=.072     # linning (stående remse) og hemper (liggende remser over forstykkene)
LP=[(T[0][...,0].min()+.004+i*.078,T[0][...,1].max()+.008) for i in range(4)]+[(T[2][...,0].min()+.004,T[2][...,1].max()+.008)]
if __name__=='__main__': print('bredde brukt',x0+BWID,'av',AW,'høyde',max(t[...,1].max() for t in T),'av',AH,'hemper',LP[0][1]+LWID)
mm=1e-3
def res(p,step=.25):                    # jevn oppdeling, step i mm
    p=np.asarray(p,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=max(4,int(s[-1]/(step*mm)));x=np.linspace(0,s[-1],n);return np.c_[np.interp(x,s,p[:,0]),np.interp(x,s,p[:,1])]
def curve(p,n=200):
    p=np.array(p,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];x=np.linspace(0,t[-1],n)
    return CubicSpline(t,p)(x) if len(p)>2 else np.c_[np.interp(x,t,p[:,0]),np.interp(x,t,p[:,1])]
def tang(p): t=np.gradient(p,axis=0);return t/(np.linalg.norm(t,axis=1,keepdims=True)+1e-15)
def off(p,dist): t=tang(p);return p+np.c_[-t[:,1],t[:,0]]*np.asarray(dist).reshape(-1,1)*mm       # + = venstre
class Overdel:                          # (a,b): a mm fra midtsømmen langs linningen, b mm ned fra underkant linning
    def __init__(s,k):
        t=T[k];s.k=k;top=t[NL-1:][::-1]            # rad 0 = overkant
        L=np.concatenate([np.zeros((1,t.shape[1])),np.cumsum(np.linalg.norm(np.diff(top,axis=0),axis=-1),0)]);s.b=np.arange(0,.34,.002);s.rows=[]
        ext=t[:NL][::-1];Lx=np.concatenate([L,L[-1]+np.cumsum(np.linalg.norm(np.diff(t[:NL][::-1],axis=0),axis=-1),0)]);al=np.concatenate([top,ext[1:]])
        for b in s.b:
            r=np.array([[np.interp(b,Lx[:,j],al[:,j,c]) for c in(0,1)] for j in range(t.shape[1])]);a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(r,axis=0),axis=1))];x=np.linspace(0,1,120);s.rows.append((a[-1],np.c_[np.interp(x*a[-1],a,r[:,0]),np.interp(x*a[-1],a,r[:,1])]))
        s.w=np.array([r[0] for r in s.rows]);s.P=np.stack([r[1] for r in s.rows]);s.f=[RBS(s.b,np.linspace(0,1,120),s.P[...,c],kx=1,ky=1) for c in(0,1)]
    def bredde(s,b): return np.interp(b*mm+Bh,s.b,s.w)/mm
    def __call__(s,ab,frac=False):
        ab=np.asarray(ab,float);b=ab[:,1]*mm+Bh;w=np.interp(b,s.b,s.w);a=ab[:,0] if frac else ab[:,0]*mm/w
        o=np.stack([f.ev(b,np.clip(a,0,1)) for f in s.f],-1);ex=(a-np.clip(a,0,1))*w      # litt utenfor kanten: rett fram
        if np.abs(ex).max()>0:
            e=np.stack([f.ev(b,np.where(a>.5,.99,.01)) for f in s.f],-1);q=o-e;q/=np.linalg.norm(q,axis=1,keepdims=True)+1e-12;o=o+q*np.abs(ex)[:,None]
        return o
OV=[Overdel(k) for k in range(4)]
def kant(k,rows,col):                   # panelkant som linje, jevnet
    e=T[k][rows,col].copy();return res(e,.5)
def innover(k,p,dist):                  # forskyv kantlinje inn mot panelet
    c=T[k][len(T[k])//3,T[k].shape[1]//2];l=off(p,1.);m=len(p)//2
    inn=1 if np.linalg.norm(l[m]-np.array([c[0],p[m,1]]))<np.linalg.norm(p[m]-np.array([c[0],p[m,1]])) else -1
    return off(p,inn*np.asarray(dist)),inn
class Som:                              # sømrom: s = lengde langs linja (mm), t = avstand (mm, + mot 'side')
    def __init__(s,p,side=1,step=.3):
        s.p=res(p,step);s.side=side;s.t=tang(s.p);s.n=np.c_[-s.t[:,1],s.t[:,0]]*side;s.s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s.p,axis=0),axis=1))]/mm;s.L=s.s[-1]
    def lin(s,dist): return s.p+s.n*np.asarray(dist).reshape(-1,1)*mm
    def piks(s,t0,t1,S,ppm,ends=0.):    # piksler i båndet -> (iy,ix,s,t)
        r=max(abs(t0),abs(t1))*mm*ppm+3;q=np.c_[s.p[:,0]*ppm,S[0]-s.p[:,1]*ppm];x0,y0=[max(0,int(v-r-2)) for v in q.min(0)];x1,y1=[int(v+r+3) for v in q.max(0)];x1=min(x1,S[1]);y1=min(y1,S[0])
        if x1<=x0 or y1<=y0: e=np.zeros(0,int);return e,e,e*1.,e*1.
        m=np.zeros((y1-y0,x1-x0),np.uint8);cv2.polylines(m,[np.round((q-[x0,y0])*16).astype(np.int32)],False,1,int(np.ceil(2*r)),shift=4)
        iy,ix=np.nonzero(m);iy+=y0;ix+=x0;P=np.c_[(ix+.5)/ppm,(S[0]-iy-.5)/ppm];_,i=cKDTree(s.p).query(P,workers=4 if len(P)>20000 else 1);e=P-s.p[i];t=(e*s.n[i]).sum(1)/mm;a=(e*s.t[i]).sum(1)/mm
        k=(t>=t0)&(t<=t1)&(((i>0)|(a>-ends))&((i<len(s.p)-1)|(a<ends)));return iy[k],ix[k],(s.s[i]+a)[k],t[k]
def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
