"""Figuren: menneskeform fra MakeHumans grunnmodell (CC0), stilt opp som en utstillingsdukke."""
import numpy as np, gzip, json, os
MH=os.environ.get('MH','mh')
def last():
    V=[];F=[];G={};g=None
    for l in open(f'{MH}/3dobjs/base.obj'):
        if l.startswith('v '): V.append([float(a) for a in l.split()[1:4]])
        elif l.startswith('g '): g=l.split()[1]
        elif l.startswith('f '):
            q=[int(a.split('/')[0])-1 for a in l.split()[1:]];G.setdefault(g,[]).append(q)
    return np.array(V),G
def maal(navn):
    i=[];d=[]
    for l in gzip.open(f'{MH}/targets/{navn}.target.gz','rt'):
        if l[0]=='#' or not l.strip(): continue
        a=l.split();i.append(int(a[0]));d.append([float(x) for x in a[1:4]])
    return np.array(i,int),np.array(d)
def form(valg):
    V,G=last();V=V.copy()
    for n,w in valg:
        i,d=maal(n);
        if len(i): V[i]+=w*d
    return V,G
rot=lambda ax,a:(lambda k,c,s:np.eye(3)*c+s*np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])+(1-c)*np.outer(k,k))(np.asarray(ax,float)/np.linalg.norm(ax),np.cos(a),np.sin(a))
class Rigg:
    def __init__(s,V,G):
        r=json.load(open(f'{MH}/rigs/standard/rig.default.json'));s.b=r;vg=json.load(open(f'{MH}/mesh_metadata/basemesh_vertex_groups.json'))
        def kube(n):
            q=vg[n];i=np.concatenate([np.arange(a,b+1) for a,b in q]) if isinstance(q[0],(list,tuple)) else np.array(q);return V[i].mean(0)
        def pkt(d,k):
            st=d['strategy']
            if st=='CUBE': return kube(d['cube_name'])
            if st=='VERTEX': return V[d['vertex_index']]
            if st=='MEAN': return V[np.array(d['vertex_indices'])].mean(0)
            raise ValueError(st)
        s.h={k:pkt(v['head'],k) for k,v in r.items()};s.t={k:pkt(v['tail'],k) for k,v in r.items()};s.par={k:v['parent'] for k,v in r.items()}
        w=json.load(open(f'{MH}/rigs/standard/weights.default.json'))['weights'];s.navn=[k for k in r];s.ix={k:i for i,k in enumerate(s.navn)}
        I=[];J=[];W=[]
        for k,l in w.items():
            for i,a in l: I.append(i);J.append(s.ix[k]);W.append(a)
        import scipy.sparse as sp
        M=sp.csr_matrix((W,(I,J)),shape=(len(V),len(s.navn)));su=np.asarray(M.sum(1)).ravel();su[su==0]=1;s.W=sp.diags(1/su)@M
        s.orden=[];igjen=list(s.navn)
        while igjen:
            for k in list(igjen):
                if not s.par[k] or s.par[k] in s.orden: s.orden.append(k);igjen.remove(k)
    def pos(s,V,R):                      # R: bein -> 3x3 i verdensretninger, lagt på i leddet
        A={}
        for k in s.orden:
            p=A[s.par[k]] if s.par[k] else (np.eye(3),np.zeros(3));r=R.get(k)
            if r is None: A[k]=p;continue
            Rm=p[0]@r;A[k]=(Rm,p[0]@s.h[k]+p[1]-Rm@s.h[k])
        M=np.stack([np.c_[A[k][0],A[k][1]] for k in s.navn]);B=s.W@M.reshape(len(s.navn),12);B=B.reshape(-1,3,4);s.A=A
        return np.einsum('nij,nj->ni',B[:,:,:3],V)+B[:,:,3]
    def ledd(s,k): return s.A[k][0]@s.h[k]+s.A[k][1]
