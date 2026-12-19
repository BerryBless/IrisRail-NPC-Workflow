"""Per-component layout, keyed directly to paths in the three render batches."""
from layout import *
pages={}
def define(n,*data):pages[n]=data
def row(keys,labels,prefix='',mode='fit'):
    return [(prefix+k,t,'',mode) for k,t in zip(keys.split(),labels.split('|'),strict=True)]
define(3,'얼굴과 머리 모양','HEAD  /  VIEWS','왼쪽 귀 위에 꽃핀을 꽂았습니다. 옆모습에서는 볼을 감싸는 앞머리와 목덜미에 닿는 단발의 길이가 보입니다.','head',[
row('front three_left left back_three','정면|왼쪽 사선|왼쪽|왼쪽 뒤','head_'),
row('three_right right back top','오른쪽 사선|오른쪽|뒷면|정수리','head_')])
define(4,'단발과 덧붙인 가닥','HAIR  /  LAYERS','윗줄은 처음 만든 단발입니다. 납작한 꽃핀은 원형에 붙어 있습니다. 아래 가운데 두 장은 나중에 덧붙인 가닥만 따로 찍었습니다.','hair',[
row('front left back right','기본 단발 앞|왼쪽|뒤|오른쪽','base_'),
[('detail_bangs','앞머리','','fill'),('locks_front','앞쪽 가닥'),('locks_back','뒤쪽 가닥'),('detail_bob','뒷머리 끝','','fill')]])
define(5,'꽃핀','HAIR ORNAMENT','가운데에는 청록색 보석을 놓고 양쪽 날개에는 금색 선을 둘렀습니다. 아래쪽 세 장은 꽃핀만 따로 찍었습니다.','hairpin',[
[('head_three_left','꽃핀을 꽂은 모습'),('detail_pin','왼쪽 앞에서 본 모습','','fill',1.38),('detail_pin_side','옆에서 본 모습','','fill',1.38)],
row('front side back','정면|사선|뒷면','pin_','trim')],[1.18,.82])
define(6,'눈과 시선','EYES  /  GAZE','눈동자와 속눈썹은 얼굴 표면을 따라 움직입니다. 아랫줄은 고개를 고정하고 시선만 바꾼 모습입니다.','eyes',[
[('detail_eye','홍채와 속눈썹','','fill',1.1),('detail_eyes','눈매','','fill',1.56),('detail_nose_mouth','코와 입술','','fill',1.02)],
[('gaze_'+key,ko,'','fill',1,(.145,.375,.855,.805)) for key,ko in zip(('left','right','up','down'),('왼쪽 보기','오른쪽 보기','위 보기','아래 보기'))]],[1.1,.9])
define(7,'표정','FACIAL EXPRESSIONS','눈썹과 입꼬리가 움직이는 모습을 같은 거리에서 촬영했습니다. 윙크는 왼쪽 눈만 감은 표정입니다.','expressions',[
row('neutral happy blink wink','무표정|미소|눈 감기|윙크','expr_'),
row('angry sad surprised relaxed','화난 표정|슬픈 표정|놀란 표정|편안한 표정','expr_')])
vowels=[('aa','아'),('ih','이'),('ou','우'),('ee','에'),('oh','오')]
define(8,'발음과 입 모양','MOUTH  /  VISEMES','각 모음의 표정 키를 하나씩 켰습니다. 아랫줄은 바로 위 얼굴의 입 주변을 같은 배율로 확대한 모습입니다.','visemes',[
[('expr_'+key,ko,key.upper()) for key,ko in vowels],
[('expr_'+key,ko+' 발음','','fill',1,(.402,.75,.645,.906)) for key,ko in vowels]],[1.31,.69])
define(9,'재킷과 옷깃','UNIFORM  /  JACKET','두 줄 단추와 금색 테두리가 허리 쪽으로 모입니다. 등판에는 철도 신호수를 상징하는 날개 문장을 달았습니다.','jacket',[
row('front side back','앞판|옆모습|등판','jacket_'),
row('shoulder ribbon buttons crest','견장과 어깨|옷깃과 리본|두 줄 단추|등판 문장','','fill')],[1.19,.81])
define(10,'브로치와 금속 장식','INSIGNIA','리본과 등판, 단추 가운데에 별 문양을 반복했습니다. 아래쪽에는 옷감을 가리고 금속 부품만 남겼습니다.','insignia',[
row('ribbon crest buttons','리본에 단 브로치|등에 단 날개 문장|앞여밈과 단추','','fill'),
row('brooch brooch_side wings stud','브로치 앞면|브로치 옆면|날개 문장|별 단추','','trim')],[1.04,.96])
define(11,'허리띠와 가방','BELT  /  POUCH','왼쪽 허리에는 뚜껑이 달린 가방을 찼습니다. 반대쪽에는 길이가 다른 사슬 두 줄이 늘어집니다.','belt',[
row('front side back','정면|옆면|뒷면','belt_'),
row('buckle chain pouch coattail','버클|장식 사슬|허리 가방|재킷 뒷자락','','fill')])
define(12,'치마와 자수','SKIRT  /  HEM','앞은 짧고 뒤는 길게 재단했습니다. 앞자락 아래로 흰 주름 장식이 드러납니다.','skirt',[
row('front side back','정면|옆면|뒷면','skirt_'),
[('embroidery','별과 잎사귀 자수','','fill',1.15),('frill','금색 테두리와 주름','','fill',1.15),('coattail','허리 아래의 뒷자락','','fill',1)]],[1.22,.78])
define(13,'부츠','BOOTS','종아리까지 올라오는 가죽 부츠입니다. 앞쪽은 끈으로 조여 묶고 발목에는 금색 버클을 달았습니다.','boots',[
row('boots_front boots_side boots_back soles','정면|옆면|뒷면|밑창'),
row('laces toe boot_clasp heel','부츠 끈|앞코|옆 버클|발목과 굽','','fit')],[1.21,.79])
define(14,'양팔과 소맷단','SLEEVES  /  CUFFS','소매의 금색 띠와 팔꿈치 주름, 장갑 위로 덮이는 소맷단이 한눈에 보이도록 어깨부터 손끝까지 세로로 맞췄습니다.','sleeves',[
row('L_front L_back R_front R_back','왼팔 앞|왼팔 뒤|오른팔 앞|오른팔 뒤','sleeve_'),
[('uniform/sleeve','소매 옆선','','fit',1.38),('cuff','소맷단의 물결 주름','','fit',1),('button','손목의 별 단추','','fill',.88)]],[1.34,.66])
define(15,'손과 장갑','GLOVES','손등에는 박음질 세 줄을 넣었습니다. 손바닥 쪽에서는 엄지가 갈라지는 위치와 손가락 길이를 볼 수 있습니다.','gloves',[
row('L_back L_palm R_back R_palm side','왼손등|왼손바닥|오른손등|오른손바닥|엄지 쪽','glove_'),
row('glove_stitch fingers cuff button','손등의 박음질|손가락 마디|소맷단과 손목|손목 단추','','fit')],[1.22,.78])
define(16,'철도 신호용 랜턴','SIGNAL LANTERN','앞면에는 청록색 렌즈가, 뒷면에는 빨간색 렌즈가 달려 있습니다. 양옆에는 손잡이가 돌아가는 축을 뒀습니다.','lantern',[
row('front left back side','정면|왼쪽|뒷면|오른쪽','lamp_'),
row('angle reverse top bottom','앞 사선|뒤 사선|윗면|바닥','lamp_')])
define(17,'랜턴을 쥔 왼손','GRIP  /  DETAILS','막차에 신호를 보내려고 랜턴을 들어 올리는 순간입니다. 윗줄은 같은 동작의 42번째 프레임에서 손목과 손잡이를 가까이서 본 모습입니다.','grip',[
row('grip grip_side grip_detail','앞에서 본 손목|옆에서 본 손목|손가락과 손잡이'),
row('lens handle pivot badge','렌즈와 챙|가죽 손잡이|손잡이 회전축|옆판의 날개 문장','lamp_')],[1.12,.88])
define(20,'와이어프레임 비교','TOPOLOGY','윗줄은 주인공, 아랫줄은 NPC입니다. 같은 각도에서 보면 특히 옷깃과 치맛자락에서 면의 크기가 달라집니다.','topology',[
[(k+'_mesh',a+' 전신','','fit',.84),(k+'_mesh_face',a+' 얼굴과 옷깃','','fill',1.01),(k+'_mesh_hem',a+' 허리와 치마','','fill',1.01)] for k,a in [('hero','주인공'),('npc','NPC')]])
define(21,'주인공과 NPC 비교','HERO  /  NPC','랜턴을 포함한 삼각형 수입니다. 주인공 871,448개에서 NPC 46,719개로 94.6% 줄였습니다.','comparison',[
[(k+'_three',a+' 앞 사선','','fit',.78),(k+'_rear',a+' 뒤 사선','','fit',.78),('../lod/shots/'+k+'_face',a+' 얼굴','','fill',1),('../lod/shots/'+k+'_hand',a+' 손과 랜턴','','fit',.98)] for k,a in [('hero','주인공'),('npc','NPC')]])
define(22,'무릎과 부츠 안쪽','LOWER LEG  /  DETAIL','치마를 가리고 무릎부터 발끝까지 촬영했습니다. 네 번째 사진은 왼쪽 부츠만 따로 떼어 안쪽에서 본 모습입니다.','lower_leg',[
row('legs_front legs_side legs_back boot_inner','정면|왼쪽|뒷면|왼쪽 부츠 안쪽')])
if __name__=='__main__':
    for n in map(int,sys.argv[1:] or pages.keys()):grid(n,*pages[n])
