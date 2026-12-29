"""Appends levels 501-700 to final.json: our own drawings (draw_own.py) and pictures from Google's Noto Emoji
(Apache 2.0). Each entry holds its picture at 22 cells and, as "small", at 20 cells for the Normal levels."""
import json,sys,os,random,colorsys,itertools
from collections import Counter
sys.argv=['x','','22']; import quant2, numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
P='C:/Users/User/Desktop/Tap-Away-Arrows/tools/level_pictures/'
old=json.load(open(P+'final.json',encoding='utf8'))[:500]
src=open('quant2.py').read(); src=src[:src.index('if __name__=="__main__"')].replace("def conv(p):","def conv(p,EY=True):").replace("eyes=[]\n    for i in dark:","eyes=[]\n    if not EY: dark=[]\n    for i in dark:"); ns={}; sys.argv=['x','','22']; exec(src,ns)
N='''articulated-lorry=Big Truck:T axe=Axe:O baby=Baby:H baby-angel=Little Angel:H bagel=Bagel:F basket=Basket:O bat=Bat:A black-bird=Crow:A blowfish=Puffer Fish:A bone=Bone:O boy=Boy:H girl=Girl:H construction-worker=Builder:H couch-and-lamp=Sofa:O detective=Detective:H diving-mask=Diving Mask:O dna=DNA:O egg=Egg:F evergreen-tree=Pine Tree:A eraser=Eraser:O astronaut=Astronaut:H fairy=Fairy:H farmer=Farmer:H firecracker=Firecracker:O firefighter=Firefighter:H flexed-biceps=Strong Arm:H fondue=Fondue:F fortune-cookie=Fortune Cookie:F giraffe=Giraffe:A guard=Royal Guard:H guide-dog=Puppy:A hairy-creature=Bigfoot:H hammer-and-pick=Hammer And Pick:O harp=Harp:O horse-racing=Horse Rider:H hyacinth=Hyacinth:A ice=Ice Cube:F label=Price Tag:O lighthouse=Lighthouse:P mage=Wizard:H mechanic=Mechanic:H megaphone=Megaphone:O mermaid=Mermaid:H meteor=Meteor:P metro=Metro Train:T military-helmet=Green Helmet:O military-medal=Star Medal:O mountain=Mountain:P mouth=Lips:H mrs-claus=Mrs Claus:H nut-and-bolt=Nut And Bolt:O ogre=Ogre Mask:H old-man=Grandpa:H old-woman=Grandma:H oncoming-automobile=Red Car:T orca=Orca:A pie=Pie:F pilot=Pilot:H police-officer=Police Officer:H poodle=Poodle:A pool-8-ball=Pool Ball:O post-office=Post Office:P postbox=Post Box:O pot-of-food=Hot Soup:F prince=Prince:H princess=Princess:H rat=White Mouse:A root-vegetable=Beetroot:F santa-claus=Santa:H satellite-antenna=Dish Antenna:O seat=Office Chair:O shamrock=Shamrock:A ship=Steam Ship:T shrimp=Shrimp:A skunk=Skunk:A snow-capped-mountain=Snowy Peak:P snowboarder=Snowboarder:H spaghetti=Spaghetti:F spider=Spider:A squid=Squid:A sun-behind-rain-cloud=Sunny Shower:P superhero=Superhero:H takeout-box=Noodle Box:F teacher=Teacher:H treasure-chest=Treasure Chest:O trident-emblem=Trident:O trolleybus=Trolley Bus:T vampire=Vampire:H video-camera=Video Camera:O volleyball=Volleyball:O thumbs-up=Thumbs Up:H water-wave=Ocean Wave:P whale=Whale:A wheel=Wheel:O white-flower=Pink Blossom:A womans-boot=Boot:O woman-dancing=Dancer:H roasted-sweet-potato=Sweet Potato:F'''
import re
noto=re.findall(r'(\S+)=(.+?):([A-Z])(?:\s|$)',N); two={'baby','construction-worker','astronaut','firefighter','mage','mrs-claus','santa-claus','old-man','old-woman','mechanic'}; one={'black-bird','blowfish','rat','shrimp'}
info=json.load(open('own/own_eyes.json')); need=200-len(info); DROP=json.load(open('noto_unused.json')) if os.path.exists('noto_unused.json') else []
noto=[n for n in noto if n[0] not in DROP]; print('own',len(info),'noto',len(noto),'need',need); noto=noto[:need] if len(noto)>=need else noto
grp={'T':'Travel','O':'Objects','H':'People','F':'Food','A':'Nature','P':'Places'}
def pack(f,ey,E):
    r={}
    for k,n in (('big',22),('small',20)):
        ns['N']=n; g,cs,keep,eyes=ns['conv'](f,ey is not None)
        if E is None: eyes=[e for e in sorted(eyes,key=lambda e:-e[2]) if e[1]<.62][:ey] if ey else []
        else: eyes=[[a,b,z*n/22] for a,b,z in E]
        r[k]={"cols":g.shape[1],"rows":g.shape[0],"grid":[[keep.index(v) if v>=0 else -1 for v in q] for q in g.tolist()],"c":[cs[x] for x in keep],"e":[[float(v) for v in e] for e in eyes],"cells":int((g>=0).sum())}
    return r
out={}
for n,v in info.items():
    r=pack(f'own/{n}.png',None,v['e']); out[n]={"name":n,"title":v['title'],"group":v['group'],**r['big'],"small":r['small'],"by":"own"}
for n,t,g in noto:
    r=pack(f'cand/{n}.png',2 if n in two else 1 if n in one else None,None); k=n.replace('-','_'); assert k not in out,k; out[k]={"name":k,"title":t,"group":grp[g],**r['big'],"small":r['small'],"by":"noto"}
T=Counter([p['title'].lower() for p in old]+[p['title'].lower() for p in out.values()]); print('same titles',[t for t,c in T.items() if c>1], 'total',len(out))
def hue(n):
    r=out[n]; cnt=[sum(v==k for row in r['grid'] for v in row) for k in range(len(r['c']))]; c=quant2.shown(r['c'][cnt.index(max(cnt))]); h,s,v=colorsys.rgb_to_hsv(*[x/255 for x in c]); return 'n' if s<.25 else int(h*8)
rest=list(out); rnd=random.Random(11); rnd.shuffle(rest); order=['windmill','hot_air_balloon','mermaid']; rest=[n for n in rest if n not in order+['treasure_chest']]
while rest:
    left=Counter(out[n]['group'] for n in rest); last=[(out[x]['group'],hue(x)) for x in order[-3:]]
    order.append(rest.pop(max(range(len(rest)),key=lambda i:(left[out[rest[i]]['group']]/len(rest)*3-3*(out[rest[i]]['group']==last[-1][0])-1.2*sum(hue(rest[i])==h for _,h in last)))))
order.append('treasure_chest')
def thumb(r):
    a=np.full((r['rows'],r['cols'],3),255,np.uint8)
    for y,row in enumerate(r['grid']):
        for x,v in enumerate(row):
            if v>=0: a[y,x]=quant2.shown(r['c'][v])
    s=max(a.shape[:2]); p=np.full((s,s,3),255,np.uint8); y0,x0=(s-a.shape[0])//2,(s-a.shape[1])//2; p[y0:y0+a.shape[0],x0:x0+a.shape[1]]=a
    return cv2.cvtColor(cv2.resize(p,(20,20),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2LAB).astype(float)
allp=old+[out[n] for n in order]; th=[thumb(p) for p in allp]
th=np.array(th); d_=sorted((float(v),allp[a]['title'],allp[b]['title']) for b in range(500,len(allp)) for a,v in enumerate(np.abs(th[:b]-th[b]).mean((1,2,3))) if v<9); print('closest',[(round(x,1),a,b) for x,a,b in d_[:14]])
i=[p['name'] for p in allp].index('princess'); allp[i],allp[699]=allp[699],allp[i]   # the last level: a clear, festive picture
json.dump(allp,open('final.json','w'))
print('cells',min(out[n]['cells'] for n in out),max(out[n]['cells'] for n in out),[ (n,out[n]['cells']) for n in out if out[n]['cells']<150])
F=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',17); K=10
for p in range(500,len(allp),100):
    S=Image.new('RGB',(K*190,10*216+50),'white'); d=ImageDraw.Draw(S); d.rectangle((0,0,1900,44),fill='#6d3bd1'); d.text((16,10),f'ARROW CRUSH  -  Level {p+1} to {p+100}',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',24),fill='white')
    for i,r in enumerate(allp[p:p+100]):
        q=min(176//r['cols'],182//r['rows']); X=(i%K)*190+(190-q*r['cols'])//2; Y=50+(i//K)*216+(184-q*r['rows'])//2
        for y,row in enumerate(r['grid']):
            for x,v in enumerate(row):
                if v>=0: d.rectangle((X+x*q,Y+y*q,X+x*q+q-2,Y+y*q+q-2),fill=quant2.shown(r['c'][v]))
        for e in r['e']: R_=q*e[2]/2; cx,cy=X+e[0]*r['cols']*q,Y+e[1]*r['rows']*q; d.ellipse((cx-R_,cy-R_,cx+R_,cy+R_),fill='#26203f')
        t=f'{p+i+1}. '+r['title'][:18]; d.text(((i%K)*190+95-d.textlength(t,font=F)/2,50+(i//K)*216+190),t,font=F,fill='#3b2a7a')
    S.save(f'levels_{p+1:03d}_{p+100}.png')
