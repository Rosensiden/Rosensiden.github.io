"""Figuren: dukkens overflate i ferdig oppløsning, tynnet ut, med glatte normaler og skygge."""
import sys
from flate import *
import plagg, fast_simplification as fs
if __name__=='__main__':
    t=time.time();h=float(sys.argv[1]) if len(sys.argv)>1 else .0020;v,f,X,f0=dukke(h);N=plagg.vnorm(v,f);print('fin',len(v))
    d=np.load('dukke_ra.npz');b,g=fs.simplify(v.astype('f4'),f.astype('i4'),target_count=110000,agg=3);b=b.astype(float);tr=cKDTree(v);dd,i=tr.query(b,k=6);w=1/(dd+1e-5);n=plagg.nz((N[i]*w[...,None]).sum(1));print('tynnet',len(b),len(g),round(time.time()-t,1))
    D=plagg.Deler();D.ny('figur',b,n,np.zeros((len(b),2)),plagg.vend(b,n,g));A=D.ferdig();plagg.skygge(D,navn=('figur',),R=.22,nr=64);plagg.skriv('raa_figur.glb',A);print(round(time.time()-t,1))
