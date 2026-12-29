import sys,glob,os,json,colorsys
import numpy as np, cv2
from PIL import Image,ImageDraw
T=sys.argv[1]; N=int(sys.argv[2]); out={}
def lab(c): return cv2.cvtColor(np.uint8([[c]]),cv2.COLOR_RGB2LAB)[0,0].astype(float)
def conv(p):
    im=np.array(Image.open(p).convert('RGBA')); a=im[...,3]>128; ys,xs=np.where(a); im=im[ys.min():ys.max()+1,xs.min():xs.max()+1]; a=im[...,3]>128
    H,W=a.shape; 
    s=max(W/N,H/(N*1.18)); n=max(1,round(W/s)); m=max(1,round(H/s))
    px=im[...,:3][a]; L=cv2.cvtColor(px[None],cv2.COLOR_RGB2LAB)[0].astype(np.float32)
    # exact flat colours merged by distance
    u,cnt=np.unique(px//8,axis=0,return_counts=True); o=np.argsort(-cnt); cen=[]
    for k in o:
        if cnt[k]<len(px)*.006: break
        c=np.uint8(u[k]*8+4); l=lab(c)
        for q in cen:
            if np.linalg.norm(q[1]-l)<26: q[2]+=cnt[k]; break
        else: cen.append([c,l,cnt[k]])
    C=np.array([q[1] for q in cen]); lm=np.full((H,W),-1); lm[a]=np.argmin(((L[:,None]-C[None])**2).sum(2),1)
    dark=[i for i,q in enumerate(cen) if q[1][0]<95 and q[2]<len(px)*.12]
    eyes=[]
    for i in dark:
        n_,_,st,ce=cv2.connectedComponentsWithStats((lm==i).astype(np.uint8))
        for j in range(1,n_):
            w,h,ar=st[j,2],st[j,3],st[j,4]
            if ar>s*s*.45 and max(w,h)<s*4.6 and max(w,h)/min(w,h)<1.9: eyes.append([ce[j][0]/W,ce[j][1]/H,max(w,h)/s])
    g=-np.ones((m,n),int)
    for y in range(m):
        for x in range(n):
            b=lm[int(y*H/m):max(int((y+1)*H/m),int(y*H/m)+1),int(x*W/n):int((x+1)*W/n)].ravel()
            if (b>=0).mean()>=.5:
                b=b[b>=0]; w=np.bincount(b,minlength=len(cen)).astype(float)
                for i in dark: w[i]*=.05
                g[y,x]=w.argmax()
    # keep biggest parts, small ones join the closest colour
    ids,c=np.unique(g[g>=0],return_counts=True); keep=[i for i in ids[np.argsort(-c)] if (g==i).sum()>=5][:4]
    for i in ids:
        if i not in keep: g[g==i]=min(keep,key=lambda k:np.linalg.norm(C[k]-C[i]))
    return g,[cen[k][0].tolist() for k in range(len(cen))],keep,eyes

from multiprocessing import Pool
def shown(c):
    r,g,b=[v/255 for v in c]; h,sa,v=colorsys.rgb_to_hsv(r,g,b); l=.2126*r+.7152*g+.0722*b
    if l>.72 and sa<.14: return (169,182,211)
    if v<.25: return (58,53,80)
    return tuple(c)
def one(nm):
    try: g,cs,keep,eyes=conv(f'{T}/fe/svg/png/{nm}.png')
    except Exception as e: return nm,None
    m,n=g.shape; a=(g>=0).astype(np.uint8); k,lab_,st,_=cv2.connectedComponentsWithStats(a,connectivity=4); big=st[1:,4].max()/a.sum() if k>1 else 0
    op=cv2.morphologyEx(np.pad(a,2),cv2.MORPH_OPEN,np.ones((3,3))).sum()/a.sum()
    # cells whose own colour touches a same-colour neighbour (an arrow fits there)
    same=np.zeros_like(a)
    for dy,dx in((0,1),(1,0),(0,-1),(-1,0)):
        r=np.roll(g,(dy,dx),(0,1)); same|=((r==g)&(g>=0)).astype(np.uint8)
    return nm,{"cols":n,"rows":m,"grid":[[keep.index(v) if v>=0 else -1 for v in r] for r in g.tolist()],"c":[cs[x] for x in keep],"e":[e for e in eyes if e[2]<4.7],"cells":int(a.sum()),"big":float(big),"open":float(op),"fit":float(same.sum()/a.sum())}
if __name__=="__main__":
    pool=json.load(open(T+'/fe/pool.json'))
    with Pool(8) as p: R=dict(p.map(one,pool,chunksize=8))
    bad=[n for n in R if not R[n]]; R={n:r for n,r in R.items() if r}
    ok={n:r for n,r in R.items() if r['cells']>=110 and r['big']>=.8 and r['open']>=.6 and r['fit']>=.93}
    print('bad',bad,'pool',len(R),'ok',len(ok)); print('out:',' '.join(sorted(set(R)-set(ok))))
    json.dump(ok,open(T+'/fe/ok.json','w'))
    order=sorted(ok,key=lambda n:(pool[n],n)); K=15
    for s0 in range(0,len(order),120):
        S=Image.new('RGB',(K*130,8*150),'white'); d=ImageDraw.Draw(S)
        for i,nm in enumerate(order[s0:s0+120]):
            r=ok[nm]; q=5 ; q=min(118//r['cols'],126//r['rows']); X,Y=(i%K)*130+5,(i//K)*150+3
            for y,row in enumerate(r['grid']):
                for x,v in enumerate(row):
                    if v>=0: d.rectangle((X+x*q,Y+y*q,X+x*q+q-1,Y+y*q+q-1),fill=shown(r['c'][v]))
            for e in r['e']: R_=q*e[2]/2; cx,cy=X+e[0]*r['cols']*q,Y+e[1]*r['rows']*q; d.ellipse((cx-R_,cy-R_,cx+R_,cy+R_),fill='black')
            d.text((X,Y+132),nm[:21],fill='red')
        S.save(f'{T}/fe/rev{s0//120}.png')
