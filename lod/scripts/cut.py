"""Cut Iris Bell's single-source mesh reduction and synchronized acting comparison."""
import argparse
import json
import math
import os
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
COPY = json.loads((ROOT / "자막.json").read_text(encoding="utf-8"))
OLD = ROOT.parent / "refine"
SHOTS = ROOT / "shots"
OUT = ROOT / "film"
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
KR, SERIF, ROMAN = "NotoSansKR-VF.ttf", "NotoSerifKR-VF.ttf", "GARABD.TTF"
W, H, FPS = 1080, 1350, 24
TOP, BASE = 98, 1122
FIELD = (W, BASE - TOP)
INK, VELVET = "#03181e", "#0a3438"
GOLD, MINT, IVORY, RULE = "#f1c786", "#8ef0da", "#fff4dd", "#93784d"
FFMPEG = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]


@dataclass
class Shot:
    image: Image.Image
    frames: int
    mark: str = ""


@lru_cache(maxsize=48)
def font(size, weight, family):
    f = ImageFont.truetype(str(FONTS / family), size)
    if family in (KR, SERIF):
        f.set_variation_by_axes([weight])
    return f


def text(d, x, y, words, size, color=IVORY, weight=700, family=KR, align="center"):
    f = font(size, weight, family)
    left, top, right, bottom = f.getbbox(words)
    width = right - left
    start = round(x - {"left": 0, "center": width/2, "right": width}[align])
    if start < 22 or start + width > W - 22:
        raise ValueError(f"Title crosses the picture margin: {words}")
    d.text((start - left, round(y - (top + bottom)/2)), words, font=f, fill=color)


def diamond(d, x, y, r, color):
    d.polygon([(x-r,y),(x,y-r),(x+r,y),(x,y+r)], color)


def signal(d, x, y):
    for side in (-1, 1):
        for j in range(3):
            a, b, h = x + side*(16+j), x + side*(54-10*j), y-10+8*j
            d.polygon([(a,h),(b,h-6),(b-side*6,h),(a,h+4)], GOLD)
    for r, c in [(15,GOLD),(11,INK),(6,MINT)]:
        diamond(d,x,y,r,c)


@lru_cache(maxsize=1)
def backing():
    gradient = Image.linear_gradient("L").resize((W,H))
    return ImageOps.colorize(gradient, VELVET, INK)


def frame(label):
    im = backing().copy()
    d = ImageDraw.Draw(im)
    if label:
        signal(d, 101, 49)
        text(d, 178, 50, "IRIS  BELL", 44, GOLD, family=ROMAN, align="left")
        text(d, 1024, 49, label, 40, IVORY, 630, align="right")
    d.line((0, TOP-3, W, TOP-3), GOLD, 2)
    d.line((0, BASE+1, W, BASE+1), GOLD, 2)
    return im


def photo(src, size=FIELD, center=(.5,.5)):
    with Image.open(src) as a:
        return ImageOps.fit(a.convert("RGB"), size, Image.Resampling.LANCZOS, centering=center)


def render(key, kind):
    return SHOTS / f"{key}_{kind}.png"


def feature(path, label, heading, sub):
    im = frame(label)
    im.paste(photo(path, center=(.5,.12)), (0,TOP))
    d = ImageDraw.Draw(im)
    text(d,540,1196,heading,65,IVORY,800,SERIF)
    text(d,540,1281,sub,41,MINT,610)
    return im


def intro(hero):
    first = ROOT.parent / "shots"
    work = OLD / "tailor_work"
    yield Shot(feature(render("hero","face"), *COPY["opening"]), 38, "01_opening")
    for directory, name, duration in [
        (first, "01_clay", 10), (first, "01_wire", 8), (first, "01_ink", 10),
        (work, "00_jacket", 8), (work, "01_tunic", 9), (work, "02_belt", 13),
    ]:
        im = feature(directory / (name+".png"), *COPY["making"])
        yield Shot(im,duration,{"01_clay":"02_clay","02_belt":"03_goldwork"}.get(name,""))


STEPS = {k:COPY[k] for k in ("hero","trim","mid","low","npc")}


def stage(key, kind, count, original, caption=None, capture=None):
    label, note = STEPS[key]
    im = frame(label)
    d = ImageDraw.Draw(im)
    im.paste(photo(render(capture or key,kind),center=(.5,.13) if kind=="face" else (.5,.5)),(0,TOP))
    ratio = count / original
    text(d,52,1196,"삼각형",40,GOLD,630,align="left")
    text(d,200,1189,f"{count:,}",82,IVORY,830,align="left")
    if key == "hero":
        text(d,1025,1193,"원본",45,MINT,670,align="right")
    else:
        text(d,1025,1193,f"원본 대비 {100*(1-ratio):.1f}% 감소",43,MINT,700,align="right")
    d.rectangle((54,1243,1026,1249),"#305258")
    end = round(54+972*ratio)
    d.rectangle((54,1243,end,1249),GOLD if key=="hero" else MINT)
    diamond(d,end,1246,9,IVORY)
    text(d,540,1294,caption or note,40,IVORY,570)
    return im


def pair(a, b, title, subtitle):
    im = frame("")
    d = ImageDraw.Draw(im)
    for x, name, count, color in [(270,"주인공",a,GOLD),(810,"NPC",b,MINT)]:
        text(d,x-52,49,name,38,color,680,align="right")
        text(d,x-22,47,f"{count:,}",54,IVORY,770,align="left")
    signal(d,540,48)
    text(d,540,1195,title,58,IVORY,760,SERIF)
    text(d,540,1280,subtitle,40,MINT,590)
    return im


def divider(im, x):
    d = ImageDraw.Draw(im)
    d.line((x,TOP,x,BASE-1),GOLD,3)
    for y in (TOP+1,BASE-2):
        diamond(d,x,y,10,GOLD)


def reveal(counts, kind, title, subtitle, tag):
    before, after = (photo(render(k,kind), center=(.5,.13) if kind=="face" else (.5,.5))
                     for k in ("hero","npc"))
    base = pair(*counts,title,subtitle)
    base.paste(before,(0,TOP))
    # The two renders share a camera. Only the boundary moves, never the mesh.
    for i in range(65):
        t = min(1, max(0, (i-5)/19)) + min(1,max(0,(i-40)/19))
        x = round(W*(.5+.47*math.cos(math.pi*t/2)))
        out = base.copy()
        out.paste(after.crop((x,0,W,FIELD[1])),(x,TOP))
        divider(out,x)
        yield Shot(out,1,tag if i==32 else "")


def twins(im, kind):
    for i,key in enumerate(("hero","npc")):
        im.paste(photo(render(key,kind),(540,FIELD[1])),(i*540,TOP))
    divider(im,540)
    return im


def full_and_face(key, count, original, caption=None):
    im = stage(key,"face",count,original,caption)
    im.paste(photo(render(key,"body"),(540,FIELD[1])),(0,TOP))
    im.paste(photo(render(key,"face"),(540,FIELD[1]),(.45,.5)),(540,TOP))
    divider(im,540)
    return im


def acting(base, number, directories):
    im = base.copy()
    # Follow the camera's push-in for the lower eye detail. Both crops are identical.
    u = .5 - .5*math.cos(math.pi*min(1,(number-1)/95/.67))
    cx,cy = 423-121*u, 190+113*u
    span = 316 + 170*u
    half = span*349/540/2
    for i,directory in enumerate(directories):
        with Image.open(directory/f"{number:04}.png") as raw:
            src = raw.convert("RGB")
        im.paste(src.resize((540,675),Image.Resampling.LANCZOS),(540*i,TOP))
        box = (cx-span/2,cy-half,cx+span/2,cy+half)
        im.paste(src.resize((540,349),Image.Resampling.LANCZOS,box=box),(540*i,TOP+675))
    ImageDraw.Draw(im).line((0,TOP+675,W,TOP+675),GOLD,2)
    divider(im,540)
    return im


def savings(metrics):
    a,b=metrics['hero'],metrics['npc']
    title,subtitle,size,texture,primitives=COPY["cost"]
    im=pair(a['triangles'],b['triangles'],title,subtitle)
    d=ImageDraw.Draw(im)
    for i,k in enumerate(('hero','npc')):
        im.paste(photo(render(k,'face'),(540,588),(.5,.4)),(540*i,TOP))
    d.line((540,TOP,540,TOP+588),GOLD,2)
    for y,label,one,two in [
        (762,size,f"{a['bytes']/1e6:.1f} MB",f"{b['bytes']/1e6:.1f} MB"),
        (894,texture,'4,096 px','2,048 px'),
        (1026,primitives,str(a['primitives'])+'개',str(b['primitives'])+'개')]:
        text(d,215,y,one,53,GOLD,750)
        size_px=38
        while font(size_px,610,KR).getlength(label)>298 and size_px>30:
            size_px-=1
        text(d,540,y,label,size_px,IVORY,610)
        text(d,865,y,two,53,MINT,750)
        if y<1000:d.line((66,y+66,1014,y+66),'#305258',2)
    return im


def timeline(data):
    rows = {s["key"]:s for s in data["stages"]}
    counts = tuple(rows[k]["triangles"] for k in ("hero","npc"))
    hero,npc = counts
    yield from intro(hero)
    yield Shot(full_and_face("hero",hero,hero),26,"04_high_body")
    for kind,n in (("hand",20),("face",18)):
        yield Shot(stage("hero",kind,hero,hero),n,"04_high_"+kind)
    for key,n in zip(STEPS,(28,36,24,24,42)):
        if key in ('mid','low','npc'):
            steps=json.loads((SHOTS/'samples'/(key+'.json')).read_text(encoding='utf8'))
            for i,sample in enumerate(steps):
                yield Shot(stage(key,'wire',sample['triangles'],hero,capture=sample['key'],
                    caption=COPY['reducing'] if key=='npc' else None),
                    4,'05_progress_'+key if i==3 else '')
        yield Shot(stage(key,"wire",rows[key]["triangles"],hero),n,"05_wire_"+key)
    for key in STEPS:
        yield Shot(full_and_face(key,rows[key]["triangles"],hero,COPY['compare']),
                   14 if key!="npc" else 24, "05_color_"+key if key in ("mid","npc") else "")
    yield from reveal(counts,"wire",*COPY["wire"],"06_split_wire")
    yield from reveal(counts,"face",*COPY["face"],"07_split_face")
    yield Shot(twins(pair(*counts,*COPY["hand"]),"hand"),59,"08_grip")
    yield Shot(savings(json.loads((ROOT/'readback.json').read_text(encoding='utf8'))),78,'08_cost')
    motion = pair(*counts,*COPY["acting"])
    for n in range(1,97):
        yield Shot(acting(motion,n,(OLD/"shots/motion",SHOTS/"motion")),1,
                   {1:"09_motion_start",49:"10_motion_lift",68:"11_motion_smile"}.get(n,""))
    last = pair(*counts,*COPY["end"])
    yield Shot(twins(last,"body"),78,"12_final")


def encode(data):
    movie = OUT/"Iris_Hero_to_NPC.mp4"
    partial = movie.with_suffix(".partial.mp4")
    command = FFMPEG + ["-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
        "-i","pipe:0","-map_metadata","-1","-an","-vf","scale=out_color_matrix=bt709:out_range=tv",
        "-c:v","libx264","-crf","15","-preset","fast","-threads","6","-pix_fmt","yuv420p",
        "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-movflags","+faststart",str(partial)]
    index, marks = 0, {}
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        for shot in timeline(data):
            if shot.mark:
                marks[index+shot.frames//2] = shot.mark
            pixels = shot.image.tobytes()
            for _ in range(shot.frames):
                proc.stdin.write(pixels)
            index += shot.frames
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed to finish the movie")
    partial.replace(movie)
    stills = OUT/"stills"
    stills.mkdir(exist_ok=True)
    select = "+".join(f"eq(n\\,{i})" for i in marks)
    subprocess.run(FFMPEG + ["-i",str(movie),"-vf","select="+select,"-fps_mode","vfr",
                   str(stills/"frame_%02d.png")],check=True)
    for n,(i,tag) in enumerate(marks.items(),1):
        (stills/f"frame_{n:02}.png").replace(stills/f"{tag}.png")
        print(f"{i/FPS:6.2f} s  {tag}")
    print(f"{movie}  {index} frames  {index/FPS:.2f} s")


def proof():
    """Layout samples use real Hero plates only. No stand-in NPC or estimated metrics."""
    count = json.loads((OLD/"logs/results.json").read_text(encoding="utf-8-sig"))["Hero"]["triangles"]
    folder = OUT/"layout"
    folder.mkdir(exist_ok=True)
    for shot in intro(count):
        if shot.mark:
            shot.image.save(folder/f"{shot.mark}.png")
    stage("hero","wire",count,count).save(folder/"04_wire.png")
    full_and_face("hero",count,count).save(folder/"04_high_body.png")
    im = frame("주인공 동작  ·  구도 시안")
    text(ImageDraw.Draw(im),540,1225,"첫 장면과 미소 짓는 장면",54,IVORY,720,SERIF)
    motion = OLD/"shots/motion"
    start = acting(im,1,(motion,motion))
    smile = acting(im,68,(motion,motion))
    start.paste(smile.crop((540,TOP,W,BASE)),(540,TOP))
    start.save(folder/"05_acting.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof", action="store_true",help="Save Hero-only design samples.")
    OUT.mkdir(exist_ok=True)
    if parser.parse_args().proof:
        proof()
    else:
        encode(json.loads((ROOT/"metrics.json").read_text(encoding="utf-8-sig")))
