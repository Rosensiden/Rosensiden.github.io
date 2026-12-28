"""Gjør simulert stoff om til ferdige plagg: glatt og tett nett, tykkelse i alle åpninger, sømmer, tråd, glidelås, merker og skygge i folder."""
import numpy as np, sys, os, time, json, struct
import scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector as RMI
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
tri=lambda q:np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]])
def grid(r,c): i=np.arange(r*c).reshape(r,c);return tri(np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4))
def vnorm(v,f):
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);N=np.zeros_like(v)
    for k in range(3):
        for c in range(3): N[:,c]+=np.bincount(f[:,k],n[:,c],len(v))
    return nz(N)
def kanter(F):                           # (unike kanter, kantnummer per trekantside, antall trekanter)
    m=len(F);E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);u,i,c=np.unique(E,axis=0,return_inverse=True,return_counts=True);return u,i.ravel().reshape(3,m),c
class Plagg:
    def __init__(s,fn):
        d=np.load(fn,allow_pickle=False);s.x,s.F,s.UV,s.sv,s.del_=d['x'],d['F'],d['UV'],d['sv'],d['delnr'];s.navn=[str(a) for a in d['navn']];s.luke=d['luke'];ix=np.split(d['kantix'],np.cumsum(d['kantn'])[:-1]);s.kant={tuple(str(a).split('/')):i for a,i in zip(d['kantnavn'],ix)}
    def glatt(s,n=4,l=.5,m=-.52):
        u,_,c=kanter(s.sv[s.F]);N=len(s.x);b=np.zeros(N,bool);b[u[c==1].ravel()]=True;I=np.r_[u[:,0],u[:,1]];J=np.r_[u[:,1],u[:,0]];w=np.ones(len(I));ke=np.r_[c==1,c==1];w[b[I]&~ke]=0;A=sp.csr_matrix((w,(I,J)),shape=(N,N));A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1e-9))@A
        for _ in range(n):
            for q in(l,m): N_=vnorm(s.x,s.sv[s.F]);d=A@s.x-s.x;s.x=s.x+q*(N_*(d*N_).sum(1,keepdims=True)*(~b)[:,None]+d*b[:,None])
        return s
    def loop(s):                         # en runde glatt oppdeling (Loop)
        Fw=s.sv[s.F];n=len(s.x);x=s.x;u,ei,c=kanter(Fw);op=np.zeros((len(u),3));
        for k in range(3): o=x[Fw[:,(k+2)%3]];[op.__setitem__((slice(None),q),op[:,q]+np.bincount(ei[k],o[:,q],len(u))) for q in range(3)]
        inn=c==2;a=x[u].sum(1);em=np.where(inn[:,None],a*3/8+op/8,a/2);b=np.zeros(n,bool);b[u[~inn].ravel()]=True
        val=np.bincount(u.ravel(),minlength=n);S=np.zeros((n,3));Sb=np.zeros((n,3))
        for q in range(3):
            S[:,q]=np.bincount(u[:,0],x[u[:,1],q],n)+np.bincount(u[:,1],x[u[:,0],q],n);ub=u[~inn];Sb[:,q]=np.bincount(ub[:,0],x[ub[:,1],q],n)+np.bincount(ub[:,1],x[ub[:,0],q],n)
        be=np.where(val==3,3/16,3/(8*np.maximum(val,1)))[:,None];X=np.where(b[:,None],.75*x+Sb/8,(1-val[:,None]*be)*x+be*S)
        U,eu,cu=kanter(s.F);N=len(s.UV);svm=np.zeros(len(U),int)
        for k in range(3): svm[eu[k]]=n+ei[k]
        # mønsteret deles med samme regel som flaten, så det ikke blir skjevt der nettet er ujevnt
        W=s.UV;ub=U[cu==1];bu=np.zeros(N,bool);bu[ub.ravel()]=True;vu=np.bincount(U.ravel(),minlength=N);Su=np.zeros((N,2));Bu=np.zeros((N,2));ou=np.zeros((len(U),2))
        for q in range(2):
            Su[:,q]=np.bincount(U[:,0],W[U[:,1],q],N)+np.bincount(U[:,1],W[U[:,0],q],N);Bu[:,q]=np.bincount(ub[:,0],W[ub[:,1],q],N)+np.bincount(ub[:,1],W[ub[:,0],q],N)
            for k in range(3): ou[:,q]+=np.bincount(eu[k],W[s.F[:,(k+2)%3],q],len(U))
        bq=np.where(vu==3,3/16,3/(8*np.maximum(vu,1)))[:,None];Wb=.75*W+Bu/8;Wb=np.where((np.linalg.norm(Wb-W,axis=1)>.0004)[:,None],W,Wb);Wn=np.where(bu[:,None],Wb,(1-vu[:,None]*bq)*W+bq*Su);Wm=np.where((cu==2)[:,None],W[U].sum(1)*3/8+ou/8,W[U].sum(1)/2)
        s.UV=np.r_[Wn,Wm];s.del_=np.r_[s.del_,s.del_[U[:,0]]];s.sv=np.r_[s.sv,svm];s.x=np.r_[X,em];F=s.F;a,b_,c_=[N+eu[k] for k in range(3)];s.F=np.concatenate([np.stack([F[:,0],a,c_],1),np.stack([a,F[:,1],b_],1),np.stack([c_,b_,F[:,2]],1),np.stack([a,b_,c_],1)])
        key=U[:,0].astype(np.int64)*N+U[:,1]
        for k_,ix in s.kant.items():
            p,q=np.minimum(ix[:-1],ix[1:]).astype(np.int64),np.maximum(ix[:-1],ix[1:]);j=np.searchsorted(key,p*N+q);o=np.empty(2*len(ix)-1,int);o[::2]=ix;o[1::2]=N+j;s.kant[k_]=o
        return s
    def linje(s,d,k): return s.UV[s.kant[d,k]]
    def flater(s):                        # oppslag fra mønsterpunkt til 3D, per del
        s.oppslag={};
        for i,n in enumerate(s.navn):
            f=s.F[(s.del_[s.F]==i).all(1)];tm=trimesh.Trimesh(np.c_[s.UV*100,np.zeros(len(s.UV))],f,process=False);s.oppslag[n]=(RMI(tm),f)
    def paa(s,d,uv):
        it,f=s.oppslag[d];uv=np.asarray(uv,float);O=np.c_[uv*100,np.ones(len(uv))];ti=it.intersects_first(O,np.tile([0,0,-1.],(len(uv),1)));ok=ti>=0;G=f[np.maximum(ti,0)];a,b,c=[s.UV[G[:,k]] for k in range(3)];D=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
        l1=((b[:,0]-uv[:,0])*(c[:,1]-uv[:,1])-(b[:,1]-uv[:,1])*(c[:,0]-uv[:,0]))/D;l2=((c[:,0]-uv[:,0])*(a[:,1]-uv[:,1])-(c[:,1]-uv[:,1])*(a[:,0]-uv[:,0]))/D;l=np.stack([l1,l2,1-l1-l2],1);w=s.sv[G];return (s.X[w]*l[...,None]).sum(1),nz((s.N[w]*l[...,None]).sum(1)),ok
def avst_linje(P,L):                      # avstand og løpelengde til en brukket linje
    a,b=L[:-1],L[1:];d=b-a;l=np.linalg.norm(d,axis=1);S=np.r_[0,np.cumsum(l)];D=np.full(len(P),9.);T=np.zeros(len(P));t=cKDTree(a);k=min(6,len(a));_,j=t.query(P,k=k);j=j.reshape(len(P),-1)
    for q in range(j.shape[1]):
        for o in(0,-1):
            i=np.clip(j[:,q]+o,0,len(a)-1);u=np.clip(((P-a[i])*d[i]).sum(1)/np.maximum(l[i]**2,1e-18),0,1);e=np.linalg.norm(P-(a[i]+d[i]*u[:,None]),axis=1);m=e<D;D[m]=e[m];T[m]=(S[i]+l[i]*u)[m]
    return D,T
KODE=dict(stoff=0,ribb=1,krage=2,mans=3,slag=4)
class Deler:
    def __init__(s): s.M={}
    def ny(s,n,v,nn,t,f,c=None):
        M=s.M.setdefault(n,dict(v=[],n=[],t=[],f=[],c=[]));o=sum(len(a) for a in M['v']);M['v'].append(np.asarray(v,float));M['n'].append(np.asarray(nn,float));M['t'].append(np.asarray(t,float));M['f'].append(np.asarray(f,int)+o);M['c'].append(np.ones((len(v),4)) if c is None else np.asarray(c,float))
    def ferdig(s): s.D={n:{k:np.concatenate(v) for k,v in M.items()} for n,M in s.M.items()};return s.D
def vend(v,n,f): g=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);return f if (g*n[f].mean(1)).sum()>=0 else f[:,::-1]
def skall(p,D,tykk=.003,tykkr=.004,inn=.06,kode=lambda n:0,somfri=(),navn='stoff',ekstra=None,ytre=0.,vrengt=()):
    """ytterside, avrundet kant i alle åpninger og innside et stykke innover. vrengt: deler som er brettet ned, så man ser begge sider"""
    Fw=p.sv[p.F];x=p.x;n=len(x);N=vnorm(x,Fw);kd=np.array([kode(a) for a in p.navn]);kv=kd[p.del_];rib=np.zeros(n);np.maximum.at(rib,p.sv,(kv>0).astype(float))
    u,ei,c=kanter(Fw);A=sp.csr_matrix((np.ones(2*len(u)),(np.r_[u[:,0],u[:,1]],np.r_[u[:,1],u[:,0]])),shape=(n,n));dg=np.maximum(np.asarray(A.sum(1)).ravel(),1);r=rib.copy()
    for _ in range(3): r=(r+(A@r)/dg)/2
    t=(tykk+(tykkr-tykk)*r)/2;p.t=t;p.N=N;p.X=x+N*(t+ytre)[:,None]
    # avstand til nærmeste søm, i mønsteret
    sd=np.full(len(p.UV),9.)
    for (d,k),ix in p.kant.items():
        if (d,k) in somfri or k in somfri: continue
        m=np.nonzero(p.del_==p.navn.index(d))[0];e,_=avst_linje(p.UV[m],p.UV[ix]);sd[m]=np.minimum(sd[m],e)
    for d,L in (ekstra or []): m=np.nonzero(p.del_==p.navn.index(d))[0];e,_=avst_linje(p.UV[m],np.asarray(L));sd[m]=np.minimum(sd[m],e)
    p.sd=sd;vr=np.isin(p.del_,[p.navn.index(a) for a in vrengt]);cc=lambda i,inni:np.stack([np.ones(len(i)),np.ones(len(i)),(kv[i]*2+np.where(vr[i],0,inni))/32.+.004,np.clip(sd[i]/.016,0,1)],1)
    al=np.arange(len(p.UV));T=lambda uv:(uv+1)/2;D.ny(navn,p.X[p.sv],N[p.sv],T(p.UV),p.F,cc(al,0))
    # åpninger
    b=u[c==1];be=np.zeros(n,bool);be[b.ravel()]=True
    if len(b)==0: return
    L=np.linalg.norm(x[u[:,0]]-x[u[:,1]],axis=1);W=sp.csr_matrix((L,(u[:,0],u[:,1])),shape=(n,n));W=W+W.T;ds=dijkstra(W,indices=np.nonzero(be)[0],min_only=True,limit=inn);p.kantavst=ds
    U,eu,cu=kanter(p.F);o=np.zeros((n,3));ou=np.zeros((len(p.UV),2));kl=[]
    for k in range(3):
        m=np.nonzero(c[ei[k]]==1)[0];i,j,h=p.F[m,k],p.F[m,(k+1)%3],p.F[m,(k+2)%3];wi,wj,wh=p.sv[i],p.sv[j],p.sv[h];e=x[wj]-x[wi];q=nz(np.cross(e,N[wi]+N[wj]));q*=np.sign((q*((x[wi]+x[wj])/2-x[wh])).sum(1))[:,None]
        for a in(wi,wj): np.add.at(o,a,q)
        eu_=p.UV[j]-p.UV[i];qu=nz(np.stack([eu_[:,1],-eu_[:,0]],1));qu*=np.sign((qu*((p.UV[i]+p.UV[j])/2-p.UV[h])).sum(1))[:,None]
        for a in(i,j): np.add.at(ou,a,qu)
        kl.append(np.stack([i,j],1))
    kl=np.concatenate(kl);o=nz(o-N*(o*N).sum(1,keepdims=True));ou=nz(ou);p.ut=o;p.apne=kl;vi=np.unique(kl);nr=np.full(len(p.UV),-1);nr[vi]=np.arange(len(vi));w=p.sv[vi];th=np.radians([90,58,28,0,-28,-58,-90]);V=[];NN=[];TT=[]
    for a in th: d=N[w]*np.sin(a)+o[w]*np.cos(a);V.append(x[w]+N[w]*ytre+d*t[w][:,None]);NN.append(d);TT.append(T(p.UV[vi]+ou[vi]*((np.pi/2-a)*t[w])[:,None]))
    m=len(vi);f=[];
    for r_ in range(len(th)-1): a,b_=nr[kl[:,0]]+r_*m,nr[kl[:,1]]+r_*m;f+=[np.stack([b_,a,a+m],1),np.stack([b_,a+m,b_+m],1)]
    V=np.concatenate(V);NN=np.concatenate(NN);f=np.concatenate(f);C=np.tile(cc(vi,0),(len(th),1));C[:,3]=1;D.ny(navn,V,NN,np.concatenate(TT),vend(V,NN,f),C)
    # innsiden
    ok=np.isfinite(ds[Fw]).all(1);fi=p.F[ok];vi=np.unique(fi);nr=np.full(len(p.UV),-1);nr[vi]=np.arange(len(vi));w=p.sv[vi];k=ss(inn*.55,inn*.97,ds[w]);X=x[w]+N[w]*(ytre-t[w]*(1-k)+(t[w]-.0007)*k)[:,None];D.ny(navn,X,-N[w],T(p.UV[vi]),nr[fi][:,::-1],cc(vi,1))
def patch(p,D,navn,d,c,b,h,vri=0.,loft=.0005,nu=26,nv=10,inni=False):
    """lite merke som følger stoffet: midtpunkt c, bredde b, høyde h i mønsteret"""
    X,Y=np.meshgrid(np.linspace(-.5,.5,nu),np.linspace(-.5,.5,nv));ca,sa=np.cos(vri),np.sin(vri);uv=np.stack([X*b*ca-Y*h*sa,X*b*sa+Y*h*ca],-1).reshape(-1,2)+c;q,n,ok=p.paa(d,uv);n=np.repeat(nz(n.mean(0))[None],len(n),0)*.5+n*.5;n=nz(n);t2=np.interp(0,[0],[p.t.mean()])
    v=q-n*(2*t2+loft) if inni else q+n*loft;T=np.c_[X.ravel()+.5,.5-Y.ravel()];n=-n if inni else n
    if inni: T[:,0]=1-T[:,0]
    f=grid(nv,nu);D.ny(navn,v,n,T,vend(v,n,f));return ok.all()
def res(p,s):
    p=np.asarray(p,float);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];k=max(2,int(round(l[-1]/s))+1);x=np.linspace(0,l[-1],k);return np.stack([np.interp(x,l,p[:,c]) for c in range(p.shape[1])],-1)
def tang2(p): return nz(np.gradient(p,axis=0))
def sting(p,D,d,L,av=0.,navn='sting',hw=.0009,loft=.00018,rng=np.random.default_rng(3),steg=.003):
    """tråd langs en linje i mønsteret, flyttet av meter til venstre for retningen"""
    L=res(L,steg);t=tang2(L);n2=np.c_[-t[:,1],t[:,0]];L=L+n2*av;a,na,o1=p.paa(d,L+n2*hw);b,nb,o2=p.paa(d,L-n2*hw);ok=o1&o2
    if ok.sum()<3: return
    n=nz(na+nb);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))]+rng.uniform(0,.04);v=np.stack([a+n*loft,b+n*loft],1).reshape(-1,3);nn=np.stack([n,n],1).reshape(-1,3);T=np.stack([np.c_[s,np.zeros(len(s))],np.c_[s,np.ones(len(s))]],1).reshape(-1,2);i=np.nonzero(ok[:-1]&ok[1:])[0];f=np.concatenate([np.stack([2*i,2*i+1,2*i+3],1),np.stack([2*i,2*i+3,2*i+2],1)]);D.ny(navn,v,nn,T,vend(v,nn,f))
_ao={}
def _aojob(a):
    v,n,sd=a;it=_ao['it'];R=_ao['r'];nr=_ao['n'];g=np.pi*(3-5**.5);i=np.arange(nr)+.5;r=np.sqrt(i/nr);sph=np.c_[r*np.cos(g*i),r*np.sin(g*i),np.sqrt(1-i/nr)];t=nz(np.cross(np.where(np.abs(n[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]),n));b=np.cross(n,t);ro=np.random.default_rng(sd).uniform(0,6.28,len(v))[:,None];t,b=t*np.cos(ro)+b*np.sin(ro),-t*np.sin(ro)+b*np.cos(ro);out=np.zeros(len(v))
    for s in sph:
        d=t*s[0]+b*s[1]+n*s[2];O=v+n*.0009;loc,ri,_=it.intersects_location(O,d,multiple_hits=False);q=np.full(len(v),9.);q[ri]=np.linalg.norm(loc-O[ri],axis=1);out+=np.clip(q/R,0,1)**.5
    return out/nr
def skygge(D,navn=('stoff',),R=.30,nr=48,blokk=None,glatt=2,okkl=None):
    """skygge i kroker: r = siden normalen peker, g = baksiden"""
    import multiprocessing as mp
    A=D.D;v=[];f=[];o=0
    for n in (okkl or [k for k in A if k not in('sting','trens')]): v.append(A[n]['v']);f.append(A[n]['f']+o);o+=len(A[n]['v'])
    if blokk is not None: v.append(blokk[0]);f.append(blokk[1]+o)
    _ao['it']=RMI(trimesh.Trimesh(np.concatenate(v),np.concatenate(f),process=False));_ao['r']=R;_ao['n']=nr;J=[];I=[]
    for n in navn:
        q=np.array_split(np.arange(len(A[n]['v'])),max(1,len(A[n]['v'])//8000))
        for i in q:
            J.append((A[n]['v'][i],A[n]['n'][i],1));I.append((n,0,i))
            if n=='stoff': J.append((A[n]['v'][i],-A[n]['n'][i],2));I.append((n,1,i))
    with mp.get_context('fork').Pool(4) as po:
        for (n,c,i),a in zip(I,po.map(_aojob,J,chunksize=1)): A[n]['c'][i,c]=a
    if glatt and 'stoff' in navn:            # støy fra strålene jevnes ut over naboene
        F=A['stoff']['f'];n=len(A['stoff']['v']);u,_,_=kanter(F);M=sp.csr_matrix((np.ones(2*len(u)),(np.r_[u[:,0],u[:,1]],np.r_[u[:,1],u[:,0]])),shape=(n,n));dg=np.maximum(np.asarray(M.sum(1)).ravel(),1)[:,None]
        for _ in range(glatt): A['stoff']['c'][:,:2]=(A['stoff']['c'][:,:2]+(M@A['stoff']['c'][:,:2])/dg)/2
def skriv(fn,A,flytt=(0,0,0),tenner=None):
    buf=bytearray();bv=[];ac=[];ms=[];nd=[];mt=[]
    def add(a,ct,ty,tgt,mm=False,nm=False):
        while len(buf)%4: buf.append(0)
        bv.append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes,target=tgt));x=dict(bufferView=len(bv)-1,componentType=ct,count=len(a) if ty!='SCALAR' else a.size,type=ty)
        if nm: x['normalized']=True
        if mm: x['min']=a.min(0).tolist();x['max']=a.max(0).tolist()
        ac.append(x);buf.extend(a.tobytes());return len(ac)-1
    for n,M in A.items():
        at=dict(POSITION=add((M['v']+flytt).astype('f4'),5126,'VEC3',34962,True),NORMAL=add(M['n'].astype('f4'),5126,'VEC3',34962),TEXCOORD_0=add(M['t'].astype('f4'),5126,'VEC2',34962))
        if 'c' in M: at['COLOR_0']=add((M['c'].clip(0,1)*255+.5).astype('u1'),5121,'VEC4',34962,nm=True)
        ms.append(dict(name=n,primitives=[dict(attributes=at,indices=add(M['f'].astype('u4').ravel(),5125,'SCALAR',34963),material=len(mt))]));mt.append(dict(name=n));nd.append(dict(name=n,mesh=len(ms)-1))
    if tenner is not None:                  # ett punkt per tann: midtpunkt, retning ut og retning på tvers
        c,m,b=tenner;at=dict(POSITION=add((c+flytt).astype('f4'),5126,'VEC3',34962,True),NORMAL=add(m.astype('f4'),5126,'VEC3',34962),TANGENT=add(np.c_[b,np.ones(len(b))].astype('f4'),5126,'VEC4',34962));ms.append(dict(name='tenner',primitives=[dict(attributes=at,mode=0,material=len(mt))]));mt.append(dict(name='tenner'));nd.append(dict(name='tenner',mesh=len(ms)-1))
    j=dict(asset=dict(version='2.0',generator='rosensiden'),scene=0,scenes=[dict(nodes=list(range(len(nd))))],nodes=nd,meshes=ms,materials=mt,accessors=ac,bufferViews=bv,buffers=[dict(byteLength=len(buf))])
    s=json.dumps(j).encode();s+=b' '*(-len(s)%4);buf.extend(b'\0'*(-len(buf)%4));open(fn,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(s)+len(buf))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(buf),b'BIN\0')+bytes(buf))
