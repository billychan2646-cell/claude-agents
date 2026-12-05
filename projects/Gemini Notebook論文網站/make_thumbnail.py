# -*- coding: utf-8 -*-
"""
Shorts 封面產生器：Gemini Notebook 把 90 多頁台積電論文變網站
輸出 1080x1920 JPG（< 2MB），存在本資料夾。

用法：
  python make_thumbnail.py            # 產出全部版本（v1 v2 v3）
  python make_thumbnail.py --only v2  # 只產出某一版
  python make_thumbnail.py --force    # 覆寫同名檔（預設不覆寫，自動加 _2、_3）

素材（都在 截圖/）：
  12_site_header_clean_R2-0200.jpg  網站首屏（錄影 2 的 2:00，用來取代 04，04 有 Claude 橫條）
  06_timeline_最優化_R2-0240.jpg     時間軸「七大轉折點」
只裁網站內容區，不含 Claude in Chrome 橫條／紅框、大頭貼、帳號名稱；不用測驗畫面（避免洩題）。
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHOT = os.path.join(HERE, "截圖")
W, H = 1080, 1920
TOPIC = "Gemini Notebook論文網站"

YELLOW = (255, 214, 0)
WHITE = (255, 255, 255)
PAGE_BG = (249, 248, 243)  # 網站背景色（米白）

# ---------- 字型 ----------
PINGFANG = ("/System/Library/AssetsV2/com_apple_MobileAsset_Font8/"
            "86ba2c91f017a3749571a82f2c6d890ac7ffb2fb.asset/AssetData/PingFang.ttc")
FONT_CANDIDATES = [
    (PINGFANG, 10),                                  # PingFang TC Semibold
    ("/System/Library/Fonts/STHeiti Medium.ttc", 0),  # Heiti TC Medium
    ("C:/Windows/Fonts/msjhbd.ttc", 0),              # Windows 微軟正黑體粗體
]


def font(size):
    for path, idx in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size, index=idx)
    sys.exit("找不到繁中字型，請修改 FONT_CANDIDATES")


# ---------- 素材裁切 ----------
def crop_header():
    """網站首屏：BRIEFING 標籤＋作者＋論文中文標題（不含 Claude 橫條與大頭貼）。"""
    im = Image.open(os.path.join(SHOT, "12_site_header_clean_R2-0200.jpg")).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((1137, 646, 1156, 684), fill=PAGE_BG)  # 擦掉停在「電」「的」之間的滑鼠游標
    return im.crop((170, 392, 1990, 948))


def crop_timeline():
    """時間軸：標題「七大轉折點」＋篩選按鈕（全部事件 7）。"""
    im = Image.open(os.path.join(SHOT, "06_timeline_最優化_R2-0240.jpg")).convert("RGB")
    title = im.crop((170, 330, 2010, 560))
    btns = im.crop((170, 775, 1185, 880))
    out = Image.new("RGB", (title.width, title.height + btns.height + 10), PAGE_BG)
    out.paste(title, (0, 0))
    out.paste(btns, (0, title.height + 10))
    return out


# ---------- 繪圖工具 ----------
def gradient(top, bottom):
    bg = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W - 700, 500, W + 300, 1500), fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    return Image.composite(Image.new("RGB", (W, H), (60, 110, 220)), bg, glow)


def blurred_site_bg():
    im = Image.open(os.path.join(SHOT, "12_site_header_clean_R2-0200.jpg")).convert("RGB")
    im = im.crop((170, 330, 2000, 1250))  # 只取網站內容
    scale = H / im.height
    im = im.resize((int(im.width * scale), H))
    left = (im.width - W) // 2
    im = im.crop((left, 0, left + W, H)).filter(ImageFilter.GaussianBlur(18))
    dark = Image.new("RGB", (W, H), (8, 14, 30))
    return Image.blend(im, dark, 0.78)


def text_size(fnt, s, stroke=0):
    b = fnt.getbbox(s, stroke_width=stroke)
    return b[2] - b[0], b[3] - b[1], b


def draw_runs(img, runs, y, size, max_w=940, stroke=10, x=None):
    """runs = [(文字, 顏色), ...] 同一行多色；自動縮字到 max_w 內；回傳下一行 y。"""
    while True:
        f = font(size)
        widths = [f.getlength(t) for t, _ in runs]
        total = sum(widths) + stroke * 2
        if total <= max_w or size < 60:
            break
        size -= 4
    # 陰影
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    cx = (W - total) / 2 + stroke if x is None else x
    for (t, _), w in zip(runs, widths):
        sd.text((cx + 8, y + 12), t, font=f, fill=(0, 0, 0, 200), stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
        cx += w
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    img.paste(shadow, (0, 0), shadow)
    d = ImageDraw.Draw(img)
    cx = (W - total) / 2 + stroke if x is None else x
    for (t, col), w in zip(runs, widths):
        d.text((cx, y), t, font=f, fill=col, stroke_width=stroke, stroke_fill=(10, 10, 10))
        cx += w
    asc, desc = f.getmetrics()
    return y + asc + desc


def pill(img, text, y, fill=(26, 115, 232), color=WHITE, size=46, x=None):
    f = font(size)
    tw = f.getlength(text)
    pad_x, pad_y = 30, 14
    asc, desc = f.getmetrics()
    w, h = tw + pad_x * 2, asc + desc + pad_y * 2
    x0 = (W - w) / 2 if x is None else x
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y, x0 + w, y + h), radius=h / 2, fill=fill)
    d.text((x0 + pad_x, y + pad_y), text, font=f, fill=color)
    return y + h


def card(img, src, box_w, center, angle=0.0, label=None):
    """把截圖做成白底圓角卡片（含陰影、可旋轉），貼到 center。"""
    pad = 18
    s = box_w / src.width
    shot = src.resize((int(src.width * s), int(src.height * s)), Image.LANCZOS)
    cw, ch = shot.width + pad * 2, shot.height + pad * 2
    c = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, ch - 1), radius=26, fill=255)
    base = Image.new("RGBA", (cw, ch), PAGE_BG + (255,))
    base.paste(shot, (pad, pad))
    c.paste(base, (0, 0), mask)
    if angle:
        c = c.rotate(angle, resample=Image.BICUBIC, expand=True)
    # 陰影
    sh = Image.new("RGBA", (c.width + 80, c.height + 80), (0, 0, 0, 0))
    alpha = c.split()[3].point(lambda a: int(a * 0.6))
    sh.paste((0, 0, 0, 255), (40, 52), alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    x, y = int(center[0] - c.width / 2), int(center[1] - c.height / 2)
    img.paste(sh, (x - 40, y - 40), sh)
    img.paste(c, (x, y), c)
    if label:
        pill(img, label, y - 72, fill=YELLOW, color=(20, 20, 20), size=40, x=x + 30)
    return (x, y, x + c.width, y + c.height)


def pdf_stack(img, x, y, w=200, h=250, pages=4, label="PDF", sub="90多頁"):
    """畫一疊論文紙（通用圖示，不是任何品牌）。"""
    d = ImageDraw.Draw(img)
    for i in range(pages - 1, -1, -1):
        ox, oy = x + i * 14, y - i * 14
        d.rounded_rectangle((ox, oy, ox + w, oy + h), radius=14, fill=(235, 238, 245) if i else WHITE,
                            outline=(150, 160, 180), width=3)
    # 最上面那張的內容
    for k in range(5):
        ly = y + 120 + k * 22
        d.rounded_rectangle((x + 28, ly, x + w - 28 - (40 if k == 4 else 0), ly + 9), radius=4, fill=(190, 196, 210))
    d.rounded_rectangle((x + 24, y + 24, x + 24 + 110, y + 24 + 66), radius=10, fill=(214, 48, 49))
    f = font(44)
    d.text((x + 34, y + 30), label, font=f, fill=WHITE)
    if sub:
        f2 = font(40)
        tw = f2.getlength(sub)
        d.text((x + (w - tw) / 2, y + h + 18), sub, font=f2, fill=YELLOW, stroke_width=4, stroke_fill=(10, 10, 10))


def arrow(img, x0, y, x1, color=YELLOW, thick=26):
    d = ImageDraw.Draw(img)
    head = thick * 1.6
    d.rectangle((x0, y - thick / 2, x1 - head, y + thick / 2), fill=color, outline=(10, 10, 10), width=4)
    d.polygon([(x1 - head - 6, y - head), (x1, y), (x1 - head - 6, y + head)], fill=color, outline=(10, 10, 10))


# ---------- 各版本 ----------
def v1():
    """主推：90多頁論文→網站（配標題 1）。深藍漸層、紙疊→網站卡片。"""
    img = gradient((10, 18, 40), (16, 36, 84)).convert("RGBA")
    pill(img, "Gemini Notebook 實測", 228)
    y = draw_runs(img, [("90多頁", YELLOW), ("論文", WHITE)], 330, 210)
    # 第二行：紙疊 → 網站
    pdf_stack(img, 90, y + 40, w=180, h=220, sub=None)
    arrow(img, 330, y + 150, 500)
    draw_runs(img, [("網站", WHITE)], y + 30, 200, x=530)
    card(img, crop_header(), 930, (W / 2, 1105), angle=-2.0, label="AI 做出的網站")
    card(img, crop_timeline(), 900, (W / 2 + 10, 1440), angle=1.5)
    return img


def v2():
    """A/B 備案：論文看不完？（配標題 2）。紙疊痛點 → 網站解法。"""
    img = gradient((30, 12, 20), (70, 20, 40)).convert("RGBA")
    pill(img, "Gemini Notebook（原 NotebookLM）", 228, fill=(255, 255, 255), color=(30, 30, 30), size=42)
    y = draw_runs(img, [("論文", WHITE), ("看不完", YELLOW), ("？", WHITE)], 330, 200)
    # 一大疊紙 + 「一句話變網站」
    pdf_stack(img, 110, y + 60, w=200, h=250, pages=6, sub="90多頁")
    arrow(img, 400, y + 190, 560)
    f = font(76)
    d = ImageDraw.Draw(img)
    for i, line in enumerate(["一句話", "變網站"]):
        d.text((590, y + 95 + i * 96), line, font=f, fill=WHITE, stroke_width=6, stroke_fill=(10, 10, 10))
    card(img, crop_header(), 930, (W / 2, 1200), angle=-2.0, label="AI 做出的網站")
    card(img, crop_timeline(), 900, (W / 2 + 10, 1530), angle=1.5)
    return img


def v3():
    """主推文案換背景：網站模糊底，網站卡片放大置中。"""
    img = blurred_site_bg().convert("RGBA")
    pill(img, "Gemini Notebook 實測", 228)
    y = draw_runs(img, [("90多頁", YELLOW), ("論文", WHITE)], 330, 210)
    y = draw_runs(img, [("→", YELLOW), ("網站", WHITE)], y + 10, 210)
    card(img, crop_header(), 960, (W / 2, y + 290), angle=0, label="AI 做出的網站")
    pill(img, "一句話 ‧ 3～5 分鐘", y + 590, fill=(255, 255, 255), color=(20, 20, 20), size=48)
    return img


VERSIONS = {"v1": v1, "v2": v2, "v3": v3}


def save(img, name, force):
    path = os.path.join(HERE, f"縮圖_{TOPIC}_{name}.jpg")
    if not force:
        base, n = path[:-4], 2
        while os.path.exists(path):
            path = f"{base}_{n}.jpg"
            n += 1
    img = img.convert("RGB")
    q = 92
    while True:
        img.save(path, "JPEG", quality=q, optimize=True, progressive=True)
        if os.path.getsize(path) < 2 * 1024 * 1024 or q <= 60:
            break
        q -= 5
    print(f"{path}  {img.size}  {os.path.getsize(path) / 1024:.0f} KB  q={q}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=list(VERSIONS))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    for k, fn in VERSIONS.items():
        if a.only and a.only != k:
            continue
        save(fn(), k, a.force)
