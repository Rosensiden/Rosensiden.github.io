"""Syr hver overdel og lar den falle på dukken. Grovt nett først, så et finere som får de små foldene."""
from monster import *
import vis, sys, os, json
class Fin:
    """samme plagg med halvparten så store trekanter"""
    def __init__(s,S):
        F=S.F;N=S.N;E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);u,inv,cnt=np.unique(E,axis=0,return_inverse=True,return_counts=True);inv=inv.ravel();m=len(F);a,b,c=[N+inv[k*m:(k+1)*m] for k in range(3)]
        s.F=np.concatenate([np.stack([F[:,0],a,c],1),np.stack([a,F[:,1],b],1),np.stack([c,b,F[:,2]],1),np.stack([a,b,c],1)]);md=lambda v:np.concatenate([v,(v[u[:,0]]+v[u[:,1]])/2])
        s.UV,s.sx,s.sy,s.bov,s.rho=[md(v) for v in(S.UV,S.sx,S.sy,S.bov,S.rho)];s.delnr=np.r_[S.delnr,S.delnr[u[:,0]]];s.N=len(s.UV);s.navn=S.navn;s.h=S.h/2;s.u=u;s.S=S;s.N0=N
        # midtpunkt på sømkanter sveises som kantene selv
        sv=np.r_[S.sv,np.full(len(u),-1)];k=S.n;kant=cnt==1;W=np.sort(S.sv[u],1);d={}
        for i in np.nonzero(kant)[0]:
            q=(W[i,0],W[i,1])
            if q in d and S.delnr[u[d[q],0]]*1000+0!=-1: sv[N+i]=sv[N+d[q]]
            else: d[q]=i;sv[N+i]=k;k+=1
        for i in np.nonzero(~kant)[0]: sv[N+i]=k;k+=1
        s.sv=sv;s.n=k;s.u0=u
        # glidelåspar: også midtpunktene
        l=S.luke
        if len(l):
            ei={(x,y):i for i,(x,y) in enumerate(u)};ny=[]
            for p,q in zip(l[:-1],l[1:]):
                i=ei.get(tuple(sorted((int(p[0]),int(q[0])))));j=ei.get(tuple(sorted((int(p[1]),int(q[1])))))
                if i is not None and j is not None: ny.append([N+i,N+j,(p[2]+q[2])/2])
            l=np.r_[l,np.array(ny)] if ny else l
        s.luke=l;s.par=np.zeros((0,2),int)
        ei={(x,y):i for i,(x,y) in enumerate(u)};s.kant={}
        for (d,kn),ix in S.kant.items():
            ix=ix+S.off[d];o=[ix[0]]
            for p,q in zip(ix[:-1],ix[1:]):
                i=ei.get((min(p,q),max(p,q)))
                if i is not None: o.append(N+i)
                o.append(q)
            s.kant[d,kn]=np.array(o)
    flat3=Sydd.flat3;fjaerer=Sydd.fjaerer;masse=Sydd.masse
    def loft(s,x):                         # punktene fra det grove nettet
        X=x[s.S.sv];M=(X[s.u0[:,0]]+X[s.u0[:,1]])/2;Y=np.concatenate([X,M]);k=np.bincount(s.sv);return np.stack([np.bincount(s.sv,Y[:,c])/k for c in range(3)],-1)
def kle(K,P,h=.012,seed=None,log=print,fin=True):
    t=time.time();g=lambda k,d:P.get(k,d);seed=seed or g('seed',1);dl,som,luk,info=genser(K,P);zo=g('zipopp',1.);S=Sydd(dl,som,h,[l+(lambda a:(a,1.) if l[0][0].startswith('krage') else (a,1.))(0.) for l in luk])
    # hvor langt glidelåsen er lukket: regnes nedenfra langs hele åpningen
    if len(S.luke):
        y=S.UV[S.luke[:,0].astype(int),1]+np.array([hoy.get(S.navn[S.delnr[int(i)]].split('_')[0],0.) for i in S.luke[:,0]]) if (hoy:={'krage':-P['halsf'],'ribb':-P['lengde']}) else 0
        S.luke=S.luke[y<=-g('zipned',9.)] if zo<1 else S.luke
    kw=dict(rho=g('rho',.32),Y=g('Y',600.),B=g('B',2e-5),TH=g('TH',.006),seed=seed);sub=g('sub',16);mu=g('mu',.3)
    s=Sim(S,K.F,K.lo,K.h,sveist=False,**kw);s.sel=False
    s.kjor(.35,sub,g=lambda u:1.*u,damp=.985,aS=2e-4,lim=2.);s.kjor(.35,sub,g=2.,damp=.985,aS=1e-6,lim=2.);q=s.S.par;gap=np.linalg.norm(s.x[q[:,0]]-s.x[q[:,1]],axis=1);log('sydd',round(time.time()-t,1),'s  åpning maks',gap.max().round(4))
    x=s.sveis();s2=Sim(S,K.F,K.lo,K.h,sveist=True,x=x,**kw);s2.kjor(.5,sub,damp=.996,mu=mu)
    s2.kjor(1.2,sub,til=1.,damp=.998,mu=mu);log('armer ned',round(time.time()-t,1),np.abs(s2.v).mean().round(3));s2.kjor(.5,sub,damp=.996,mu=mu)
    if not fin: s2.kjor(.6,sub,damp=.98,mu=mu);log('hvile',round(time.time()-t,1),np.abs(s2.v).mean().round(4));return S,s2,info
    D=Fin(S);s3=Sim(D,K.F,K.lo,K.h,sveist=True,x=D.loft(s2.x),rp=g('tykk',.0045),uro=g('uro',.004),**kw);s3.t=1.;s3.x+=np.random.default_rng(seed).standard_normal(s3.x.shape)*2e-4;sf=int(sub*1.5)
    s3.kjor(g('Tfin',.8),sf,damp=.997,mu=mu,hver=8);log('fint nett',D.n,round(time.time()-t,1),np.abs(s3.v).mean().round(4));s3.kjor(.35,sf,damp=.975,mu=mu,hver=8);log('hvile',round(time.time()-t,1),np.abs(s3.v).mean().round(4));return D,s3,info
def under(K,P,h=.012,log=print):
    """T-skjorta slik den ligger under en genser: tett inntil kroppen"""
    t=time.time();g=lambda k,d:P.get(k,d);dl,som,luk,info=genser(K,P);S=Sydd(dl,som,h,[]);kw=dict(rho=g('rho',.32),Y=g('Y',600.),B=g('B',2e-5),TH=g('TH',.0022),seed=4);sub=16;mu=.25
    s=Sim(S,K.F,K.lo,K.h,sveist=False,**kw);s.sel=False;s.kjor(.35,sub,g=lambda u:1.*u,damp=.985,aS=2e-4,lim=2.);s.kjor(.35,sub,g=2.,damp=.985,aS=1e-6,lim=2.);x=s.sveis();s2=Sim(S,K.F,K.lo,K.h,sveist=True,x=x,**kw);s2.kjor(.4,sub,damp=.996,mu=mu);s2.kjor(1.,sub,til=1.,damp=.998,mu=mu)
    s2.kjor(.5,sub,damp=.99,mu=mu,tak=.010);s2.kjor(.5,sub,damp=.98,mu=mu,tak=.0040);D=Fin(S);s3=Sim(D,K.F,K.lo,K.h,sveist=True,x=D.loft(s2.x),rp=.0016,**kw);s3.t=1.;s3.kjor(.5,24,damp=.985,mu=mu,hver=8,tak=.0036);s3.kjor(.25,24,damp=.96,mu=mu,hver=8,tak=.0034)
    d=np.array([smp(K.F[-1],K.F[-1],0.,K.lo[0],K.lo[1],K.lo[2],1/K.h,*p)[0] for p in s3.x]);log('under',round(time.time()-t,1),'avstand til kroppen',np.percentile(d[np.abs(s3.x[:,0])<.18],[1,50,95,99]).round(4),'nederst',s3.x[:,1].min().round(3));return D,s3,info
def vis_(S,s,fn,vinkler=(0,40,90,180),maal=(0,1.17,0),hoyde=.98,st=(560,620),kropp=True,ao=5,farge=(.50,.42,.36),bukse='chris_paa.npz'):
    d=np.load('dukke_ra.npz');c=(.82,.80,.77);F=S.sv[S.F];dd=[(s.x,F,farge)]
    if kropp: dd.append((d['v'],d['f'],c))
    if bukse: import visb;V,f=visb.nett(bukse,2);dd.append((V,f,(.30,.36,.48)))
    r=vis.mange([(dd,dict(az=a,maal=maal,hoyde=hoyde,st=st,ao=ao)) for a in vinkler]);vis.rad(r,fn)
def lagre(n,S,s): np.savez(f'top_{n}.npz',x=s.x,F=S.F,UV=S.UV,sv=S.sv,delnr=S.delnr,navn=np.array(S.navn),luke=S.luke,sx=S.sx,kantnavn=np.array([f'{a}/{b}' for a,b in S.kant]),kantix=np.concatenate(list(S.kant.values())),kantn=np.array([len(v) for v in S.kant.values()]))
RUND=dict(bryst=.280,lengde=.610,skulder=.235,skraa=.046,hals=.096,halsf=.086,halsb=.022,ermhull=.240,fald=.268,ermb=.410,ermm=.225,erml=.445,ribbm=.065,ribbf=.065,krympm=.78,krympf=.84,kraget=.024,krymph=.86,krympt=.80)
SLOMME=np.array([(.196,-.335),(.203,-.360),(.208,-.395),(.211,-.430),(.213,-.470),(.214,-.505)])   # stikklomme på scubagenseren
PLAGG=dict(
 strikk=dict(RUND,B=1.6e-6,lengde=.648,erml=.488,krympf=.75,ermb=.440,mu=.48,Y=300.,rho=.42,bryst=.292,fald=.278,ermm=.238,uro=.010),
 luca_under=dict(RUND,B=2.0e-6,lengde=.722,skulder=.236,skraa=.050,hals=.090,halsf=.078,halsb=.018,ermhull=.232,fald=.262,bryst=.262,ermb=.400,ermm=.360,erml=.200,ribbm=0,ribbf=0,kraget=.018,krymph=.86,krympt=.80,kragestiv=3.,Y=300.,rho=.19,TH=.0018),
 scuba=dict(RUND,bryst=.285,lengde=.585,skulder=.240,skraa=.050,hals=.092,halsf=.080,fald=.268,ermb=.430,ermm=.235,erml=.468,ribbm=.065,ribbf=.070,krympm=.86,krympf=.92,ribbstiv=1.6,ribbvekt=1.3,kraget=.078,krymph=.98,krympt=.93,kragestiv=2.,hel=True,gb=.0060,linjer=dict(foran_v=[SLOMME],foran_h=[SLOMME*[-1,1]]),zipopp=.6,zipned=.17,B=6e-5,rho=.40,TH=.006,mu=.4),
 cubus=dict(RUND,B=1.6e-6,lengde=.628,erml=.505,krympf=.72,krympm=.70,ermb=.440,ermm=.236,ermhull=.250,mu=.48,Y=300.,rho=.42,bryst=.290,fald=.284,hals=.106,halsf=.098,halsb=.028,ribbm=.075,ribbf=.076,kraget=.031,krymph=.84,krympt=.72,uro=.010,seed=3,raglan=(.044,.032)),
 merino=dict(RUND,B=2.2e-6,lengde=.640,skulder=.250,ermhull=.250,erml=.490,krympf=.74,krympm=.72,ermb=.450,ermm=.242,mu=.48,Y=300.,rho=.46,bryst=.296,fald=.284,hals=.100,halsf=.094,halsb=.024,ribbm=.076,ribbf=.074,kraget=.029,krympt=.76,uro=.011,seed=5),
 barkley=dict(RUND,B=1.9e-6,lengde=.632,skulder=.226,erml=.502,krympf=.76,krympm=.73,ermb=.424,ermm=.226,mu=.48,Y=300.,rho=.44,bryst=.280,fald=.270,hals=.098,halsf=.092,ribbm=.062,ribbf=.058,kraget=.024,krympt=.78,uro=.009,seed=8),
 selected=dict(RUND,B=2.2e-6,lengde=.648,skulder=.228,erml=.508,krympf=.78,krympm=.73,ermb=.428,ermm=.228,mu=.48,Y=320.,rho=.47,bryst=.282,fald=.272,hals=.100,halsf=.094,halsb=.024,ribbm=.060,ribbf=.053,kraget=.022,krympt=.78,uro=.009,seed=12),
 ellos=dict(RUND,B=3.4e-6,lengde=.610,skulder=.222,erml=.488,krympf=.84,krympm=.76,ermb=.420,ermm=.226,mu=.48,Y=320.,rho=.52,bryst=.276,fald=.268,hals=.094,halsf=.080,ribbm=.082,ribbf=.086,kraget=.074,krymph=.96,krympt=.90,kragestiv=5.,zip=.170,gb=.0045,zipopp=.5,zipned=.045,uro=.009,seed=15),
 luca=dict(RUND,B=3.0e-6,lengde=.700,skulder=.246,skraa=.052,hals=.094,halsf=.094,ermhull=.236,fald=.286,bryst=.284,ermb=.430,ermm=.392,erml=.222,ribbm=0,ribbf=0,kraget=.026,krymph=.88,krympt=.80,kragestiv=3.,mu=.42,Y=420.,rho=.19,TH=.0030,tykk=.0012,uro=.008,seed=21),
 dressmann=dict(RUND,B=1.8e-6,lengde=.632,skulder=.224,erml=.506,krympf=.74,krympm=.71,ermb=.426,ermm=.228,mu=.48,Y=300.,rho=.45,bryst=.282,fald=.272,hals=.096,halsf=.070,halsb=.022,ribbm=.072,ribbf=.074,kraget=.076,staa=.030,spiss=.010,spissn=.004,krymph=.98,krympt=1.05,kragestiv=8.,slaa=.022,vtopp=(.080,-.046),vdyp=.082,uro=.009,seed=18),
 teddy=dict(RUND,bryst=.298,lengde=.665,skulder=.285,skraa=.060,hals=.094,halsf=.082,fald=.262,ermhull=.250,ermb=.460,ermm=.270,erml=.448,ribbm=.040,ribbf=0,krympm=.70,kraget=.085,krymph=.98,krympt=.95,kragestiv=1.6,zip=.150,gb=.0050,zipopp=.5,zipned=.165,B=3e-5,rho=.46,TH=.007,mu=.4),
)
if __name__=='__main__':
    nb.set_num_threads(int(os.environ.get('TR','4')));K=Kropp('felles_over.npy','felles_over.npz')
    for n in sys.argv[1:]:
        S,s,info=under(K,PLAGG[n]) if n.endswith('_under') else kle(K,PLAGG[n],log=lambda *a:print(n,*a),fin=os.environ.get('FIN','1')=='1');lagre(n,S,s);vis_(S,s,f'q_{n}.png')
