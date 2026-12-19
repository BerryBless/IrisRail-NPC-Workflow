"""Edit the original Iris Bell stage renders. Run with --preview up to the rig.

Requires Pillow, the Windows Garamond / Noto KR fonts, and ffmpeg on PATH.
The editor never resamples time in the 24 fps performance or crops a render.
"""
import argparse
import json
import os
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
SHOTS, FACE, OUT = ROOT / "shots", ROOT / "face_work", ROOT / "film"
LAMP = ROOT / "lamp_stages" / "20261219_180919_432278"
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
KST = timezone(timedelta(hours=9))
SIZE, FPS = (1080, 1350), 24
GOLD, LINE, MINT, IVORY = "#e3bc7c", "#987c51", "#8ce8db", "#fff1d8"
INK, PAPER = "#061b24", "#0b3137"
SERIF, BOLD, ITALIC = "GARA.TTF", "GARABD.TTF", "GARAIT.TTF"
KOREAN, SANS = "NotoSerifKR-VF.ttf", "NotoSansKR-VF.ttf"


@dataclass
class Cut:
    plate: Image.Image
    frames: int
    still: str = ""
    wipe: int = 0


@lru_cache(maxsize=36)
def font(name, size, weight=0):
    f = ImageFont.truetype(str(FONTS / name), size)
    if weight:
        f.set_variation_by_axes([weight])
    return f


def title(d, pos, text, face, size, colour, weight=0, tracking=0, align="center"):
    """Center by the visible ink, including Korean type with tall font ascenders."""
    x, y = pos
    f = font(face, size, weight)
    left, top, right, bottom = f.getbbox(text)
    y -= (top + bottom) / 2
    if tracking:
        advance = [f.getlength(c) + tracking for c in text]
        width = sum(advance) - tracking
    else:
        width = right - left
    x -= {"left": 0, "right": width, "center": width / 2}[align]
    if x < 28 or x + width > 1052:
        raise ValueError(f"Caption exceeds the film margin: {text}")
    if tracking:
        for letter, step in zip(text, advance):
            d.text((round(x), round(y)), letter, font=f, fill=colour)
            x += step
    else:
        d.text((round(x - left), round(y)), text, font=f, fill=colour)


def lozenge(d, x, y, r, colour):
    d.polygon([(x-r, y), (x, y-r), (x+r, y), (x, y+r)], fill=colour)


def crest(d, x, y):
    # The winged signal on the side of the prop is echoed in the letterhead.
    for side in (-1, 1):
        for i in range(3):
            a = x + side * (14 + i*2)
            b = x + side * (69 - i*12)
            v = y - 12 + i*9
            d.polygon([(a, v+5), (b, v-4), (b-side*6, v+2), (a, v+9)], GOLD)
    lozenge(d, x, y, 17, GOLD)
    lozenge(d, x, y, 13, INK)
    lozenge(d, x, y, 8, MINT)


@lru_cache(maxsize=1)
def paper():
    tone = Image.linear_gradient("L").resize(SIZE).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    base = ImageOps.colorize(tone, INK, PAPER)
    d = ImageDraw.Draw(base)
    for inset, notch, colour in ((25, 25, LINE), (31, 23, "#476354")):
        a, b, c = inset, SIZE[0]-inset-1, SIZE[1]-inset-1
        d.line([(a+notch,a),(b-notch,a),(b,a+notch),(b,c-notch),(b-notch,c),
                (a+notch,c),(a,c-notch),(a,a+notch),(a+notch,a)], colour, 2)
    for x in (44, 1035):
        for y in (44, 1305):
            lozenge(d, x, y, 5, GOLD)
    return base


def clock(path):
    return datetime.fromtimestamp(path.stat().st_mtime, KST).strftime("%H:%M")


def plate(section, stamp, heading, sub):
    out = paper().copy()
    d = ImageDraw.Draw(out)
    crest(d, 135, 82)
    title(d, (225, 83), section, BOLD, 34, GOLD, tracking=4, align="left")
    title(d, (1005, 83), stamp, "consola.ttf", 33, MINT, align="right")
    for x1, x2 in ((66, 520), (560, 1014)):
        d.line((x1, 121, x2, 121), LINE, 2)
    lozenge(d, 540, 121, 7, GOLD)
    title(d, (540, 1192), heading, KOREAN, 51, IVORY, 660)
    title(d, (540, 1262), sub, SANS, 33, MINT, 460)
    return out


def mount(out, path, center, box, border=True):
    """Use an intact frame, with a uniform scale and no generated in-between views."""
    with Image.open(path) as source:
        art = ImageOps.contain(source, box, Image.Resampling.LANCZOS)
    x, y = center[0] - art.width//2, center[1] - art.height//2
    if border:
        d = ImageDraw.Draw(out)
        d.rectangle((x-5, y-5, x+art.width+4, y+art.height+4), outline=LINE, width=2)
    out.paste(art, (x, y), art.getchannel("A") if "A" in art.getbands() else None)
    return x, y, art.width, art.height


def feature(path, section, heading, sub, stamp=None):
    out = plate(section, stamp or f"{clock(path)} KST", heading, sub)
    x, y, w, h = mount(out, path, (540, 634), (926, 970))
    d = ImageDraw.Draw(out)
    for u in (x-5, x+w+4):
        for v in (y-5, y+h+4):
            lozenge(d, u, v, 6, GOLD)
    if x >= 116:
        for col in (87, 993):
            d.line((col, 179, col, 597), "#567366", 2)
            d.line((col, 671, col, 1089), "#567366", 2)
            for row, size in ((604, 3), (634, 10), (664, 3)):
                lozenge(d, col, row, size, GOLD)
            lozenge(d, col, 634, 6, PAPER)
    return out


def cover(preview):
    out = paper().copy()
    d = ImageDraw.Draw(out)
    crest(d, 540, 84)
    title(d, (264, 85), "THE  LAST", BOLD, 29, GOLD, tracking=7)
    title(d, (816, 85), "DEPARTURE", BOLD, 29, GOLD, tracking=7)
    portrait = SHOTS / ("01_ink.png" if preview else "04_Hero_bust.png")
    mount(out, portrait, (540, 583), (854, 899))
    title(d, (540, 1134), "IRIS BELL", SERIF, 144, IVORY, tracking=11)
    title(d, (540, 1250), "야간 열차 신호수 아이리스 벨", KOREAN, 41, MINT, 620)
    for x in (76, 1004):
        d.line((x, 139, x, 1025), LINE, 2)
        for y in (140, 582, 1024):
            lozenge(d, x, y, 9, GOLD)
    return out


def vowels():
    before, after = FACE/"03_shapes"/"aa.png", FACE/"04_open"/"aa.png"
    out = plate("VOICE", f"{clock(after)} KST", "‘아’ 소리에 입이 열리도록",
                "거의 닫혀 있던 입을 고쳐 치아와 혀가 보이게 했습니다")
    d = ImageDraw.Draw(out)
    for x, label, path in ((301, "수정 전", before), (779, "수정 후", after)):
        title(d, (x, 196), label, SANS, 36, IVORY, 600)
        mount(out, path, (x, 473), (451, 451))
    for x, key, char in zip(range(160, 921, 190), ("aa", "ih", "ou", "ee", "oh"), "아이우에오"):
        mount(out, after.parent / f"{key}.png", (x, 883), (172, 172))
        title(d, (x, 1029), char, KOREAN, 42, GOLD, 560)
    return out


def density():
    log = ROOT/"logs"/"reduce.txt"
    if log.exists():
        text = log.read_text(encoding="utf-8", errors="replace")
        hero = int(re.search(r"^WORLD .*?\] (\d+) \[", text, re.M)[1])
        npc = int(re.search(r"^REDUCED 38000 (\d+)", text, re.M)[1])
    else:
        hero, npc = 644588, 37999  # Archived original mesh measurements.
    out = plate("MESH", f"{clock(SHOTS/'02_Hero_face.png')} KST",
                "얼굴은 촘촘하게, 옷은 가볍게", "신호등을 달기 전 인물 본체의 삼각형 수입니다")
    d = ImageDraw.Draw(out)
    for x, name, count in ((302, "Hero", hero), (778, "NPC", npc)):
        title(d, (x, 194), f"{name.upper()}   {count:,}", "consolab.ttf", 38, IVORY)
        for row, suffix in ((458, "wire"), (903, "face")):
            mount(out, SHOTS/f"02_{name}_{suffix}.png", (x, row), (382, 425))
    return out


def expressions():
    directory = FACE / "07_NPC"
    out = plate("EXPRESSION", f"{clock(directory/'lookLeft.png')} KST",
                "가벼워진 얼굴에 표정을 입힙니다", "NPC의 미소와 눈짓, 놀란 표정을 살펴봅니다")
    for x, y, key in ((302, 395, "neutral"), (778, 395, "happy"),
                      (302, 872, "blinkLeft"), (778, 872, "surprised")):
        mount(out, directory/f"{key}.png", (x, y), (450, 450))
    return out


def comparison():
    out = plate("IRIS BELL", "FINALE", "어디서 차이가 먼저 보이나요?",
                "얼굴과 옷자락, 손에 든 신호등을 비교해 보세요")
    d = ImageDraw.Draw(out)
    title(d, (540, 227), "The Last Departure", ITALIC, 76, GOLD)
    for x, name, label in ((302, "Hero", "주연"), (778, "NPC", "게임 NPC")):
        mount(out, SHOTS/f"04_{name}.png", (x, 617), (456, 570))
        title(d, (x, 988), label, KOREAN, 48, IVORY, 640)
    crest(d, 540, 1090)
    return out


def edit(preview):
    yield Cut(cover(preview), 42, "cover")
    exported = json.loads((ROOT/"logs"/"HDExport.json").read_text(encoding="utf-8-sig"))
    export_time = datetime.fromisoformat(exported["end"]).astimezone(KST).strftime("%H:%M")
    for view, n in (("front", 22), ("portrait", 16), ("back", 19)):
        source = SHOTS/f"HD_{view}.png"
        yield Cut(feature(source, "FIRST MODEL", "첫 원형의 앞뒤를 살펴봅니다",
                          f"{export_time}에 Tripo에서 받은 모델을 블렌더로 옮겼습니다"),
                  n, "source" if view == "front" else "")
    for variant, hold, wipe in (("clay", 19, 0), ("wire", 20, 8),
                                ("ink", 26, 11), ("ink_body", 21, 0)):
        yield Cut(feature(SHOTS/f"01_{variant}.png", "SHADING",
                          "제복의 반짝임을 줄였습니다", "옷 주름을 따라 밝은 면과 그림자를 나눴습니다"),
                  hold, "shading" if variant == "ink" else "", wipe)
    for stage, hold, wipe in (("01_body", 15, 0), ("02_optics", 16, 7),
                              ("03_winged_signal", 23, 7), ("03_winged_signal_ruby", 20, 0)):
        yield Cut(feature(LAMP/f"{stage}.png", "SIGNAL LAMP", "황동 신호등의 두 얼굴",
                          "앞에는 청록색 렌즈를, 뒤에는 붉은 렌즈를 달았습니다"),
                  hold, "lamp" if stage == "03_winged_signal" else "", wipe)
    yield Cut(vowels(), 73, "vowels")
    yield Cut(density(), 70, "mesh")
    yield Cut(expressions(), 43, "expressions")
    yield Cut(feature(SHOTS/"03_rig.png", "RIGGING", "손과 치맛자락에 움직임을 더합니다",
                      "금색 뼈로 신호등과 치마를 따로 움직입니다"), 49, "rig")
    if preview:
        return
    for p, heading, line, tag in (
        ("03_boot_flex", "붙어 있던 장화 밑창을 분리했습니다", "발을 굽혀 반대쪽 장화가 따라오는지 봅니다", "boots"),
        ("early_draft_NPC_hand", "첫 자세는 손가락이 위로 꺾였습니다", "손잡이에 손바닥만 닿아 있습니다", "hand_before"),
        ("04_NPC_hand", "손가락을 손잡이 쪽으로 굽혔습니다", "손목과 등을 따로 움직여 수직을 유지합니다", "hand_after"),
    ):
        yield Cut(feature(SHOTS/f"{p}.png", "FITTING", heading, line), 36, tag)
    for name, label, line in (
        ("NPC", "게임 속 신호수", "인물과 함께 손에 든 신호등도 가볍게 만들었습니다"),
        ("Studio", "방송용 아바타", "신호등을 내려놓고 얼굴 표정에 집중합니다"),
        ("Hero", "근접 촬영용 주연", "머리핀부터 신호등의 장식까지 담았습니다"),
    ):
        yield Cut(feature(SHOTS/f"04_{name}.png", name.upper(), label, line), 40, name.lower())
        if name == "Studio":
            for pose, n in (("aa", 12), ("lookRight", 13), ("happy", 20)):
                yield Cut(feature(SHOTS/f"04_Studio_{pose}.png", "STUDIO", label, line),
                          n, "studio_smile" if pose == "happy" else "")
            for pose, n in (("rest", 24), ("aa", 16), ("blink", 11), ("happy", 20)):
                yield Cut(feature(SHOTS/f"06_VRM_{pose}.png", "VRM 1.0", "방송용 파일을 다시 열었습니다",
                                  "블렌더의 VRM 확장에서 발음과 표정을 움직였습니다"), n, "vrm" if pose == "happy" else "")
    for i in range(1, 97):
        src = SHOTS/"motion"/f"{i:04}.png"
        yield Cut(feature(src, "LAST DEPARTURE", "막차에 신호를 보냅니다",
                          "블렌더에서 촬영한 실제 동작", "24 FPS"), 1,
                  {1:"motion_start", 49:"motion_lift", 68:"motion_smile"}.get(i, ""))
    yield Cut(comparison(), 74, "compare")


def encode(preview):
    OUT.mkdir(exist_ok=True)
    base = "Iris_Bell_preview" if preview else "Iris_Bell"
    tmp, movie = OUT/f"{base}.partial.mp4", OUT/f"{base}.mp4"
    marks, frame_no, previous = {}, 0, None
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", "1080x1350", "-r", str(FPS), "-i", "pipe:0",
           "-map_metadata", "-1", "-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
           "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-threads", "6",
           "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
           "-color_trc", "bt709", "-movflags", "+faststart", "-fflags", "+bitexact", str(tmp)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        for cut in edit(preview):
            if cut.still:
                marks[frame_no + max(cut.wipe, cut.frames//2)] = cut.still
            # Only reveal matched renders through a moving edge. The artwork stays still.
            for step in range(1, cut.wipe+1):
                t = step/(cut.wipe+1)
                x = round(SIZE[0] * (3*t*t - 2*t*t*t))
                reveal = previous.copy()
                reveal.paste(cut.plate.crop((0, 0, x, SIZE[1])), (0, 0))
                ImageDraw.Draw(reveal).line((x, 147, x, 1121), GOLD, 3)
                process.stdin.write(reveal.tobytes())
            pixels = cut.plate.tobytes()
            for _ in range(cut.frames - cut.wipe):
                process.stdin.write(pixels)
            previous = cut.plate
            frame_no += cut.frames
        process.stdin.close()
        if process.wait():
            raise RuntimeError("ffmpeg could not finish the edit")
    tmp.replace(movie)
    grabs = OUT / ("preview_stills" if preview else "stills")
    grabs.mkdir(exist_ok=True)
    selection = "+".join(f"eq(n\\,{i})" for i in marks)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(movie),
                    "-vf", "select=" + selection, "-fps_mode", "vfr", str(grabs/"grab_%02d.png")],
                   check=True)
    for number, (index, name) in enumerate(marks.items(), 1):
        (grabs/f"grab_{number:02}.png").replace(grabs/f"{name}.png")
        print(f"{index/FPS:6.2f} s  {name}")
    print(f"{movie.name}   {frame_no} frames   {frame_no/FPS:.2f} s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="Stop after the rigging plate.")
    encode(parser.parse_args().preview)
