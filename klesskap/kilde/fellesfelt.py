"""Kroppen med bukse på, til å henge overdelene utenpå: avstandsfelt for alle armstillinger, der hoftepartiet er kroppen + begge buksesnitt."""
from flate import *
import baner, visb
def bukse_fast(fn,lo,n,h):
    V,F=visb.nett(fn);x=lo[0]+(np.arange(n[0])+.5)*h+1e-6;y=lo[1]+(np.arange(n[1])+.5)*h+1e-6;XX,YY=np.meshgrid(x,y,indexing='ij');it=RMI(trimesh.Trimesh(V,F,process=False));I=np.zeros(n,bool);O=np.c_[XX.ravel(),YY.ravel(),np.full(XX.size,1.)]
    a=it.intersects_first(O,np.tile([0,0,-1.],(len(O),1)));O[:,2]=-1.;b=it.intersects_first(O,np.tile([0,0,1.],(len(O),1)));ok=(a>=0)&(b>=0)
    def hit(ti,z0,d): f=F[ti];A,B,C=V[f[:,0]],V[f[:,1]],V[f[:,2]];N=np.cross(B-A,C-A);o=np.c_[O[ok,0],O[ok,1]];return A[:,2]-((o[:,0]-A[:,0])*N[:,0]+(o[:,1]-A[:,1])*N[:,1])/np.where(np.abs(N[:,2])<1e-12,1e-12,N[:,2])
    z1=hit(a[ok],1,-1);z0=hit(b[ok],-1,1);z=lo[2]+(np.arange(n[2])+.5)*h;J=(z[None]<z1[:,None])&(z[None]>z0[:,None])&((z1-z0)[:,None]>.01);T=np.zeros((XX.size,n[2]),bool);T[ok]=J;return T.reshape(n),V
if __name__=='__main__':
    t=time.time();B=np.load('bane_over.npy');m=np.load('bane_over.npz');lo,h=m['lo'],float(m['h']);n=np.array(B.shape[1:]);G=None
    from scipy.ndimage import distance_transform_edt as edt, binary_closing, binary_opening
    I=np.zeros(n,bool)
    for fn in('chris_paa.npz','alex_paa.npz'): T,V=bukse_fast(fn,lo,n,h);I|=T
    I=binary_closing(I,iterations=2);D=(np.where(I,-edt(I)+.5,edt(~I)-.5)*h);D=gf(D,.9);D=np.clip(D-.0045,-.04,.04).astype(np.float32);y=lo[1]+(np.arange(n[1])+.5)*h;D[:,y>1.13]=np.maximum(D[:,y>1.13],.03)
    K=np.minimum(B,D[None]);
    # glatt overgang der magen møter linningen
    np.save('felles_over.npy',K);np.savez('felles_over.npz',**m);print('felles',K.shape,round(time.time()-t,1),'s')
