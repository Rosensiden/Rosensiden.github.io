"""Skyggen på gulvet under føttene: hvor mye av himmelen som er dekket, for figuren alene og med bukse."""
import numpy as np,cv2,sys
from plagg import *
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector as RMI
def kart(deler,ut,B=1.6,N=192,nr=160,R=.9):
    v=[];f=[];o=0
    for a,b in deler: v.append(a);f.append(b+o);o+=len(a)
    it=RMI(trimesh.Trimesh(np.concatenate(v),np.concatenate(f),process=False));g=(np.arange(N)+.5)/N*B-B/2;X,Z=np.meshgrid(g,g);O=np.c_[X.ravel(),np.full(N*N,.0015),Z.ravel()];s=np.zeros(N*N);i=np.arange(nr)+.5;r=np.sqrt(i/nr);a=np.pi*(3-5**.5)*i;ro=np.random.default_rng(1).uniform(0,6.28,N*N)
    for k in range(nr):
        d=np.stack([r[k]*np.cos(a[k]+ro),np.full(N*N,np.sqrt(1-i[k]/nr)),r[k]*np.sin(a[k]+ro)],1);p,q,_=it.intersects_location(O,d,multiple_hits=False);l=np.full(N*N,9.);l[q]=np.linalg.norm(p-O[q],axis=1);s+=1-np.clip(l/R,0,1)**.6
    s=(s/nr).reshape(N,N);s=cv2.GaussianBlur(s,(0,0),1.1);k=np.hypot(X,Z)/(B/2);s*=1-ss_(.72,1.,k);print(ut,s.max().round(3));cv2.imwrite(ut,np.clip(s*255*1.0,0,255).astype(np.uint8))
def ss_(a,b,x): x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
if __name__=='__main__':
    from pakketsjekk import les
    def nett(fn,navn): P,_,_,_,F=les(fn,navn);return P.astype(float),F.astype(int)
    fig=nett('raa_figur.glb','figur');kart([fig],'gulv_bar.png')
    for n in('chris','alex'): kart([fig,nett(f'{n}_paa/jeans_raw.glb','denim')],f'gulv_{n}.png')
