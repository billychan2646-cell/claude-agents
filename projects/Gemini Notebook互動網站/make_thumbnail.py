# -*- coding: utf-8 -*-
"""
Shorts 封面圖產生器（1080x1920）— Gemini Notebook 互動網站

用法：
  python make_thumbnail.py                 # 產出 A、B、C 三張（漸層背景）
  python make_thumbnail.py --only C        # 只產 C
  python make_thumbnail.py --bg 截圖.png    # 改用實際截圖當背景（自動裁成 9:16、加暗色遮罩）
  python make_thumbnail.py --bg-A a.png --bg-C c.png   # 每版各自指定背景

改字：直接改下方 VERSIONS。每行是一串 (文字, 顏色) 片段，可在同一行混色強調。
不會覆寫既有檔案：若輸出檔已存在，自動加 _2、_3… 另存。加 --overwrite 才會覆寫。
"""
import argparse
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
TOPIC = "Gemini Notebook互動網站"

FONT_BOLD = r"C:\Windows\Fonts\msjhbd.ttc"   # 微軟正黑體粗體
FONT_REG = r"C:\Windows\Fonts\msjh.ttc"

WHITE = (255, 255, 255)
YELLOW = (255, 214, 0)
BLACK = (0, 0, 0)

# ---- 文案設定（改這裡）---------------------------------------------------
VERSIONS = {
    "A": {  # 推薦；126 數字需實測核對
        "lines": [[("126", YELLOW), ("單", WHITE)], [("才不倒？", WHITE)]],
        "grad": ((20, 24, 60), (150, 30, 40)),   # 深藍 → 磚紅
    },
    "B": {  # 90 元需實測核對
        "lines": [[("90元", YELLOW), ("鍋貼", WHITE)], [("會倒嗎", WHITE)]],
        "grad": ((60, 20, 10), (230, 110, 20)),  # 深褐 → 橘
    },
    "C": {  # 不依賴數字，核對失敗時用這張
        "lines": [[("一句話", WHITE)], [("做", WHITE), ("網站", YELLOW)]],
        "grad": ((10, 20, 50), (30, 110, 200)),  # 深藍 → 亮藍
        "prompt_box": "make me a site",
    },
}
SUBTITLE = "Gemini Notebook 實測"
SUB2 = "（原 NotebookLM）"
BADGE = "模擬案例"

# 版面（Shorts 安全區：上方約 200px 有搜尋列、下方約 500px 有標題/頻道名、右側約 150px 有按鈕）
MAIN_TOP = 520          # 主文案起始 y
MAIN_MAX_W = 860        # 主文案最大寬度（避開右側按鈕）
MAIN_SIZE = 250         # 主文案字級上限（自動縮到不超過 MAIN_MAX_W）
LEFT_PAD = 70
# --------------------------------------------------------------------------


def font(path, size):
    return ImageFont.truetype(path, size)


def gradient_bg(c1, c2):
    img = Image.new("RGB", (W, H), c1)
    px = img.load()
    for y in range(H):
        for x in range(0, W):
            t = min(1.0, max(0.0, (y / H) * 0.75 + (x / W) * 0.25))
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
    # 柔光圓點增加層次
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W - 700, 150, W + 300, 1150), fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img = Image.composite(Image.new("RGB", (W, H), WHITE), img, glow.point(lambda v: v // 3))
    return img


def image_bg(path):
    src = Image.open(path).convert("RGB")
    r = max(W / src.width, H / src.height)
    src = src.resize((int(src.width * r + 0.5), int(src.height * r + 0.5)), Image.LANCZOS)
    left, top = (src.width - W) // 2, (src.height - H) // 2
    img = src.crop((left, top, left + W, top + H))
    # 暗色遮罩讓大字清楚
    return Image.blend(img, Image.new("RGB", (W, H), BLACK), 0.45)


def line_width(draw, segs, f, stroke):
    return sum(draw.textlength(t, font=f) for t, _ in segs) + stroke * 2


def draw_segments(draw, x, y, segs, f, stroke):
    for t, color in segs:
        draw.text((x, y), t, font=f, fill=color, stroke_width=stroke, stroke_fill=BLACK)
        x += draw.textlength(t, font=f)


def draw_shadowed(img, fn):
    """先畫一層模糊陰影再畫本體。fn(draw, offset) 負責畫字。"""
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(shadow), 14, True)
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    img.paste(shadow, (0, 0), shadow)
    fn(ImageDraw.Draw(img), 0, False)


def make(key, cfg, bg_path, overwrite):
    img = image_bg(bg_path) if bg_path else gradient_bg(*cfg["grad"])
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img)

    # 主文案：自動找出能塞進寬度的最大字級
    size = MAIN_SIZE
    while size > 80:
        f = font(FONT_BOLD, size)
        stroke = max(8, size // 18)
        if max(line_width(d, l, f, stroke) for l in cfg["lines"]) <= MAIN_MAX_W:
            break
        size -= 5
    line_h = int(size * 1.18)

    def main_text(draw, off, is_shadow):
        y = MAIN_TOP
        for segs in cfg["lines"]:
            segs2 = [(t, (0, 0, 0, 170)) for t, _ in segs] if is_shadow else segs
            draw_segments(draw, LEFT_PAD + off, y + off, segs2, f, stroke)
            y += line_h

    draw_shadowed(img, main_text)
    d = ImageDraw.Draw(img)
    y_after = MAIN_TOP + line_h * len(cfg["lines"]) + 30

    # 副標
    fs = font(FONT_BOLD, 64)
    d.text((LEFT_PAD, y_after), SUBTITLE, font=fs, fill=WHITE, stroke_width=4, stroke_fill=BLACK)
    fs2 = font(FONT_REG, 44)
    d.text((LEFT_PAD, y_after + 88), SUB2, font=fs2, fill=(230, 230, 230), stroke_width=3, stroke_fill=BLACK)

    # C 版：make me a site 輸入框示意
    if cfg.get("prompt_box"):
        fb = font(FONT_BOLD, 58)
        bx, by = LEFT_PAD, y_after + 190
        tw = d.textlength(cfg["prompt_box"], font=fb)
        d.rounded_rectangle((bx, by, bx + tw + 150, by + 110), radius=55, fill=WHITE)
        d.text((bx + 45, by + 20), cfg["prompt_box"], font=fb, fill=(30, 30, 30))
        cx = bx + tw + 95
        d.ellipse((cx - 32, by + 23, cx + 32, by + 87), fill=(30, 110, 200))
        d.polygon([(cx - 12, by + 38), (cx - 12, by + 72), (cx + 16, by + 55)], fill=WHITE)

    # 角落「模擬案例」標籤（左上，避開右上搜尋鈕）
    fbad = font(FONT_BOLD, 52)
    tw = d.textlength(BADGE, font=fbad)
    bx, by = LEFT_PAD, 250
    d.rounded_rectangle((bx, by, bx + tw + 60, by + 90), radius=18, fill=(0, 0, 0, 200),
                        outline=YELLOW, width=4)
    d.text((bx + 30, by + 12), BADGE, font=fbad, fill=YELLOW)

    out = os.path.join(HERE, f"縮圖_{TOPIC}_{key}.jpg")
    if not overwrite:
        n = 2
        base = out[:-4]
        while os.path.exists(out):
            out = f"{base}_{n}.jpg"
            n += 1
    rgb = img.convert("RGB")
    q = 92
    while True:
        rgb.save(out, "JPEG", quality=q, optimize=True)
        if os.path.getsize(out) < 2 * 1024 * 1024 or q <= 40:
            break
        q -= 8
    print(f"{out}  {rgb.size[0]}x{rgb.size[1]}  {os.path.getsize(out)/1024:.0f} KB  (q={q})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="只產指定版本，例如 A 或 AC")
    ap.add_argument("--bg", help="所有版本共用的背景截圖")
    for k in VERSIONS:
        ap.add_argument(f"--bg-{k}", dest=f"bg_{k}", help=f"{k} 版專用背景截圖")
    ap.add_argument("--overwrite", action="store_true", help="覆寫既有輸出檔")
    a = ap.parse_args()
    for k, cfg in VERSIONS.items():
        if a.only and k not in a.only.upper():
            continue
        make(k, cfg, getattr(a, f"bg_{k}") or a.bg, a.overwrite)
