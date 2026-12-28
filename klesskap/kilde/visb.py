import numpy as np,sys,vis
def nett(fn,k=1):
    d=np.load(fn);V=[];F=[];o=0
    for q in range(4):
        X=d[f'arr_{q}'][::k,::k];r,c=X.shape[:2];i=np.arange(r*c).reshape(r,c);f=vis.tri(np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4))
        if q in(0,3): f=f[:,::-1]
        V.append(X.reshape(-1,3));F.append(f+o);o+=r*c
    return np.concatenate(V),np.concatenate(F)
if __name__=='__main__':
    V,F=nett(sys.argv[1]);d=np.load('dukke_ra.npz');dd=[(V,F,(.30,.36,.48)),(d['v'],d['f'],(.82,.80,.77))]
    J=[(a,(0,.56,0),1.2,(430,760),5) for a in(0,45,90,180)]+[(20,(.1,.14,.03),.40,(560,380),15),(90,(.1,.14,.03),.40,(560,380),5),(30,(0,1.05,0),.40,(560,380),25)]
    r=vis.mange([(dd,dict(az=a,maal=m,hoyde=H,st=s,el=e,ao=5)) for a,m,H,s,e in J]);vis.rad(r[:4],sys.argv[2]);vis.rad(r[4:],sys.argv[2].replace('.png','b.png'))
