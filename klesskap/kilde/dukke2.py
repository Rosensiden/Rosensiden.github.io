from dukke import *
nz=vis.nz
def rett(a,b):                          # minste rotasjon a -> b
    a=nz(np.asarray(a,float));b=nz(np.asarray(b,float));v=np.cross(a,b);s=np.linalg.norm(v);c=a@b
    return np.eye(3) if s<1e-9 else rot(v,np.arctan2(s,c))
def still(R,V,p):
    """p: vinkler i grader. arm: ut fra kroppen, armz: fram, alb: framover i albuen, albx: ut, vri: håndflatens vridning, ben: beinas helning"""
    ut={};A={}
    def sett(k,Rw):                      # ønsket verdensrotasjon for bein k
        q=R.par[k];Rp=A.get(q)
        while Rp is None: q=R.par[q];Rp=A.get(q) if q else np.eye(3)
        ut[k]=Rp.T@Rw;A[k]=Rw
    A['root']=np.eye(3)
    for s,m in(('L',1.),('R',-1.)):
        S=0 if s=='L' else 1;g=lambda n:(p[n][S] if isinstance(p[n],(tuple,list)) and len(p[n])==2 else p[n]);r=np.radians
        # skulder
        kl=rot([0,0,1],m*r(g('skulder')));sett(f'clavicle.{s}',kl);sett(f'shoulder01.{s}',kl)
        d0=R.h[f'lowerarm01.{s}']-R.h[f'upperarm01.{s}'];d=np.array([m*np.sin(r(g('arm'))),-np.cos(r(g('arm'))),np.sin(r(g('armz')))])
        Ru=rett(kl@d0,d)@kl;Ru=rot(d,m*r(g('armvri')))@Ru;sett(f'upperarm01.{s}',Ru);sett(f'upperarm02.{s}',Ru)
        f0=R.h[f'wrist.{s}']-R.h[f'lowerarm01.{s}'];f=np.array([m*np.sin(r(g('albx'))),-np.cos(r(g('albx')))*np.cos(r(g('alb'))),np.sin(r(g('alb')))]);Rf=rett(Ru@f0,f)@Ru
        sett(f'lowerarm01.{s}',Rf);Rf2=rot(f,m*r(g('vri')*.5))@Rf;sett(f'lowerarm02.{s}',Rf2)
        Rh=rot(f,m*r(g('vri')*.5))@Rf2
        h0=R.h[f'finger3-1.{s}']-R.h[f'wrist.{s}'];h=np.array([m*np.sin(r(g('hx'))),-np.cos(r(g('hx')))*np.cos(r(g('hz'))),np.sin(r(g('hz')))]);Rh=rett(Rh@h0,h)@Rh;sett(f'wrist.{s}',Rh)
        # fingre: bøyes rundt aksen på tvers av håndflaten
        a=Rh@(R.h[f'finger2-1.{s}']-R.h[f'finger5-1.{s}']);tv=nz(a)
        fl=nz(np.cross(tv,Rh@nz(R.h[f'finger3-1.{s}']-R.h[f'wrist.{s}'])))   # normal på håndflaten
        for i in range(2,6):
            for j,b in enumerate(g('finger')):
                k=f'finger{i}-{j+1}.{s}';q=R.par[k];Rp=None
                while Rp is None and q: Rp=A.get(q);q=R.par[q]
                Rq=rot(tv,-m*r(b*(1+.12*(i-2))))@Rp;sett(k,rot(fl,m*r(p['samle'][i-2]))@Rq if j==0 else Rq)
        for j,b in enumerate(g('tommel')):
            k=f'finger1-{j+1}.{s}';sett(k,rot(fl,-m*r(b))@A[f'finger1-{j}.{s}' if j else f'wrist.{s}'])
        # bein
        l0=R.h[f'foot.{s}']-R.h[f'upperleg01.{s}'];l=np.array([m*np.sin(r(g('ben'))),-np.cos(r(g('ben'))),np.sin(r(g('benz')))]);Rl=rett(l0,l);Rl=rot([0,1,0],m*r(g('tut')*.6))@Rl
        sett(f'upperleg01.{s}',Rl);sett(f'upperleg02.{s}',Rl);sett(f'foot.{s}',rot([0,1,0],m*r(g('tut'))))
    for k,v in p.get('rygg',{}).items(): sett(k,rot([1,0,0],np.radians(v)))
    return R.pos(V,ut)
HVILE=dict(skulder=-3,arm=13,armz=-4,armvri=0,alb=14,albx=6,vri=0,hx=2,hz=10,finger=(5,11,7),tommel=(-14,-4,4),samle=(5,1,-4,-10),ben=0,benz=-1,tut=7)
HODE=[('head/head-oval',.3)]
EK=[]
def figur(musk=.25,tynn=.15,ekstra=EK,H=1.80,**k):
    V,G=lag(musk,tynn,ekstra=ekstra);b=V[:13380];sk=H/np.ptp(b[:,1]);V=V*sk;V[:,1]-=V[:13380,1].min();return V,G
if __name__=='__main__':
    import sys
    V,G=figur();f=vis.tri(G['body']);R=Rigg(V,G);X=still(R,V,HVILE)[:13380];X[:,1]-=X[:,1].min();print('høyde',np.ptp(X[:,1]))
    for k in('foot.L','foot.R','lowerleg01.L','upperleg01.L','wrist.L'): print(k,R.ledd(k).round(3))
    for y in(1.12,1.10,1.087,1.07,1.05,1.02,.98,.94,.90): print(y,omkrets(X,f,y)[:3])
    c=(.8,.78,.75);vis.rad([vis.bilde([(X,f,c)],az=a,maal=(0,.92,0),hoyde=2.0) for a in(0,40,90,180)],'d1.png')
    vis.rad([vis.bilde([(X,f,c)],az=a,maal=(.27,.86,.05),hoyde=.42,st=(600,600)) for a in(0,45,90,-60)],'d1h.png')
