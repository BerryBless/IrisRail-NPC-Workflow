import layout as l
from layout import *
b=json.loads((S/'body/hero.json').read_text(encoding='utf8'))['bones']
assert len(b)==76
openplate(18,'뼈대와 관절','RIG  /  76 BONES','정수리 위로 뻗은 끝점은 생략했습니다. 청록색은 몸과 손, 금색은 치마, 붉은색은 왼손의 랜턴을 움직이는 본입니다.','rig')
def bone(p,q,col,scale):
    r=scale*1.34
    for c,w in [(INK2,int(scale*1.8)+3),(col,int(scale*1.8))]:line(p,q,c,w)
    for x,y in [p,q]:
        l.d.ellipse((x-r,y-r,x+r,y+r),fill=WHITE,outline=INK2,width=max(1,round(r*.2)))
def overlay(cx,top,ht,lat=False):
    def point(p):return (cx+(p[1] if lat else p[0])*ht/1.83,top+ht/2-(p[2]-.86)*ht/1.83)
    full('hero_left' if lat else 'hero_front',cx,top,ht,.56)
    for k,(p,q) in b.items():
        if k=='HeadTop_End':continue
        c='#ed7266' if k=='Signal' else '#e4a642' if k.startswith('Skirt') else '#2adecf'
        bone(point(p),point(q),c,3 if 'Hand' in k or 'Toe' in k else 5 if k.startswith('Skirt') else 7)
    return point
top=238;ht=1690
a=overlay(781,top,ht);overlay(1948,top,ht,True)
label(781,1978,1,'정면','FRONT')
label(1948,1978,2,'왼쪽','LEFT')
for key,ko,x,y,side in [('Head','머리',370,430,-1),('RightArm','어깨',380,610,-1),('RightForeArm','팔꿈치',215,705,-1),('Hips','골반',362,1080,-1),('RightLeg','무릎',272,1475,-1),('RightFoot','발목',335,1750,-1),('LeftHand','손목',1330,716,1),('Signal','랜턴',1395,1150,1),('Skirt.02','치마',1305,1380,1)]:
    p=a(b[key][0] if key not in ['Skirt.02','Signal'] else b[key][1])
    mid=(x-side*54,y)
    line(p,mid,SLATE,2);line(mid,(x,y),SLATE,2)
    text(x+side*16,y,ko,36,INK,670,'kr','right' if side==-1 else 'left')
rect((2420,226,3944,2018),PALE)
text(2497,311,'손가락 뼈대와 부위별 본 수',51,INK,750)
line((2497,388),(3863,388),LINE,3)
# The side-view hand is projected along its palm normal using the measured joints.
import math
def norm(v):
    m=math.sqrt(sum(x*x for x in v))
    return [x/m for x in v]
def sub(q,p):return [x-y for x,y in zip(q,p)]
def dot(p,q):return sum(x*y for x,y in zip(p,q))
def projection(cx,cy,side):
    hand=side+'Hand'
    p0=b[hand][0];u=norm(sub(b[hand+'Middle4'][1],p0))
    v0=sub(b[hand+'Index1'][0],b[hand+'Pinky1'][0]);v=norm(sub(v0,[e*dot(v0,u) for e in u]))
    def xy(p):return (cx+(-1 if side=='Left' else 1)*dot(sub(p,p0),v)*4500,cy+dot(sub(p,p0),u)*4500)
    root=xy(p0)
    for finger in ('Thumb','Index','Middle','Ring','Pinky'):
        a=xy(b[hand+finger+'1'][0])
        bone(root,a,'#93aea7',5)
        for i in range(1,5):
            p,q=b[hand+finger+str(i)];bone(xy(p),xy(q),'#26c5b8',8)
projection(2820,470,'Left');projection(3518,470,'Right')
label(2820,1330,3,'왼손');label(3518,1330,4,'오른손')
line((2497,1410),(3863,1410),LINE,3)
for i,(name,value,brief) in enumerate([('양손 손가락','40','손가락 하나에 본 4개'),('치마','10','허리에서 치맛단까지'),('랜턴','01','왼손에 연결한 손잡이'),('몸통과 팔다리','25','머리와 손목, 발끝 포함')]):
    y=1493+i*128
    text(2500,y,name,40,TEXT,630);text(3050,y,value,52,TEAL,680,'en','right');text(3200,y,brief,36,TEXT,540)
finish()
