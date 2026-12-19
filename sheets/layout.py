"""Typeset the orthographic renders. All photographs come from the character assets."""
import json,sys,math,os
from pathlib import Path
from PIL import Image,ImageDraw, ImageFont,ImageOps
from functools import lru_cache
S=Path(__file__).resolve().parent
out=S/'plates';pr=S/'preview'
for q in (out,pr):q.mkdir(exist_ok=True)
F=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
W,H=4000,2160
INK='#122f37';INK2='#0d252c';TEAL='#117a7b';GREEN='#84ddd1';GOLD='#e3b576';BRASS='#956124'
PAPER='#f6f5ee'; PALE='#ebece5'; LINE='#c4cfc9'; TEXT='#284850';WHITE='#fffdf5';SLATE='#506971'
@lru_cache(maxsize=60)
def font(size,weight=650,family='kr'):
    fn={'kr':'NotoSansKR-VF.ttf','roman':'GARABD.TTF','en':'bahnschrift.ttf','serif':'NotoSerifKR-VF.ttf'}[family]
    f=ImageFont.truetype(str(F/fn),size)
    if family in ('kr','serif'):f.set_variation_by_axes([weight])
    if family=='en':
        try:f.set_variation_by_axes([min(700,weight),95])
        except:pass
    return f
def text(x,y,msg,size,col=INK,weight=650,family='kr',align='left',limit=None):
    f=font(size,weight,family)
    while limit and f.getlength(msg)>limit:
        size-=1;f=font(size,weight,family)
    a,b,c,e=f.getbbox(msg)
    x=round(x-{'left':0,'center':.5,'right':1}[align]*(c-a))
    assert x>=0 and x+c-a<=W,(msg,x,c-a)
    d.text((x-a,round(y-(b+e)/2)),msg,font=f,fill=col)
def rect(box,col):
    d.rectangle(tuple(map(round,box)),fill=col)
def line(a,b,col=LINE,w=2):
    d.line([tuple(map(round,a)),tuple(map(round,b))],fill=col,width=w)
def dashed(x,y,end,col=LINE):
    for i in range(int(x),int(end-12),31):line((i,y),(i+14,y),col,2)
def emblem(x,y):
    for sign in (-1,1):
        for j in range(3):
            x1=x+sign*(34+2*j);x2=x+sign*(95-j*16);h=y-19+j*16
            d.polygon([(x1,h),(x2,h-6),(x2-sign*11,h+6),(x1,h+11)],fill=GOLD)
    for r,c in [(39,GOLD),(34,INK),(24,GREEN),(11,TEAL)]:
        d.polygon([(x,y-r),(x+r*.82,y),(x,y+r),(x-r*.82,y)],fill=c)
def openplate(no,title,en,note,slug):
    global im,d,number,tag,inputs,chapter
    number=no;tag=f'{no:02d}_'+slug;inputs=[];chapter=title
    im=Image.new('RGB',(W,H),PAPER);d=ImageDraw.Draw(im)
    rect((0,0,W,179),INK);rect((0,179,W,184),GOLD);rect((0,0,23,179),GREEN)
    emblem(150,88)
    text(286,94,'IRIS BELL',101,WHITE,700,'roman')
    line((845,46),(845,131),'#507078',2)
    text(896,88,'아이리스 벨',51,GOLD,750)
    text(1222,89,'철도 신호수',37,WHITE,520)
    for i,c in enumerate(['#aa4422','#0d3d53','#67172e','#dbaa64','#f8efd8','#249fa1']):
        x=1625+i*84;rect((x,68,x+73,111),c)
    text(2320,90,title,64,WHITE,770,limit=1020)
    text(3735,90,en,37,GREEN,650,'en','right',limit=405)
    line((3796,46),(3796,131),'#507078',2)
    text(3893,91,f'{no:02}',75,WHITE,650,'en','center')
    line((56,2053),(3944,2053),INK,3)
    rect((58,2088,82,2112),TEAL)
    text(110,2100,note,36,TEXT,530,limit=2910)
    text(3942,2102,'IRIS RAIL    /    MODEL SHEETS     +     '+f'{no:02d}',33,SLATE,640,'en','right')
def source(name):
    if '/' not in name:
        key=name.split('_')[0]
        folder='body' if key in ('hero','npc') else 'heads' if key in ('head','detail','pin','expr','gaze','base','locks') else 'equipment' if key in ('glove','sleeve','cuff','button','grip','fingers','lamp') else 'uniform'
        name=folder+'/'+name
    inputs.append(name+'.png')
    return S/(name+'.png')
def photo(name,box,mode='fit',bounds=None,alpha=1):
    x,y,b,e=map(round,box);w=b-x;h=e-y
    with Image.open(source(name)) as raw:
        p=raw.convert('RGBA')
    if bounds:p=p.crop(tuple(round(k*l) for k,l in zip(bounds,(p.width,p.height,p.width,p.height))))
    if mode=='trim':
        bb=p.getchannel('A').point(lambda v:255 if v>20 else 0).getbbox()
        if bb:p=p.crop(bb)
    if mode=='fill':p=ImageOps.fit(p,(w,h),Image.Resampling.LANCZOS)
    else:p=ImageOps.contain(p,(w,h),Image.Resampling.LANCZOS)
    if alpha<1:p.putalpha(p.getchannel('A').point(lambda v:int(v*alpha)))
    x+=(w-p.width)//2;y+=(h-p.height)//2
    im.paste(p,(x,y),p.getchannel('A'));return x,y,p.width,p.height
def label(x,y,idx,title,en='',dark=False,small=False):
    ko=WHITE if dark else INK;muted=GREEN if dark else TEAL
    num=f'{idx:02d}';size=38 if small else 43
    n=font(size-3,680,'en').getlength(num);k=font(size,700).getlength(title);e=font(size-7,570,'en').getlength(en) if en else 0
    a=x-(n+33+k+(68+e if en else 0))/2
    text(a,y,num,size-3,muted,680,'en')
    text(a+n+33,y,title,size,ko,700)
    if en:
        line((a+n+64+k,y+15),(a+n+76+k,y-15),muted,3)
        text(a+n+101+k,y+2,en,size-7,muted if dark else SLATE,570,'en')
def finish():
    im.save(out/(tag+'.png'),compress_level=3,dpi=(240,240))
    im.resize((1500,810),Image.Resampling.LANCZOS).save(pr/(tag+'.jpg'),quality=94,subsampling=0)
    (pr/(tag+'.json')).write_text(json.dumps(dict(page=number,title=chapter,id=tag,images=inputs),ensure_ascii=False,indent=2),encoding='utf8')
    print('PLATE',tag,chapter,flush=True)
def framebox(x,y,r,b,idx,title,name,en='',mode='fit',bg=PALE,band=False,small=False,bounds=None):
    x,y,r,b=map(int,(x,y,r,b));depth=83 if small else 92
    rect((x,y,r,b-depth),bg)
    if band:rect((x,b-depth,r,b),INK)
    else:line((x,b-depth),(r,b-depth),LINE,2)
    margin=0 if mode=='fill' else 15 if mode=='fit' else 44
    photo(name,(x+margin,y+margin,r-margin,b-depth-margin),mode,bounds)
    label((x+r)/2,b-depth/2,idx,title,en,band,small)
def grid(no,title,en,note,slug,rows,weights=None):
    openplate(no,title,en,note,slug)
    weights=weights or [1]*len(rows)
    y=230;idx=0
    for row,weight in zip(rows,weights):
        height=(2025-230-28*(len(rows)-1))*weight/sum(weights)
        unit=(W-112-30*(len(row)-1))/sum((a[4] if len(a)>4 else 1) for a in row);x=56
        for it in row:
            idx+=1;name,ko=it[:2];eng=it[2] if len(it)>2 else '';mode=it[3] if len(it)>3 else 'fit'
            width=unit*(it[4] if len(it)>4 else 1)
            framebox(x,y,x+width,y+height,idx,ko,name,eng,mode,PALE if (idx%2) else '#e9ece9',len(rows)==1 or len(row)<=3,len(row)>4,it[5] if len(it)>5 else None)
            x+=width+30
        y+=height+28
    finish()
def full(name,x,top,ht,alpha=1):
    return photo(name,(x-ht*.49,top,x+ht*.49,top+ht),'fit',alpha=alpha)
def cover(npc=False):
    v='npc' if npc else 'hero'
    openplate(19 if npc else 1,'NPC 전신' if npc else '전신과 제복','NPC  /  TURNAROUND' if npc else 'HERO  /  TURNAROUND',
    '같은 자세로 본 NPC입니다. 랜턴을 포함해 삼각형 46,719개입니다.' if npc else '키 172 cm   /   양팔을 벌린 기본자세   /   왼쪽과 오른쪽은 아이리스가 바라보는 방향을 기준으로 합니다.',v+'_turnaround')
    top=232;ht=1715;xx=[615,1484,2354]
    bottom=top+ht-(ht*0.055/1.83)
    meta=json.loads((S/'body/hero.json').read_text())['bones']
    for z in [1.72,1.526,meta['LeftArm'][0][2],meta['Hips'][0][2],meta['LeftLeg'][0][2],0]:
        yy=bottom-z*ht/1.83;dashed(58,yy,2913,'#b5c5bf')
        line((56,yy),(80,yy),'#95aba8',3)
    for i,(direction,ko,en) in enumerate([('front','정면','FRONT'),('left','왼쪽','LEFT'),('back','뒷면','BACK')]):
        x=xx[i];line((x,223),(x,1949),'#d7ded6',2);full(v+'_'+direction,x,top,ht)
        rect((x-66,1939,x+66,1945),BRASS)
        label(x,1990,i+1,ko,en)
    rect((2952,185,3999,2030),INK)
    for i,(src,ko,en,bounds) in enumerate([('npc_front' if npc else 'head_front','얼굴과 앞머리','PORTRAIT',(.37,.016,.63,.244) if npc else None),('npc_back' if npc else 'jacket_back','옷깃과 등 장식','BACK DETAIL',(.317,.174,.683,.4) if npc else None)]):
        y=218+899*i
        framebox(2981,y,3969,y+888,i+4,ko,src,en,'fill' if i==1 else 'fit',PALE,True,True,bounds)
    finish()
def scaleplate():
    openplate(2,'전신 비례와 높이','ORTHOGRAPHIC','장화 밑창부터 잰 높이입니다. 어깨·골반·무릎은 관절의 중심을 기준으로 표시했습니다. 위에서 본 모습은 배율이 다릅니다.','proportions')
    poses=json.loads((S/'body/hero.json').read_text())['bones']
    ht=1750;top=229;base=top+ht-ht*.055/1.83
    for j in range(0,173,2):
        yy=base-j*ht/183;w=32 if j%10==0 else 16
        line((75,yy),(75+w,yy),SLATE,2)
    for z,tx in [(1.72,'정수리'),(poses['LeftArm'][0][2],'어깨'),(poses['Hips'][0][2],'골반'),(poses['LeftLeg'][0][2],'무릎'),(0,'밑창')]:
        yy=base-z*ht/1.83;dashed(367,yy,2680,'#acbdb3')
        text(134,yy-16,tx,32,TEXT);text(134,yy+30,f'{z*100:.1f} cm',34,TEAL,630,'en')
    for i,(direction,ko,en,x) in enumerate([('front','정면','FRONT',936),('left','왼쪽','LEFT',1780),('right','오른쪽','RIGHT',2330)]):
        full('hero_'+direction,x,top,ht);label(x,1998,i+1,ko,en)
    framebox(2710,230,3945,935,4,'위에서 본 모습','hero_top','TOP','trim',PALE,True,True)
    framebox(2710,965,3312,2028,5,'앞 사선','hero_three','','trim',PALE)
    framebox(3340,965,3945,2028,6,'뒤 사선','hero_rear','','trim',PALE)
    finish()
if __name__=='__main__':
    for n in sys.argv[1:]:
        if n=='1':cover()
        if n=='2':scaleplate()
        if n=='19':cover(True)
