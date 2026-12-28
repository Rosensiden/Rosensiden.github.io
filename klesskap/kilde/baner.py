"""Avstandsfelt for kroppen mens den beveger seg. Klærne sys på med armene ut, så senkes armene (overdel).
Buksa sitter på mens hofter og knær bøyes og rettes ut igjen."""
from flate import *
import multiprocessing as mp, sys
UTE=dict(HVILE,skulder=0,arm=50,armz=0,alb=4,albx=48,hx=48,hz=4,finger=(0,4,2))
def bland(a,b,t): return {k:(tuple(x+(y-x)*t for x,y in zip(a[k],b[k])) if isinstance(a[k],tuple) else a[k]+(b[k]-a[k])*t) for k in a}
H=.006
OVER=(np.array([-.84,.60,-.26]),np.array([.84,1.80,.31])); UNDER=(np.array([-.33,-.03,-.42]),np.array([.33,1.26,.42]))
def felt(a):
    """a=(stilling, boks) -> felt; kroppen står med føttene på gulvet i hvilestillingen"""
    p,(lo,hi)=a;V,G=felt.VG;R=Rigg(V,G);X=still(R,V,p);X[:,1]-=felt.y0
    if 'loft' in p: X=X+np.array(p['loft'])
    X,Q=cc(X,np.array(G['body']));n=np.round((hi-lo)/H).astype(int);return avstand(X,vis.tri(Q),lo,n,H,bånd=.040,tett=.0025).astype(np.float32)
def start():
    V,G=figur(ekstra=FORM);R=Rigg(V,G);felt.VG=(V,G);felt.y0=still(R,V,HVILE)[:13380,1].min();return R,V,G
def mykt(t): return t*t*(3-2*t)
if __name__=='__main__':
    t=time.time();R,V,G=start()
    K=[bland(UTE,HVILE,u) for u in np.linspace(0,1,13)]
    with mp.get_context('fork').Pool(4) as po: F=po.map(felt,[(k,OVER) for k in K],chunksize=1)
    F=np.stack(F);np.save('bane_over.npy',F);print('overdel',F.shape,round(time.time()-t,1),'s')
    # ledd i hver stilling, til å legge ermene rundt armene
    J=[]
    for k in K:
        still(R,V,k);J.append([R.ledd(n)-[0,felt.y0,0] for n in('upperarm01.L','lowerarm01.L','wrist.L','upperarm01.R','lowerarm01.R','wrist.R')])
    np.savez('bane_over.npz',lo=OVER[0],h=H,J=np.array(J));print(np.array(J)[0].round(3),np.array(J)[-1].round(3))
