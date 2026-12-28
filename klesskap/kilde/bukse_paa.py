"""Buksa på dukken: samme mønster og samme nett som buksa i skapet, men nå faller den over hoftene, beina og føttene til figuren."""
import numpy as np, sys, os, time, re, numba as nb
SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'shape.py')
LO=np.array([-.36,-.04,-.24]);HF=.005;NF=(144,236,96)
ny='''
@nb.njit(fastmath=True,inline='always')
def tri_(A,fx,fy,fz):
    i=int(fx);j=int(fy);k=int(fz);a=fx-i;b=fy-j;c=fz-k
    return (((A[i,j,k]*(1-c)+A[i,j,k+1]*c)*(1-b)+(A[i,j+1,k]*(1-c)+A[i,j+1,k+1]*c)*b)*(1-a)+((A[i+1,j,k]*(1-c)+A[i+1,j,k+1]*c)*(1-b)+(A[i+1,j+1,k]*(1-c)+A[i+1,j+1,k+1]*c)*b)*a)
@nb.njit(fastmath=True)
def sdf(x,y,z,J):
    fx=(x-(%r))/%r-.5;fy=(y-(%r))/%r-.5;fz=(z-(%r))/%r-.5;n0,n1,n2=J.shape
    if fx<0 or fy<0 or fz<0 or fx>=n0-1 or fy>=n1-1 or fz>=n2-1: return .04,0,0.,0.
    return tri_(J,fx,fy,fz),0,0.,0.
'''%(float(LO[0]),HF,float(LO[1]),HF,float(LO[2]),HF)
def modul():
    s=open(SRC).read();a=s.index('@nb.njit(fastmath=True)\ndef sdf(');b=s.index('def pose(');s=s[:a]+ny.strip('\n')+'\n'+s[b:];s=s.replace('e=5e-4;gx=','e=2.5e-3;gx=').replace('else pose','else pose');s=s.split("if __name__=='__main__':")[0]
    M={};exec(compile(s,'shape_d','exec'),M);return M
sk=lambda y:np.interp(y,[-1.1,-1.0,-.8,-.6,-.4,-.2,-.1,0,.05],[-.018,-.018,-.025,-.02,.012,.034,.040,.055,.058])
def felt():
    from flate import avstand
    fn='bane_under.npy'
    if os.path.exists(fn): return np.load(fn)
    d=np.load('dukke_ra.npz');v,f=d['v'],d['f'];F=avstand(v,f,LO,np.array(NF),HF,bånd=.035,tett=.0022).astype(np.float64);np.save(fn,F);return F
if __name__=='__main__':
    nb.set_num_threads(int(os.environ.get('TR','4')));t=time.time();inn=sys.argv[1];ut=sys.argv[2];Y0=float(os.environ.get('Y0','1.080'));M=modul();F=felt();print('felt',F.shape,round(time.time()-t,1))
    d=np.load(inn)
    def x0(s):
        X=np.zeros((s.n,3))
        for k,i in enumerate(s.ids): X[i]=d[f'arr_{k}']
        return X
    S=M['Sim'](M['Net'](float(os.environ.get('K','1'))),x0=x0);print('nett',S.n)
    def flytt(X): X=X.copy();X[:,0]*=np.interp(X[:,1],[-.16,-.03],[1.,.965]);X[:,2]+=sk(X[:,1]);X[:,1]+=Y0;return X
    X=flytt(S.x);fest=S.w==0;print('linning x',X[fest,0].min(),X[fest,0].max(),'z',X[fest,2].min(),X[fest,2].max())
    # linningen skal ligge så vidt utenpå magen
    def sd(p):
        f=((p-LO)/HF-.5);f=np.clip(f,0,np.array(NF)-1.001);i=f.astype(int);a,b,c=(f-i).T;i,j,k=i.T;return (((F[i,j,k]*(1-c)+F[i,j,k+1]*c)*(1-b)+(F[i,j+1,k]*(1-c)+F[i,j+1,k+1]*c)*b)*(1-a)+((F[i+1,j,k]*(1-c)+F[i+1,j,k+1]*c)*(1-b)+(F[i+1,j+1,k]*(1-c)+F[i+1,j+1,k+1]*c)*b)*a)
    P=X[fest];dd=sd(P);print('avstand linning',np.percentile(dd,[0,5,25,50,75,95,100]).round(4))
    for _ in range(30):
        dd=sd(P);e=2.5e-3;g=np.stack([sd(P+[e,0,0])-dd,0*dd,sd(P+[0,0,e])-dd],-1);g/=np.linalg.norm(g,axis=1,keepdims=True)+1e-9;m=np.where(dd<.004,.004-dd,np.where(dd>.0085,.0085-dd,0));P=P+g*(m*.4)[:,None]
    X[fest]=P;dd=sd(P);print('avstand linning etter',np.percentile(dd,[0,5,25,50,75,95,100]).round(4))
    hh=(.0043*190/S.N.NL)**2;M['plast'](S.x,S.B,S.Bc,0.,float(os.environ.get('MINNE','.6')),200*hh)   # folder som har satt seg i stoffet blir med
    S.x=X;S.xs[:]=0;S.v[:]=0;S.x[~fest]+=0
    steg=M['steg'];Ba=S.Bk/1.1e-4;sub=14;dt=1/60/sub
    def kjor(T,damp,mu=.25,pl=None):
        hh=(.0043*190/S.N.NL)**2
        for k in range(int(T*60)):
            for q in range(sub): steg(S.x,S.v,S.w,S.ch,S.chp,S.R,S.cc,S.ccp,S.L,S.Lr,S.La,S.Lp,S.B,S.Bc,Ba,S.Bp,F,F,dt,9.81,damp,S.xs,mu,1.5,.0022)
            if pl: M['plast'](S.x,S.B,S.Bc,pl[0]*hh,pl[1],pl[2]*hh)
    kjor(.4,.98);kjor(.8,.9975,pl=(30.,.05,70.));print('falt',round(time.time()-t,1),np.abs(S.v).mean());kjor(.6,.99);kjor(.3,.96);print('ferdig',round(time.time()-t,1),np.abs(S.v).mean())
    # skjelving fra simuleringen glattes bort uten at foldene krymper
    import scipy.sparse as sp
    I=np.r_[S.L[:,0],S.L[:,1]];J=np.r_[S.L[:,1],S.L[:,0]];A=sp.csr_matrix((np.ones(len(I)),(I,J)),shape=(S.n,S.n));A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A;fri=(~fest)[:,None]
    for q in range(5):
        for l in(.55,-.57): S.x=S.x+fri*l*(A@S.x-S.x)
    dd=sd(S.x);m=dd<.0015;print('for nær kroppen etter glatting',m.sum())
    S.Ps=[S.x[i] for i in S.ids];S.lagre(ut)
    x=S.x;dd=sd(x[::7]);print('nærmest kroppen',np.percentile(dd,[0,1,5]).round(4),'laveste punkt',x[:,1].min())
