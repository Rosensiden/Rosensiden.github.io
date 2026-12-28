"""Regner ut hvilke deler av figuren som alltid er skjult av klærne, og legger det i fargene på figuren:
g = under alle gensere, b = under buksene, a = under T-skjorta. Kjøres etter fig.py og når plaggene er laget.
Kameraet kommer aldri rett under eller rett over, så de retningene regnes ikke med."""
import sys,time,multiprocessing as mp
from flate import *
import plagg,trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector as RMI
from pakketsjekk import les
GENSERE='cubus merino barkley selected ellos scuba teddy dressmann'.split();S={}
def retn(n):
    k=np.arange(n)+.5;z=1-2*k/n;p=np.pi*(1+5**.5)*k;r=np.sqrt(1-z*z);return np.c_[r*np.cos(p),r*np.sin(p),z]
def jobb(a):
    i,V,N=a;ut=np.ones(len(V),bool);R=retn(260)
    for k in range(0,len(V),4000):
        v=V[k:k+4000];n=N[k:k+4000];D=np.broadcast_to(R,(len(v),260,3));m=((n@R.T)>.03)&(R[:,1]>-.71)&(R[:,1]<.985);j,l=np.nonzero(m);o=v[j]+n[j]*2e-4;t=S['it'].intersects_any(o,D[j,l]);f=np.zeros(len(v),bool);f[j[~t]]=True;ut[k:k+4000]=~f
    return i,ut
def dekket(V,N,F,plaggene):
    ut=np.ones(len(V),bool)
    for fn,navn in plaggene:
        P,_,_,_,G=les(fn,navn);S['it']=RMI(trimesh.Trimesh(np.concatenate([V,P]),np.concatenate([F,G+len(V)]),process=False));q=np.array_split(np.nonzero(ut)[0],12)
        with mp.get_context('fork').Pool(4) as po:
            for i,u in po.imap_unordered(jobb,[(i,V[i],N[i]) for i in q]): ut[i]=u
        print('  ',fn,round(ut.mean(),3),flush=True)
    return ut
if __name__=='__main__':
    t=time.time();P,N,U,C,F=les('raa_figur.glb','figur');P=P.astype(float);N=plagg.nz(N.astype(float));F=F.astype(int);import os
    g=dekket(P,N,F,[(f'raa_{n}.glb','stoff') for n in GENSERE if os.path.exists(f'raa_{n}.glb')]);b=dekket(P,N,F,[(p,'denim') for p in sys.argv[1:]]);a=dekket(P,N,F,[('raa_luca.glb','stoff')])
    c=C.copy();c[:,1]=g;c[:,2]=b;c[:,3]=a;A={'figur':dict(v=P,n=N,t=U,f=F,c=c)};plagg.skriv('raa_figur.glb',A);print('ferdig',round(time.time()-t,1),'s')
