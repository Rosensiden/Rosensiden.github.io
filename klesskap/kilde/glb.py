import numpy as np,json,struct
from sew import AW,AH
d=np.load('deler.npz');names=['denim','metall','kobber','laer','merke','knapp','sting','trens']
buf=b'';bv=[];ac=[];ms=[];nd=[];mt=[]
def add(a,ct,ty,tgt,mm=False):
    global buf
    while len(buf)%4: buf+=b'\0'
    bv.append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes,target=tgt));x=dict(bufferView=len(bv)-1,componentType=ct,count=len(a) if ty!='SCALAR' else a.size,type=ty)
    if mm:x['min']=a.min(0).tolist();x['max']=a.max(0).tolist()
    ac.append(x);buf+=a.tobytes();return len(ac)-1
yy=d['denim_v'][:,1];SY=0. if __import__('os').environ.get('PAA') else -(yy.max()+yy.min())/2;print('høyde',yy.max()-yy.min(),'midt',SY)
for n in names:
    v,nn,t,f,c=[d[f'{n}_{k}'] for k in 'vntfc']
    if n=='denim': t=np.c_[t[:,0]/AW,1-t[:,1]/AH]
    elif n in('sting','trens'): t=np.c_[t[:,0]/1000,t[:,1]]      # meter langs tråden, 0-1 på tvers
    else: t=np.c_[t[:,0],1-t[:,1]]
    p=dict(attributes=dict(POSITION=add((v+[0,SY,0]).astype('f4'),5126,'VEC3',34962,True),NORMAL=add(nn.astype('f4'),5126,'VEC3',34962),TEXCOORD_0=add(t.astype('f4'),5126,'VEC2',34962),COLOR_0=add(np.c_[c,np.ones((len(c),2))].clip(0,1).astype('f4'),5126,'VEC4',34962)),indices=add(f.astype('u4').ravel(),5125,'SCALAR',34963),material=len(mt))
    mt.append(dict(name=n));ms.append(dict(name=n,primitives=[p]));nd.append(dict(name=n,mesh=len(ms)-1))
j=dict(asset=dict(version='2.0',generator='rosensiden'),scene=0,scenes=[dict(nodes=list(range(len(nd))))],nodes=nd,meshes=ms,materials=mt,accessors=ac,bufferViews=bv,buffers=[dict(byteLength=len(buf))])
s=json.dumps(j).encode();s+=b' '*(-len(s)%4);buf+=b'\0'*(-len(buf)%4)
open('jeans_raw.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(s)+len(buf))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(buf),b'BIN\0')+buf);print(len(buf))
