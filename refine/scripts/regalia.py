from atelier import *

def flourish(w,x,z,sign,amp=1):
    def draw(controls,mat,radius):
        pts=w.lay([(x+sign*a*amp,z+b*amp)for a,b in controls],1.45,26)
        w.tube(pts,[.18+radius*sin(pi*j/25)**.65 for j in range(26)],mat)
    draw([(0,0),(4,9),(12,17),(24,16),(32,19),(32,26),(27,28),(25,25),(28,23)],0,.935)
    draw([(4,8),(16,7),(23,11),(38,10),(47,16)],2,.71)
    draw([(6,11),(8,21),(14,27),(16,35),(20,40)],2,.695)
    for a,b,h in [(11,8,-1),(19,9,-1),(12,16,1),(27,12,-1),(17,16,1)]:
        draw([(a,b),(a+2,b+4*h),(a+8,b+6*h),(a+12,b+7*h)],0,1.46)
def insignia(w,x,z,r):
    c=w.on(x,z,2.8)
    w.stud(c,r,0,r*.34,r,n=18 if not w.low else 6)
    sign=1 if w.back else -1
    w.stud(c+Y*(sign*.32*r),.82*r,4,.225*r,.82*r,n=18 if not w.low else 6)
    if not w.low:
        w.ring(c+Y*(sign*.38*r),.84*r,.84*r,.79,2)
        w.star(c+Y*(sign*.606*r),r*.711,2)
        w.stud(c+Y*(sign*.69*r),.16*r,7,n=10)
def hem(w):
    for x,z in [(-103,885),(128,698),(145,528)]:
        insignia(w,x,z,10.3)
    if w.low:return
    for sign in (-1,1):
        rail=[(-89,963),(-100,902),(-109,831),(-119,730),(-126,643),(-131,566)] if sign==-1 else [(90,963),(104,884),(120,805),(130,730),(139,634),(148,542)]
        w.line(rail,1.14,0,1.45,122)
        w.stitch([(x-sign*5,z) for x,z in rail],2,1.73,.39,4.6)
        # Centre panel. A single rising trail of tiny diamonds above the skirt border.
        path=[(sign*3,570),(sign*19,546),(sign*44,524),(sign*67,516),(sign*85,520)]
        w.line(path,.97,0,1.78,50)
        w.line([(x,z-5)for x,z in path],.62,2,1.46,50)
        flourish(w,sign*12,538,sign,1.28)
        w.line([(sign*8,559),(sign*16,575),(sign*13,589),(sign*6,603),(0,612)],.72,0,1.35,44)
        w.stitch([(sign*3,484),(sign*38,485),(sign*68,487),(sign*86,493)],3,1.65,.52,4.5)
        for k in range(3):
            a=sign*(148+k*36);z=574+k*9 if sign<0 else 565+k*8
            flourish(w,a,z,sign,.79)
        for i in range(4):
            a=sign*(21+18*i);z=509-.1*abs(a)
            c=w.on(a,z,1.6);w.star(c,3.9 if i%2==0 else 2.5,2,.72)
    for z,d in [(531,6.0),(582,11.1),(624,5.4),(645,2.7)]:
        c=w.on(0,z,2.21);w.star(c,d,2,.65)
    # Raised scallops follow the ivory petticoat without flattening the folds.
    for side in (-1,1):
        path=[(side*126,505),(side*162,500),(side*199,513),(side*237,525),(side*255,534)]
        if side<0:path=[(x,z+10)for x,z in path]
        w.stitch(path,1,1.72,.45,4.1)
def crest(w):
    if w.low:return
    w.back=True
    for side in (-1,1):
        path=[(side*7,1040),(side*16,995),(side*26,942),(side*32,906),(side*61,910),(side*106,932),(side*139,955)]
        w.line(path,.99,0,1.55,105)
        w.stitch([(x,z+4.2)for x,z in path],2,1.44,.35,4.22)
        flourish(w,side*47,924,side,1.05)
        # Open wings and a pendant on the back collar.
        for k in range(3):
            pl=[(side*10,1297-k*8),(side*28,1296-k*7),(side*(56-k*7),1303-k*9),(side*(70-k*10),1318-k*13)]
            pat=w.lay(pl,2,53)
            w.tube(pat,[.19+1.92*max(0,sin(pi*j/52))**.59 for j in range(53)],0)
        w.line([(side*3,1340),(side*15,1333),(side*26,1302),(side*14,1272),(0,1250)],1.25,2,2.5,64)
        w.line([(side*24,1245),(side*28,1217),(side*31,1180),(side*27,1145)],.66,4,1.09,52)
    insignia(w,2,1297,19)
    for z,r in [(1264,3),(1256,2),(1245,4.8)]:w.stud(w.on(1,z,2.56),r,0 if z>1250 else 7)
    w.back=False
