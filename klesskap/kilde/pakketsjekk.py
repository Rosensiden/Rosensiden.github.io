"""Leser en utpakket glb og ser etter rare trekanter i et område: python pakketsjekk.py u.glb x0 x1 y0 y1 [z0]"""
import json,struct,numpy as np,sys
def les(p,navn='stoff'):
    b=open(p,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);B=b[20+n+8:]
    def acc(i):
        a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5120:'i1',5122:'<i2'}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];s=np.dtype(t).itemsize*k;st=v.get('byteStride',s);o=v.get('byteOffset',0)+a.get('byteOffset',0);r=np.lib.stride_tricks.as_strided(np.frombuffer(B,'u1',offset=o),(a['count'],s),(st,1));return np.frombuffer(r.tobytes(),t).reshape(-1,k)
    mi=[i for i,m in enumerate(j['meshes']) if m['name']==navn][0];m=j['meshes'][mi]['primitives'][0];P,N,U,C=[acc(m['attributes'][k]) if k in m['attributes'] else None for k in('POSITION','NORMAL','TEXCOORD_0','COLOR_0')];F=acc(m['indices']).reshape(-1,3)
    nd=[x for x in j['nodes'] if x.get('mesh')==mi][0];P=P*np.array(nd.get('scale',[1,1,1]))+np.array(nd.get('translation',[0,0,0]));C=C.astype(float);C=C/255 if C.max()>1.5 else C;return P,N,U,C,F
if __name__=='__main__':
    x0,x1,y0,y1=map(float,sys.argv[2:6]);z0=float(sys.argv[6]) if len(sys.argv)>6 else .05
    P,N,U,C,F=les(sys.argv[1]);k=np.floor(C[:,2]*32+.1).astype(int);c=P[F].mean(1);print('utstrekning',P.min(0).round(3),P.max(0).round(3));q=(c[:,0]>x0)&(c[:,0]<x1)&(c[:,1]>y0)&(c[:,1]<y1)&(c[:,2]>z0);f=F[q];cq=c[q];print('trekanter',len(f),'koder',np.unique(k[f],return_counts=True))
    g=np.cross(P[f[:,1]]-P[f[:,0]],P[f[:,2]]-P[f[:,0]]);A=np.linalg.norm(g,axis=1)/2;nn=N[f].mean(1);d=(g*nn).sum(1)/(2*A+1e-20);i=np.argsort(d)[:8];print('dårligste normaler');[print('  ',d[t].round(2),(A[t]*1e6).round(3),'mm2',cq[t].round(4),k[f][t]) for t in i]
    e=np.linalg.norm(U[f].max(1)-U[f].min(1),axis=1)*2;h=np.linalg.norm(P[f].max(1)-P[f].min(1),axis=1);i=np.argsort(-(e/h))[:6];print('uv-strekk');[print('  ',(e/h)[t].round(2),cq[t].round(4),k[f][t]) for t in i];z=(k[f]%2).sum(1);print('blandet inni',np.unique(z,return_counts=True))
    i=np.nonzero((z>0)&(z<3))[0][:8];[print('  ',cq[t].round(4),k[f][t],(A[t]*1e6).round(2)) for t in i]
