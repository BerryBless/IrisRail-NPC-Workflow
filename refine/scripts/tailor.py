from atelier import *
def tunic(w):
    high,low=w.high,w.low
    for x,z in [(-48,1176),(53,1179),(-43,1139),(49,1144),(-94,1322),(-52,1036)]:
        a=9.7 if z<1200 else 7.9
        c=w.on(x,z,1.8)
        w.stud(c,a,0,4.3,a,n=24 if high else 12 if not low else 6)
        if not low:
            w.ring(c-Y*3.1,a*.82,a*.82,.82,2)
            w.stud(c-Y*4,a*.68,1,1.15,a*.68)
            w.star(c-Y*5.4,a*.61)
            if high:
                for j in range(16):
                    t=TAU*j/16
                    w.stud(c+Vector((cos(t)*a*.91,-2.1,sin(t)*a*.91)),.52,2,n=6)
    if low:return
    for i,lapel in enumerate([[(-112,1312),(-93,1292),(-69,1267),(-41,1244),(4,1213),(44,1183)],[(109,1322),(95,1292),(66,1264),(42,1243),(11,1218),(-37,1183)]]):
        w.piping(lapel,1.38,0,1.35)
        w.stitch([(x,z+3.9) for x,z in lapel],2,1.5,.30,3.6)
    for j in [-1,1]:
        bow=[(j*19,1387),(j*39,1393),(j*62,1396),(j*73,1395),(j*74,1376),(j*74,1353),(j*70,1347),(j*48,1350),(j*25,1356)]
        w.line(bow,.88,8,1.1,70)
        w.stitch([(x*.956,z+(1.8 if z<1360 else -2.3)) for x,z in bow],3,1.18,.27,3.1)
        tail=[(j*15,1346),(j*29,1324),(j*41,1305),(j*54,1292)]
        w.piping(tail,.82,3,1.5)
        if high:w.stitch([(x-j*2.9,z) for x,z in tail],8,1.63,.33,2.9)
        # Fine line on the princess seam, where the cloth turns towards the waist.
        path=[(j*86,1261),(j*94,1237),(j*87,1203),(j*74,1163),(j*67,1139)]
        w.piping(path,.79,4,1.35)
        w.stitch([(x-j*2.1,z) for x,z in path],10,1.5,.31,3.45)
    c=Vector((.1,-174,1366))
    for j in range(28):
        a=TAU*(j+.5)/28
        w.stud(c+Vector((22.6*cos(a),.65,26.36*sin(a))),.84,2,n=8)
    for j in [-1,1]:
        for k in range(3):
            arc=[(j*19,1376-k*6),(j*30,1384-k*8),(j*43,1386-k*8.8),(j*(57-k*4),1388-k*9)]
            path=w.lay(arc,1.12,19)
            w.tube(path,[.3+sin(pi*i/18)*.53 for i in range(19)],8)
    for x in [-8.5,8.5]:
        w.piping([(x,1330),(x*1.2,1305),(x*.91,1275),(x*.8,1251)],.6,9,.72)
    for z in (1316,1297,1278,1259):
        c=w.on(0,z,1.4);w.stud(c,2.43,1,1.3,2.43);w.stud(c-Y*1.1,1.94,9)
def belt(w):
    if w.low:return
    ctrl=[(-24,1099),(-21,1117),(-16,1121),(15,1119),(21,1115),(21,1095),(16,1086),(-16,1088),(-24,1094),(-24,1099)]
    w.line(ctrl,2.05,0,2.1,80)
    w.line([(-23,1104),(-17,1103),(-7,1103),(6,1102)],1.64,2,3.5,28)
    w.stud(w.on(6,1102,3),2.29,1)
    for x,z in [(-35,1105),(-51,1107),(-67,1110)]:
        c=w.on(x,z,1.38);w.stud(c,1.88,6,1,1.88);w.ring(c-Y*.44,2.1,2.1,.44,1,n=14)
    for line in [[(-82,1133),(-44,1123),(-12,1117)], [(-89,1092),(-59,1090),(-28,1088)],[(27,1091),(37,1090),(45,1089)]]:
        w.stitch(line,3,1.37,.39,3.8)
    # The ticket pouch follows the actual folded flap.
    ctrl=[(49,1106),(55,1096),(70,1072),(81,1067),(98,1072),(113,1077)]
    w.line(ctrl,1.12,5,1.6,44)
    w.stitch([(x,z+2.85) for x,z in ctrl],2,1.92,.39,3.6)
    w.stitch([(52,1081),(60,1054),(74,1028),(83,1027),(106,1032),(122,1038)],3,1.32,.48,4.3)
    c=w.on(99,1058,2)
    w.stud(c,8.6,0,3.6,8.25);w.ring(c-Y*3,6.9,6.9,.82,2);w.stud(c-Y*3.4,5.94,4,1,5.94)
    w.star(c-Y*4.64,4.9,2)
    # Swag of individual interlocking oval links, supported at the belt and coat button.
    for start,end,drop in [((-86,1108),(-52,1036),21),((-86,1108),(-23,1096),36)]:
        pts=[]
        for t in np.linspace(0,1,80):
            x=(1-t)*start[0]+t*end[0]-15*sin(pi*t)
            z=(1-t)*start[1]+t*end[1]-drop*4*t*(1-t)
            pts.append(w.on(x,z,5+sin(pi*t)*8))
        for _ in range(4):pts=[pts[0]]+[a*.25+b*.5+d*.25 for a,b,d in zip(pts,pts[1:],pts[2:])]+[pts[-1]]
        if not w.high:
            w.tube(pts[::3],.89,0);continue
        lens=np.cumsum([0]+[(a-b).length for a,b in zip(pts,pts[1:])])
        for i,s in enumerate(np.linspace(0,lens[-1],int(lens[-1]/3.45))):
            j=min(78,int(np.searchsorted(lens,s,side='right')-1));c=pts[j].lerp(pts[j+1],(s-lens[j])/(lens[j+1]-lens[j]))
            u=(pts[min(79,j+2)]-pts[max(0,j-1)]).normalized()
            v=Quaternion(u,(-1 if i%2 else 1)*.7)@u.cross(Y).normalized()
            w.ring(c,2.72,1.61,.53,0 if i%2 else 2,u,v,12)
    c=w.on(-86,1108,4.3);w.stud(c,4.4,0);w.stud(c-Y*3,2.5,7)
def boots(w):
    # Replace the ambiguous lace marks with stitched leather tongues and paired brass eyelets.
    for side in (-1,1):
        def cx(z):
            return float(np.interp(z,[134,185,237,306,358],[(-35 if side<0 else 47),(-40 if side<0 else 51),(-48 if side<0 else 57),(-56 if side<0 else 64),(-63 if side<0 else 66)]))
        cols,rows=(5,13) if w.low else (17,67) if w.high else (9,41)
        levels=np.linspace(136,365,77)
        near=np.array([min(w.on(cx(z)+a,z).y-.017*a*a for a in np.linspace(-18,18,14)) for z in levels])
        for i in range(4):near=np.minimum(near, np.convolve(np.pad(near,2,mode='edge'),[.10,.22,.36,.22,.10],'valid'))
        def tongue(u,z):
            x=cx(z)+u*(17.2+(z-134)*.025)
            front=float(np.interp(z,levels,near))-3.6+4.7*u*u
            p=w.on(x,z,.86)
            p.y=min(p.y,front)
            return p
        for j,z in enumerate(np.linspace(136,365,rows)):
            for i,u in enumerate(np.linspace(-1,1,cols)):
                t=len(w.v);w.v.append(tongue(u,z))
                if i*j:w.face((t-cols-1,t-cols,t,t-1),5 if i not in (1,cols-1) else 6)
        for sign in [-1,1]:
            rail=[tongue(.94*sign,z) for z in np.linspace(136,365,13 if w.low else 58)]
            for p,q in zip(rail,rail[1:]):
                t=len(w.v)
                w.v.extend([p,q,q+Y*13,p+Y*13])
                w.face((t,t+1,t+2,t+3) if sign>0 else (t+3,t+2,t+1,t),6)
            if w.low:continue
            w.tube(rail,1.09,6)
            if w.high:
                for i in range(0,57,1):w.tube([rail[i]-Y*1.08,rail[i].lerp(rail[i+1],.6)-Y*1.08],.28,3,4)
        pairs=[]
        for z in np.linspace(151,349,10):
            row=[]
            for sign in (-1,1):
                c=tongue(.696*sign,z)-Y*1.35
                if not w.low:
                    w.stud(c,3.8,6,1.23,3.8,n=10);w.ring(c-Y,3.26,3.26,.89,0,n=16 if w.high else 8)
                else:w.stud(c,3.7,0,1.35,3.7,n=4)
                row.append(c-Y*2.1)
            pairs.append(row)
        for i,(a,b) in enumerate(zip(pairs,pairs[1:])):
            for j in range(2):
                start=a[j];end=b[1-j]
                compact=[]
                for t in np.linspace(0,1,3 if w.low else 14):
                    co=start.lerp(end,t)
                    co.y=min(co.y,tongue(0,co.z).y-1.77)-sin(t*pi)*(1.1+j*2.9)
                    compact.append(co)
                w.tube(compact,1.38,3 if j==0 else 6)
        w.tube([pairs[0][0],tongue(0,151)-Y*3,pairs[0][1]],1.52,6)
        if w.low:continue
        for offset in [-1,1]:
            path=[(cx(z)+offset*d,z) for d,z in [(14,349),(6,354),(2,359),(9,365),(17,366),(22,359),(12,354),(1,353),(4,334),(9,323)]]
            ribbon=w.lay(path,10.5,63)
            for p in ribbon:p.y=tongue(0,p.z).y-7
            w.tube(ribbon,1.55,6)
            w.stud(ribbon[-1],1.7,0,1.75,4.08,n=10)
        w.stud(tongue(0,354)-Y*8,4.5,3)
        for k in [-1,1]:
            cap=[(cx(140)+k*d,z) for d,z in [(0,69),(8,66),(15,63),(21,59),(25,53)]]
            w.line(cap,.91,6,1,30)
            w.stitch([(x,z-2.3)for x,z in cap],3,1.15,.43,3.1)
            for a in range(4):
                p=w.on(cx(140)+k*(4+a*5),63-a*1.95,.94)
                w.stud(p,.85,6,n=6)
        path=[(cx(151)+d,140-(d/34)**2*9) for d in [-22,-19,-12,0,12,19,22]]
        w.stitch(path,3,1.7,.44,3.6)
        c=w.on(cx(151),123,2.4);w.stud(c,4.65,0,2.3,4.65);w.star(c-Y*2.7,3.49,2)
