from sew import *
import cairo
rng=np.random.default_rng(3);mm=PPM/1000
def px(p): p=np.asarray(p)*PPM; return np.c_[p[:,0],PY-p[:,1]]
def surf(): 
    s=cairo.ImageSurface(cairo.FORMAT_A8,PX,PY);c=cairo.Context(s);c.set_line_join(cairo.LINE_JOIN_ROUND);return s,c
def arr(s): s.flush();return np.frombuffer(s.get_data(),np.uint8).reshape(PY,s.get_stride())[:,:PX].astype(np.float32)/255
def path(c,p):
    p=px(p);c.move_to(*p[0]);[c.line_to(*q) for q in p[1:]]
def blur(a,s): return cv2.GaussianBlur(a,(0,0),s*mm)
class Lay: 
    def __init__(s): s.s,s.c=surf()
    def a(s): return arr(s.s)
stL,grL,ribL,ribD,edL,shL,upL=[Lay() for _ in range(7)]
def off(p,dist): # forskyv polylinje, + = venstre for retningen
    p=np.asarray(p);t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-12;return p+np.c_[-t[:,1],t[:,0]]*dist/1000
def res(p,step=.0015):
    p=np.asarray(p);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=max(3,int(s[-1]/step));x=np.linspace(0,s[-1],n);return np.c_[np.interp(x,s,p[:,0]),np.interp(x,s,p[:,1])]
def stitch(p,w=.85,dash=2.7,gap=.75):
    p=res(p);c=grL.c;c.set_source_rgba(1,1,1,1);c.set_dash([]);c.set_line_width(1.7*mm);path(c,p);c.stroke()
    c=stL.c;c.set_source_rgba(1,1,1,1);c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_line_width(w*mm);c.set_dash([(dash-w)*mm,(gap+w)*mm]);path(c,p);c.stroke()
def line(L,p,w,a=1.): L.c.set_dash([]);L.c.set_source_rgba(1,1,1,a);L.c.set_line_width(w*mm);path(L.c,res(p));L.c.stroke()
def ribs(p,w,space=3.3,amp=1.,slant=.5):
    p=res(p,.0004);t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-12;n=np.c_[-t[:,1],t[:,0]]
    i=0.
    while i<len(p):
        k=int(i);h=w/2000*rng.uniform(.7,1.05);sl=slant*rng.uniform(.4,1.4)*h
        a=p[k]-n[k]*h-t[k]*sl;b=p[k]+n[k]*h+t[k]*sl
        for L,o in((ribL,0),(ribD,space*.5)):
            q=np.array([a,b])+t[k]*o/1000;c=L.c;c.set_dash([]);c.set_source_rgba(1,1,1,amp*rng.uniform(.25,1));c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_line_width(space*rng.uniform(.3,.55)*mm);path(c,q);c.stroke()
        i+=space*rng.uniform(.65,1.5)/.4
def fill(L,p,a=1.): L.c.set_source_rgba(1,1,1,a);path(L.c,p);L.c.close_path();L.c.fill()
def edge(p,out): # slitt lys kant + mørk skygge på utsiden (out = +1 venstre / -1 høyre)
    line(edL,off(p,-out*.5),1.3);line(shL,off(p,out*1.3),2.1)
def bartack(p,w=1.9): 
    c=stL.c;c.set_dash([]);c.set_source_rgba(1,1,1,1);c.set_line_cap(cairo.LINE_CAP_BUTT);c.set_line_width(w*mm);path(c,res(p));c.stroke()
inn=lambda k,col,nx:(lambda e,i:e+(i-e)/np.linalg.norm(i-e,axis=1,keepdims=True)*nx/1000)
def ins(k,rows,col,dist): # innover fra panelkant
    e=T[k][rows,col];i=T[k][rows,1 if col==0 else -2];return e+(i-e)/np.linalg.norm(i-e,axis=1,keepdims=True)*dist/1000
LEG=slice(0,L2+1);TOP=slice(L2,-1);ALL=slice(0,-1)
for k in range(4):
    front=k%2==0
    # hem
    h=T[k][0];h=h[np.argsort(h[:,0])]
    stitch(h+[0,.0125]);ribs(h+[0,.0062],12,4.2,.9,.8);line(edL,h+[0,.0006],1.8);line(shL,h+[0,.0146],2)
    # ytre søm
    line(edL,ins(k,ALL,-1,.7),1.6,.6);line(shL,ins(k,ALL,-1,2.6),2,.5);ribs(ins(k,ALL,-1,3.5),6,6,.28,.2)
    # innersøm
    if front:
        stitch(ins(k,LEG,0,1.6));stitch(ins(k,LEG,0,7.6));ribs(ins(k,LEG,0,4.6),6.5,3.4,.9)
        line(edL,ins(k,LEG,0,8.6),1.1,.8);line(shL,ins(k,LEG,0,10),2.2,.8)
    else: line(shL,ins(k,LEG,0,1),1.8,.6)
# --- front
A=PN[0];B=PN[2]
# gylf på høyre side sett forfra
e=ins(0,TOP,0,.4);line(edL,ins(0,TOP,0,.8),1.8)
stitch(ins(0,TOP,0,2.2));stitch(ins(0,slice(L2,L2+26),0,8.2))
line(shL,ins(2,TOP,0,1.2),2.6,.7)
for o in(0,-8.5):
    stitch(A.uv(curve([(384+o,118),(384+o,220),(383+o,320),(381+o,356),(372+o*.95,392+o*.3),(352+o*.7,420+o),(324,436+o*1.6)])))
flyp=A.uv(curve([(388,118),(387,320),(385,358),(375,396),(354,425),(322,441)]))
ribs(A.uv(curve([(380,130),(379,320),(375,362)])),8,4.5,1.,.2)
fill(upL,np.r_[A.uv(curve([(320,118),(320,441)])),flyp[::-1]])
line(shL,off(flyp,1.2),2.2,.8)
# slitasje over skjulte knapper
for cy in(170,222,274,326): 
    for n_ in range(5):
        a_=rng.uniform(326,350);b_=cy+rng.uniform(-20,20);l_=rng.uniform(8,22);h_=rng.uniform(-7,7)
        for s,L in((0,ribL),(4.5,ribD)): line(L,A.uv(curve([(a_,b_+s),(a_+l_/2,b_+h_/2+rng.uniform(-3,3)+s),(a_+l_,b_+h_+s)])),rng.uniform(1.6,3.),rng.uniform(.25,.6))
bartack(A.uv(curve([(322,404),(341,402)])));bartack(A.uv(curve([(323,436),(324,424)])),1.6)
pk={2:[(151,118),(149,140),(141,166),(124,190),(98,211),(62,225),(15,233)],0:[(490,112),(493,138),(503,164),(524,188),(554,207),(590,219),(640,226)]}
for k,p in pk.items():
    q=PN[k].uv(curve(p));o=1 if k==0 else -1
    # posepose (innenfor åpningen) ligger lavere
    s=-o
    line(edL,off(q,s*.6),1.7);line(shL,off(q,-s*1.8),3.4,1.)
    stitch(off(q,s*2.2));stitch(off(q,s*8.6));ribs(off(q,s*5.4),7.5,3.3,1.);line(shL,off(q,s*10.4),2,.6);line(edL,off(q,s*9.4),1,.5)
    if k==2: opn=q;osd=s
fillpk={}
for k,p in pk.items():
    c=[(p[0][0],95),(15 if k==2 else 640,95)];q=np.r_[PN[k].uv(curve(p)),PN[k].uv(curve(c[::-1]))];fillpk[k]=q
low=Lay();[fill(low,q) for q in fillpk.values()]
# myntlomme
coin=[(24,128),(98,139),(97,196),(80,216),(40,227),(20,230)]
def clipin(fn): 
    for L in(stL,grL,ribL,ribD,edL,shL): L.c.save();path(L.c,fillpk[2]);L.c.close_path();L.c.clip()
    fn();[L.c.restore() for L in(stL,grL,ribL,ribD,edL,shL)]
coL=Lay()
def cn():
    t=B.uv(curve([(20,127),(60,132),(98,139)],80));s=B.uv(curve([(98,139),(96,230)],80))
    line(edL,t,1.6);line(edL,s,1.4);line(shL,off(t,1.8),2.4);line(shL,off(s,1.8),2.4)
    stitch(off(t,-5.5));stitch(off(s,-1.8));stitch(off(s,-7.2));ribs(off(t,-2.8),5,3.2,.9);ribs(off(s,-4.5),5,3.6,.8)
clipin(cn);coL.c.save();path(coL.c,fillpk[2]);coL.c.close_path();coL.c.clip();fill(coL,B.uv([(18,127),(60,132),(98,139),(96,240),(18,240)]));coL.c.restore()
# --- bak
for k in(1,3):
    s=ins(k,TOP,0,1);
    # bakre midtsøm: fold på ene siden
    if k==3: stitch(ins(k,TOP,0,2));stitch(ins(k,TOP,0,8));ribs(ins(k,TOP,0,5),6.5,3.3,.95);line(edL,ins(k,TOP,0,9),1.1,.8);line(shL,ins(k,TOP,0,10.6),2.4,.9)
    else: line(shL,ins(k,TOP,0,1.4),2.6,.9)
Yk={3:[(327,184),(270,178),(190,165),(110,157),(20,160)],1:[(327,184),(385,177),(465,164),(545,155),(634,157)]}
lp={3:[(30,264),(120,252),(213,243),(206,370),(195,495),(115,552),(38,511)],1:[(422,250),(520,245),(622,263),(618,380),(612,507),(545,550),(440,498)]}
# bak-fotoet: cx speilet: panel 1 (+x) ligger til venstre sett bakfra
swap={1:3,3:1}
Yk={swap[k]:v for k,v in Yk.items()};lp={swap[k]:v for k,v in lp.items()}
pkB=Lay()
arcs={1:[[(33,406),(45,428),(66,440),(86,432),(96,418)],[(99,438),(112,422),(134,407),(160,398),(201,397)]],3:[[(432,397),(470,395),(497,404),(520,420),(533,438)],[(538,420),(550,434),(568,442),(592,430),(615,402)]]}
for k in(1,3):
    y=PN[k].uv(curve(Yk[k]));sg_=1 if y[-1,0]>y[0,0] else -1
    stitch(off(y,sg_*1.6));stitch(off(y,-sg_*4.6));ribs(off(y,-sg_*1.5),7,3.3,1.);line(edL,off(y,-sg_*6),1.4);line(shL,off(y,-sg_*7.8),3,1.)
    # lommen tegnes i ekte mål (meter) ut fra øvre, indre hjørne
    o0=PN[k].uv([(213,243) if k==1 else (424,247)])[0];sx=-1 if k==1 else 1
    loc=lambda p,o0=o0,sx=sx:np.c_[o0[0]+sx*np.asarray(p,float)[:,0],o0[1]-np.asarray(p,float)[:,1]]
    TI,TO,BO,TP,BI=(0,0),(.146,.013),(.139,.150),(.071,.176),(.006,.146)
    poly=np.array([TI,TO,BO,TP,BI,TI]);cen=loc([(.07,.08)])[0]
    fill(pkB,loc(poly))
    def cl(fn,m=.0):
        for L in(stL,grL,ribL,ribD,edL,shL): L.c.save();path(L.c,loc(poly));L.c.close_path();L.c.clip()
        fn();[L.c.restore() for L in(stL,grL,ribL,ribD,edL,shL)]
    segs=[curve([TI,(.073,.005),TO],60)]+[curve([poly[j],poly[j+1]],60) for j in range(1,5)]
    for q0 in segs:
        q=loc(q0);nn=off(q,1)-q;o=1 if (nn[30]@(q[30]-cen))>0 else -1
        line(edL,off(q,-o*.5),1.6);line(shL,off(q,o*2.),3.2)
    def inner():
        for j,q0 in enumerate(segs):
            q=loc(q0);nn=off(q,1)-q;o=1 if (nn[30]@(q[30]-cen))>0 else -1
            if j==0: stitch(off(q,-o*10));ribs(off(q,-o*5),9,4.2,.8,.2);line(shL,off(q,-o*11.6),1.6,.5)
            else: stitch(off(q[6:],-o*1.8));stitch(off(q[4:-4],-o*8));ribs(off(q,-o*5),6.5,3.5,.9,.2)
        for a in arcs[1]:
            q=loc(curve([((213-c)/183*.146,(d-243)/309*.176) for c,d in a]));stitch(off(q,1.7),.8);stitch(off(q,-1.7),.8)
    cl(inner)
    bartack(loc([(.0005,.0016),(.011,.0024)]),2.2);bartack(loc([(.135,.0132),(.1455,.0144)]),2.2)
# --- linning og hemper: egne remser helt til høyre i atlaset
BX=W0+.004;BWID=.036;LX=BX+BWID+.006;LWID=.013;BLEN=1.12;LLEN=.075
vy=np.c_[np.zeros(400),np.linspace(.004,BLEN,400)]
for o in(2,10.5,34): stitch(vy+[BX+o/1000,0])
ribs(vy+[BX+.0062,0],8,3.4,1.);line(edL,vy+[BX+.0005,0],1.6);line(edL,vy+[BX+.0358,0],1.8);line(shL,vy+[BX+.0125,0],2,.6)
for j in range(520): # små krøller på linningen
    a=rng.uniform(.01,BLEN);b=rng.uniform(.011,.033);h=rng.uniform(.002,.007);sl=rng.uniform(-1.1,1.1);c0=rng.uniform(-.0015,.0015)
    p=np.array([[BX+b-h,a-h*sl],[BX+b,a+c0],[BX+b+h,a+h*sl]]);w_=rng.uniform(1.2,2.6);am=rng.uniform(.12,.5)
    line(ribL,p,w_,am);line(ribD,p+[0,.0022],w_,am)
for o in(2.6,10.4): stitch(vy[vy[:,1]<LLEN+.004]*1+[LX+o/1000,0])
line(edL,np.array([[LX+.0004,0],[LX+.0004,LLEN+.006]]),1.5);line(edL,np.array([[LX+.0126,0],[LX+.0126,LLEN+.006]]),1.5);ribs(np.array([[LX+.0065,.004],[LX+.0065,LLEN+.003]]),7,3.6,.9)
for v in(.0075,LLEN-.002): bartack(np.array([[LX+.001,v],[LX+.012,v]]),2)
# =============== høyde (mm) og slitasje
st=stL.a();gr=grL.a();rl=blur(ribL.a(),.55);rd=blur(ribD.a(),.55);ed=edL.a();sh=shL.a()
def noise(sx,sy,seed):
    r=np.random.default_rng(seed);f=max(1,int(min(sx,sy)*mm/2.5));a=r.standard_normal((PY//f+2,PX//f+2)).astype(np.float32)
    a=cv2.GaussianBlur(a,(0,0),sigmaX=sx*mm/f,sigmaY=sy*mm/f);a=cv2.resize(a,(a.shape[1]*f,a.shape[0]*f),interpolation=cv2.INTER_CUBIC)[:PY,:PX];return a/a.std()
crk=noise(2.2,2.2,1);big=noise(14,20,2);cloud=noise(4,6,5);slub=noise(.35,16,3);slubw=noise(9,.35,4);fine=noise(.38,1.1,6);
H=.55*blur(upL.a(),.5)-.7*blur(low.a(),.6)+.6*blur(coL.a(),.5)+.8*blur(pkB.a(),.5)
seamy=np.clip(blur(np.maximum(rl,rd),3)*1.6,0,1)
H+=.42*(rl-rd)+.22*blur(st,.12)-.28*blur(gr,.35)+.25*blur(ed,.5)-.25*blur(sh,1.)+.07*crk*(1+1.5*seamy)+.035*cloud
# vask
def wash(q,front):
    x=np.abs(q[...,0]);y=q[...,1];t=(.036-y)/1.07;d=-y
    cx=(shape.Xo(d)+shape.Xi(d))/2;hw=(shape.Xo(d)-shape.Xi(d))/2;a=(x-cx)/hw;g=lambda v,c,s:np.exp(-((v-c)/s)**2)
    if front:
        top=np.where(t<.45,.17,.145);w=.40+.29*g(t,.45,top)*g(a,-.05,.66)+.09*g(t,.40,.12)-.09*g(t,.74,.09)-.05*g(t,.92,.07)-.13*np.abs(a)**3*(t>.05)+.05*g(t,.09,.03)*(a>.2)
        for i in range(5):
            c=.128+.027*i+(x/.17)*(-.012+.012*i)+.004*np.sin(x*60+i);r=np.clip((x-.035)/.03,0,1)*np.clip((.178-x)/.05,0,1)
            w=w+r*(.060*g(t,c,.0055)-.060*g(t,c+.0095,.005))*(1+.35*np.sin(x*90+i*1.7))
    else:
        w=.41+.17*g(t,.19,.10)*g(a,.0,.8)-.07*g(t,.35,.05)+.13*g(t,.44,.10)*g(a,.0,.7)-.05*g(t,.62,.06)-.02*g(t,.9,.1)-.10*np.abs(a)**3+.04*g(t,.05,.03)
        for i in range(5): c=.565+.022*i+.01*np.sin(a*3+i*2);w=w+np.clip(1-np.abs(a),0,1)*(.045*g(t,c,.004)-.04*g(t,c+.009,.004))
    return w
Wm=np.full((PY//8,PX//8),.42,np.float32);gy,gx=np.mgrid[0:PY//8,0:PX//8];gu=(gx+.5)*8/PPM;gv=(PY-(gy+.5)*8)/PPM
for k in range(4):
    w=wash(Q[k],k%2==0);uv=T[k];sel=(gu>uv[...,0].min()-.006)&(gu<uv[...,0].max()+.006)
    v=LI(uv.reshape(-1,2),w.ravel())(gu[sel],gv[sel]);m=np.isnan(v)
    if m.any(): v[m]=NI(uv.reshape(-1,2),w.ravel())(gu[sel][m],gv[sel][m])
    Wm[sel]=v
Wm=cv2.resize(Wm,(PX,PY),interpolation=cv2.INTER_CUBIC)
bandm=np.zeros((PY,PX),np.float32);bandm[:,int((BX-.002)*PPM):]=1;Wm=Wm*(1-bandm)+(.46+.05*noise(9,30,9))*bandm
hp=H-blur(H,3.)
W=Wm+.016*big+.014*cloud+.030*slub+.005*slubw+.036*fine+.30*(rl-rd)+.26*blur(ed,.35)-.21*blur(sh,.6)+.10*hp-.10*blur(gr,.3)*(1-st)
W=np.clip(W,0,1)
cav=np.clip(1-.55*blur(sh,1.)-.35*rd-.3*blur(gr,.3)*(1-st)+.05*rl,0,1)
gyh=cv2.Sobel(H,cv2.CV_32F,0,1,ksize=3)/8*mm;gxh=cv2.Sobel(H,cv2.CV_32F,1,0,ksize=3)/8*mm
n=np.dstack([-gxh,gyh,np.ones_like(H)]);n/=np.linalg.norm(n,axis=2,keepdims=True)
cv2.imwrite('nrm.png',(n[...,::-1]*127.5+128).clip(0,255).astype(np.uint8))
cv2.imwrite('msk.png',(np.dstack([cav,st,W])*255+.5).astype(np.uint8))   # R=slitasje G=tråd B=hulrom
json.dump(dict(BX=BX,BWID=BWID,LX=LX,LWID=LWID,LLEN=LLEN,PX=PX,PY=PY,AW=AW),open('atlas.json','w'))
