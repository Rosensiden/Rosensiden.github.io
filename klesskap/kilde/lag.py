"""Oppskrift for hvert plagg: hvilke sømmer, tråder, merker og lukninger det har. Skriver raa_<navn>.glb"""
from plagg import *
from zipp import glidelaas
import vis, overdel
RIBB=lambda a:1 if a.split('_')[0] in('ribb','mans','hals','krage') else 0
def start(n,runder=1):
    p=Plagg(f'top_{n}.npz').glatt()
    for _ in range(runder): p.loop()
    return p,Deler(),overdel.PLAGG[n]
def nakkemerke(p,D,P,b=.052,h=.019,ned=.016,navn='merke'):
    c=np.array([0,-P['halsb']-ned-h/2]);p.flater();return patch(p,D,navn,'bak',c,b,h,inni=True,loft=.0006)
def dobbel(p,D,somer,av=.0040,**k):       # tråd på begge sider av en søm
    for d,kn in somer: sting(p,D,d,p.linje(d,kn),av,**k)
def rull(p,D,somer,r=.0026,kode=1,n=7):
    """rund vulst langs en søm, som under halsribben"""
    p.flater()
    for d,kn in somer:
        L=res(p.linje(d,kn),.004);t=tang2(L);m=np.c_[-t[:,1],t[:,0]];c=p.UV[p.del_==p.navn.index(d)].mean(0);m*=np.sign(((c-L)*m).sum(1).sum());q,nn,ok=p.paa(d,L+m*r*.9);i=np.nonzero(ok)[0]
        if len(i)<3: continue
        f=lambda a:np.stack([np.interp(np.arange(len(L)),i,a[i,k]) for k in range(3)],-1)
        q,nn=f(q),nz(f(nn));tt=nz(np.gradient(q,axis=0));o=nz(np.cross(tt,nn));l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))];a=np.linspace(-.35,np.pi+.35,n)
        V=np.stack([q+o*np.cos(k)*r+nn*(np.sin(k)*r*.92-.0004) for k in a],1).reshape(-1,3);N=np.stack([o*np.cos(k)+nn*np.sin(k) for k in a],1).reshape(-1,3);T=np.stack([np.c_[l,k*r+np.zeros(len(l))] for k in a],1).reshape(-1,2);F=grid(len(L),n)
        C=np.tile([1,1,kode*2/32.+.004,1.],(len(V),1));C[:,3]=np.tile(np.clip(np.abs(np.abs(a-np.pi/2)-np.pi/2-.35)*r/.016,0,1),len(L));D.ny('stoff',V,N,(T+1)/2,vend(V,N,F),C)
def scuba():
    p,D,P=start('scuba');V=[('ribb_foran_v','v'),('foran_v','glid_v'),('krage','glid_v')];H=[('ribb_foran_h','h'),('foran_h','glid_h'),('krage','glid_h')];lom=[(d,overdel.SLOMME*[m,1]) for d,m in(('foran_v',1),('foran_h',-1))]
    skall(p,D,tykk=.0026,tykkr=.0032,kode=lambda a:{'ribb':1,'mans':1,'krage':2}.get(a.split('_')[0],0),somfri=('ned','topp','glid_v','glid_h',('ribb_foran_v','v'),('ribb_foran_h','h')),ekstra=lom)
    glidelaas(p,D,[(a,-1) for a in V],[(a,1) for a in H],P['gb'],to_veis=True);nakkemerke(p,D,P)
    for a in V+H: sting(p,D,*a and (a[0],p.linje(*a)),.0068)
    K=p.kant;S=[]
    for (d,k) in K:
        if k in('fald','opp','b1','b2','b3','sk_v','sk_h','erm_v','erm_h') and not(d=='bak' and k.startswith('sk')) or k.startswith('hals_') or k=='hals' or k=='mans' or k.startswith('topp_'): S.append((d,k))
    dobbel(p,D,S,.0036);sting(p,D,'krage',p.linje('krage','topp'),.0068)
    for d,m in(('foran_v',1),('foran_h',-1)):
        L=overdel.SLOMME*[m,1];sting(p,D,d,L[::-1],.0060*m);
        for e in(L[0],L[-1]): q=np.array([e+[-m*.0062,0],e+[m*.0008,0]]);sting(p,D,d,q,0,navn='trens',hw=.0006,steg=.0012)
    return p,D
def teddy():
    p,D,P=start('teddy');fl=[('foran',np.array([(-P['fald'],-P['lengde']+.021),(P['fald'],-P['lengde']+.021)])),('bak',np.array([(-P['fald'],-P['lengde']+.021),(P['fald'],-P['lengde']+.021)]))]
    skall(p,D,tykk=.0028,tykkr=.0032,kode=lambda a:{'mans':1,'krage':2}.get(a.split('_')[0],0),somfri=('ned','topp','glid_v','glid_h','glid_b','fald'),ekstra=fl)
    glidelaas(p,D,[(('foran','glid_v'),-1),(('krage','glid_v'),-1)],[(('foran','glid_h'),1),(('krage','glid_h'),1)],P['gb'],loft=.0022,tb=1.15);nakkemerke(p,D,P)
    patch(p,D,'broderi','foran',np.array([0,-P['halsf']-P['zip']-.026]),.078,.0158,loft=.0056,nu=40,nv=8);return p,D
def ellos():
    p,D,P=start('ellos');skall(p,D,tykk=.0028,tykkr=.0036,kode=lambda a:{'ribb':1,'mans':1,'krage':2}.get(a.split('_')[0],0),somfri=('ned','topp','glid_v','glid_h','glid_b'))
    glidelaas(p,D,[(('foran','glid_v'),-1),(('krage','glid_v'),-1)],[(('foran','glid_h'),1),(('krage','glid_h'),1)],P['gb'],tb=.85);nakkemerke(p,D,P);return p,D
def luca(navn='luca'):
    p,D,P=start(navn);L=P['lengde'];f=P['fald'];e=P['erml']
    if navn!='luca':                       # bare det som synes under en genser: halsen og kanten nederst
        c=p.x[p.sv[p.F]].mean(1);er=np.array([a.startswith('erme') for a in p.navn])[p.del_[p.F[:,0]]];p.F=p.F[~er&((c[:,1]<.905)|((c[:,1]>1.24)&(np.abs(c[:,0])<.145)))]
    kode=lambda a:{'hals':2,'bak':5}.get(a.split('_')[0],6 if a.startswith('erme') else 0)
    skall(p,D,tykk=.0010,tykkr=.0016,kode=kode,somfri=('ned','topp','fald','mans'));nakkemerke(p,D,P,b=.045,h=.030,ned=.012)
    for d in('foran','bak'):
        for a in(.0185,.0215): sting(p,D,d,np.array([(-f*1.2,-L+a),(f*1.2,-L+a)]),0)
        sting(p,D,d,p.linje(d,'hals'),.0022);sting(p,D,d,p.linje(d,'hals'),.0050)
    for s in ('vh' if navn=='luca' else ''):
        for a in(.0185,.0215): sting(p,D,'erme_'+s,np.array([(-.3,-e+a),(.3,-e+a)]),0)
    return p,D
def luca_under(): return luca('luca_under')
def dressmann():                           # kragen er brettet ned, og v-halsen har en strikket kant der venstre side ligger over høyre
    p,D,P=start('dressmann');skall(p,D,tykk=.0028,tykkr=.0034,inn=.105,kode=lambda a:{'ribb':1,'mans':1,'krage':2,'slaa':2}.get(a.split('_')[0],0),somfri=('ned','topp','fri','ende_v','ende_h',*[('mans_'+s,k) for s in 'vh' for k in 'vh']),vrengt=('krage',));nakkemerke(p,D,P);return p,D
def selected():                            # halsribben har en rund vulst under
    p,D=strikk('selected');rull(p,D,[('foran','hals'),('bak','hals')],r=.0025,kode=2);return p,D
def strikk(n):
    p,D,P=start(n);skall(p,D,tykk=P.get('tykk',.0030),tykkr=P.get('tykkr',.0042),kode=lambda a:{'ribb':1,'mans':1,'hals':2,'krage':2}.get(a.split('_')[0],0),somfri=('ned','topp',('hals_ring','h'),('hals_ring','v'),*[('mans_'+s,k) for s in 'vh' for k in 'vh']));nakkemerke(p,D,P);return p,D
if __name__=='__main__':
    for n in sys.argv[1:]:
        t=time.time();p,D=globals()[n]() if n in('scuba','teddy','ellos','dressmann','selected','luca','luca_under') else strikk(n);A=D.ferdig();skygge(D,navn=[k for k in A if k not in('merke','broderi','tann')],okkl=[k for k in A if k not in('sting','trens','tann')]);skriv(f'raa_{n}.glb',A,tenner=getattr(D,'tenner',None));print(n,{k:len(v['v']) for k,v in A.items()},round(time.time()-t,1),'s')
        if os.environ.get('VIS'):
            fg=dict(stoff=(.62,.55,.48),metall=(.85,.85,.85),loper=(.9,.9,.92),baand=(.4,.36,.32),merke=(.95,.95,.95),broderi=(.1,.1,.1),sting=(.45,.38,.32),trens=(.45,.38,.32));A.pop('tann',0);dd=[(S['v'],S['f'],S['c'][:,:1]*np.array([fg[k]]),S['n']) for k,S in A.items()]
            vis.rad(vis.mange([(dd,dict(az=a,maal=m,hoyde=h,st=(620,560),el=e,ao=0)) for a,m,h,e in((0,(0,1.2,0),.8,5),(0,(0,1.40,.1),.16,10),(10,(0,1.53,.07),.12,20),(0,(0,.90,.1),.12,0))]),f'm_{n}.png')
