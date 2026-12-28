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
def dressmann():                           # kragen er brettet ned, og splitten har en strikket kant
    p,D,P=start('dressmann');skall(p,D,tykk=.0030,tykkr=.0038,inn=.105,kode=lambda a:{'ribb':1,'mans':1,'krage':2}.get(a.split('_')[0],0),somfri=('ned','topp','glid_v','glid_h','glid_b'),vrengt=('krage',));nakkemerke(p,D,P);return p,D
def strikk(n):
    p,D,P=start(n);skall(p,D,tykk=P.get('tykk',.0030),tykkr=P.get('tykkr',.0042),kode=lambda a:{'ribb':1,'mans':1,'hals':2,'krage':2}.get(a.split('_')[0],0),somfri=('ned','topp'));nakkemerke(p,D,P);return p,D
if __name__=='__main__':
    for n in sys.argv[1:]:
        t=time.time();p,D=globals()[n]() if n in('scuba','teddy','ellos','dressmann','luca','luca_under') else strikk(n);A=D.ferdig();skygge(D,navn=[k for k in A if k not in('merke','broderi','tann')],okkl=[k for k in A if k not in('sting','trens','tann')]);skriv(f'raa_{n}.glb',A,tenner=getattr(D,'tenner',None));print(n,{k:len(v['v']) for k,v in A.items()},round(time.time()-t,1),'s')
        if os.environ.get('VIS'):
            fg=dict(stoff=(.62,.55,.48),metall=(.85,.85,.85),loper=(.9,.9,.92),baand=(.4,.36,.32),merke=(.95,.95,.95),broderi=(.1,.1,.1),sting=(.45,.38,.32),trens=(.45,.38,.32));A.pop('tann',0);dd=[(S['v'],S['f'],S['c'][:,:1]*np.array([fg[k]]),S['n']) for k,S in A.items()]
            vis.rad(vis.mange([(dd,dict(az=a,maal=m,hoyde=h,st=(620,560),el=e,ao=0)) for a,m,h,e in((0,(0,1.2,0),.8,5),(0,(0,1.40,.1),.16,10),(10,(0,1.53,.07),.12,20),(0,(0,.90,.1),.12,0))]),f'm_{n}.png')
