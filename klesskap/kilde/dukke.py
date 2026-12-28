from kropp import *
import vis
M='macrodetails/'
def lag(musk=.35,tynn=.45,hoyde=0.,prop=.5,ekstra=()):
    v=[(M+f'{e}-male-young',1/3) for e in('caucasian','asian','african')]
    # (muskler, vekt) blandes av MakeHumans ytterpunkter
    m={'averagemuscle':1-musk,'maxmuscle':musk};w={'averageweight':1-tynn,'minweight':tynn}
    for a,x in m.items():
        for b,y in w.items():
            v.append((M+f'universal-male-young-{a}-{b}',x*y))
            if hoyde: v.append((M+f'height/male-young-{a}-{b}-'+('maxheight' if hoyde>0 else 'minheight'),abs(hoyde)*x*y))
            if prop: v.append((M+f'proportions/male-young-{a}-{b}-idealproportions',prop*x*y))
    V,G=form(v+list(ekstra));return V,G
def omkrets(v,f,y):
    import trimesh
    m=trimesh.Trimesh(v,f,process=False);s=m.section(plane_origin=[0,y,0],plane_normal=[0,1,0])
    if s is None: return []
    return sorted([(round(float(np.linalg.norm(np.diff(d,axis=0),axis=1).sum()),3),d.mean(0).round(3)) for d in s.discrete],key=lambda a:-a[0])[:4]
if __name__=='__main__':
    V,G=lag();f=vis.tri(G['body']);b=np.arange(13380);v=V[b]*.1;print('høyde',np.ptp(v[:,1]));y0=v[:,1].min();v[:,1]-=y0
    R=Rigg(V,G)
    for k in ['neck01','head','upperarm01.L','lowerarm01.L','wrist.L','upperleg01.L','upperleg02.L','lowerleg01.L','foot.L','toe1-1.L']: print(k,(R.h[k]*.1-[0,y0,0]).round(3))
    h=np.ptp(v[:,1])
    for y in (.50,.53,.56,.58,.60,.605,.62,.66,.70,.72,.74,.76,.82,.84,.86): print(y,round(y*h,3),omkrets(v,f,y*h)[:3])
    vis.rad([vis.bilde([(v,f,(.8,.78,.75))],az=a,maal=(0,.92,0),hoyde=2.0) for a in(0,40,90,180)],'d0.png')
