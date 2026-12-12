# -*- coding: utf-8 -*-
"""
3 個 AI 員工做影片：長片＋Shorts 1 v3 剪輯腳本（阿星，2026-12-12；依審核員 1246「爆紅審核_成品v2.md」修改）

用法（在任何資料夾都可以）：
  /opt/anaconda3/bin/python -I 剪輯腳本_build_v3.py            # 長片＋Shorts 都做
  /opt/anaconda3/bin/python -I 剪輯腳本_build_v3.py long       # 只做長片
  /opt/anaconda3/bin/python -I 剪輯腳本_build_v3.py shorts     # 只做 Shorts

- 只讀取原始素材，所有輸出都寫在本資料夾（剪輯/），暫存在 剪輯/_tmp_v3/。
- 口播對齊表：口播對齊_v3.json（語音辨識對齊；Shorts 第 61、65 句已剪短）。
- 字幕照企劃定稿，和實際口播不同處用 json 的 text 覆寫。
- v3 改動：整體響度 -14 LUFS（兩段式 loudnorm）、終端機只留 2–3 行放大、C 段只裁上方、
  YouTube 頁面裁掉按讚欄、D 段說明字移到左上角、Shorts 重剪約 33 秒並可循環。
"""
import json, os, subprocess, sys, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FF = '/opt/anaconda3/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-x86_64-v9.0.2'
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAPER = os.path.join(os.path.dirname(ROOT), 'Gemini Notebook論文網站')
TMP = os.path.join(HERE, '_tmp_v3')
os.makedirs(TMP, exist_ok=True)
FONT = '/System/Library/Fonts/STHeiti Medium.ttc'

SRC = {
    'I':   os.path.join(PAPER, '剪輯初版_Gemini Notebook論文網站.mp4'),
    'II':  os.path.join(PAPER, '剪輯二版_遮答案_Gemini Notebook論文網站.mp4'),
    'III': os.path.join(PAPER, '剪輯三版_開頭版面_Gemini Notebook論文網站.mp4'),
    'P':   os.path.join(PAPER, '90 多頁台積電論文，Gemini Notebook 一句話變互動網站 [AI宇航員- Josh].mp4'),
    'A':   os.path.join(ROOT, '錄影_A_設定檔和記憶.mov'),
    'B':   os.path.join(ROOT, '錄影_B_審核報告58分.mov'),
    'C':   os.path.join(ROOT, '錄影_C_叫審核員1246.mov'),
    'D':   os.path.join(ROOT, '錄影_D_問阿星上一支拍什麼_重錄.mov'),
    'E':   os.path.join(ROOT, '錄影_E_論文版YouTube頁面.mov'),
    'F':   os.path.join(ROOT, '錄影_F_GitHub展示repo.mov'),
    'MV':  os.path.join(ROOT, '搬家重現', '螢幕錄影 2026-12-12 下午1.51.09.mov'),
    'V1':  os.path.join(ROOT, '口播', '口播_第1段_IMG_0253.m4a'),
    'V2':  os.path.join(ROOT, '口播', '口播_第2段_IMG_0256.m4a'),
}
ASSET = os.path.join(ROOT, '素材')
A_ = lambda n: os.path.join(ASSET, n)

YEL = (255, 214, 0); WHITE = (255, 255, 255); RED = (230, 40, 40)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(' '.join(cmd)); print(r.stderr[-3000:]); raise SystemExit(1)


def font(s): return ImageFont.truetype(FONT, s)


# ---------- 畫格快取 ----------
def frame(key, t):
    p = os.path.join(TMP, f'fr_{key}_{t}.png')
    if not os.path.exists(p):
        run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(t), '-i', SRC[key], '-frames:v', '1', p])
    return Image.open(p).convert('RGB')


# ---------- 遮蔽 ----------
def blur_box(im, box, r=14):
    reg = im.crop(box).filter(ImageFilter.GaussianBlur(r))
    im.paste(reg, box[:2]); return im


def mv_frame(t):
    """搬家重現終端機畫格：模糊含 /Users/apple 的路徑。"""
    im = frame('MV', t)
    for y0 in (382, 494):
        blur_box(im, (0, y0, 1580, y0 + 30))
    blur_box(im, (110, 630, 1760, 660))
    return im


# ---------- 畫布工具 ----------
def bg(W, H):
    im = Image.new('RGB', (W, H), (15, 23, 42))
    d = ImageDraw.Draw(im)
    for y in range(H):
        c = int(15 + 20 * y / H)
        d.line([(0, y), (W, y)], fill=(c, c + 8, c + 27))
    return im


def fit(img, mw, mh):
    s = min(mw / img.width, mh / img.height)
    return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)


def place(cv, img, cx, cy, mw, mh, border=6):
    im = fit(img, mw, mh)
    x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    d = ImageDraw.Draw(cv)
    if border:
        d.rectangle([x - border, y - border, x + im.width + border, y + im.height + border], fill=WHITE)
    cv.paste(im, (x, y))
    return (x, y, im.width / img.width)  # 位置與縮放，方便畫框


def text(cv, s, xy, size, color=WHITE, anchor='mm', stroke=4, sc=(0, 0, 0)):
    d = ImageDraw.Draw(cv)
    d.text(xy, s, font=font(size), fill=color, anchor=anchor, stroke_width=stroke, stroke_fill=sc)


def title(cv, s, y=70, size=62, color=YEL):
    text(cv, s, (cv.width // 2, y), size, color, stroke=5)


def badge(cv, s='重現畫面'):
    d = ImageDraw.Draw(cv); f = font(34)
    w = d.textlength(s, font=f)
    x = cv.width - w - 70; y = 30
    d.rounded_rectangle([x - 18, y - 8, x + w + 18, y + 50], 12, fill=(200, 30, 30))
    d.text((x, y), s, font=f, fill=WHITE)


def small_label(cv, s, xy=(40, 30)):
    d = ImageDraw.Draw(cv)
    d.text(xy, s, font=font(30), fill=(220, 220, 220))


def rbox(cv, box, color=RED, w=8):
    ImageDraw.Draw(cv).rectangle(box, outline=color, width=w)


def ell(cv, box, color=RED, w=10):
    ImageDraw.Draw(cv).ellipse(box, outline=color, width=w)


def textcard(W, H, lines, sub=None, label=None, color=WHITE, size=86):
    cv = bg(W, H)
    n = len(lines); lh = int(size * 1.35)
    y0 = (H // 2 - 60 if W > H else H // 2 - 200) - (n - 1) * lh // 2 - (40 if sub else 0)
    for i, s in enumerate(lines):
        text(cv, s, (W // 2, y0 + i * lh), size, color)
    if sub:
        text(cv, sub, (W // 2, y0 + n * lh + 10), int(size * 0.55), YEL, stroke=3)
    if label:
        small_label(cv, label)
    return cv


def quotecard(W, H, head, rows, label, hl=None, size=40):
    """模擬文件摘錄：白底卡片＋逐行文字。"""
    cv = bg(W, H)
    pad = 60; cw = W - 2 * pad - (0 if W > H else 0)
    lh = int(size * 1.6)
    ch = lh * (len(rows) + 1) + 80
    x0, y0 = pad, max(130, (H - ch) // 2 - 70) if W > H else (H - ch) // 2 - 150
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], 20, fill=(250, 250, 248))
    d.text((x0 + 40, y0 + 30), head, font=font(size + 4), fill=(20, 20, 20))
    for i, r in enumerate(rows):
        y = y0 + 40 + lh * (i + 1)
        if hl is not None and i == hl:
            d.rectangle([x0 + 20, y - 8, x0 + cw - 20, y + lh - 14], outline=YEL, width=6)
        d.text((x0 + 40, y), r, font=font(size), fill=(40, 40, 40))
    small_label(cv, label)
    return cv


TABLE_ROWS = [
    '90 多頁論文　✅ 正文加參考文獻 90 頁',
    '等了約 3～5 分鐘　✅ 第二次 191 秒',
    '7 個關鍵轉折　✅ 時間軸 7 個節點',
    '亞利桑那 120 億 → 400 億美元　✅ 已對照論文',
    '答錯會解釋　✅',
    '一般 Google 帳號就能用　✅ 不說「免費」',
    '沒核對的數字（遊說支出等，數字省略）　❌ 不要用',
]


def table_card(W, H, hl=None, ttl=None):
    cv = quotecard(W, H, '逐句對照實測（影片裡的說法｜狀態）', TABLE_ROWS,
                   '論文版上傳資料包（阿星）', hl=hl, size=40 if W > H else 34)
    if ttl: title(cv, ttl, 70)
    return cv


def flow_card(W, H):
    cv = bg(W, H); d = ImageDraw.Draw(cv)
    names = ['阿星', '審核員 1246', 'Duyen', '我']
    xs = [260, 760, 1260, 1660]
    for i, (n, x) in enumerate(zip(names, xs)):
        col = (60, 130, 246) if n != '我' else (230, 120, 20)
        d.rounded_rectangle([x - 190, 470, x + 190, 610], 24, fill=col)
        text(cv, n, (x, 540), 54, WHITE, stroke=0)
        if i < 3:
            text(cv, '→', ((x + xs[i + 1]) // 2, 540), 70, WHITE, stroke=0)
            text(cv, '我點名交接', ((x + xs[i + 1]) // 2, 660), 30, YEL, stroke=2)
    title(cv, '它們不能互相呼叫：每一關都要我點名', 200, 58)
    return cv


# ---------- 素材圖 ----------
def I29():
    return Image.open(A_('擷取畫格/初版_29.3s_正確答案為B.png')).convert('RGB')


def cold_open(W, H, stamp=False):
    src = I29()
    cv = bg(W, H)
    if W > H:
        crop = src.crop((0, 520, 1080, 1120))     # 測驗題區
        x, y, s = place(cv, crop, W // 2, 525, 1700, 760)
        # 紅圈：「回答不正確（正確答案為 B）」(初版座標約 x 40–380, y 1030–1080)
        ell(cv, (x + int(10 * s), y + int((1020 - 520) * s), x + int(420 * s), y + int((1090 - 520) * s)))
        small_label(cv, '論文版 Shorts 剪輯初版（12/5）')
        if not stamp:
            title(cv, '第 28 秒，答案自己跑出來了', 70)
    else:
        crop = src.crop((0, 500, 1080, 1110))
        x, y, s = place(cv, crop, W // 2, 830, 1060, 760, border=4)
        ell(cv, (x + int(10 * s), y + int((1020 - 500) * s), x + int(420 * s), y + int((1090 - 500) * s)))
        if not stamp:
            title(cv, '28秒就洩題', 330, 96)
        small_label(cv, '論文版 Shorts 剪輯初版', (40, 420))
    if stamp:
        dim = Image.new('RGB', cv.size, (0, 0, 0)); cv = Image.blend(cv, dim, 0.45)
        st = Image.open(A_('印章_58of100.png')).convert('RGBA')
        st = fit(st, 700 if W > H else 800, 700 if W > H else 800)
        cv.paste(st, (W // 2 - st.width // 2, (H // 2 - st.height // 2) if W > H else 430), st)
        title(cv, '58／100：改完再發' if W > H else 'AI打我58分', 70 if W > H else 330, 62 if W > H else 96)
    return cv


def unzip_once():
    """unzip 畫面：只留第一次 write error，接上 ls 結果（只有 MEMORY.md）。"""
    im = mv_frame(16.5)
    top = im.crop((0, 95, 2716, 440)); bot = im.crop((0, 664, 2716, 716))
    out = Image.new('RGB', (2716, top.height + 50 + bot.height), (255, 255, 255))
    out.paste(top, (0, 0)); ImageDraw.Draw(out).text((40, top.height + 2), '⋯（中略）', font=font(30), fill=(120, 120, 120))
    out.paste(bot, (0, top.height + 50))
    return out


def unzip_scene(W, H, ttl):
    cv = bg(W, H); place(cv, unzip_once(), W // 2, 525, W - 120, 740)
    title(cv, ttl, 70); badge(cv); return cv


# ---------- v3：終端機只留 2–3 行重點、放大到字高 ≥ 45px ----------
def rows_img(img, rows, pad=14, gap=18):
    """把幾行終端機文字 (x0,y0,x1,y1) 疊成一張白底圖（左對齊），回傳圖和每行的框。"""
    crops = []
    for (x0, y0, x1, y1) in rows:
        c = img.crop((x0, y0, x1, y1))
        a = np.asarray(c.convert('L')) < 150
        cols = np.where(a.any(0))[0]
        if len(cols): c = c.crop((max(0, cols[0] - 6), 0, min(c.width, cols[-1] + 8), c.height))
        crops.append(c)
    W_ = max(c.width for c in crops) + 2 * pad
    H_ = sum(c.height for c in crops) + gap * (len(crops) - 1) + 2 * pad
    out = Image.new('RGB', (W_, H_), (255, 255, 255)); y = pad; boxes = []
    for c in crops:
        out.paste(c, (pad, y)); boxes.append((pad - 6, y - 5, pad + c.width + 6, y + c.height + 5)); y += c.height + gap
    return out, boxes


def term_frames(W, H, img, boxes, ttl, hl=(), rec=False, zoom=0.0, maxs=2.6, extra=None, cy=525):
    """回傳 f(t, dur) → PIL 畫格。zoom>0 時內容從 1.0 慢速推近到 1+zoom（標題不動）。"""
    base = bg(W, H)
    s0 = min((W - 70) / img.width, 740 / img.height, maxs) / (1 + zoom)
    cache = {}

    def f(t, dur):
        z = 1 + zoom * min(1.0, t / max(dur, 0.1))
        key = round(z, 3)
        if key not in cache:
            cache.clear()
            s = s0 * z
            im = img.resize((int(img.width * s), int(img.height * s)), Image.BICUBIC)
            cv = base.copy(); d = ImageDraw.Draw(cv)
            x, y = W // 2 - im.width // 2, cy - im.height // 2
            d.rounded_rectangle([x - 10, y - 10, x + im.width + 10, y + im.height + 10], 14, fill=WHITE)
            cv.paste(im, (x, y))
            for k in hl:
                b = boxes[k]
                d.rectangle([x + int(b[0] * s), y + int(b[1] * s), x + int(b[2] * s), y + int(b[3] * s)], outline=YEL, width=7)
            title(cv, ttl, 70)
            if rec: badge(cv)
            if extra: extra(cv)
            cache[key] = cv
        return cache[key]
    return f


def render_frames(fn, dur, out, W, H):
    n = max(1, int(round(dur * 30)))
    p = subprocess.Popen([FF, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-s', f'{W}x{H}', '-r', '30', '-i', '-', *enc_args(dur), out], stdin=subprocess.PIPE)
    for k in range(n):
        p.stdin.write(fn(k / 30, dur).convert('RGB').tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit('render_frames failed: ' + out)


def mv_raw(t):
    return frame('MV', t)   # 只裁不含 /Users/apple 的區段，所以用未模糊畫格


WE_ROW = (1570, 380, 2275, 410)          # a-xing/???????????.md:  write error (disk full?).


def unzip_rows():        # 0:22：unzip 指令＋write error
    return rows_img(mv_raw(16.5), [(600, 100, 1060, 130), WE_ROW])


def unzip_rows_ls():     # 5:23：write error → ls 只剩 MEMORY.md
    return rows_img(mv_raw(16.5), [WE_ROW, (0, 660, 840, 690), (0, 689, 300, 714)])


def ditto_rows():        # 5:30：ditto 指令＋ls 結果
    return rows_img(mv_raw(16.5), [(0, 716, 780, 746), (0, 744, 900, 774), (0, 775, 860, 801)])


def download_rows():     # 5:16：下載下來的 zip＋unzip 指令
    return rows_img(mv_raw(1.0), [(0, 72, 520, 102), (600, 100, 1060, 130)])


def b58_rows():          # 1:12：審核報告「爆紅潛力：58／100」那一行
    return rows_img(frame('B', 29.8), [(0, 127, 860, 159)])


def agent_rows():        # 2:55–3:14：設定檔（description 分三段顯示，不切斷）
    im = frame('A', 19.3)
    return rows_img(im, [(0, 128, 400, 158), (0, 156, 976, 186), (976, 156, 1800, 186), (1800, 156, 2716, 186),
                         (0, 184, 960, 214), (0, 216, 400, 244)], gap=14)


def memory_rows():       # 3:48：三個員工各自的記憶資料夾
    im = frame('A', 19.3)
    return rows_img(im, [(0, 800, 600, 830), (0, 828, 900, 856), (0, 885, 600, 914), (0, 912, 900, 940),
                         (0, 968, 600, 998), (0, 996, 900, 1024)], gap=10)


def yt_page():           # 3:41：論文版 YouTube 頁面，裁掉中間按讚／留言數按鈕欄
    im = frame('E', 15.0)
    L_ = im.crop((0, 0, 785, im.height)); R_ = im.crop((1250, 0, im.width, im.height))
    out = Image.new('RGB', (L_.width + 24 + R_.width, im.height), (255, 255, 255))
    out.paste(L_, (0, 0)); out.paste(R_, (L_.width + 24, 0))
    return out


def term_crop(key, t, box, W, H, ttl, hl=None, rec=False, pre=None):
    im = mv_frame(t) if key == 'MV' else frame(key, t)
    if pre: im = pre(im)
    crop = im.crop(box)
    cv = bg(W, H)
    x, y, s = place(cv, crop, W // 2, 525, W - 120, 740) if W > H else place(cv, crop, W // 2, 830, W - 60, 760)
    if hl:
        for b in hl:
            rbox(cv, (x + int((b[0] - box[0]) * s), y + int((b[1] - box[1]) * s),
                      x + int((b[2] - box[0]) * s), y + int((b[3] - box[1]) * s)), YEL, 6)
    title(cv, ttl, 70)
    if rec: badge(cv)
    return cv


def portrait_frame(key, t, W, H, ttl, draw=None, sub=None):
    im = frame(key, t)
    cv = bg(W, H)
    x, y, s = place(cv, im, W // 2, 530, 900, 770)
    if draw: draw(cv, x, y, s)
    title(cv, ttl, 60, 54)
    if sub: text(cv, sub, (W // 2, H - 40), 34, YEL, stroke=3)
    return cv


def sbs_still(pairs, W, H, ttl, mark=None, sub=None):
    cv = bg(W, H)
    n = len(pairs)
    for i, (key, t, lab) in enumerate(pairs):
        im = frame(key, t)
        cx = W // 2 + (i - (n - 1) / 2) * (W // n if W > H else 540)
        if W > H:
            x, y, s = place(cv, im, cx, 545, 560, 730)
            text(cv, lab, (int(cx), 175), 44, YEL, stroke=3)
        else:
            x, y, s = place(cv, im, cx, 830, 510, 760, border=4)
            text(cv, lab, (int(cx), 420 if sub else 400), 44, YEL, stroke=3)
        if mark: mark(cv, i, x, y, s)
    if sub and W < H:
        title(cv, ttl, 262, 80); text(cv, sub, (W // 2, 352), 44, WHITE, stroke=3)
    else:
        title(cv, ttl, 70 if W > H else 300, 58 if W > H else 90)
    return cv


def shorts_mask(cv, i, x, y, s):
    if i == 0:
        ov = Image.new('RGBA', cv.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        d.rectangle([x, y + int(1520 * s), x + int(1080 * s), y + int(1920 * s)], fill=(90, 90, 90, 170))
        cv.paste(Image.alpha_composite(cv.convert('RGBA'), ov).convert('RGB'))
        text(cv, 'Shorts 介面遮擋區（示意）', (x + int(540 * s), y + int(1700 * s)), 26, WHITE, stroke=2)


def site_box(cv, x, y, s):
    rbox(cv, (x + int(20 * s), y + int(555 * s), x + int(1060 * s), y + int(1050 * s)), RED, 6)
    text(cv, '審核報告：約占螢幕 27%', (x + int(540 * s), y + int(1120 * s)), 34, YEL, stroke=3)


def card_png(path, W, H, ttl=None, extra=None):
    cv = bg(W, H)
    im = Image.open(path).convert('RGBA')
    im = fit(im, W - 80, 760 if W > H else H - 300)
    cv.paste(im, (W // 2 - im.width // 2, (150 if ttl else 120) if W > H else (H - im.height) // 2), im)
    if ttl: title(cv, ttl, 70)
    if extra: extra(cv)
    return cv


def shorts_cards(ttl='3 個 AI 員工'):
    W, H = 1080, 1920
    cv = bg(W, H)
    im = Image.open(A_('角色卡_Shorts用_1080x1920.png')).convert('RGBA')
    im = im.crop((0, 260, 1080, 1420))
    im = fit(im, 1040, 800)
    cv.paste(im, (W // 2 - im.width // 2, 430), im)
    title(cv, ttl, 330, 90)
    return cv


def d_answer(W, H):
    im = frame('D', 40)
    crop = im.crop((60, 150, 1460, 1420))
    cv = bg(W, H)
    x, y, s = place(cv, crop, 620, 525, 1100, 760)
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle([1210, 300, 1880, 820], 24, fill=(20, 20, 20))
    for i, s_ in enumerate(['阿星記得：', '上一支是台積電論文 Shorts', '（12/5 上傳）', '', '第 1 題答案 B，', '12/12 已在留言公布']):
        text(cv, s_, (1545, 360 + i * 74), 42, YEL if i in (0, 4) else WHITE, stroke=0)
    title(cv, '搬到 Mac 後問阿星：上一支拍什麼？', 60, 50)
    small_label(cv, '阿星用英文回答，右側為中文重點', (40, 100))   # v3：移到左上角，避開字幕
    return cv


def end_card(W, H):
    cv = bg(W, H)
    im = frame('P', 0.4)
    place(cv, im, 520, 500, 600, 760)
    text(cv, '論文版 Shorts', (1300, 360), 70, YEL)
    text(cv, 'youtube.com/shorts/PHbNzRigySw', (1300, 470), 40, WHITE, stroke=2)
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle([1080, 600, 1520, 720], 30, fill=(220, 20, 20))
    text(cv, '訂閱', (1300, 660), 60, WHITE, stroke=0)
    return cv


# ---------- 影片片段 ----------
def enc_args(dur):
    return ['-t', f'{dur:.3f}', '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-an']


def render_still(img, dur, out):
    p = out + '.png'; img.save(p)
    run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-loop', '1', '-i', p, *enc_args(dur), out])


def render_clip(base, key, ss, avail, box, dur, out, crop=None):
    """base: PIL 背景（已畫好標題）；box=(cx,cy,mw,mh) 影片放置區。"""
    p = out + '_base.png'; base.save(p)
    cx, cy, mw, mh = box
    cf = f'crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]},' if crop else ''
    vf = (f'[1:v]trim=0:{avail:.3f},setpts=PTS-STARTPTS,{cf}scale={mw}:{mh}:force_original_aspect_ratio=decrease,'
          f'setsar=1,tpad=stop_mode=clone:stop_duration={dur + 1:.3f}[v];'
          f'[0:v][v]overlay=x={cx}-overlay_w/2:y={cy}-overlay_h/2:shortest=0[o]')
    run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-loop', '1', '-i', p, '-ss', str(ss), '-t', f'{avail:.3f}',
         '-i', SRC[key], '-filter_complex', vf, '-map', '[o]', *enc_args(dur), out])


def render_sbs(base, items, dur, out, W, H):
    """items: [(key, ss, avail, cx, cy, mw, mh)]"""
    p = out + '_base.png'; base.save(p)
    cmd = [FF, '-hide_banner', '-loglevel', 'error', '-y', '-loop', '1', '-i', p]
    fc = []; last = '0:v'
    for i, (key, ss, avail, cx, cy, mw, mh) in enumerate(items):
        cmd += ['-ss', str(ss), '-t', f'{avail:.3f}', '-i', SRC[key]]
        fc.append(f'[{i + 1}:v]trim=0:{avail:.3f},setpts=PTS-STARTPTS,scale={mw}:{mh}:force_original_aspect_ratio=decrease,'
                  f'setsar=1,tpad=stop_mode=clone:stop_duration={dur + 1:.3f}[v{i}]')
        fc.append(f'[{last}][v{i}]overlay=x={cx}-overlay_w/2:y={cy}-overlay_h/2[o{i}]')
        last = f'o{i}'
    run(cmd + ['-filter_complex', ';'.join(fc), '-map', f'[{last}]', *enc_args(dur), out])


# ---------- 場景表 ----------
def long_scene(i, dur, out):
    W, H = 1920, 1080
    B = lambda ttl, rec=False: (lambda cv: (title(cv, ttl, 70), badge(cv) if rec else None, cv)[-1])(bg(W, H))
    S = lambda img: render_still(img, dur, out)
    F = lambda img, boxes, ttl, **k: render_frames(term_frames(W, H, img, boxes, ttl, **k), dur, out, W, H)
    if i == 0: return S(cold_open(W, H))
    if i == 1: return S(cold_open(W, H, stamp=True))
    if i == 2: return S(card_png(A_('角色卡_三張並排_1920x1080.png'), W, H))
    if i == 3: return F(*unzip_rows(), '最後：換電腦，AI 員工差點失憶', hl=(1,), rec=True, zoom=0.07)
    if i == 4: return S(textcard(W, H, ['AI 宇航員 Josh'], '今天的第一手實測：一整套 AI 分工'))
    if i == 5: return S(card_png(A_('角色卡_三張並排_1920x1080.png'), W, H))
    if i == 6:
        def ex(cv):
            j = fit(Image.open(A_('球衣剪影_24與16並排.png')).convert('RGBA'), 700, 500)
            cv.paste(j, (1150, 330), j)
        cv = bg(W, H)
        c = fit(Image.open(A_('角色卡_審核員1246.png')).convert('RGBA'), 600, 860)
        cv.paste(c, (260, 170), c); ex(cv)
        title(cv, '1246 = Kobe 24 號 + Gasol 16 號', 70)
        return S(cv)
    if i == 7:
        # v3：只裁上方約 40%（提問＋步驟清單）放大
        cv = B('12/5：把初版交給審核員 1246', True)
        ImageDraw.Draw(cv).rounded_rectangle([70, 150, 1850, 905], 24, fill=WHITE)
        p = out + '_base.png'; cv.save(p)
        fc = ('[1:v]trim=0:3.1,setpts=PTS-STARTPTS,split[a][b];'
              '[a]crop=1115:72:430:94,scale=1728:-2[q];[b]crop=910:340:90:255,scale=1547:-2,'
              f'tpad=stop_mode=clone:stop_duration={dur + 1:.3f}[pp];'
              f'[q]tpad=stop_mode=clone:stop_duration={dur + 1:.3f}[qq];'
              '[0:v][qq]overlay=x=96:y=175[o1];[o1][pp]overlay=x=186:y=320[o]')
        return run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-loop', '1', '-i', p, '-ss', '8.9', '-t', '3.1',
                    '-i', SRC['C'], '-filter_complex', fc, '-map', '[o]', *enc_args(dur), out])
    if i == 8:
        return F(*b58_rows(), '審核報告原文：58／100 → 改完再發', hl=(0,), zoom=0.05, cy=500)
    if i == 9:
        def ex(cv):
            d = ImageDraw.Draw(cv); d.rounded_rectangle([560, 680, 1360, 840], 30, fill=(200, 30, 30))
            text(cv, '預估 ≠ 成效', (960, 760), 80, WHITE, stroke=0)
        return F(*b58_rows(), '先說清楚', hl=(0,), extra=ex, cy=420)
    if i == 10: return S(textcard(W, H, ['必改 1', '洩題'], color=WHITE, size=110))
    if i == 11:
        cv = B('27.63–29.51 秒：答案 B 直接秀出來')
        return render_clip(cv, 'I', 27.63, 1.88, (W // 2, 530, 1100, 770), dur, out)
    if i == 12:
        cv = B('結尾卻問：你猜答案是什麼？')
        return render_clip(cv, 'I', 47.0, 5.6, (W // 2, 530, 1100, 770), dur, out)
    if i == 13:
        return S(quotecard(W, H, '必改 1 的改法', ['遮掉 B 選項的綠框：', '成品座標約 x=30–1050、y=695–805'],
                           '審核員 1246 的報告原文', size=52))
    if i == 14:
        cv = B('改完：答案遮掉了'); text(cv, '初版', (660, 175), 44, YEL, stroke=3); text(cv, '二版', (1260, 175), 44, YEL, stroke=3)
        return render_sbs(cv, [('I', 27.63, 1.88, 660, 545, 560, 730), ('II', 27.63, 1.88, 1260, 545, 560, 730)], dur, out, W, H)
    if i == 15: return S(textcard(W, H, ['必改 2', '第一格是英文'], size=110))
    if i == 16:
        cv = B('0–1.5 秒：英文 Sources 側欄')
        return render_clip(cv, 'I', 0, 1.5, (W // 2, 530, 1100, 770), dur, out)
    if i == 17:
        cv = B('改成先秀成果：四個畫面快閃'); text(cv, '初版', (660, 175), 44, YEL, stroke=3); text(cv, '三版', (1260, 175), 44, YEL, stroke=3)
        return render_sbs(cv, [('I', 0, 3.1, 660, 545, 560, 730), ('III', 0, 3.1, 1260, 545, 560, 730)], dur, out, W, H)
    if i == 18: return S(textcard(W, H, ['必改 3', '網站太小、字幕被擋'], size=110))
    if i == 19: return S(portrait_frame('I', 2.0, W, H, '初版：網站只占螢幕 27%', draw=site_box))
    if i == 20: return S(portrait_frame('I', 28.6, W, H, '字幕放太低，會被 Shorts 介面蓋住', draw=lambda cv, x, y, s: shorts_mask(cv, 0, x, y, s)))
    if i == 21: return S(sbs_still([('I', 2.0, '初版'), ('III', 2.0, '三版')], W, H, '字幕往上移，網站也放大了一些'))
    if i == 22: return S(sbs_still([('III', 2.0, '三版（有紅色操作標籤）'), ('P', 2.0, '成品')], W, H, 'Chrome 紅色操作標籤也清掉'))
    if i == 23: return S(card_png(A_('角色卡_阿星.png'), W, H, '那阿星呢？'))
    if i == 24: return S(table_card(W, H, None, '阿星的稿子：每一句對過原文才打勾'))
    if i == 25: return S(table_card(W, H, 6, '沒核對的數字：不要用'))
    if i == 26: return S(portrait_frame('P', 0.4, W, H, '這是我自己的碩論，90 多頁'))
    if i == 27:
        cv = B('阿星剪的初版：字幕和口播誤差不到 0.3 秒')
        return render_clip(cv, 'I', 0, 9.5, (W // 2, 530, 1100, 770), dur, out)
    if i == 28: return F(*agent_rows(), 'Claude Code｜我用的是 Claude Pro 方案', zoom=0.04)
    if i == 29: return F(*agent_rows(), '每個員工 = 一個設定檔', hl=(0, 4))
    if i == 30: return F(*agent_rows(), '重點：memory: user', hl=(5,))
    if i == 31: return S(flow_card(W, H))
    if i == 32: return S(textcard(W, H, ['標題也被改了'], size=100))
    if i == 33:
        cv = textcard(W, H, ['原本：', 'Gemini Notebook（原 NotebookLM）', '一句話把台積電論文變網站'], size=64)
        return S(cv)
    if i == 34:
        return S(quotecard(W, H, '審核員 1246：', ['工具名太長，重點排在後面，', '觀眾只看到 1–2 行標題，', '所以成果要排在前面。'], '審核報告原文（節錄）', size=56))
    if i == 35:
        cv = bg(W, H); place(cv, yt_page(), W // 2, 530, 1760, 760)
        title(cv, '改成：90 多頁台積電論文，Gemini Notebook 一句話變互動網站', 70, 44)
        return S(cv)
    if i == 36: return F(*memory_rows(), '三個員工，各有自己的記憶', hl=(1, 3, 5))
    if i == 37: return S(textcard(W, H, ['「英文第一格」抓過兩次'], '鍋貼企劃（未拍攝）／論文版剪輯初版', size=80))
    if i == 38:
        return S(quotecard(W, H, '## 審核時反覆出現的錯誤（尚未經數據驗證，是審核觀察）',
                           ['- 英文介面當第一格：…審 Shorts 時第一個就檢查 0–1 秒畫面。'], '審核員 1246 的記憶：爆紅規律.md', size=42))
    if i == 39:
        return S(quotecard(W, H, '## 素材禁忌',
                           ['- 要用中文的成果畫面，不要用英文介面。', '- 有測驗互動的影片，封面不能露出答案。'], 'Duyen 的記憶：縮圖風格.md', size=46))
    if i == 40: return S(textcard(W, H, ['第三次會不會再犯？'], '待驗證', size=96))
    if i == 41: return S(textcard(W, H, ['我刻意沒交給 AI 的事'], '核對原文｜說法｜交接｜上傳發布', size=90))
    if i == 42: return S(table_card(W, H, None, '第一：每個數字都有對過原文'))
    if i == 43: return S(table_card(W, H, 5, '第二：說法，影片不說「免費」'))
    if i == 44:
        cv = bg(W, H); place(cv, frame('C', 9.0).crop((0, 40, 1680, 700)), W // 2, 530, 1700, 760)
        title(cv, '第三：交接，每一關我都會看一眼', 70); badge(cv); return S(cv)
    if i == 45:
        return S(quotecard(W, H, '第四：上傳和發布，我自己按', ['上傳、設定封面、發布都由你本人操作。', 'Duyen 沒有登入任何帳號，也沒有上傳任何東西。'],
                           'Duyen 的上傳步驟檢查表', size=48))
    if i == 46: return S(textcard(W, H, ['成效：尚無數據'], '論文版已上架，數據出來再說', size=100))
    if i == 47:
        cv = B('AI 已經會自己操作螢幕（Claude in Chrome）')
        return render_clip(cv, 'III', 1.0, 2.5, (W // 2, 530, 1100, 770), dur, out)
    if i == 48: return S(textcard(W, H, ['真正要學的，不是點哪裡'], size=90))
    if i == 49: return S(card_png(A_('金句卡_1920x1080.png'), W, H))
    if i == 50:
        def ex(cv):
            d = ImageDraw.Draw(cv); d.rounded_rectangle([1560, 820, 1860, 1040], 30, fill=(230, 120, 20))
            text(cv, '？你呢', (1710, 930), 64, WHITE, stroke=0)
        return S(card_png(A_('角色卡_三張並排_1920x1080.png'), W, H, '換你說：AI 打我 58 分，準嗎？', ex))
    if i == 51: return S(textcard(W, H, ['彩蛋', 'AI 員工搬家'], '從 Windows 搬到 MacBook Air', size=110))
    if i == 52: return F(*download_rows(), '從 GitHub 下載到 MacBook Air，再解壓縮', rec=True, zoom=0.05)
    if i == 53: return F(*unzip_rows_ls(), 'unzip：中文檔名變亂碼，檔案解不出來', hl=(0, 2), rec=True, zoom=0.05)
    if i == 54: return F(*ditto_rows(), '改用 ditto：中文檔名正常', hl=(2,), rec=True)
    if i == 55: return S(d_answer(W, H))
    if i == 56: return S(textcard(W, H, ['記憶也要搬家後檢查'], '工作資料夾的 Windows 路徑 → 補上 Mac 路徑', size=90))
    if i == 57:
        im = frame('F', 7.5); cv = bg(W, H); place(cv, im.crop((0, 40, im.width, im.height)), W // 2, 530, 1760, 760)
        title(cv, '範本 repo：claude-youtube-agents（Public）', 70, 54); return S(cv)
    if i == 58: return S(end_card(W, H))
    raise ValueError(i)


# ---------- Shorts v3（審核報告第 6 節重剪，約 33 秒、可循環） ----------
Q_FULL = (0, 450, 1080, 1150)      # 測驗全貌（初版 29.3 秒畫格座標）
Q_ZOOM = (20, 690, 470, 1090)      # B 選項綠框＋「回答不正確（正確答案為 B）」紅條
Q_RED = (52, 1018, 380, 1088)      # 紅圈範圍


def quiz_frame(t, dur=None, push=1.5, title_s='28秒就洩題', dim=False):
    """0–push 秒從測驗全貌快速推近到紅圈，之後慢速再推近一點。"""
    W, H = 1080, 1920
    src = I29()
    if t < push:
        u = t / push; u = u * u * (3 - 2 * u)
        box = [Q_FULL[k] + (Q_ZOOM[k] - Q_FULL[k]) * u for k in range(4)]
    else:
        u = 0 if not dur else min(1, (t - push) / max(0.1, dur - push)) * 0.06
        cx, cy = (Q_ZOOM[0] + Q_ZOOM[2]) / 2, (Q_ZOOM[1] + Q_ZOOM[3]) / 2
        hw, hh = (Q_ZOOM[2] - Q_ZOOM[0]) / 2 / (1 + u), (Q_ZOOM[3] - Q_ZOOM[1]) / 2 / (1 + u)
        box = [cx - hw, cy - hh, cx + hw, cy + hh]
    bw, bh = box[2] - box[0], box[3] - box[1]
    s = min(1060 / bw, 840 / bh)
    crop = src.crop(tuple(int(v) for v in box)).resize((int(bw * s), int(bh * s)), Image.BICUBIC)
    cv = bg(W, H); x = W // 2 - crop.width // 2; y = 830 - crop.height // 2
    ImageDraw.Draw(cv).rectangle([x - 4, y - 4, x + crop.width + 4, y + crop.height + 4], fill=WHITE)
    cv.paste(crop, (x, y))
    ell(cv, (x + int((Q_RED[0] - box[0]) * s), y + int((Q_RED[1] - box[1]) * s),
             x + int((Q_RED[2] - box[0]) * s), y + int((Q_RED[3] - box[1]) * s)), RED, 12)
    if dim:
        cv = Image.blend(cv, Image.new('RGB', cv.size, (0, 0, 0)), 0.5)
    else:
        title(cv, title_s, 330, 96)
        small_label(cv, '論文版 Shorts 剪輯初版', (40, 1290))
    return cv


def role_panel(w=1000, h=300):
    """三個員工＋職稱（企劃／審核／縮圖）。"""
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cols = [(37, 99, 235), (220, 38, 38), (5, 150, 105)]
    names = ['阿星', '審核員\n1246', 'Duyen']; roles = ['企劃', '審核', '縮圖']
    cw = (w - 40) // 3
    for k in range(3):
        x0 = k * (cw + 20)
        d.rounded_rectangle([x0, 0, x0 + cw, h], 26, fill=cols[k] + (255,))
        d.multiline_text((x0 + cw // 2, h * 0.36), names[k], font=font(58 if k != 1 else 50), fill=WHITE, anchor='mm', align='center', spacing=4)
        d.text((x0 + cw // 2, h * 0.80), roles[k], font=font(64), fill=YEL, anchor='mm')
    return im


def stamp_frame(ttl='AI打我58分', size=760):
    W, H = 1080, 1920
    cv = quiz_frame(99, None, dim=True)
    st = fit(Image.open(A_('印章_58of100.png')).convert('RGBA'), size, size)
    cv.paste(st, (W // 2 - st.width // 2, 450), st)
    title(cv, ttl, 330, 96)
    return cv


def shorts_scene(i, dur, out):
    W, H = 1080, 1920
    S = lambda img: render_still(img, dur, out)
    if i == 59:
        return render_frames(lambda t, d: quiz_frame(t, d), dur, out, W, H)
    if i == 60:
        base = stamp_frame(); panel = role_panel()
        T0 = 2.42   # 「AI 員工」在這句的位置（辨識字時間 11.64 − 句首 9.16）

        def f(t, d):
            if not (T0 <= t < T0 + 1.0): return base
            u = min(1, (t - T0) / 0.18); v = min(1, (T0 + 1.0 - t) / 0.15)
            y = int(1960 - (1960 - 1000) * min(u, 1) + (1 - v) * 960)
            cv = base.copy(); cv.paste(panel, (40, y), panel); return cv
        return render_frames(f, dur, out, W, H)
    if i == 61:
        cv = bg(W, H); pn = role_panel(1000, 420)
        cv.paste(pn, (40, 620), pn)
        title(cv, '3 個 AI 員工', 330, 96)
        text(cv, '我用 Claude Code 請的', (W // 2, 460), 46, WHITE, stroke=3)
        return S(cv)
    if i == 62:
        return S(sbs_still([('I', 0.7, '初版 0–1.5 秒'), ('P', 0.4, '成品')], W, H, '第二個錯：英文第一格', sub='（第一個錯＝洩題）'))
    if i == 63:
        return S(sbs_still([('I', 28.6, '初版'), ('P', 20, '成品')], W, H, '第三個錯：字幕被擋', mark=shorts_mask, sub='（第一個錯＝洩題）'))
    if i == 64:
        cv = bg(W, H)
        d = ImageDraw.Draw(cv); d.rounded_rectangle([40, 580, 1040, 1200], 24, fill=(250, 250, 248))
        lines = ['## 審核時反覆出現的錯誤', '（尚未經數據驗證，', '　是審核觀察）', '', '- 英文介面當第一格：', '  審 Shorts 時第一個', '  就檢查 0–1 秒畫面。']
        for k, s_ in enumerate(lines):
            d.text((80, 620 + k * 78), s_, font=font(50), fill=(30, 30, 30))
        small_label(cv, '審核員 1246 的記憶：爆紅規律.md', (40, 515))
        title(cv, '它會記仇', 320, 96)
        text(cv, '同一個錯犯兩次', (W // 2, 430), 52, YEL, stroke=3)
        return S(cv)
    if i == 65:
        # 結尾停在「AI 給我打 58 分，你覺得準嗎？」，最後 0.3 秒切回開頭第一格（循環）
        a = out + '_a.mp4'; b = out + '_b.mp4'
        cv = stamp_frame('AI 給我打 58 分', 600)
        text(cv, '你覺得準嗎？', (W // 2, 1150), 110, YEL, stroke=7)
        render_still(cv, max(0.5, dur - 0.3), a); render_still(quiz_frame(0), 0.3, b)
        lst = out + '.txt'; open(lst, 'w').write(f"file '{a}'\nfile '{b}'\n")
        run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out])
        return
    raise ValueError(i)


# ---------- 音訊 ----------
SR = 48000


def norm_audio(key):
    p = os.path.join(TMP, f'{key}_norm.raw')
    if not os.path.exists(p):
        run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-i', SRC[key], '-af', 'highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11',
             '-ac', '1', '-ar', str(SR), '-f', 's16le', p])
    return np.fromfile(p, dtype=np.int16)


GAP = 0.28


def measure_I(src):
    r = subprocess.run([FF, '-hide_banner', *src, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
    return float(m['input_i']), float(m['input_tp'])


def loudnorm_2pass(araw, out_wav, I=-14.0, TP=-1.5):
    """v3：整體響度 -14 LUFS。
    loudnorm 的 linear 模式在峰值不夠時會退回動態模式，實測只到 -15.4，
    所以改成「輕度壓縮＋增益＋限幅器（約 -2 dBFS）」，量完再微調，最多 6 次。"""
    src = ['-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', araw]
    i0, tp0 = measure_I(src)
    g = I - i0
    for it in range(6):
        # 先用輕度壓縮器（-20 dBFS 以上 3:1）收峰值，再加增益、最後限幅，避免全靠限幅器硬壓
        run([FF, '-hide_banner', '-loglevel', 'error', '-y', *src, '-af',
             f'acompressor=threshold=0.1:ratio=3:attack=8:release=150,volume={g:.2f}dB,'
             'alimiter=limit=0.79:attack=3:release=60:level=false', '-ar', str(SR), '-ac', '1', out_wav])
        i1, tp1 = measure_I(['-i', out_wav])
        print(f'loudness pass {it}: gain {g:+.2f} dB → {i1:.2f} LUFS, true peak {tp1:.2f} dBTP')
        if abs(i1 - I) <= 0.2: break
        g += (I - i1) * 1.6
    return out_wav


def build(kind):
    L = json.load(open(os.path.join(HERE, '口播稿_逐句.json'), encoding='utf-8'))
    AL = json.load(open(os.path.join(HERE, '口播對齊_v3.json'), encoding='utf-8'))
    idx = list(range(0, 59)) if kind == 'long' else list(range(59, 66))
    al = {a['line']: a for a in AL if a['type'] == 'line'}
    audio = {1: norm_audio('V1'), 2: norm_audio('V2')}
    pieces = []; segs = []; t = 0.0; subs = []
    for i in idx:
        a = al[i]
        st = max(0, a['start'] - 0.06); en = a['end'] + 0.15
        fade = int(0.01 * SR)
        parts = []; cur = st
        for c0, c1 in a.get('cuts', []) + [[en, en]]:
            seg = audio[a['file']][int(cur * SR):int(c0 * SR)].astype(np.float32)
            if len(seg) > 2 * fade:
                seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
                parts.append(seg); parts.append(np.zeros(int(0.12 * SR), np.float32))
            cur = c1
        x = np.concatenate(parts[:-1])
        lead = 0.35 if (kind == 'long' and i == 0) else 0.0
        if lead: pieces.append(np.zeros(int(lead * SR), np.float32))
        pieces.append(x); pieces.append(np.zeros(int(GAP * SR), np.float32))
        dur = lead + len(x) / SR + GAP
        subs.append((t + lead, t + lead + len(x) / SR, a.get('text', L[i]['text'])))
        out = os.path.join(TMP, f'{kind}_{i:02d}.mp4')
        print(kind, i, f'{dur:.2f}s', L[i]['text'][:20])
        (long_scene if kind == 'long' else shorts_scene)(i, dur, out)
        segs.append(out); t += dur
    if kind == 'long':  # 結尾畫面延長 10 秒給結束畫面元素
        x = np.zeros(int(10 * SR), np.float32); pieces.append(x)
        out = os.path.join(TMP, 'long_99.mp4'); render_still(end_card(1920, 1080), 10, out); segs.append(out); t += 10
    pcm = np.clip(np.concatenate(pieces), -32768, 32767).astype(np.int16)
    araw = os.path.join(TMP, f'{kind}_audio.raw'); pcm.tofile(araw)
    lst = os.path.join(TMP, f'{kind}_list.txt')
    open(lst, 'w').write(''.join(f"file '{s}'\n" for s in segs))
    silent = os.path.join(TMP, f'{kind}_silent.mp4')
    run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', silent])
    W, H = (1920, 1080) if kind == 'long' else (1080, 1920)
    srt = os.path.join(HERE, '字幕_長片_v3.srt' if kind == 'long' else '字幕_Shorts1_v3.srt')
    ass = os.path.join(TMP, f'{kind}.ass')
    write_subs(subs, srt, ass, W, H, kind)
    final = os.path.join(HERE, '長片_v3_3個AI員工做影片.mp4' if kind == 'long' else 'Shorts1_v3_AI審核員打我58分.mp4')
    awav = loudnorm_2pass(araw, os.path.join(TMP, f'{kind}_audio_-14LUFS.wav'))
    run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-i', silent, '-i', awav,
         '-vf', f"subtitles={ass}:fontsdir=/System/Library/Fonts",
         '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
         '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-shortest', '-movflags', '+faststart', final])
    print('done', final, f'{t:.2f}s')


def _toks(s):
    return re.findall(r'[A-Za-z0-9.%+\-/:=_]+|\s+|.', s)


def _w(t):
    return sum(0.55 if ord(c) < 128 else 1.0 for c in t)


def wrap(s, n):
    """依顯示寬度換行：每行不超過 n，不切斷英文字，盡量在標點後斷、各行長度平均。"""
    import math
    s = re.sub(r'\s+', ' ', s.replace('🔔', '').replace('**', '')).strip()
    toks = _toks(s); T = len(toks)
    if _w(s) <= n: return [s]
    k0 = math.ceil(_w(s) / n)
    best = None
    for k in (k0, k0 + 1):
        ideal = _w(s) / k
        INF = 1e9; dp = [[INF] * (T + 1) for _ in range(k + 1)]; bp = {}
        dp[0][0] = 0
        for j in range(1, k + 1):
            for e in range(1, T + 1):
                if e < T and toks[e] in '，。？！：；、」）': continue      # 標點不放行首
                for st in range(e - 1, -1, -1):
                    line = ''.join(toks[st:e]).strip(); w = _w(line)
                    if w > n + 0.5: break
                    if dp[j - 1][st] >= INF: continue
                    pen = (w - ideal) ** 2
                    if e < T and not line.endswith(tuple('，。？！：；、」')): pen += 80   # 不在標點斷
                    if e < T and re.match(r'[A-Za-z0-9]', toks[e - 1][-1:]) and re.match(r'[A-Za-z0-9]', toks[e][:1]): pen += 1e6
                    v = dp[j - 1][st] + pen
                    if v < dp[j][e]: dp[j][e] = v; bp[(j, e)] = st
        if dp[k][T] < INF and (best is None or dp[k][T] + (k - k0) * 10 < best[0]):
            out = []; e = T
            for j in range(k, 0, -1):
                st = bp[(j, e)]; out.append(''.join(toks[st:e]).strip()); e = st
            best = (dp[k][T] + (k - k0) * 10, out[::-1])
    return best[1] if best else [s]


def chunk_subs(subs, n, maxl=2):
    """太長的句子拆成多個字幕事件（每個最多 maxl 行），時間依字數比例分配。"""
    out = []
    for a, b, s in subs:
        ls = wrap(s, n)
        groups = [ls[i:i + maxl] for i in range(0, len(ls), maxl)]
        tot = sum(_w(''.join(g)) for g in groups); t = a
        for g in groups:
            d = (b - a) * _w(''.join(g)) / tot
            out.append((t, t + d, g)); t += d
    return out


def ts(x, srt=True):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f'{h:02d}:{m:02d}:{s:06.3f}'.replace('.', ',') if srt else f'{h}:{m:02d}:{s:05.2f}'


def write_subs(subs, srt, ass, W, H, kind):
    n = 26 if kind == 'long' else 14.5
    ch = chunk_subs(subs, n)
    with open(srt, 'w', encoding='utf-8') as f:
        for k, (a, b, g) in enumerate(ch, 1):
            f.write(f'{k}\n{ts(a)} --> {ts(b)}\n' + '\n'.join(g) + '\n\n')
    fs = 54 if kind == 'long' else 66
    mv = 36 if kind == 'long' else 470   # Shorts：字幕底邊 y=1450
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: D,Heiti TC,{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,4,1,2,40,40,{mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(ass, 'w', encoding='utf-8') as f:
        f.write(head)
        for a, b, g in ch:
            body = '\\N'.join(g)
            f.write('Dialogue: 0,' + ts(a, False) + ',' + ts(b, False) + ',D,,0,0,0,,' + body + '\n')


if __name__ == '__main__':
    kinds = sys.argv[1:] or ['long', 'shorts']
    for k in kinds: build(k)
