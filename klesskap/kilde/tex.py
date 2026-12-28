"""Maler sømmer, rynker og slitasje. H = høyde i mm, S = slitasje (+ lysere, - mørkere), sting = tråder som blir egne bånd."""
from sew import *
import os,time
K=float(os.environ.get('RES','1'));W_,H_=int(6144*K),int(4608*K);SH=(H_,W_);ppm=H_/AH;pm=ppm/1000
H=np.zeros(SH,np.float32);S=np.zeros(SH,np.float32);SK=np.zeros(SH,np.float32);KR=np.zeros(SH,np.float32)   # SK skygge, KR hvor krøllete
sting=[];kanter=[];t0=time.time()
def blur(a,s): 
    s=s*pm
    if s>7:                              # brede uskarpheter gjøres i liten størrelse
        f=int(s//3);b=cv2.resize(a,(W_//f,H_//f),interpolation=cv2.INTER_AREA);return cv2.resize(cv2.GaussianBlur(b,(0,0),s/f),(W_,H_),interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(a,(0,0),s)
def noise(sx,sy,seed,rot=0.):            # sx,sy i mm; samme mønster uansett oppløsning
    r=np.random.default_rng(seed);gx,gy=sx/2.,sy/2.;D=1.5 if rot==0 else 1900.;n=(int((AH*1000+2 if rot==0 else D)/gy)+6,int((AW*1000+2 if rot==0 else D)/gx)+6);a=cv2.GaussianBlur(r.standard_normal(n).astype(np.float32),(0,0),2.);a/=a.std()
    c_,s_=np.cos(rot),np.sin(rot);M=np.float32([[c_/(gx*pm),s_/(gx*pm),2],[-s_/(gy*pm),c_/(gy*pm),2]])
    if rot!=0: M[:,2]=[n[1]/2-(c_*W_+s_*H_)/2/(gx*pm),n[0]/2-(-s_*W_+c_*H_)/2/(gy*pm)]
    return cv2.warpAffine(a,M,(W_,H_),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT)
warp=noise(3.,3.,90);kv=noise(.7,.7,91);kv2=noise(5,5,92)
def bolge(x,L,seed,sp,jit):              # uregelmessig bølge -1..1 langs sømmen
    r=np.random.default_rng(seed);n=int(L/sp*2/(1-jit*.5))+40;k=np.cumsum(sp/2*r.uniform(1-jit,1+jit,n))-60;v=r.uniform(.3,1,n)*np.where(np.arange(n)%2,1,-1)
    i=np.clip(np.searchsorted(k,x),1,n-1);f=np.clip((x-k[i-1])/(k[i]-k[i-1]),0,1);f=f*f*(3-2*f);return v[i-1]*(1-f)+v[i]*f
def sy(p,w=.62,kind=0): sting.append((res(p,1.0),w,kind))
def rynker(q,seed,sp,t0_,t1_,fade=3.,sl=.15,amp=.30,lys=.26,mork=.34,jit=.55,var=.5):
    """trekkfolder på tvers av sømmen mellom t0_ og t1_, toner ut over 'fade' mm"""
    iy,ix,s,t=q.piks(t0_-fade,t1_+fade,SH,ppm);x=s+sl*(t-t0_)+1.1*warp[iy,ix];m=ss(t0_-fade,t1_+fade,t)
    v=bolge(x,q.L,seed,sp,jit)*(1-m)+bolge(x+sp*.13,q.L,seed+500,sp,jit)*m*.6+.4*m*bolge(x,q.L,seed,sp,jit);v=v+.16*kv[iy,ix]
    e=ss(t0_-fade,t0_+.4,t)*ss(t1_+fade,t1_-.4,t)*(1-var+var*(.5+.5*np.tanh(bolge(s,q.L,seed+9,sp*7,.6)*1.6+.5)))
    H[iy,ix]+=amp*e*v;S[iy,ix]+=e*(lys*np.clip(v,0,1)**.8-mork*np.clip(-v,0,1)**.8)
def sone(q,a,b,fn): iy,ix,s,t=q.piks(a,b,SH,ppm);fn(iy,ix,s,t)
def fals(q,seed,rader=(1.8,7.8),bred=9.4,h=1.,sp=7.,sl=.12,lys=.20,mork=.30,kantlys=.20,skygge=.8,under=True):
    """falset søm: øverste lag begynner ved t=0, to stikninger"""
    def f(iy,ix,s,t):
        H[iy,ix]+=h*(ss(-.7,.5,t)*(1-ss(bred-1.2,bred+2.,t)));n=np.clip(.75+.35*kv[iy,ix]+.2*kv2[iy,ix],0,1.4)
        S[iy,ix]+=kantlys*np.exp(-((t-.45)/.55)**2)*n+.10*np.exp(-((t-bred+.4)/.9)**2)*n-.10*np.exp(-((t-bred-1.4)/1.1)**2)
        if under: S[iy,ix]-=.16*np.exp(-((t+1.3)/1.1)**2);SK[iy,ix]+=skygge*np.exp(-((t+.75)/.75)**2)
        KR[iy,ix]=np.maximum(KR[iy,ix],np.exp(-(np.maximum(t-bred,0)/7)**2-(np.minimum(t,0)/4)**2))
    sone(q,-6,bred+16,f)
    for r in rader: rad(q,r)
    rynker(q,seed,sp,.8,bred-.6,2.6,sl,.30,lys,mork)
def rad(q,r,w=.62,a=0,b=None,groove=.22,sew=True):
    def f(iy,ix,s,t):
        g=np.exp(-((t-r)/.60)**2);e=(s>=a)&(s<=(b or 1e9));H[iy,ix]-=groove*g*e;SK[iy,ix]+=.30*np.exp(-((t-r)/.45)**2)*e;S[iy,ix]-=.05*g*e
    sone(q,r-2,r+2,f)
    if sew:
        P=q.lin(r);m=(q.s>=a)&(q.s<=(b or 1e9));sy(P[m],w)
def flate(p,h=0.,s=0.,soft=.5):          # hev/senk en flate
    m=np.zeros(SH,np.uint8);cv2.fillPoly(m,[np.round(np.c_[p[:,0]*ppm,H_-p[:,1]*ppm]*16).astype(np.int32)],255,cv2.LINE_AA,4);return m.astype(np.float32)/255
def strek(p,w,ds=0.,dh=0.):              # kort slitt strek
    q=Som(p,1,.5)
    def f(iy,ix,s,t): e=np.exp(-(t/w)**2)*np.sin(np.pi*np.clip(s/q.L,0,1))**.7*np.clip(.8+.4*kv[iy,ix],0,2);S[iy,ix]+=ds*e;H[iy,ix]+=dh*e
    sone(q,-2.6*w,2.6*w,f)
def xa(k,x,b):                           # (x fra midten sett forfra, b) -> a langs stoffet
    c=OV[k];r=R[k];top=r[NL-1:][::-1];L=np.concatenate([np.zeros((1,r.shape[1])),np.cumsum(np.linalg.norm(np.diff(top,axis=0),axis=-1),0)]);y=b*mm+Bh
    P=np.array([[np.interp(y,L[:,j],top[:,j,c_]) for c_ in range(3)] for j in range(r.shape[1])]);a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];return np.interp(x*mm,np.abs(P[:,0]),a)/mm*float(c.bredde(b))/(a[-1]/mm)
rng=np.random.default_rng(3)
LEG=slice(0,NL);TOP=slice(NL-1,None);ALL=slice(0,None)
# ======== forstykker
for k in(0,2):
    p=kant(k,LEG,0);_,i=innover(k,p,1);q=Som(p,i);fals(q,10+k,(1.9,8.2),9.8,1.0,8.,.10,.18,.32,.10)            # innersøm
    p=kant(k,ALL,-1);_,i=innover(k,p,1);q=Som(p,i)                                                              # yttersøm: sømrommet synes gjennom
    def ys(iy,ix,s,t): H[iy,ix]+=-.35*np.exp(-(t/1.0)**2)+.35*ss(14,10,t);S[iy,ix]+=.10*np.exp(-((t-1.2)/1.)**2)+.05*np.exp(-((t-10.5)/1.6)**2)-.10*np.exp(-(t/.8)**2);SK[iy,ix]+=.45*np.exp(-(t/.6)**2)
    sone(q,-5,17,ys);rynker(q,20+k,9.,1.,9.,4.,.05,.26,.16,.20)
    A=OV[k];w_=lambda b:float(A.bredde(b))
    # lommeåpning
    pts=[(xa(k,x,max(b,0))+dx,b) for x,b,dx in((104,-6,0),(105.5,4,0),(110,18,0),(119.5,35,0),(137,53,0),(160,66,0))]+[(w_(74)*.955,73.5),(w_(78)+3,78)]
    if k==0: pts=[(a-3+b*.02,b-1.5) for a,b in pts]
    q=curve(A(pts),400);l=off(q,1.);sd=1 if l[200,1]<q[200,1] else -1;Q=Som(q,sd);lomme=np.r_[q,A([(w_(-8)+4,-9),(pts[0][0],-9)])]
    m=flate(lomme);H-=1.5*blur(m,.35);PM=m if k==2 else None
    fals(Q,30+k,(3.6,10.2),12.2,.9,6.2,.22,.26,.30,.40,1.3)
    sone(Q,-9,0,lambda iy,ix,s,t:(SK.__setitem__((iy,ix),SK[iy,ix]+.55*np.exp(-(t/3.2)**2)),S.__setitem__((iy,ix),S[iy,ix]-.16*np.exp(-(t/3.)**2))))
    kanter.append(('lomme',k,Q.p,sd))
    # lyse strekfolder fra naglene
    for j in range(16):
        a0,b0=pts[1][0]-rng.uniform(5,26),rng.uniform(5,40);an=rng.uniform(.9,2.0);L=rng.uniform(5,15);strek(curve(A([(a0,b0),(a0-L*.5*np.cos(an)*.5,b0+L*.5+rng.uniform(-2,2)),(a0-L*np.cos(an),b0+L)]),40),rng.uniform(.8,1.5),rng.uniform(.10,.26)*rng.choice([1,1,-1]),.12)
# myntlomme på venstre side sett forfra
k=2;A=OV[2];sH,sS,sSK,sKR=H.copy(),S.copy(),SK.copy(),KR.copy();ns=len(sting)
x1=xa(2,139,24);t_=curve(A([(w_:=float(A.bredde(24)),28),(x1+45,25.5),(x1,24)]),200);s_=curve(A([(x1,24),(x1-1,45),(x1-3,95)]),200)
cm=flate(np.r_[t_,s_[1:],A([(float(A.bredde(95)),95)])]);H+=.95*blur(cm,.3)
sd=1 if off(t_,1.)[100,1]<t_[100,1] else -1;Q=Som(t_,sd)
def kantf(kl=.36): 
    def f(iy,ix,s,t): n=np.clip(.75+.35*kv[iy,ix]+.2*kv2[iy,ix],0,1.4);S[iy,ix]+=kl*np.exp(-((t-.5)/.6)**2)*n-.14*np.exp(-((t+1.3)/1.)**2);SK[iy,ix]+=.9*np.exp(-((t+.8)/.8)**2);KR[iy,ix]=np.maximum(KR[iy,ix],np.exp(-((t-3)/9)**2))
    return f
sone(Q,-5,24,kantf());rad(Q,8.6);rynker(Q,61,7.,.8,8.,2.5,.2,.26,.24,.34)
sd2=1 if np.linalg.norm(off(s_,1.)[100]-A([(w_,60)])[0])<np.linalg.norm(s_[100]-A([(w_,60)])[0]) else -1;Q2=Som(s_,sd2);sone(Q2,-5,16,kantf(.30));rad(Q2,2.2);rad(Q2,8.4);rynker(Q2,63,7.,.8,8.,3.,.1,.26,.2,.36)
for x in(141,147): sy(A([(xa(2,x,b),b) for b in np.linspace(-6,22,20)]))
stc=[(a,b,c) for a,b,c in sting[ns:]];del sting[ns:]
H[:]=sH*(1-PM)+H*PM;S[:]=sS*(1-PM)+S*PM;SK[:]=sSK*(1-PM)+SK*PM;KR[:]=sKR*(1-PM)+KR*PM;KR+=.35*PM*(1-KR)
for p,w,c in stc:                        # klipp tråden der lommeåpningen dekker den
    i=np.clip((p[:,0]*ppm).astype(int),0,W_-1);j=np.clip((H_-p[:,1]*ppm).astype(int),0,H_-1);g=PM[j,i]>.5
    if g.sum()>3: a=np.where(g)[0];sting.append((p[a[0]:a[-1]+1],w,c))
kanter+=[('mynt',2,Q.p,sd),('mynt',2,Q2.p,sd2)]
# gylf på høyre side sett forfra
A=OV[0];p=kant(0,TOP,0);p=p[::-1] if p[0,1]<p[-1,1] else p;_,i=innover(0,p,1);q=Som(p,i);sb=q.s-Bh/mm;gb=152;ge=float(Bh/mm+gb)
fl=np.r_[A([(-.5,b) for b in np.linspace(-9,168,60)]),A(curve([(1,169),(19,161),(32,145),(38.5,120),(40,95),(40,0),(40,-9)],120))];gm=flate(fl);H+=.75*blur(gm,.45)
def gy(iy,ix,s,t):
    n=np.clip(.8+.35*kv[iy,ix]+.25*kv2[iy,ix],0,1.5);o=ss(-.7,.4,t);H[iy,ix]+=1.3*o*(1-ss(9,17,t));S[iy,ix]+=.50*np.exp(-((t-.8)/1.0)**2)*n+.14*np.exp(-((t-2.8)/2.2)**2)-.26*np.exp(-((t+1.5)/1.5)**2);SK[iy,ix]+=1.4*np.exp(-((t+.9)/1.)**2)
    KR[iy,ix]=np.maximum(KR[iy,ix],np.exp(-(np.maximum(np.abs(t-14)-14,0)/9)**2))
sone(q,-6,44,gy);rad(q,5.4,b=ge+10)
qs=Som(p[(np.arange(len(p))*.5>ge)],i);rad(qs,1.8,a=14);rad(qs,7.6,a=14);rynker(qs,71,7,.8,8,2.5,.1,.3,.24,.36)
J=[curve([(o+34.,-6),(o+34,60),(o+34,93),(o*.95+32.6,114),(o*.8+27,136+o*1.1),(o*.4+16,152+o*1.4),(1.0,159+o*1.6)],400) for o in(0,6.2)]
for j in J: sy(A(j))
qj=Som(A(J[1]),1);l=qj.lin(3)[200];sdj=1 if np.linalg.norm(l-A([(10,40)])[0])<np.linalg.norm(qj.p[len(qj.p)//2]-A([(10,40)])[0]) else -1;qj=Som(A(J[1]),sdj)
def jf(iy,ix,s,t):
    for r in(0,6.0): g=np.exp(-((t-r)/.6)**2);H[iy,ix]-=.22*g;SK[iy,ix]+=.3*np.exp(-((t-r)/.45)**2)
    S[iy,ix]+=.12*np.exp(-((t+1.6)/.9)**2)-.14*np.exp(-((t+3.6)/1.5)**2);KR[iy,ix]=np.maximum(KR[iy,ix],np.exp(-(np.minimum(t,0)/8)**2)*(t<8))
sone(qj,-9,9,jf);rynker(qj,73,8.,.2,5.8,3.2,.15,.28,.18,.30)
for b in(30,62,94,126):                  # skjulte knapper dytter opp stoffet
    c=A([(13+rng.uniform(-2,2),b)])[0];iy,ix=np.ogrid[:H_,:W_];cy,cx=int(H_-c[1]*ppm),int(c[0]*ppm);r=int(30*pm);sl=(slice(cy-r,cy+r),slice(cx-r,cx+r));yy,xx=np.mgrid[-r:r,-r:r]/pm;rr=np.hypot(xx,yy*1.05)
    H[sl]+=.8*np.exp(-(rr/8)**2);S[sl]+=.16*np.exp(-((rr-7.5)/2.4)**2)*(.6+.5*kv2[sl])+.06*np.exp(-(rr/9)**2)
for j in range(34):                      # bølgete slitte folder i gylfen
    b0=rng.uniform(4,140);a0=rng.uniform(6,22);L=rng.uniform(6,16);dy=rng.uniform(-7,7);strek(curve(A([(a0,b0),(a0+L*.5,b0+dy*.5+rng.uniform(-3,3)),(a0+L,b0+dy)]),40),rng.uniform(.9,1.9),rng.choice([1,1,-1.2])*rng.uniform(.10,.26),.16)
# ======== bakstykker
for k in(1,3):
    A=OV[k];w_=lambda b:float(A.bredde(b));p=kant(k,LEG,0);_,i=innover(k,p,1);q=Som(p,i)
    def bi(iy,ix,s,t): S[iy,ix]-=.12*np.exp(-(t/1.4)**2);SK[iy,ix]+=.7*np.exp(-(t/.9)**2);H[iy,ix]+=.3*ss(1,12,t)*ss(16,12,t)
    sone(q,-5,18,bi);rynker(q,110+k,8.,1.,5.,5.,.1,.16,.10,.16)
    p=kant(k,ALL,-1);_,i=innover(k,p,1);q=Som(p,i);sone(q,-5,17,ys);rynker(q,120+k,9.,1.,9.,4.,.05,.26,.16,.20)
    # midtsøm bak
    p=kant(k,TOP,0);p=p[::-1] if p[0,1]<p[-1,1] else p;_,i=innover(k,p,1);q=Som(p,i)
    if k==1: fals(q,131,(1.8,8.0),9.6,1.,7.4,.1,.26,.40,.30,1.1)
    else: sone(q,-4,10,lambda iy,ix,s,t:(S.__setitem__((iy,ix),S[iy,ix]-.18*np.exp(-(t/1.8)**2)),SK.__setitem__((iy,ix),SK[iy,ix]+1.0*np.exp(-(t/1.2)**2))))
    # bærestykke
    y=curve(A([(-.5,57),(60,50),(130,41),(195,34),(w_(32)+3,32)]),500);sd=1 if off(y,1.)[250,1]<y[250,1] else -1;q=Som(y,sd);fals(q,140+k,(2.2,8.2),9.8,1.,5.8,.10,.26,.30,.40,1.1);kanter.append(('bær',k,q.p,sd))
    # baklomme
    a0,b0=60,93;TI,TO,BO,TP,BI=(0,0),(143,-9),(141,134),(82,163),(12,148);loc=lambda P:A(np.c_[a0+np.asarray(P,float)[:,0],b0+np.asarray(P,float)[:,1]])
    sg_=[res(loc(curve([TI,(72,-6.5),TO],80)))]+[res(loc(np.linspace(u,v,80))) for u,v in((TO,BO),(BO,TP),(TP,BI),(BI,TI))]
    poly=np.concatenate(sg_);cen=loc([(74,80)])[0];pm_=flate(poly);H+=1.05*blur(pm_,.35);KR+=.12*pm_*(1-KR)
    bH,bS,bSK=H.copy(),S.copy(),SK.copy();ns=len(sting);QQ=[]
    for j,sgm in enumerate(sg_):
        l=off(sgm,1.);m_=len(sgm)//2;sd=1 if np.linalg.norm(l[m_]-cen)<np.linalg.norm(sgm[m_]-cen) else -1;q=Som(sgm,sd);QQ.append(q);kanter.append(('bak',k,q.p,sd));sone(q,-5,20,kantf(.34 if j else .30))
        if j==0: rad(q,9.);rynker(q,150+k,5.8,1.,8.4,3.,.10,.24,.20,.28)
        elif j in(1,4): rad(q,2.4);rad(q,14.,a=6 if j==1 else 0,b=q.L-9 if j==4 else q.L-6);rynker(q,155+k*10+j,8.0,3.,13.6,2.5,.1,.34,.24,.36)
        else: rad(q,2.4);rad(q,9.,a=5,b=q.L-3);rynker(q,155+k*10+j,6.2,2.6,8.8,3.,.15,.26,.22,.28)
    out=blur(pm_,.8);
    for c,sl_ in(([(5,91),(18,86),(33,83.4),(51,89.3),(62,99),(71,109.5)],-1),([(76,95.2),(87,106.5),(101,109.6),(117,104.6),(131,94.3),(141,81.1)],0)):
        z=loc(curve(c,300));g1_,g2_=off(z,1.8),off(z,-1.8)
        for g in(g1_,g2_): rad(Som(g,1),0,.5,groove=.16,sew=False)
        sy(np.r_[g1_,g2_[::-1]] if sl_==-1 else np.r_[g1_[::-1],g2_],.5)          # dobbel sting som snur i enden
    o_=(1-out)*.999;                      # utenfor lommen gjelder bare skyggen rundt
    KR[:]=np.clip(KR,0,1)
    for (x0_,x1_,yb) in((1.2,13.5,2.6),(134.5,146.3,-1.0)): sting.append((res(loc([(x0_,yb),(x1_,yb-.6)]),1.),2.0,1))
# under linningen ligger stoffet flatt, ellers stikker gylfen gjennom
for k in range(4):
    w=float(OV[k].bredde(0));x=np.linspace(-6,w+6,80);m=blur(flate(np.r_[OV[k](np.c_[x,np.full(80,-1.6)]),OV[k](np.c_[x[::-1],np.full(80,-60.)])]),.7);H*=1-m
# ======== falder
for k in range(4):
    h=T[k][0];h=h[np.argsort(h[:,0])];h=np.r_[[h[0]-[.004,0]],h,[h[-1]+[.004,0]]];q=Som(h,1)
    def fa(iy,ix,s,t): n=np.clip(.7+.4*kv[iy,ix]+.3*kv2[iy,ix],0,1.5);H[iy,ix]+=.75*ss(14.5,12.3,t);S[iy,ix]+=.34*np.exp(-((t-.4)/1.1)**2)*n+.10*np.exp(-((t-13.4)/.9)**2)-.12*np.exp(-((t-15.6)/1.4)**2);SK[iy,ix]+=.35*np.exp(-((t-14.6)/.8)**2);KR[iy,ix]=np.maximum(KR[iy,ix],np.exp(-(np.maximum(t-14,0)/9)**2))
    sone(q,-4,32,fa);rad(q,11.6);rynker(q,170+k,8.6,.4,10.6,4.5,.75,.42,.32,.44,.5,.35)
# ======== linning og hemper
v=np.linspace(.001,BLEN+.03,900);q=Som(np.c_[np.full(900,BX),v],-1)          # t = mm fra venstre kant av remsa; 2=underkant, 41=overkant
def li(iy,ix,s,t):
    n=np.clip(.95+.22*kv[iy,ix]+.16*kv2[iy,ix],0,1.5);S[iy,ix]+=.42*np.exp(-((t-2.9)/.95)**2)*n+.30*np.exp(-((t-40.6)/1.)**2)*n+.05+.44*np.exp(-((s-5.7)/1.0)**2)*n;KR[iy,ix]=.62
    for a_,_ in HEMPER: e=np.abs(s-5-a_*1000)-6.7;S[iy,ix]-=.20*np.exp(-(np.maximum(e,0)/4.5)**2)*(e>-2)          # mørkere der hempa har skygget for slitasjen
sone(q,0,46,li)
for r in(6.2,13.4,38.6): rad(q,r,a=10.2)
e_=Som(np.c_[np.linspace(BX+.0062,BX+.0386,200),np.full(200,.0112)],1);rad(e_,0)                         # loddrett sting ved kanten foran
rynker(e_,187,6.,-5.,-.8,1.5,.1,.22,.20,.26)
KA=.0176;ky=.006+KA;kh=[]                                                                                 # knapphull: tett kastesting rundt en smal spalte
for sg in(-1,1): kh.append(res(curve([(BX+.0225+sg*.0030,ky-.002),(BX+.0225+sg*.0028,ky+.004),(BX+.0225+sg*.00172,ky+.0076),(BX+.0225+sg*.00160,ky+.0174)],100),.8))
for p_ in kh: sting.append((p_,1.72,2))
sting.append((res([(BX+.0225-.0029,ky+.0184),(BX+.0225+.0029,ky+.0184)],.5),1.7,2))
qh=Som(np.c_[np.full(80,BX+.0225),np.linspace(ky,ky+.0172,80)],1);sone(qh,-4,4,lambda iy,ix,s,t:(S.__setitem__((iy,ix),S[iy,ix]-.30*np.exp(-(t/.5)**2)-.10*np.exp(-(t/3.2)**2)),H.__setitem__((iy,ix),H[iy,ix]-.5*np.exp(-(t/.5)**2)+.25*np.exp(-((np.abs(t)-1.3)/1.)**2)),SK.__setitem__((iy,ix),SK[iy,ix]+1.2*np.exp(-(t/.45)**2))))
q=Som(np.c_[np.full(900,BX),v],-1)
rynker(q,181,5.8,3.,13.,3.,.16,.30,.26,.32);rynker(q,183,8.,36.,41.,3.,.1,.2,.16,.2)
for j in range(520):                     # knitrete slitasje
    b0=rng.uniform(15,37);s0=rng.uniform(4,1060);L=rng.uniform(3,11);an=rng.normal(0,.9);d_=np.array([np.cos(an),np.sin(an)])*L;c=np.array([b0,s0]);P=np.array([c,c+d_*.5+rng.uniform(-1.6,1.6,2),c+d_]);P[:,0]=np.clip(P[:,0],14.5,38);strek(curve(np.c_[BX+P[:,0]*mm,P[:,1]*mm],30),rng.uniform(.55,1.25),rng.choice([1,1,1,-1])*rng.uniform(.06,.22),.14)
for j,(x,y) in enumerate(LP):
    q=Som(np.c_[np.linspace(x-.002,x+LLEN+.002,200),np.full(200,y)],1)
    def he(iy,ix,s,t): n=np.clip(.75+.4*kv[iy,ix]+.3*kv2[iy,ix],0,1.5);S[iy,ix]+=.44*(np.exp(-((t-.6)/.85)**2)+np.exp(-((t-12.9)/.85)**2))*np.clip(.55+.5*n,0,1.4)+.06+.2*np.exp(-((s-5)/1.4)**2)+.2*np.exp(-((s-LLEN*1000)/1.6)**2);KR[iy,ix]=.8
    sone(q,-2,15.5,he);rad(q,2.7);rad(q,10.8);rynker(q,190+j,6.,3.,10.5,1.5,.1,.24,.12,.26)
    for s_0 in(5.6,65.): sting.append((res([(x+s_0*mm,y+.0014),(x+s_0*mm,y+.0121)],1.),1.8,1))
for a_,sk_ in HEMPER:
    if a_<AB*.5: k_,a0_=0,a_
    elif a_<=AB: k_,a0_=1,AB-a_
    elif a_<AB*1.5: k_,a0_=3,a_-AB
    else: k_,a0_=2,LEN-a_
    for kk,sg in(((1,1),(3,1)) if abs(a_-AB)<1e-6 else ((k_,1),)):
        x_=a0_*1000;qq=Som(OV[kk](np.c_[np.full(60,x_),np.linspace(-6,27,60)]),1);sone(qq,-15,15,lambda iy,ix,s,t:S.__setitem__((iy,ix),S[iy,ix]-.17*np.exp(-(np.maximum(np.abs(t)-6.5,0)/3.8)**2)*ss(33,27,s)))
# ======== stoffet ellers: krøller fra vask og små ujevnheter
KR=np.clip(blur(np.clip(KR,0,1),1.2),0,1);lysst=np.zeros(SH,np.float32);mrkst=np.zeros(SH,np.float32)
for i,v_ in enumerate((.25,.8,1.35,1.9,2.5,3.0)):      # korte streker i alle retninger, som når stoffet har vært krøllet i vaskemaskinen
    n_=noise(5.5,.95,200+i,v_);lysst=np.maximum(lysst,ss(1.0,2.7,n_));mrkst=np.maximum(mrkst,ss(1.1,2.8,-n_))
ar=np.zeros(SH,np.float32)
for i,(a_,b_) in enumerate(((7.5,5.5),(5.5,8.),(10.,7.))): n_=noise(a_,b_,300+i,.4+i*1.1);m_=noise(9,9,310+i);ar=np.maximum(ar,np.exp(-(n_/.13)**2)*ss(-.1,1.0,m_)-.55*np.exp(-((n_-.34)/.17)**2)*ss(-.1,1.0,m_))
n1=noise(2.4,3.2,1);kr=lysst-.8*mrkst
S+=.10*KR*lysst-.10*KR*mrkst+.15*KR*ar+.022*lysst-.018*mrkst+.03*KR*n1+.006*noise(7,9,5)+.005*noise(2.2,3.2,6)+.009*noise(1.1,2.2,16)
H+=.16*kr*KR+.085*noise(5,6,7)*(.35+KR)+.10*noise(13,17,8)
exp_=H-blur(H,2.6);S+=np.clip(.16*exp_,-.10,.12)
hul=np.clip(1-.62*np.clip(SK,0,1.35)-.30*np.clip(blur(H,1.6)-H,0,1.2),0.12,1)
S=np.clip(S,-.5,.5)
g=lambda a:np.clip(a*255+.5,0,255).astype(np.uint8)
cv2.imwrite('slit.png',g(.5+S),[cv2.IMWRITE_PNG_COMPRESSION,1])
N4=(int(4096*K),int(3072*K));Hn=cv2.resize(blur(H,.22),N4,interpolation=cv2.INTER_AREA);p4=N4[1]/AH/1000
nx=-cv2.Sobel(Hn,cv2.CV_32F,1,0,ksize=3)/8*p4;ny=cv2.Sobel(Hn,cv2.CV_32F,0,1,ksize=3)/8*p4;l=np.sqrt(1+nx*nx+ny*ny)
cv2.imwrite('nx.png',g(.5+.5*nx/l),[cv2.IMWRITE_PNG_COMPRESSION,1]);cv2.imwrite('ny.png',g(.5+.5*ny/l),[cv2.IMWRITE_PNG_COMPRESSION,1]);cv2.imwrite('hul.png',g(cv2.resize(hul,(2048,1536),interpolation=cv2.INTER_AREA)),[cv2.IMWRITE_PNG_COMPRESSION,1])
np.save('H.npy',cv2.resize(blur(H,.30),(4096,3072),interpolation=cv2.INTER_AREA).astype(np.float32))
np.savez('sting.npz',p=np.concatenate([a for a,_,_ in sting]),n=[len(a) for a,_,_ in sting],w=[b for _,b,_ in sting],k=[c for _,_,c in sting])
np.savez('kanter.npz',p=np.concatenate([a[2] for a in kanter]),n=[len(a[2]) for a in kanter],k=[a[1] for a in kanter],navn=[a[0] for a in kanter],s=[a[3] for a in kanter])
print('malt',round(time.time()-t0,1),'s','sting m',sum(np.linalg.norm(np.diff(a,axis=0),axis=1).sum() for a,_,_ in sting),'H',H.min(),H.max(),'S',S.min(),S.max())
