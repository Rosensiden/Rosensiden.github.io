"""Glidelås i metall: tenner som griper i hverandre der den er lukket, løse tannrekker der den er åpen, bånd, løper og hempe."""
from plagg import *
def boks(D,navn,c,ax,ay,az,lx,ly,lz,b=.0002,topp=1.):
    """avfaset boks; ax, ay, az er akser, l* er hele mål. topp: hvor mye smalere toppen er i x"""
    hx,hy,hz=lx/2,ly/2,lz/2;V=[];N=[];F=[];o=0;P=np.array([[-1,-1],[1,-1],[1,1],[-1,1]],float)
    def quad(p,n):
        nonlocal o
        V.append(p);N.append(np.repeat(np.array(n,float)[None],4,0));F.append(np.array([[0,1,2],[0,2,3]])+o);o+=4
    b=min(b,hx*.9,hy*.9,hz*.9)
    for a,(h,q,r) in enumerate(((hx,1,2),(hy,2,0),(hz,0,1))):
        for s in(-1,1):
            H=[hx,hy,hz];p=np.zeros((4,3));p[:,a]=s*h;p[:,q]=P[:,0]*(H[q]-b);p[:,r]=P[:,1]*(H[r]-b);n=np.zeros(3);n[a]=s;quad(p,n)
    for a,q in((0,1),(1,2),(2,0)):          # fasede kanter
        H=[hx,hy,hz];r=3-a-q
        for s in(-1,1):
            for t in(-1,1):
                p=np.zeros((4,3));p[0:2,a]=s*H[a];p[0:2,q]=t*(H[q]-b);p[2:4,a]=s*(H[a]-b);p[2:4,q]=t*H[q];p[[0,3],r]=-(H[r]-b);p[[1,2],r]=H[r]-b;n=np.zeros(3);n[a]=s;n[q]=t;quad(p,n/2**.5)
    V=np.concatenate(V);N=np.concatenate(N);F=np.concatenate(F);V[:,0]*=1+(topp-1)*(V[:,1]/ly+.5);A=np.stack([ax,ay,az]);v=c+V@A;n=N@A;g=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]);m=(g*n[F[:,0]]).sum(1)<0;F[m]=F[m][:,::-1];D.ny(navn,v,n,np.zeros((len(v),2)),F)
def ringplate(D,navn,c,ax,ay,az,ytre,indre,h,seg=56):
    """plate med hull: ytre(th), indre(th) er radier; tykkelse h, avrundet"""
    th=np.linspace(0,2*np.pi,seg+1);e=np.stack([np.cos(th),np.sin(th)],1);ro,ri=ytre(th),indre(th);b=min(h*.45,.0006);pr=[(0,-h/2+b),(0,h/2-b),(b*.35,h/2-b*.35),(b,h/2),(-1,h/2),(-1-b*.35,h/2-b*.35),(-1-b,h/2-b),(-1-b,-h/2+b),(-1-b*.35,-h/2+b*.35),(-1,-h/2),(b,-h/2),(b*.35,-h/2+b*.35),(0,-h/2+b)]
    R=[]
    for q,z in pr:
        r=ro-q if q>=0 else ri+b+(q+1);R.append(np.c_[e*r[:,None],np.full(len(th),z)])
    P=np.stack(R);f=grid(len(pr),seg+1);v=c+P.reshape(-1,3)@np.stack([ax,ay,az]);n=vnorm(v,f).reshape(len(pr),seg+1,3);m=nz(n[:,0]+n[:,-1]);n[:,0]=n[:,-1]=m;m=nz(n[0]+n[-1]);n[0]=n[-1]=m
    if (n[3]@az).mean()<0: n=-n
    n=n.reshape(-1,3);D.ny(navn,v,n,np.zeros((len(v),2)),vend(v,n,f))
def kurve(p,L):                            # samlet kant nedenfra og opp: punkt, normal, retning ut i åpningen
    ix=np.concatenate([p.kant[k][::d] for k,d in L]);w=p.sv[ix];w=w[np.r_[True,np.diff(w)!=0]];return p.x[w],p.N[w],p.ut[w]
def jevnk(X,N,O,n,glatt=6):
    from scipy.ndimage import gaussian_filter1d as g1
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))];s=np.linspace(0,l[-1],n);f=lambda a:g1(np.stack([np.interp(s,l,a[:,c]) for c in range(3)],-1),glatt*n/600,axis=0,mode='nearest');return f(X),nz(f(N)),nz(f(O)),l[-1]
def rygg(X):                               # tangent
    return nz(np.gradient(X,axis=0))
def glidelaas(p,D,VL,HL,gb,to_veis=False,stopp=True,vri=.12,loft=0.,P=.0022,tb=1.):
    n=1600;Xv,Nv,Ov,lv=jevnk(*kurve(p,VL),n);Xh,Nh,Oh,lh=jevnk(*kurve(p,HL),n);Ltot=(lv+lh)/2;s=np.linspace(0,Ltot,n);g=np.linalg.norm(Xv-Xh,axis=1);lukk=g<2*gb*1.16+.0008;k=n if lukk.all() else int(np.argmax(~lukk[20:]))+20;sc=s[min(k,n-1)];print('glidelås',round(Ltot,3),'lukket til',round(sc,3),'avstand',np.percentile(g[:max(k-20,5)],[5,50,95]).round(4))
    TN=[];C=(Xv+Xh)/2;w=ss(sc-.004,sc+.016,s)[:,None]          # 0 = lukket, 1 = åpen
    Zv=C*(1-w)+(Xv+Ov*gb)*w;Zh=C*(1-w)+(Xh+Oh*gb)*w;Nc=nz(Nv+Nh);nv=nz(Nc*(1-w)+Nv*w);nh=nz(Nc*(1-w)+Nh*w);lf=.0004+loft
    for Z,N,X,O,sg in((Zv,nv,Xv,Ov,1),(Zh,nh,Xh,Oh,-1)):
        T=rygg(Z);B=nz(np.cross(T,N));B*=np.sign((B*(Z-X)).sum(1).mean())      # B peker fra stoffet mot midten
        q=np.arange(.0012+(P/2 if sg<0 else 0),Ltot-.003,P);i=np.searchsorted(s,q)
        for j in i:
            t=T[j];b=nz(B[j]-t*(B[j]@t));m=np.cross(b,t);m=m if m@N[j]>0 else -m;c=Z[j]+N[j]*lf;TN.append((c,m,b))
        # båndet: fra undersiden av stoffkanten til tennene
        rows=np.stack([X-O*.007-N*.0012,X-O*.001-N*.0011,Z-B*.0012-N*.0006+N*loft,Z-B*.0002-N*.0006+N*loft]);a=np.arange(0,n,4);a=np.r_[a,n-1] if a[-1]!=n-1 else a;R=rows[:,a];r,c_=R.shape[:2];v=R.reshape(-1,3);f=grid(r,c_);nn=vnorm(v,f);nn=nn if (nn.reshape(r,c_,3)*N[a]).sum()>0 else -nn;u=np.stack([np.repeat(np.array([0,.4,.8,1.])[:,None],c_,1),np.repeat(s[a][None],r,0)],-1).reshape(-1,2);D.ny('baand',v,nn,u,vend(v,nn,f))
        # endestopp øverst
        j=n-8;t=T[j];b=nz(B[j]-t*(B[j]@t));m=np.cross(b,t);m=m if m@N[j]>0 else -m;boks(D,'metall',Z[j]+N[j]*lf-b*.0008,b,t,m,.0030,.0042,.0022,.0004)
    # én tann + plasseringen av alle: tegnes som kopier av samme form
    e=np.eye(3);boks(D,'tann',e[0]*-.0014*tb,e[0],e[1],e[2],.0036*tb,.00122,.0018,.00026);boks(D,'tann',e[0]*.0006,e[0],e[1],e[2],.0012,.0016,.0017,.0003)
    TN=np.array(TN);D.tenner=(TN[:,0],TN[:,1],TN[:,2])
    def loeper(j,opp=1.,vr=vri):
        t=nz((rygg(C)[j]))*opp;m=nz(Nc[j]-t*(Nc[j]@t));b=np.cross(t,m);c=C[j]+m*(lf+.0012);X_=lambda x,y,z:c+b*x+t*y+m*z
        boks(D,'loper',X_(0,-.0002,.0006),b,t,m,.0080,.0112,.0015,.0005,topp=1.28);boks(D,'loper',X_(0,-.0002,-.0034),b,t,m,.0076,.0104,.0012,.0004,topp=1.25)
        boks(D,'loper',X_(0,.0008,.0022),b,t,m,.0024,.0098,.0021,.0007);boks(D,'loper',X_(0,.0056,.0010),b,t,m,.0034,.0016,.0026,.0005)
        # hempa henger ned fra løperen
        ned=np.array([0,-1.,0]);ned=nz(ned-m*(ned@m)) if opp>0 else -t;ca,sa=np.cos(vr),np.sin(vr);d=ned*ca+np.cross(m,ned)*sa;e=np.cross(m,d);h=c+m*.0031-t*.0006;tl=nz(d*1.-m*.02)
        for q in(-1,1): boks(D,'loper',h+e*q*.0031+d*.0034,e,d,m,.0017,.0088,.0013,.0004)
        boks(D,'loper',h-d*.0010,e,d,m,.0078,.0016,.0014,.0005);boks(D,'loper',h+d*.0092,e,d,m,.0086,.0050,.0013,.0004,topp=1.12)
        yt=lambda th:np.where(np.sin(th)<0,1.,1.)*(.0056+.0010*np.cos(2*th))
        ringplate(D,'loper',h+d*.0162,e,-d,m,lambda th:1/np.sqrt((np.cos(th)/.0070)**2+(np.sin(th)/.0060)**2),lambda th:1/np.sqrt((np.cos(th)/.0052)**2+(np.sin(th)/.0038)**2),.0013)
    loeper(int(np.searchsorted(s,sc+.001)) if k<n else n-20)
    if to_veis: loeper(int(np.searchsorted(s,.0045)),opp=-1.,vr=-vri*.6)
    elif stopp:
        j=6;t=rygg(C)[j];m=nz(Nc[j]-t*(Nc[j]@t));b=np.cross(t,m);boks(D,'metall',C[j]+m*lf-t*.0010,b,t,m,.0062,.0048,.0024,.0005)
    return dict(C=C,s=s,sc=sc,Nc=Nc)
