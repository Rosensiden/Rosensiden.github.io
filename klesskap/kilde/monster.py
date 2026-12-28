"""Mønster til gensere og T-skjorter: forstykke, bakstykke, ermer, ribb og krage som flate deler i meter, og hvor de henger før de sys."""
from stoff import *
from scipy.ndimage import gaussian_filter, maximum_filter, distance_transform_edt as edt
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
class Kropp:
    """kroppen i startstillingen, til å henge delene rundt"""
    def __init__(s,fn='bane_over.npy',meta='bane_over.npz'):
        d=np.load(meta);s.lo=d['lo'];s.h=float(d['h']);s.J=d['J'];s.F=np.load(fn);A=s.F[0];n=A.shape;s.z=s.lo[2]+(np.arange(n[2])+.5)*s.h
        s.kart={}
        for fr in(True,False):
            I=A<.024;m=I.any(2);k=np.where(m,(n[2]-1-I[:,:,::-1].argmax(2)) if fr else I.argmax(2),0);Z=s.z[k];y=s.lo[1]+(np.arange(n[1])+.5)*s.h;x=np.abs(s.lo[0]+(np.arange(n[0])+.5)*s.h)
            m&=(y[None]<1.56);i=edt(~m,return_distances=False,return_indices=True);Z=np.where(m,Z,.012+(Z[i[0],i[1]]-.012)*.35)
            Z=(maximum_filter(Z,5) if fr else -maximum_filter(-Z,5));s.kart[fr]=gaussian_filter(Z,2.2)
    def zf(s,x,y,foran):
        K=s.kart[foran];a=np.clip((x-s.lo[0])/s.h-.5,0,K.shape[0]-1.001);b=np.clip((y-s.lo[1])/s.h-.5,0,K.shape[1]-1.001);i=a.astype(int);j=b.astype(int);f=a-i;g=b-j
        return (K[i,j]*(1-f)+K[i+1,j]*f)*(1-g)+(K[i,j+1]*(1-f)+K[i+1,j+1]*f)*g
bue=lambda n:np.linspace(0,1,n)
def hermite(p0,p1,t0,t1,n=40):
    t=np.linspace(0,1,n)[:,None];p0,p1,t0,t1=[np.asarray(v,float) for v in(p0,p1,t0,t1)];return (2*t**3-3*t**2+1)*p0+(t**3-2*t**2+t)*t0+(-2*t**3+3*t**2)*p1+(t**3-t**2)*t1
def genser(K,P):
    """P: mål i meter (halve bredder). Gir (deler, sømmer, luker, info)"""
    g=lambda k,d=0.:P.get(k,d);br,L,sk,skr=P['bryst'],P['lengde'],P['skulder'],g('skraa',.045);nb,hf,hb=P['hals'],P['halsf'],g('halsb',.022);ad=P['ermhull'];kr=g('krok',.022);fb=g('fald',br);yH=P.get('yh',1.532);zip_=g('zip',0.);hel=bool(g('hel',False));gb=g('gb',.0055)
    # ---- for- og bakstykke, garmentets venstre side = +x
    def side(hd):
        hals=hermite((nb,0),(0,-hd),(-.01*g('hrund',1.),-hd*1.75),(-nb*1.7,0),50)       # HPS -> midten
        skul=np.array([(sk,-skr),(nb,0)]);und=np.array([br,-skr-ad]);erm=hermite(und,(sk,-skr),((sk-br)*1.0-kr*1.6,ad*.22),(kr*.9,ad*1.15),60);sid=hermite((fb,-L),und,(0,(L-skr-ad)*.9),((br-fb)*.4,(L-skr-ad)*.9),40);return hals,skul,erm,sid
    M=lambda p:np.asarray(p)*[-1,1]
    H,S,E,D=side(hf);Hb,_,Eb,Db=side(hb)
    rag=g('raglan',None)                   # (foran, bak): så langt fra skulderen møter raglansømmen halsen. None = vanlig isatt erme
    if rag:
        def skraa(p0,p1): d=np.asarray(p1)-p0;return hermite(p0,p1,(d[0]*1.30,d[1]*.40),(d[0]*.80,d[1]*1.25),60)
        def kutt(h,a): l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(h,axis=0),axis=1))];q=np.array([np.interp(a,l,h[:,k]) for k in(0,1)]);return np.r_[[q],h[l>a+1e-4]]
        H,Hb=kutt(H,rag[0]),kutt(Hb,rag[1]);E,Eb=skraa(E[0],H[0]),skraa(Eb[0],Hb[0])
    dl={};som=[];luk=[]
    pf=lambda fr:(lambda uv:(lambda x,y:np.c_[x,y,K.zf(x,y,fr)])(uv[:,0]*(1 if fr else -1),yH+uv[:,1]))
    nedre=-L;slaa=g('slaa',0.)
    if slaa>0:                             # åpen krage: v-hals med en strikket kant på hver side, der den venstre ligger over den høyre nederst
        ga,yt=g('vtopp',(.083,-.050));vd=g('vdyp',.085);q=slaa/2
        for _ in range(40): th=np.arctan((ga-q)/vd);q=slaa/(2*np.cos(th))
        yz=yt-vd;TL,BL,BR,Q,TI=[np.array(a) for a in((ga,yt),(q,yz),(-q,yz),(0,yz+q/np.tan(th)),(ga-2*q,yt))];Hz=hermite((nb,0),TL,(-.001,yt*.8),((ga-nb)*2.2,yt*.9),24)
        kf=[('fald',[(-fb,-L),(fb,-L)]),('side_v',D),('erm_v',E),('sk_v',S),('hals_v',Hz),('glid_v',[TL,BL]),('glid_b',[BL,BR]),('glid_h',[BR,M(TL)]),('hals_h',M(Hz)[::-1]),('sk_h',M(S)[::-1]),('erm_h',M(E)[::-1]),('side_h',M(D)[::-1])]
        dl['foran']=dict(kanter=kf,plass=pf(True));fk={k:('foran',k) for k in('hals_v','hals_h','sk_v','sk_h','erm_v','erm_h','side_v','side_h')};fa=[('foran','fald')]
        for s,m,pk in(('v',1.,[('ytre',BL,TL),('topp',TL,TI),('fri',TI,Q),('under',Q,BR),('bunn',BR,BL)]),('h',-1.,[('ytre',M(TL),BR),('under',BR,Q),('fri',Q,M(TI)),('topp',M(TI),M(TL))])):
            c_,s_=np.cos(th),np.sin(th)*m;o=BL if m>0 else BR;R=np.array([[c_,-s_],[s_,c_]])      # egne akser, så ribben følger kanten
            dl['slaa_'+s]=dict(kanter=[(k,(np.array([a,b_])-o)@R.T) for k,a,b_ in pk],plass=(lambda uv,R=R,o=o,f=pf(True):f(uv@R+o)),bov=lambda uv:np.full(len(uv),2.),vekt=lambda uv:np.full(len(uv),g('ribbvekt',1.5)))
        som+=[(('foran','glid_v'),('slaa_v','ytre')),(('foran','glid_h'),('slaa_h','ytre')),(('foran','glid_b'),('slaa_v','bunn')),(('slaa_v','under'),('slaa_h','under'))]
    elif zip_>0 and not hel:
        ga=g('apen',gb);i=np.nonzero(H[:,0]<ga)[0][0];Hz=np.r_[H[:i],[[ga,np.interp(-ga,-H[:,0],H[:,1])]]];yz=-hf-zip_      # apen: halve åpningen øverst når splitten er v-formet
        kf=[('fald',[(-fb,-L),(fb,-L)]),('side_v',D),('erm_v',E),('sk_v',S),('hals_v',Hz),('glid_v',[Hz[-1],(gb,yz)]),('glid_b',[(gb,yz),(-gb,yz)]),('glid_h',[(-gb,yz),M(Hz[-1])]),('hals_h',M(Hz)[::-1]),('sk_h',M(S)[::-1]),('erm_h',M(E)[::-1]),('side_h',M(D)[::-1])]
        dl['foran']=dict(kanter=kf,plass=pf(True));luk.append((('foran','glid_v'),('foran','glid_h'),2*gb))
        fk={'hals_v':('foran','hals_v'),'hals_h':('foran','hals_h'),'sk_v':('foran','sk_v'),'sk_h':('foran','sk_h'),'erm_v':('foran','erm_v'),'erm_h':('foran','erm_h'),'side_v':('foran','side_v'),'side_h':('foran','side_h')};fa=[('foran','fald')]
    elif hel:
        i=np.nonzero(H[:,0]<gb)[0][0];Hz=np.r_[H[:i],[[gb,np.interp(-gb,-H[:,0],H[:,1])]]]
        dl['foran_v']=dict(kanter=[('fald',[(gb,-L),(fb,-L)]),('side_v',D),('erm_v',E),('sk_v',S),('hals_v',Hz),('glid_v',[Hz[-1],(gb,-L)])],plass=pf(True))
        dl['foran_h']=dict(kanter=[('fald',[(-fb,-L),(-gb,-L)]),('glid_h',[(-gb,-L),M(Hz[-1])]),('hals_h',M(Hz)[::-1]),('sk_h',M(S)[::-1]),('erm_h',M(E)[::-1]),('side_h',M(D)[::-1])],plass=pf(True))
        luk.append((('foran_v','glid_v'),('foran_h','glid_h'),2*gb));fk={k:('foran_'+k[-1],k) for k in('hals_v','hals_h','sk_v','sk_h','erm_v','erm_h','side_v','side_h')};fa=[('foran_v','fald'),('foran_h','fald')]
    else:
        dl['foran']=dict(kanter=[a for a in[('fald',[(-fb,-L),(fb,-L)]),('side_v',D),('erm_v',E),('sk_v',S),('hals',np.r_[H,M(H)[::-1][1:]]),('sk_h',M(S)[::-1]),('erm_h',M(E)[::-1]),('side_h',M(D)[::-1])] if not(rag and a[0][:2]=='sk')],plass=pf(True))
        fk={k:('foran',k) for k in('hals','sk_v','sk_h','erm_v','erm_h','side_v','side_h')};fa=[('foran','fald')]
    dl['bak']=dict(kanter=[a for a in[('fald',[(-fb,-L),(fb,-L)]),('side_h',Db),('erm_h',Eb),('sk_h',S),('hals',np.r_[Hb,M(Hb)[::-1][1:]]),('sk_v',M(S)[::-1]),('erm_v',M(Eb)[::-1]),('side_v',M(Db)[::-1])] if not(rag and a[0][:2]=='sk')],plass=pf(False))
    for s in 'vh': som+=[(fk['side_'+s],('bak','side_'+s))]+([] if rag else [(fk['sk_'+s],('bak','sk_'+s))])
    # ---- ermer
    W,wm,Le=P['ermb'],P['ermm'],P['erml'];mal=(lengde(E)+lengde(Eb))/2*g('ermlett',1.)
    def topp(hc,n=60): return hermite((W/2,-hc),(0,0),(-W*.30,hc*.35),(-W*.62,0),n)
    a,b=.005,.30
    for _ in range(40):
        c=(a+b)/2
        if lengde(topp(c))<mal: a=c
        else: b=c
    hc=c;T=topp(hc)
    if rag:
        Ls=float(np.hypot(sk-nb,skr))*g('raglanl',1.);wf,wb=rag[0]*g('raglanb',.92),rag[1]*g('raglanb',.92);lin=lambda w,hc,t:skraa(np.array([W/2,-hc]),np.array([w,t]))
        a,b=.03,.32
        for _ in range(40):
            hc=(a+b)/2
            if lengde(lin(wb,hc,Ls))<lengde(Eb): a=hc
            else: b=hc
        a,b=Ls-.12,Ls+.04
        for _ in range(40):
            tf=(a+b)/2
            if lengde(lin(wf,hc,tf))<lengde(E): a=tf
            else: b=tf
        Tr=dict(f=lin(wf,hc,tf),b=lin(wb,hc,Ls));T=Tr['b']
    sid=hermite((wm/2,-Le),(W/2,-hc),(0,(Le-hc)*.7),((W-wm)*.30,(Le-hc)*.8),50);info=dict(hc=hc,ermtopp=T,W=W,Le=Le)
    ku=np.maximum
    def akse(J,m):                         # punkt og retning s meter ut langs armen
        P0,P1,P2=J;l1=np.linalg.norm(P1-P0);l2=np.linalg.norm(P2-P1);d1,d2=(P1-P0)/l1,(P2-P1)/l2
        def f(s):
            t=ss(l1-.05,l1+.05,s)[:,None];d=nz(d1*(1-t)+d2*t);p=np.where((s<l1)[:,None],P0+d1*s[:,None],P1+d2*(s-l1)[:,None]);return p,d
        return f
    for s,m,J in(('v',1.,K.J[0][:3]),('h',-1.,K.J[0][3:])):
        A=akse(J,m);st=np.array([m*sk,yH-skr,.01]);s0=(st-J[0])@nz(J[1]-J[0])+g('erminn',.0)
        def plass(uv,A=A,m=m,s0=s0,cuff=False):
            v=-uv[:,1];w=np.interp(v,[0,hc,Le],[W,W,wm]) if not cuff else np.full(len(uv),wm);fi=uv[:,0]/(w/2)*np.pi;p,d=A(s0+v);up=nz(np.cross(np.array([0,0,1.]),d)*m);r=ku(w/(2*np.pi),.030)*(1.0);r=r[:,None]
            if rag and not cuff: t=ss(0,1,np.clip(-v/Ls,0,1))[:,None];p=p-up*t*(r-.016)+np.array([0,.014,0])*np.sin(np.pi*np.clip(-v/Ls,0,1))[:,None]   # over skulderen ligger stoffet flatt inn mot halsen
            return p+r*(np.cos(fi)[:,None]*up-m*np.sin(fi)[:,None]*np.array([0,0,1.]))
        # u>0 er bak på venstre erme, foran på høyre
        hoy,ven=('b','f') if s=='v' else ('f','b');T2=T;kt=[('mans',[(-wm/2,-Le),(wm/2,-Le)]),('und_'+hoy,sid),('topp_'+hoy,T2),('topp_'+ven,M(T2)[::-1]),('und_'+ven,M(sid)[::-1])]
        if rag: th,tv=Tr[hoy],Tr[ven];kt[2:4]=[('topp_'+hoy,th),('hals',[th[-1],M(tv)[-1]]),('topp_'+ven,M(tv)[::-1])]
        n='erme_'+s;dl[n]=dict(kanter=kt,plass=plass);som+=[(fk['erm_'+s],(n,'topp_f')),(('bak','erm_'+s),(n,'topp_b')),((n,'und_b'),(n,'und_f'))]
        rm=g('ribbm',0.)
        if rm>0:                           # mansjett
            kx=g('krympm',.74);w=wm;q=[('ned',[(-w/2,-rm),(w/2,-rm)]),('h',[(w/2,-rm),(w/2,0)]),('opp',[(w/2,0),(-w/2,0)]),('v',[(-w/2,0),(-w/2,-rm)])]
            dl['mans_'+s]=dict(kanter=q,plass=(lambda uv,pl=plass:pl(np.c_[uv[:,0],uv[:,1]-Le],cuff=True)),sx=(lambda uv,kx=kx,rm=rm:kx+(1-kx)*ss(-.012,0,uv[:,1])*.6),bov=lambda uv:np.full(len(uv),g('ribbstiv',3.)),vekt=lambda uv:np.full(len(uv),g('ribbvekt',1.5)))
            som+=[((n,'mans'),('mans_'+s,'opp')),(('mans_'+s,'h'),('mans_'+s,'v'))]
    # ---- ribb nederst
    rf=g('ribbf',0.)
    if rf>0:
        kx=g('krympf',.80);sx=lambda uv:kx+(1-kx)*ss(-.014,0,uv[:,1])*.6;eg=dict(sx=sx,bov=lambda uv:np.full(len(uv),g('ribbstiv',3.)),vekt=lambda uv:np.full(len(uv),g('ribbvekt',1.5)))
        stk=[('foran',-fb,fb,True)] if not hel else [('foran_v',gb,fb,True),('foran_h',-fb,-gb,True)]
        for n,a,b,fr in stk+[('bak',-fb,fb,False)]:
            r='ribb_'+n;q=[('ned',[(a,-rf),(b,-rf)]),('h',[(b,-rf),(b,0)]),('opp',[(b,0),(a,0)]),('v',[(a,0),(a,-rf)])];dl[r]=dict(kanter=q,plass=(lambda uv,p=pf(fr):p(np.c_[uv[:,0],uv[:,1]-L])),**eg);som.append(((n,'fald'),(r,'opp')))
        if hel: som+=[(('ribb_foran_v','h'),('ribb_bak','v')),(('ribb_foran_h','v'),('ribb_bak','h'))];luk.append((('ribb_foran_v','v'),('ribb_foran_h','h'),2*gb))
        else: som+=[(('ribb_foran','h'),('ribb_bak','v')),(('ribb_foran','v'),('ribb_bak','h'))]
    # ---- hals: ribbekant, eller høy krage som er åpen foran
    def kantpkt(kl):                       # 3D-linje langs en eller flere halskanter på det plasserte plagget (motsatt vei av kanten)
        o=[]
        for d,k in kl: p=np.asarray(dict(dl[d]['kanter'])[k],float)[::-1];o.append(dl[d]['plass'](jevn(p,60)))
        return o
    staa=g('staa',0.)                      # krage som er brettet ned: så høyt står den før bretten
    def ring(linjer,ls,opp,inn):
        X=np.concatenate(linjer);S_=np.concatenate([np.linspace(a,b,61) for a,b in zip(np.r_[0,np.cumsum(ls)[:-1]],np.cumsum(ls))])
        c=X.mean(0)
        def f(uv):
            p=np.stack([np.interp(uv[:,0],S_,X[:,k]) for k in range(3)],-1);r=nz((c-p)*[1,0,1]);v=uv[:,1:2]
            if staa: return p+np.minimum(v,staa)*(r*.25+np.array([0,.97,0]))+np.maximum(v-staa,0)*(-r*.80+np.array([0,-.60,0]))
            return p+v*(r*inn+np.array([0,opp,0]))
        return f
    hh=P['kraget'];kh=g('krymph',.90);kt=g('krympt',kh)
    eg=dict(sx=lambda uv:kh+(kt-kh)*np.clip(uv[:,1]/hh,0,1),bov=lambda uv:np.full(len(uv),g('kragestiv',4.)),vekt=lambda uv:np.full(len(uv),g('ribbvekt',1.5)))
    if slaa>0:
        kl=[('slaa_v','topp'),('foran','hals_v'),('bak','hals'),('foran','hals_h'),('slaa_h','topp')];l=[lengde(dict(dl[a]['kanter'])[k]) for a,k in kl];S_=np.r_[0,np.cumsum(l)];Lk=S_[-1];sp,sn=g('spiss',0.),g('spissn',0.)
        dl['krage']=dict(kanter=[(f'b{i+1}',[(S_[i],0),(S_[i+1],0)]) for i in range(5)]+[('ende_h',[(Lk,0),(Lk+sp,hh+sn)]),('topp',[(Lk+sp,hh+sn),(Lk*.72,hh),(Lk*.28,hh),(-sp,hh+sn)]),('ende_v',[(-sp,hh+sn),(0,0)])],plass=ring(kantpkt(kl),l,.93,.30),**eg)
        som+=[(a,('krage',f'b{i+1}')) for i,a in enumerate(kl)]
    elif zip_>0 or hel:
        l1=lengde(dict(dl[fk['hals_v'][0]]['kanter'])['hals_v']);l2=lengde(dict(dl['bak']['kanter'])['hals']);Lk=2*l1+l2;sp,sn=g('spiss',0.),g('spissn',0.);q=[('b1',[(0,0),(l1,0)]),('b2',[(l1,0),(l1+l2,0)]),('b3',[(l1+l2,0),(Lk,0)]),('glid_h',[(Lk,0),(Lk+sp,hh+sn)]),('topp',[(Lk+sp,hh+sn),(Lk*.72,hh),(Lk*.28,hh),(-sp,hh+sn)]),('glid_v',[(-sp,hh+sn),(0,0)])]
        dl['krage']=dict(kanter=q,plass=ring(kantpkt([fk['hals_v'],('bak','hals'),fk['hals_h']]),[l1,l2,l1],.93,.30),**eg);som+=[(fk['hals_v'],('krage','b1')),(('bak','hals'),('krage','b2')),(fk['hals_h'],('krage','b3'))];luk.append((('krage','glid_v'),('krage','glid_h'),2*gb))
    elif rag:
        kl=[('foran','hals'),('erme_v','hals'),('bak','hals'),('erme_h','hals')];l=[lengde(dict(dl[a]['kanter'])[k]) for a,k in kl];S_=np.r_[0,np.cumsum(l)];Lk=S_[-1]
        dl['hals_ring']=dict(kanter=[(f'b{i+1}',[(S_[i],0),(S_[i+1],0)]) for i in range(4)]+[('h',[(Lk,0),(Lk,hh)]),('topp',[(Lk,hh),(0,hh)]),('v',[(0,hh),(0,0)])],plass=ring(kantpkt(kl),l,.75,.62),**eg)
        som+=[(a,('hals_ring',f'b{i+1}')) for i,a in enumerate(kl)]+[(('hals_ring','h'),('hals_ring','v'))]
    else:
        l1=lengde(dict(dl['foran']['kanter'])['hals']);l2=lengde(dict(dl['bak']['kanter'])['hals'])
        for n,l in(('foran',l1),('bak',l2)):
            q=[('ned',[(0,0),(l,0)]),('h',[(l,0),(l,hh)]),('topp',[(l,hh),(0,hh)]),('v',[(0,hh),(0,0)])];dl['hals_'+n]=dict(kanter=q,plass=ring(kantpkt([(n,'hals')]),[l],.75,.62),**eg);som.append(((n,'hals'),('hals_'+n,'ned')))
        som+=[(('hals_foran','h'),('hals_bak','v')),(('hals_foran','v'),('hals_bak','h'))]
    for d_,l_ in g('linjer',{}).items(): dl[d_]['linje']=l_
    return dl,som,luk,info
