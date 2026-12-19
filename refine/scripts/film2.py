"""Edit real workshop renders, the acting take and the camera orbit. No generated in-betweens."""
from pathlib import Path
import sys, json
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R.parent/'scripts'))
import film as f
f.OUT=R/'film'
S=R/'shots'
from film import Cut,feature,mount,plate,title,ImageDraw
data=json.loads((R/'logs'/'results.json').read_text(encoding='utf8'))
def twin(a,b,section,heading,sub,left='수정 전',right='수정 후'):
    out=plate(section,'IRIS  /  II',heading,sub)
    d=ImageDraw.Draw(out)
    for x,path,label in ((300,a,left),(780,b,right)):
        mount(out,path,(x,581),(455,791))
        title(d,(x,1020),label,f.SANS,36,f.IVORY,590)
    return out
def cover():
    out=f.paper().copy()
    d=ImageDraw.Draw(out)
    f.crest(d,540,84)
    title(d,(264,85),'THE LAST',f.BOLD,30,f.GOLD,tracking=6)
    title(d,(816,85),'DEPARTURE',f.BOLD,30,f.GOLD,tracking=6)
    mount(out,S/'V2_Hero_portrait.png',(540,583),(854,899))
    title(d,(540,1134),'IRIS BELL',f.SERIF,144,f.IVORY,tracking=11)
    title(d,(540,1249),'두 번째 제작기  ·  야간 열차의 신호수',f.KOREAN,40,f.MINT,620)
    return out
def edit(_):
    yield Cut(cover(),45,'cover')
    for i,(name,title_,sub,srcs,hold) in enumerate((
        ('ORIGIN','처음에는 빈손이었습니다','Tripo에서 만든 원형에 명암과 골격을 입혔습니다',['../shots/HD_front','../shots/01_wire','../shots/01_ink_body','../shots/03_rig'],17),
        ('SIGNAL','야간 열차의 신호등','황동 몸체 앞뒤에 서로 다른 렌즈를 달았습니다',['../lamp_stages/20261219_180919_432278/'+n for n in ('01_body','02_optics','03_winged_signal','03_winged_signal_ruby')],15),
        ('PORTRAIT','청록색 눈동자를 다시 그렸습니다','이마에 튄 피부색과 겹친 눈썹을 차례로 고쳤습니다',['eye_work/'+n+'/neutral' for n in ['before_Hero','polish1_Hero','polish3_Hero','celadon_Hero']],21),
        ('COPPER','머리카락이 흐르는 방향을 따라','윤곽 밖으로 튀는 잔머리를 줄이고 꽃잎을 세웠습니다',['hair_work/00_Hero_55','hair_work/01_Hero_0','hair_work/04_Hero_55','hair_work/04_Hero_pin'],19),
        ('TAILORING','리본에서 허리까지','별 단추와 리본의 솔기를 만들고 사슬을 걸었습니다',['tailor_work/00_jacket','tailor_work/01_tunic','tailor_work/02_belt','shots/V2_Hero_belt'],21),
        ('LEATHER','한쪽에 열 쌍씩','장화에 가죽 덧댐을 대고 황동 고리에 끈을 걸었습니다',['tailor_work/00_shoes','tailor_work/03_boots','shots/V2_Hero_shoes'],22),
        ('GOLDWORK','등에도 신호수의 표식을','치맛단에 금실을 두르고 등판에 날개를 달았습니다',['tailor_work/00_skirt','shots/V2_Hero_hem','tailor_work/00_back','shots/V2_Hero_back'],21),
        ('GLOVES','손가락 열 개를 다시 만들었습니다','손목을 자르고 새 장갑의 관절을 손잡이에 맞췄습니다',['glove_work/source/Hero_grip','glove_work/pattern/Hero_grip','glove_work/final/Hero_over','shots/V2_Hero_grip'],24),
        ('STUDIO','방송용 파일을 다시 열었습니다','VRM에서 모음과 눈 감기, 시선과 미소를 움직였습니다',['shots/06_VRM_'+p for p in ('rest','aa','blink','look_left','happy')],16),
    )):
        for j,src in enumerate(srcs):
            yield Cut(feature(R/(src+'.png'),name,title_,sub,f'{i+1:02} / {j+1:02}'),hold,name.lower() if j==len(srcs)-1 else '',6 if j and name in ('PORTRAIT','LEATHER') else 0)
    yield Cut(twin(R/'glove_work/source/Hero_grip.png',R/'glove_work/final/Hero_grip.png','CONTACT','손잡이를 쥔 모양이 달라졌습니다','손바닥과 네 손가락이 손잡이에 닿습니다'),57,'before_after')
    yield Cut(twin(R/'glove_work/final/NPC_before_pad.png',R/'glove_work/final/NPC_grip.png','NPC CONTACT','멀리서는 안 보이던 틈','면 사이를 측정한 뒤 왼손 안쪽을 도톰하게 했습니다'),55,'npc_pad')
    for kind,heading,sub in (('orbit','한 바퀴 돌아본 제복','같은 자세에서 카메라만 한 바퀴 돌렸습니다'),('motion','막차에 신호를 보냅니다','본과 표정으로 만든 4초 동작입니다')):
        for n in range(1,97):
            yield Cut(feature(S/kind/f'{n:04}.png','LAST DEPARTURE',heading,sub,'24 FPS'),1,kind+str(n) if n in (1,49,68) else '')
    h,n=data['Hero']['triangles'],data['NPC']['triangles']
    yield Cut(twin(S/'V2_Hero_body.png',S/'V2_NPC_body.png','TWO DISTANCES','두 거리에서 같은 사람으로 보이나요?', '삼각형 수에 손에 든 신호등도 포함했습니다',f'주연   {h:,}',f'NPC   {n:,}'),88,'compare')
if __name__=='__main__':
    f.edit=edit
    f.encode(False)
    import subprocess
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y']
    for key in ('orbit','motion'):
        cmd+=['-framerate','24','-start_number','1','-i',str(S/key/'%04d.png')]
    subprocess.run(cmd+['-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0,scale=out_color_matrix=bt709:out_range=tv[v]',
        '-map','[v]','-map_metadata','-1','-an','-c:v','libx264','-crf','15','-preset','fast',
        '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-movflags','+faststart',str(f.OUT/'Iris_reel.mp4')],check=True)
