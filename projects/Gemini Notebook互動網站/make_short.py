# -*- coding: utf-8 -*-
"""
Shorts 試作短片（animatic）產生器 — Gemini Notebook「make me a site」互動網站

依《企劃_Gemini Notebook互動網站_v2.md》的 Shorts 腳本，把每一幕做成 1080x1920 字幕卡，
加 edge-tts 台灣中文旁白（預設女聲 HsiaoChen）、燒入繁中字幕、交叉淡化轉場，輸出 mp4。

用法：
  python make_short.py                    # 產出 試作_Gemini Notebook互動網站.mp4（已存在則自動加 _2、_3…）
  python make_short.py --voice zh-TW-YunJheNeural   # 換台灣男聲（服務正常時）
  python make_short.py --no-tts           # 不要旁白（靜音，依腳本秒數）
  python make_short.py --overwrite        # 覆寫同名輸出檔

換成真實螢幕錄影：
  把素材放進 _試作短片_素材/media/，檔名用幕次：s01.mp4、s02.png、s06.jpg…（支援 png/jpg/mp4/mov）
  有素材的那一幕會把「【待實測畫面】」占位框換成素材（自動裁切填滿）；重跑即可。
  實測後要改口播或字幕，直接改下方 SCENES（narr＝口播／字幕，tts＝念法，可省略）。

需要：pip install pillow imageio-ffmpeg edge-tts（Mac 用 pip3／python3；Windows、Mac 皆可）（edge-tts 需連網；旁白會快取在 _試作短片_素材/tts/）
"""
import argparse
import asyncio
import hashlib
import os
import re
import subprocess
import wave

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
TOPIC = "Gemini Notebook互動網站"
WORK = os.path.join(HERE, "_試作短片_素材")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# 字型：Windows 用微軟正黑體；Mac 用蘋方-繁（PingFang TC），找不到再退回黑體-繁。
# 若要指定其他字型，設環境變數 SHORT_FONT_BOLD / SHORT_FONT_REG（字型檔路徑）。
FONT_CANDIDATES = {
    "bold": [r"C:\Windows\Fonts\msjhbd.ttc",
             ("PingFang TC", ("Semibold", "Medium")),
             "/System/Library/Fonts/STHeiti Medium.ttc"],
    "reg": [r"C:\Windows\Fonts\msjh.ttc",
            ("PingFang TC", ("Regular",)),
            "/System/Library/Fonts/STHeiti Light.ttc"],
}
PINGFANG_PATHS = ["/System/Library/Fonts/PingFang.ttc"]


def _find_pingfang(family, styles):
    import glob
    paths = PINGFANG_PATHS + glob.glob("/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc")
    for p in paths:
        if not os.path.exists(p):
            continue
        found = {}
        for idx in range(40):
            try:
                fam, sty = ImageFont.truetype(p, 20, index=idx).getname()
            except OSError:
                break
            if fam == family:
                found[sty] = idx
        for st in styles:
            if st in found:
                return (p, found[st])
    return None


def _pick_font(kind):
    env = os.environ.get(f"SHORT_FONT_{kind.upper()}")
    if env:
        return (env, 0)
    for c in FONT_CANDIDATES[kind]:
        if isinstance(c, tuple):
            r = _find_pingfang(*c)
            if r:
                return r
        elif os.path.exists(c):
            return (c, 0)
    raise SystemExit(f"找不到中文字型（{kind}），請設定環境變數 SHORT_FONT_{kind.upper()}=字型檔路徑")


FONT_BOLD = _pick_font("bold")
FONT_REG = _pick_font("reg")

WHITE = (255, 255, 255)
YELLOW = (255, 214, 0)
BLACK = (0, 0, 0)
GREY = (200, 200, 210)
RED = (255, 90, 90)
Y_, W_ = YELLOW, WHITE

# 版面（Shorts 安全區：上 ~200px 搜尋列、下 ~500px 標題/頻道名、右 ~150px 按鈕）
LEFT = 70
SAFE_R = W - 150
BADGE_Y = 250
HEAD_Y = 390
COVER_Y = 470                       # 封面風格幕的大標起點
BOX = (LEFT, 660, SAFE_R, 1150)     # 畫面區（占位框／真實錄影）
SUB_Y = 1200                        # 字幕區上緣（到 ~1410 為止）
XFADE = 0.25                        # 轉場秒數
PAD_AFTER = 0.35                    # 每幕旁白後留白

# ---- 分鏡（改這裡）------------------------------------------------------------
# head：大標，每行是 (文字, 顏色) 片段；narr：口播＝字幕；tts：念法（避開 TTS 念不出的詞，可省略）
# slot：腳本原本秒數（無旁白時用）；flags：右上角警示小標；hint：占位框裡的畫面提示
# kind：cover（封面 A 風格，無占位框）／box（占位框）／sources／prompt／split／checks
SCENES = [
    dict(kind="cover", slot=2.5,
         head=[[("126", Y_), ("單", W_)], [("才不倒？", W_)]],
         narr="這間鍋貼店，一天要賣 126 單才不會倒。",
         tts="這家鍋貼店，一天要賣一百二十六單，才不會倒。",
         flags=["數字待核對"],
         hint="網站「126」段落放大"),
    dict(kind="box", slot=3,
         head=[[("一句話", Y_), ("做出來的", W_)]],
         narr="這整個分析網站，是 AI 用一句話幫我做的。",
         hint="快速拉遠，看到整個網站"),
    dict(kind="sources", slot=5,
         head=[[("只丟 ", W_), ("4", Y_), (" 份資料", W_)]],
         narr="我只丟了 4 份資料：商圈、顧客訪談、食安、供應商報價。",
         tts="我只丟了四份資料：商圈、顧客訪談、食安、供應商報價。",
         hint="「4 sources」展開，四個來源跳中文字幕"),
    dict(kind="prompt", slot=4,
         head=[[("打一句就送出", W_)]],
         narr="打一句 make me a site，送出。",
         flags=["實際等了 __ 秒【待實測】"],
         hint="打字 → 送出 → 等待畫面 8 倍速"),
    dict(kind="box", slot=8,
         head=[[("自動分成 ", W_), ("5", Y_), (" 段", W_)]],
         # 7 分鐘／30% 標【案例 4 核對後才用】→ 口播先不講數字
         narr="它自己分成五段，還幫我抓出重點：排隊幾分鐘客人會跑、外送平台抽多少。",
         flags=["7 分鐘／30% 待核對"],
         hint="捲動 01–05 章節；「7 分鐘」「30%」標黃放大（核對後才用）"),
    dict(kind="split", slot=8,
         head=[[("英文", W_), (" → ", Y_), ("中文？", W_)]],
         # 【實測閘門】中文網站：結果未知，口播用問句，不寫成事實
         narr="唯一的問題：我用英文問，網站就是英文。加一句「用繁體中文」，能不能整個變中文？這段還在實測。",
         tts="唯一的問題：我用英文問，網站就是英文。加一句，用繁體中文，能不能整個變中文？這段還在實測。",
         flags=["實測閘門"],
         hint="英文版 → 中文版左右對比（高潮）"),
    dict(kind="checks", slot=5,
         head=[[("網頁版", Y_), ("就能用", W_)]],
         # 【實測閘門】重算／分享／下載 HTML 都未測；「網頁版」為官方確認
         narr="改售價能不能重算、連結能不能丟給合夥人，也都等實測。目前網頁版就能用。",
         flags=["帳號類型待確認"],
         hint="依實測結果擇一示範"),
    dict(kind="cover", slot=5,
         head=[[("90", Y_), ("塊的鍋貼", W_)], [("撐得下去？", W_)]],
         narr="所以 90 塊的鍋貼，到底撐不撐得下去？",
         tts="所以九十塊的鍋貼，到底撐不撐得下去？",
         cta="想看完整做法，留言 +1 ",
         hint="回到結論頁；剪接點接回第 1 幕形成循環"),
]
# -------------------------------------------------------------------------------


def F(font, size):
    path, index = font
    return ImageFont.truetype(path, size, index=index)


_BG = {}


def gradient_bg(c1=(20, 24, 60), c2=(150, 30, 40)):
    """沿用封面 A：深藍 → 磚紅 + 右上柔光（算一次後快取）。"""
    if (c1, c2) in _BG:
        return _BG[(c1, c2)].copy()
    # 在 1/4 解析度算漸層再放大，速度快且不需 numpy
    sw, shh = W // 4, H // 4
    img = Image.new("RGB", (sw, shh))
    px = img.load()
    for y in range(shh):
        for x in range(sw):
            t = min(1.0, y / shh * 0.75 + x / sw * 0.25)
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
    img = img.resize((W, H), Image.BICUBIC)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W - 700, 150, W + 300, 1150), fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img = Image.composite(Image.new("RGB", (W, H), WHITE), img, glow.point(lambda v: v // 3))
    _BG[(c1, c2)] = img
    return img.copy()


def seg_width(d, segs, f, stroke):
    return sum(d.textlength(t, font=f) for t, _ in segs) + stroke * 2


def fit_size(d, lines, max_w, start, font_path=FONT_BOLD):
    size = start
    while size > 60:
        f = F(font_path, size)
        stroke = max(6, size // 18)
        if max(seg_width(d, l, f, stroke) for l in lines) <= max_w:
            return f, stroke, size
        size -= 5
    return F(font_path, size), max(6, size // 18), size


def draw_lines(img, lines, x, y, f, stroke, line_h, shadow=True):
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        yy = y
        for segs in lines:
            xx = x + 12
            for t, _ in segs:
                sd.text((xx, yy + 12), t, font=f, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
                xx += sd.textlength(t, font=f)
            yy += line_h
        sh = sh.filter(ImageFilter.GaussianBlur(10))
        img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    for segs in lines:
        xx = x
        for t, c in segs:
            d.text((xx, y), t, font=f, fill=c, stroke_width=stroke, stroke_fill=BLACK)
            xx += d.textlength(t, font=f)
        y += line_h
    return y


def pill(d, x, y, text, f, fg, bg=(0, 0, 0, 200), outline=None, pad=(28, 12), r=18):
    tw = d.textlength(text, font=f)
    asc, desc = f.getmetrics()
    h = asc + desc + pad[1] * 2
    d.rounded_rectangle((x, y, x + tw + pad[0] * 2, y + h), radius=r, fill=bg,
                        outline=outline, width=4 if outline else 0)
    d.text((x + pad[0], y + pad[1]), text, font=f, fill=fg)
    return x + tw + pad[0] * 2, y + h


def dashed_rect(d, box, color, dash=28, gap=16, width=5):
    x0, y0, x1, y1 = box
    for xs, ys, xe, ye in [(x0, y0, x1, y0), (x0, y1, x1, y1), (x0, y0, x0, y1), (x1, y0, x1, y1)]:
        length = max(xe - xs, ye - ys)
        p = 0
        while p < length:
            q = min(p + dash, length)
            if ye == ys:
                d.line((xs + p, ys, xs + q, ys), fill=color, width=width)
            else:
                d.line((xs, ys + p, xs, ys + q), fill=color, width=width)
            p += dash + gap


def placeholder(d, box, hint, title="【待實測畫面】"):
    d.rounded_rectangle(box, radius=28, fill=(0, 0, 0, 120))
    dashed_rect(d, (box[0] + 10, box[1] + 10, box[2] - 10, box[3] - 10), YELLOW)
    cx = (box[0] + box[2]) // 2
    ft = F(FONT_BOLD, 64)
    d.text((cx, box[1] + 70), title, font=ft, fill=YELLOW, anchor="mt")
    fh = F(FONT_REG, 40)
    for i, ln in enumerate(wrap(d, hint, fh, box[2] - box[0] - 100)):
        d.text((cx, box[1] + 175 + i * 58), ln, font=fh, fill=GREY, anchor="mt")


def wrap(d, text, f, max_w):
    out, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=f) > max_w and cur:
            out.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def load_media(i):
    mdir = os.path.join(WORK, "media")
    for ext in ("mp4", "mov", "png", "jpg", "jpeg"):
        p = os.path.join(mdir, f"s{i + 1:02d}.{ext}")
        if os.path.exists(p):
            return p
    return None


def cover_fit(im, w, h):
    r = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * r + 0.5), int(im.height * r + 0.5)), Image.LANCZOS)
    l, t = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((l, t, l + w, t + h))


def rounded_mask(w, h, r=28):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    return m


# ---------------------------------------------------------------- 靜態底圖（每幕一次）
def render_base(i, sc, has_media):
    img = gradient_bg().convert("RGBA")
    d = ImageDraw.Draw(img)

    # 左上「模擬案例」＋警示小標
    fb = F(FONT_BOLD, 52)
    x2, _ = pill(d, LEFT, BADGE_Y, "模擬案例", fb, YELLOW, outline=YELLOW)
    fx = F(FONT_BOLD, 34)
    fy = BADGE_Y + 102
    for fl in sc.get("flags", []):
        _, fy2 = pill(d, LEFT, fy, "! " + fl, fx, WHITE, bg=(170, 30, 30, 230), pad=(20, 8), r=14)
        fy = fy2 + 12
    # 右上小字：幕次
    fs = F(FONT_REG, 34)
    d.text((SAFE_R, BADGE_Y + 22), f"試作 {i + 1}/{len(SCENES)}", font=fs, fill=(230, 230, 230), anchor="ra")

    kind = sc["kind"]
    if kind == "cover":
        return img  # 大標在動態層畫
    if has_media:
        return img

    bx = BOX
    if kind == "box":
        placeholder(d, bx, sc["hint"])
    elif kind == "sources":
        d.rounded_rectangle(bx, radius=28, fill=(0, 0, 0, 120))
        names = [("商圈", "Market"), ("顧客訪談", "Interviews"), ("廚房食安", "Food Safety"), ("供應商報價", "Supplier Quotes")]
        fn, fe = F(FONT_BOLD, 54), F(FONT_REG, 30)
        gx, gy = bx[0] + 40, bx[1] + 40
        cw, ch = (bx[2] - bx[0] - 120) // 2, 160
        for k, (zh, en) in enumerate(names):
            x = gx + (k % 2) * (cw + 40)
            y = gy + (k // 2) * (ch + 30)
            d.rounded_rectangle((x, y, x + cw, y + ch), radius=22, fill=(255, 255, 255, 235))
            d.text((x + 30, y + 22), f"0{k + 1}", font=F(FONT_BOLD, 34), fill=(150, 30, 40))
            d.text((x + 30, y + 62), zh, font=fn, fill=(25, 25, 40))
            d.text((x + cw - 20, y + 22), en, font=fe, fill=(120, 120, 130), anchor="ra")
        d.text(((bx[0] + bx[2]) // 2, bx[3] - 70), "示意卡｜【待實測畫面】4 sources 展開", font=F(FONT_REG, 36), fill=YELLOW, anchor="mm")
    elif kind == "prompt":
        d.rounded_rectangle(bx, radius=28, fill=(0, 0, 0, 120))
        fbx = F(FONT_BOLD, 60)
        text = "make me a site"
        tw = d.textlength(text, font=fbx)
        px, py = bx[0] + 50, bx[1] + 90
        d.rounded_rectangle((px, py, px + tw + 160, py + 120), radius=60, fill=WHITE)
        d.text((px + 48, py + 22), text, font=fbx, fill=(30, 30, 30))
        cx = px + tw + 100
        d.ellipse((cx - 34, py + 26, cx + 34, py + 94), fill=(30, 110, 200))
        d.polygon([(cx - 13, py + 42), (cx - 13, py + 78), (cx + 17, py + 60)], fill=WHITE)
        d.text((px, py + 175), "＋ 一句用途描述（開店評估網站）", font=F(FONT_REG, 40), fill=GREY)
        d.text(((bx[0] + bx[2]) // 2, bx[3] - 70), "示意卡｜【待實測畫面】打字→送出→等待 8 倍速", font=F(FONT_REG, 36), fill=YELLOW, anchor="mm")
    elif kind == "split":
        mid = (bx[0] + bx[2]) // 2
        placeholder(d, (bx[0], bx[1], mid - 15, bx[3] - 90), "英文版網站", title="【待實測】")
        placeholder(d, (mid + 15, bx[1], bx[2], bx[3] - 90), "中文版網站（成功才有）", title="【待實測】")
        d.text(((bx[0] + bx[2]) // 2, bx[3] - 35), "失敗改口播：「中文我還在測，測好再發一支」", font=F(FONT_REG, 32), fill=GREY, anchor="mm")
    elif kind == "checks":
        d.rounded_rectangle(bx, radius=28, fill=(0, 0, 0, 120))
        rows = [("改售價自動重算", "Reset Inputs"), ("分享連結給合夥人", "Share"), ("下載成 HTML", "Download")]
        fr, fe = F(FONT_BOLD, 50), F(FONT_REG, 30)
        y = bx[1] + 50
        for zh, en in rows:
            d.text((bx[0] + 50, y), "？", font=fr, fill=YELLOW)
            d.text((bx[0] + 120, y), zh, font=fr, fill=WHITE)
            d.text((bx[0] + 125, y + 70), en, font=fe, fill=GREY)
            pill(d, bx[2] - 230, y + 8, "待實測", F(FONT_BOLD, 34), BLACK, bg=YELLOW, pad=(20, 8), r=14)
            y += 125
        d.text(((bx[0] + bx[2]) // 2, bx[3] - 55), "失敗的那句刪掉；帳號類型字幕【待確認】", font=F(FONT_REG, 34), fill=GREY, anchor="mm")
    return img


# ---------------------------------------------------------------- 字幕切段
def chunk_narr(text, max_chars=11):
    parts = [p for p in re.split(r"(?<=[，。：、？！；])", text) if p.strip()]
    chunks, cur = [], ""
    for p in parts:
        if len(cur) + len(p) <= max_chars * 2 and cur:
            cur += p
        elif not cur:
            cur = p
        else:
            chunks.append(cur)
            cur = p
    if cur:
        chunks.append(cur)
    return chunks


NUM_RE = re.compile(r"(\d+(?:\.\d+)?%?|make me a site)")


def color_segs(line):
    segs = []
    for k, part in enumerate(NUM_RE.split(line)):
        if part:
            segs.append((part, YELLOW if k % 2 else WHITE))
    return segs


PUNCT = "，。：、；？！」』）"


def smart_wrap(d, text, f, max_w):
    """字幕斷行：能一行就一行；否則在接近中間的標點後斷開，行首不放標點。"""
    if d.textlength(text, font=f) <= max_w:
        return [text]
    n = len(text)
    best = None
    for i in range(1, n):
        a, b = text[:i], text[i:]
        if b[0] in PUNCT or d.textlength(a, font=f) > max_w:
            continue
        score = abs(len(a) - len(b)) - (7 if a[-1] in PUNCT else 0)
        if best is None or score < best[0]:
            best = (score, i)
    if best is None:
        return wrap(d, text, f, max_w)
    a, b = text[:best[1]], text[best[1]:]
    return [a] + smart_wrap(d, b, f, max_w)


def draw_subtitle(img, text):
    d = ImageDraw.Draw(img)
    text = text.rstrip("，。：、；")
    for size in (66, 60, 54):
        f = F(FONT_BOLD, size)
        lines = smart_wrap(d, text, f, SAFE_R - LEFT - 20)
        if len(lines) <= 2:
            break
    lh = int(f.size * 1.3)
    y = SUB_Y + max(0, (210 - lh * len(lines)) // 2)
    for ln in lines:
        segs = color_segs(ln)
        tw = sum(d.textlength(t, font=f) for t, _ in segs)
        x = (LEFT + SAFE_R) / 2 - tw / 2
        for t, c in segs:
            d.text((x, y), t, font=f, fill=c, stroke_width=7, stroke_fill=BLACK)
            x += d.textlength(t, font=f)
        y += lh


_HEAD = {}


def draw_head(img, sc, pop):
    """pop: 0→1 進場彈出比例。大標圖層每幕只算一次。"""
    if id(sc) not in _HEAD:
        _HEAD[id(sc)] = head_layer(sc)
    layer = _HEAD[id(sc)]
    if pop < 1:
        s = 0.85 + 0.15 * pop
        a = int(255 * min(1, pop * 1.5))
        cx, cy = LEFT, (HEAD_Y + 60 if sc["kind"] != "cover" else COVER_Y)
        scaled = layer.resize((int(W * s), int(H * s)), Image.BILINEAR)
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tmp.paste(scaled, (int(cx - cx * s), int(cy - cy * s)))
        tmp.putalpha(tmp.getchannel("A").point(lambda v: v * a // 255))
        layer = tmp
    img.alpha_composite(layer)


def head_layer(sc):
    lines = sc["head"]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if sc["kind"] == "cover":
        f, stroke, size = fit_size(d, lines, 860, 230)
        draw_lines(layer, lines, LEFT, COVER_Y, f, stroke, int(size * 1.18))
        yb = COVER_Y + int(size * 1.18) * len(lines) + 30
        d = ImageDraw.Draw(layer)
        if not sc.get("cta"):
            d.text((LEFT, yb), "Gemini Notebook 實測", font=F(FONT_BOLD, 64), fill=WHITE, stroke_width=4, stroke_fill=BLACK)
            d.text((LEFT, yb + 88), "（原 NotebookLM）", font=F(FONT_REG, 44), fill=(230, 230, 230), stroke_width=3, stroke_fill=BLACK)
    else:
        f, stroke, size = fit_size(d, lines, SAFE_R - LEFT, 140)
        draw_lines(layer, lines, LEFT, HEAD_Y + 60, f, stroke, int(size * 1.15))
    return layer


def draw_cta(img, text):
    d = ImageDraw.Draw(img)
    f = F(FONT_BOLD, 58)
    tw = d.textlength(text, font=f)
    x, y = LEFT, 1050
    d.rounded_rectangle((x, y, x + tw + 130, y + 100), radius=50, fill=(255, 214, 0, 240))
    d.text((x + 35, y + 16), text, font=f, fill=BLACK)
    d.text((x + 45 + tw, y + 22), "▼", font=F(FONT_BOLD, 48), fill=BLACK)


# ---------------------------------------------------------------- TTS
def ffmpeg(*args):
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", *args], check=True)


async def _tts(text, voice, rate, out):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate).save(out)


def tts_wav(text, voice, rate):
    """回傳 24kHz mono wav 路徑；失敗時把句子拆短重試，再不行退回女聲。"""
    os.makedirs(os.path.join(WORK, "tts"), exist_ok=True)
    key = hashlib.md5(f"{voice}|{rate}|{text}".encode()).hexdigest()[:12]
    wav = os.path.join(WORK, "tts", f"{key}.wav")
    if os.path.exists(wav):
        return wav

    def one(t, v):
        mp3 = wav[:-4] + f"_{hashlib.md5((v + t).encode()).hexdigest()[:6]}.mp3"
        try:
            asyncio.run(_tts(t, v, rate, mp3))
        except Exception:
            if os.path.exists(mp3):
                os.remove(mp3)
            raise
        w = mp3[:-4] + ".wav"
        ffmpeg("-i", mp3, "-ac", "1", "-ar", "24000", "-sample_fmt", "s16", w)
        os.remove(mp3)
        return w

    try:
        tmp = one(text, voice)
        os.replace(tmp, wav)
        return wav
    except Exception:
        pass
    pieces = []
    for p in [p for p in re.split(r"[，。：、？！；]", text) if p.strip()]:
        try:
            pieces.append(one(p, voice))
        except Exception:
            print(f"  ! {voice} 念不出「{p}」，改用 zh-TW-HsiaoChenNeural")
            pieces.append(one(p, "zh-TW-HsiaoChenNeural"))
    concat_wavs(pieces, wav, gap=0.12)
    for p in pieces:
        os.remove(p)
    return wav


def read_wav(p):
    with wave.open(p, "rb") as w:
        return w.readframes(w.getnframes()), w.getframerate()


def concat_wavs(paths, out, gap=0.0, rate=24000):
    data = b""
    for p in paths:
        fr, _ = read_wav(p)
        data += fr + b"\x00\x00" * int(gap * rate)
    with wave.open(out, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(data)


def wav_dur(p):
    with wave.open(p, "rb") as w:
        return w.getnframes() / w.getframerate()


# ---------------------------------------------------------------- 媒體幀
class Media:
    def __init__(self, path):
        self.path = path
        self.box = (BOX[2] - BOX[0], BOX[3] - BOX[1])
        self.mask = rounded_mask(*self.box)
        self.still = None
        self.gen = None
        self.last = None
        if path.lower().endswith((".png", ".jpg", ".jpeg")):
            self.still = cover_fit(Image.open(path).convert("RGB"), *self.box)
        else:
            self.gen = imageio_ffmpeg.read_frames(path, fps=FPS)
            meta = next(self.gen)
            self.src_size = meta["size"]

    def frame(self):
        if self.still is not None:
            return self.still
        try:
            raw = next(self.gen)
            self.last = cover_fit(Image.frombytes("RGB", self.src_size, raw), *self.box)
        except StopIteration:
            pass  # 片段比這幕短：停在最後一格
        return self.last


# ---------------------------------------------------------------- 主程式
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="zh-TW-HsiaoChenNeural")  # 男聲 zh-TW-YunJheNeural（2026-11 服務端常失敗）
    ap.add_argument("--rate", default="+30%")
    ap.add_argument("--no-tts", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, f"試作_{TOPIC}.mp4"))
    a = ap.parse_args()
    os.makedirs(os.path.join(WORK, "media"), exist_ok=True)

    # 1) 旁白與每幕長度
    durs, wavs = [], []
    for i, sc in enumerate(SCENES):
        if a.no_tts:
            durs.append(sc["slot"])
            wavs.append(None)
            continue
        print(f"TTS 第 {i + 1} 幕…")
        w = tts_wav(sc.get("tts", sc["narr"]), a.voice, a.rate)
        wavs.append(w)
        durs.append(round(wav_dur(w) + PAD_AFTER + (0.15 if i == 0 else 0), 2))
    starts = [sum(durs[:k]) for k in range(len(durs))]
    total = sum(durs)
    print("每幕秒數：", durs, f"總長 {total:.1f}s")

    # 2) 音軌：每幕旁白放在該幕起點（第 1 幕延後 0.15s）
    audio = None
    if not a.no_tts:
        rate = 24000
        buf = bytearray(b"\x00\x00" * int((total + 0.5) * rate))
        for k, w in enumerate(wavs):
            fr, _ = read_wav(w)
            off = int((starts[k] + (0.15 if k == 0 else 0.05)) * rate) * 2
            buf[off:off + len(fr)] = fr
        audio = os.path.join(WORK, "narration.wav")
        with wave.open(audio, "wb") as wf:
            wf.setnchannels(1), wf.setsampwidth(2), wf.setframerate(rate)
            wf.writeframes(bytes(buf))

    # 3) 字幕時間：依字數比例分配在旁白時間內
    subs = []
    for k, sc in enumerate(SCENES):
        chunks = chunk_narr(sc["narr"])
        speak = (wav_dur(wavs[k]) if wavs[k] else durs[k])
        n = sum(len(c) for c in chunks)
        t = starts[k]
        for j, c in enumerate(chunks):
            dt = speak * len(c) / n
            end = starts[k] + durs[k] if j == len(chunks) - 1 else t + dt
            subs.append((t, end, c))
            t += dt

    # 4) 輸出路徑（不覆寫）
    out = a.out
    if not a.overwrite:
        n, base = 2, out[:-4]
        while os.path.exists(out):
            out = f"{base}_{n}.mp4"
            n += 1

    bases = [render_base(i, sc, load_media(i) is not None) for i, sc in enumerate(SCENES)]
    medias = [load_media(i) for i in range(len(SCENES))]
    for i, m in enumerate(medias):
        print(f"第 {i + 1} 幕：", "素材 " + os.path.basename(m) if m else "占位卡")
    mobjs = {}

    cmd = [FFMPEG, "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio:
        cmd += ["-i", audio]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart"]
    cmd += ["-c:a", "aac", "-b:a", "160k", "-shortest"] if audio else ["-an"]
    cmd += [out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def scene_frame(k, t):
        sc = SCENES[k]
        img = bases[k].copy()
        if medias[k] and sc["kind"] != "cover":
            mo = mobjs.setdefault(k, Media(medias[k]))
            fr = mo.frame()
            if fr is not None:
                img.paste(fr, (BOX[0], BOX[1]), mo.mask)
        lt = t - starts[k]
        draw_head(img, sc, min(1.0, lt / 0.3))
        if sc.get("cta") and lt > 0.4:
            draw_cta(img, sc["cta"])
        cur = next((s for s in subs if s[0] <= t < s[1] and starts[k] <= s[0] < starts[k] + durs[k]), None)
        if cur:
            draw_subtitle(img, cur[2])
        # 頂端進度條
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, int(W * t / total), 10), fill=YELLOW)
        return img

    nframes = int(round(total * FPS))
    for fi in range(nframes):
        t = fi / FPS
        k = max(j for j in range(len(SCENES)) if starts[j] <= t + 1e-6)
        img = scene_frame(k, t)
        # 交叉淡化：本幕最後 XFADE 秒混入下一幕
        nxt = k + 1
        if nxt < len(SCENES) and t > starts[nxt] - XFADE:
            alpha = (t - (starts[nxt] - XFADE)) / XFADE
            img = Image.blend(img, scene_frame(nxt, starts[nxt] + 0.0), alpha)
        proc.stdin.write(img.convert("RGB").tobytes())
        if fi % (FPS * 5) == 0:
            print(f"  畫面 {t:5.1f}s / {total:.1f}s")
    proc.stdin.close()
    proc.wait()
    print(f"完成：{out}  {total:.1f} 秒  {os.path.getsize(out) / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
