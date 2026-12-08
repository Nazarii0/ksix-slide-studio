"""Шаблон «Червона студія»: червоний фон із сіткою-підлогою, персонаж у кепці з лого,
біла картка зі слайдом, стрілки >>> під карткою, лічильник 1/N, фінал веде на закріплене відео."""
import math, random, os
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
RED = (232, 30, 40); YEL = (250, 215, 30)
HOR = 760
CX0, CX1 = 80, 1000
CHX, CHY = 300, 230


def blank():
    return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def vgrad(top, bot):
    im = Image.new('RGBA', (W, H)); g = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        g.line((0, y, W, y), fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)) + (255,))
    return im


def character(logo, mouth=1):
    skin, hair, hoodie = (235, 190, 155), (30, 22, 18), (28, 28, 32)
    S = 2; Wc, Hc = 600, 640
    im = Image.new('RGBA', (Wc * S, Hc * S), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    def P(*a): return [v * S for v in a]
    dark = lambda c, k=0.75: tuple(int(v * k) for v in c[:3])
    g.rounded_rectangle(P(40, 420, 560, 760), 160 * S, fill=hoodie)
    g.ellipse(P(170, 380, 430, 480), fill=dark(hoodie, 0.8))
    g.rectangle(P(262, 330, 338, 430), fill=dark(skin, 0.88))
    g.ellipse(P(225, 395, 375, 445), fill=dark(skin, 0.88))
    g.line(P(265, 450, 258, 540), fill=(235, 235, 235), width=7 * S); g.line(P(335, 450, 342, 540), fill=(235, 235, 235), width=7 * S)
    g.ellipse(P(250, 535, 266, 551), fill=(235, 235, 235)); g.ellipse(P(334, 535, 350, 551), fill=(235, 235, 235))
    g.ellipse(P(128, 215, 180, 295), fill=skin); g.ellipse(P(420, 215, 472, 295), fill=skin)
    g.ellipse(P(148, 70, 452, 400), fill=skin)
    g.chord(P(138, 48, 462, 330), 170, 370, fill=hair)
    g.polygon(P(150, 190, 250, 120, 420, 110, 460, 200, 455, 140, 380, 60, 240, 55, 160, 110), fill=hair)
    for ex in (235, 365):
        g.ellipse(P(ex - 30, 215, ex + 30, 280), fill='white')
        g.ellipse(P(ex - 15, 232, ex + 15, 272), fill=(30, 30, 40))
        g.ellipse(P(ex - 6, 238, ex + 4, 250), fill='white')
    g.line(P(200, 190, 262, 178), fill=dark(hair, 0.8), width=12 * S); g.line(P(338, 178, 400, 190), fill=dark(hair, 0.8), width=12 * S)
    blush = Image.new('RGBA', im.size, (0, 0, 0, 0)); bg_ = ImageDraw.Draw(blush)
    bg_.ellipse(P(178, 290, 238, 325), fill=(255, 120, 120, 110)); bg_.ellipse(P(362, 290, 422, 325), fill=(255, 120, 120, 110))
    im.alpha_composite(blush.filter(ImageFilter.GaussianBlur(6 * S)))
    if mouth == 0:
        g.arc(P(255, 300, 345, 362), 20, 160, fill=(120, 20, 35), width=9 * S)
    else:
        hgt = {1: 22, 2: 40, 3: 58}[mouth]; wd = {1: 44, 2: 52, 3: 56}[mouth]
        g.rounded_rectangle(P(300 - wd, 322, 300 + wd, 322 + hgt), int(min(hgt, wd) * 0.9) * S, fill=(120, 20, 35))
        g.rectangle(P(300 - wd + 12, 322, 300 + wd - 12, 330), fill='white')
        if hgt > 30:
            g.chord(P(300 - 26, 322 + hgt - 22, 300 + 26, 322 + hgt + 12), 180, 360, fill=(235, 95, 110))
    # кепка з лого
    g.chord(P(145, 30, 455, 260), 180, 360, fill=RED)
    g.rounded_rectangle(P(140, 135, 470, 170), 16 * S, fill=(170, 15, 25))
    g.polygon(P(300, 150, 520, 150, 500, 185, 300, 175), fill=(150, 10, 20))
    g.ellipse(P(246, 44, 354, 152), fill=(255, 255, 255)); g.ellipse(P(251, 49, 349, 147), fill=(150, 10, 20))
    for a in range(0, 360, 15):
        ar = math.radians(a); x1 = 300 + 50 * math.cos(ar); y1 = 98 + 50 * math.sin(ar)
        g.ellipse(P(x1 - 2, y1 - 2, x1 + 2, y1 + 2), fill=(255, 255, 255))
    im.alpha_composite(logo.resize((92 * S, 92 * S), Image.LANCZOS), (254 * S, 52 * S))
    # нашивка-лого на худі
    im.alpha_composite(logo.resize((105 * S, 105 * S), Image.LANCZOS), (355 * S, 455 * S))
    return im.resize((Wc, Hc), Image.LANCZOS)


# Варіанти: той самий сценарій, але інший колір, розміщення, перехід, темп і музика,
# щоб TikTok бачив різні відео. Варіант 0 = оригінальна «Червона студія».
VARIANTS = [
    dict(name='Червоний', acc=(232, 30, 40), top=(60, 4, 10), bot=(22, 2, 6), glow=(230, 40, 50), line=(255, 60, 70), hz=(255, 90, 90), hzl=(255, 140, 140), fl=(14, 1, 4),
         chx=300, dy=0, tr='swipe', tempo=1.0, bpm=100, key=1.0, seed=7, pill=18, floor=0.5),
    dict(name='Синій', acc=(30, 110, 245), top=(6, 16, 64), bot=(2, 5, 24), glow=(40, 100, 235), line=(70, 140, 255), hz=(90, 150, 255), hzl=(160, 200, 255), fl=(1, 3, 16),
         chx=560, dy=50, tr='zoom', tempo=0.92, bpm=112, key=1.122, seed=11, pill=8, floor=0.8),
    dict(name='Фіолетовий', acc=(150, 50, 235), top=(42, 6, 66), bot=(14, 2, 26), glow=(150, 60, 235), line=(180, 100, 255), hz=(190, 120, 255), hzl=(220, 180, 255), fl=(8, 1, 16),
         chx=40, dy=-30, tr='up', tempo=1.08, bpm=92, key=0.891, seed=23, pill=30, floor=0.35),
    dict(name='Бірюзовий', acc=(0, 165, 155), top=(2, 44, 48), bot=(1, 14, 18), glow=(0, 170, 165), line=(40, 220, 210), hz=(80, 230, 220), hzl=(160, 250, 240), fl=(0, 8, 10),
         chx=300, dy=60, tr='zoom', tempo=0.96, bpm=104, key=1.335, seed=31, pill=12, floor=0.65),
    dict(name='Помаранчевий', acc=(240, 105, 15), top=(66, 26, 4), bot=(24, 8, 2), glow=(240, 110, 30), line=(255, 140, 60), hz=(255, 160, 90), hzl=(255, 200, 150), fl=(14, 5, 1),
         chx=560, dy=-20, tr='up', tempo=1.04, bpm=96, key=0.944, seed=41, pill=24, floor=0.45),
]


def V(opts):
    return VARIANTS[int(opts.get('variant', 0) or 0) % len(VARIANTS)]


_CACHE = {}


def _heavy(ctx, v):
    k = v['name']
    if k not in _CACHE:
        _CACHE[k] = Studio.build_heavy(ctx, v)
    return _CACHE[k]


class Studio:
    """Готує все важке один раз, далі швидко малює кадри."""

    def __init__(self, ctx, slides, opts):
        self.ctx, self.slides, self.o = ctx, slides, opts
        self.N = len(slides)
        self.F = lambda s: ctx.font('Inter-Black.otf', s)
        self.v = v = V(opts); self.acc = v['acc']; self.dy = v['dy']
        hv = _heavy(ctx, v)
        self.logo, self.bg = hv['logo'], hv['bg']
        self.stars_ = hv['stars']
        self.char = hv['char'] if opts.get('character', True) else None
        self.top = self.top_layer()
        self._cards = {}

    @staticmethod
    def build_heavy(ctx, v):
        raw = Image.open(ctx.asset('logo.png')).convert('RGBA')
        logo = Studio.ring_logo(raw, 240)
        bg = vgrad(v['top'], v['bot'])
        gx = {300: 0, 560: 160, 40: -160}.get(v['chx'], 0)
        gl = blank(); ImageDraw.Draw(gl).ellipse((160 + gx, 150, 920 + gx, 1300), fill=v['glow'] + (170,)); bg.alpha_composite(gl.filter(ImageFilter.GaussianBlur(160)))
        hz = blank(); ImageDraw.Draw(hz).rectangle((0, HOR - 40, W, HOR + 40), fill=v['hz'] + (90,)); bg.alpha_composite(hz.filter(ImageFilter.GaussianBlur(30)))
        fl = blank(); ImageDraw.Draw(fl).rectangle((0, HOR, W, H), fill=v['fl'] + (200,)); bg.alpha_composite(fl)
        r = random.Random(v['seed'])
        stars = [(r.randint(0, W), r.randint(0, 760), r.choice([2, 2, 3, 4]), r.uniform(0, 6.28)) for _ in range(110)]
        char = [character(logo, m).resize((480, 512), Image.LANCZOS) for m in (0, 1, 2, 3)]
        return {'logo': logo, 'bg': bg, 'stars': stars, 'char': char}

    @staticmethod
    def ring_logo(raw, d):
        S = 3; im = raw.resize((d * S, d * S), Image.LANCZOS)
        m = Image.new('L', im.size, 0); ImageDraw.Draw(m).ellipse((0, 0, d * S - 1, d * S - 1), fill=255)
        o = Image.new('RGBA', im.size, (0, 0, 0, 0)); o.paste(im, (0, 0), m)
        ImageDraw.Draw(o).ellipse((2, 2, d * S - 3, d * S - 3), outline=RED, width=int(d * S * 0.035))
        return o.resize((d, d), Image.LANCZOS)

    def top_layer(self):
        l = blank(); l.alpha_composite(self.logo.resize((124, 124), Image.LANCZOS), (38, 68))
        t = (self.o.get('series_title') or '').strip()
        if t:
            g = ImageDraw.Draw(l); fs = 54
            while fs > 30 and g.textlength(t, font=self.F(fs)) > W - 185 - 40:
                fs -= 2
            g.text((185, 130), t, font=self.F(fs), fill=(255, 255, 255), anchor='lm')
        return l

    def floor(self, c, t):
        l = blank(); g = ImageDraw.Draw(l); vx = 540
        for i in range(-40, 41):
            g.line((vx + i * 9, HOR, vx + i * 140, H), fill=self.v['line'] + (120,), width=2)
        ph = (t * self.v['floor']) % 1
        for k in range(26):
            z = k + ph; y = HOR + (H - HOR) * ((1.16 ** z - 1) / (1.16 ** 25 - 1))
            g.line((0, y, W, y), fill=self.v['line'] + (int(50 + 110 * (y - HOR) / (H - HOR)),), width=2)
        g.line((0, HOR, W, HOR), fill=self.v['hzl'] + (200,), width=3)
        c.alpha_composite(l)

    def stars(self, c, t):
        g = ImageDraw.Draw(c)
        for (x, y, s_, ph) in self.stars_:
            a = int(150 + 100 * math.sin(t * 2.2 + ph)); g.ellipse((x, y, x + s_, y + s_), fill=(220, 230, 255, max(40, a)))

    # ---------- текст із червоними плашками ----------
    def layout(self, text, fs, maxw):
        toks = []; hl = False
        for part in text.split('*'):
            if hl:
                if part.strip(): toks.append((part.strip(), True))
            else:
                for wd in part.split(): toks.append((wd, False))
            hl = not hl
        f = self.F(fs); g = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
        sp = g.textlength(' ', font=f) * 1.1
        lines = [[]]; w = 0
        for wd, h in toks:
            tw = g.textlength(wd, font=f) + (24 if h else 0)
            if lines[-1] and w + sp + tw > maxw:
                lines.append([]); w = 0
            w += (sp if lines[-1] else 0) + tw; lines[-1].append((wd, h, tw))
        return lines, f, sp

    def draw_text(self, c, text, box, maxfs=110):
        x0, y0, x1, y1 = box; fs = maxfs
        while True:
            lines, f, sp = self.layout(text, fs, x1 - x0)
            lh = fs * 1.28
            if fs <= 28 or (len(lines) * lh <= y1 - y0 and all(sum(t for _, _, t in L) + sp * (len(L) - 1) <= x1 - x0 for L in lines)):
                break
            fs -= 4
        g = ImageDraw.Draw(c); lh = fs * 1.28
        y = (y0 + y1) / 2 - len(lines) * lh / 2 + lh / 2
        for L in lines:
            lw = sum(t for _, _, t in L) + sp * (len(L) - 1); x = (x0 + x1) / 2 - lw / 2
            i = 0
            while i < len(L):
                wd, h, tw = L[i]
                if h:
                    j = i; ww = 0
                    while j < len(L) and L[j][1]:
                        ww += L[j][2] + (sp if j > i else 0); j += 1
                    ww -= 24 * (j - i - 1)
                    g.rounded_rectangle((x - 2, y - fs * 0.66, x + ww + 2, y + fs * 0.62), self.v['pill'], fill=self.acc)
                    xx = x + 12
                    for k in range(i, j):
                        g.text((xx, y), L[k][0], font=f, fill='white', anchor='lm'); xx += L[k][2] - 24 + sp
                    x += ww + sp; i = j
                else:
                    g.text((x, y), wd, font=f, fill=(20, 20, 30), anchor='lm'); x += tw + sp; i += 1
            y += lh

    @staticmethod
    def pin_icon(g, x, y, s, col):
        g.ellipse((x - s * 0.5, y - s, x + s * 0.5, y), fill=col)
        g.polygon([(x - s * 0.15, y - s * 0.1), (x + s * 0.15, y - s * 0.1), (x, y + s * 0.9)], fill=col)
        g.ellipse((x - s * 0.18, y - s * 0.68, x + s * 0.18, y - s * 0.32), fill=(255, 255, 255))

    def is_pinned_final(self, i):
        return i == self.N - 1 and self.o.get('final_pinned', True)

    def card(self, i):
        if i in self._cards:
            return self._cards[i]
        s = self.slides[i]; head, text = (s.get('head') or '').strip(), (s.get('text') or '').strip()
        last = self.is_pinned_final(i)
        RED = self.acc
        cy0 = 640 + self.dy; cy1 = (1450 if last else 1360) + self.dy
        l = blank()
        sh = blank(); ImageDraw.Draw(sh).rounded_rectangle((CX0 + 8, cy0 + 16, CX1 + 8, cy1 + 16), 44, fill=(0, 0, 0, 150)); l.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
        gw = blank(); ImageDraw.Draw(gw).rounded_rectangle((CX0 - 6, cy0 - 6, CX1 + 6, cy1 + 6), 48, outline=RED + (230,), width=18); l.alpha_composite(gw.filter(ImageFilter.GaussianBlur(18)))
        g = ImageDraw.Draw(l)
        g.rounded_rectangle((CX0, cy0, CX1, cy1), 44, fill=(255, 255, 255))
        g.rounded_rectangle((CX0, cy0, CX1, cy0 + 104), 44, fill=RED); g.rectangle((CX0, cy0 + 60, CX1, cy0 + 104), fill=RED)
        pg = f'{i + 1}/{self.N}'; f = self.F(40); tw = g.textlength(pg, font=f)
        hf = 52
        while hf > 30 and g.textlength(head, font=self.F(hf)) > (CX1 - CX0) - 46 - tw - 120:
            hf -= 2
        g.text((CX0 + 46, cy0 + 54), head, font=self.F(hf), fill='white', anchor='lm')
        g.rounded_rectangle((CX1 - 46 - tw - 28, cy0 + 26, CX1 - 46, cy0 + 82), 28, fill=(255, 255, 255)); g.text((CX1 - 46 - tw / 2 - 14, cy0 + 54), pg, font=f, fill=RED, anchor='mm')
        if not last:
            self.draw_text(l, text, (CX0 + 60, cy0 + 140, CX1 - 60, cy1 - 50), maxfs=120 if i == 0 else 104)
        else:
            self.draw_text(l, text, (CX0 + 60, cy0 + 125, CX1 - 60, cy0 + 445), maxfs=90)
            cap = [x for x in (self.o.get('final_caption') or '').split('\n') if x.strip()][:2] or ['']
            tw_, th_ = 230, 300; gx = (CX0 + CX1) / 2 - (3 * tw_ + 2 * 34) / 2; gy = cy0 + 470
            for k in range(3):
                x = gx + k * (tw_ + 34)
                if k == 0:
                    gw = blank(); ImageDraw.Draw(gw).rounded_rectangle((x - 8, gy - 8, x + tw_ + 8, gy + th_ + 8), 24, outline=YEL + (255,), width=16); l.alpha_composite(gw.filter(ImageFilter.GaussianBlur(10)))
                    g = ImageDraw.Draw(l)
                    g.rounded_rectangle((x - 7, gy - 7, x + tw_ + 7, gy + th_ + 7), 24, fill=YEL)
                    g.rounded_rectangle((x, gy, x + tw_, gy + th_), 18, fill=(40, 6, 12))
                    l.alpha_composite(self.logo.resize((110, 110), Image.LANCZOS), (int(x + tw_ / 2 - 55), int(gy + 60)))
                    g = ImageDraw.Draw(l)
                    for li, ln in enumerate(cap):
                        fs = 34
                        while fs > 18 and g.textlength(ln, font=self.F(fs)) > tw_ - 16: fs -= 2
                        g.text((x + tw_ / 2, gy + 205 + li * 38 + (19 if len(cap) == 1 else 0)), ln, font=self.F(fs), fill='white', anchor='mm')
                    g.rounded_rectangle((x + 10, gy + 10, x + 176, gy + 50), 10, fill=RED)
                    self.pin_icon(g, x + 32, gy + 26, 18, (255, 255, 255))
                    g.text((x + 102, gy + 30), 'Закріплене', font=self.F(22), fill='white', anchor='mm')
                else:
                    g.rounded_rectangle((x, gy, x + tw_, gy + th_), 18, fill=(225, 225, 232))
                    g.polygon([(x + tw_ / 2 - 24, gy + th_ / 2 - 30), (x + tw_ / 2 - 24, gy + th_ / 2 + 30), (x + tw_ / 2 + 30, gy + th_ / 2)], fill=(185, 185, 195))
        self._cards[i] = l
        return l

    @staticmethod
    def chevrons(g, x, y, t, col, n=3, s=26):
        for k in range(n):
            a = 0.35 + 0.65 * max(0, math.sin(t * 6 - k * 0.9)) if t is not None else 1.0 - 0.25 * (n - 1 - k)
            xx = x + k * s * 1.1
            g.line([(xx, y - s), (xx + s * 0.8, y), (xx, y + s)], fill=col + (int(255 * a),), width=20, joint='curve')

    def hint(self, i, t=None):
        l = blank(); g = ImageDraw.Draw(l)
        if i < self.N - 1:
            sz = 54; n = 3; span = sz * 1.1 * (n - 1) + sz * 0.8
            self.chevrons(g, 540 - span / 2, 1450 + self.dy, t, (255, 255, 255), n=n, s=sz)
        elif self.is_pinned_final(i):
            txt = (self.o.get('final_hint') or '').strip()
            if txt:
                y = 1530 + self.dy; fs = 44
                while fs > 26 and g.textlength(txt, font=self.F(fs)) > W - 160: fs -= 2
                f = self.F(fs); tw = g.textlength(txt, font=f)
                g.rounded_rectangle((540 - tw / 2 - 36, y - 42, 540 + tw / 2 + 36, y + 42), 42, fill=(255, 255, 255))
                g.text((540, y + 2), txt, font=f, fill=self.acc, anchor='mm')
        return l

    def peek(self, i):
        l = blank()
        if i < self.N - 1:
            g = ImageDraw.Draw(l)
            d = self.dy
            g.rounded_rectangle((1030, 700 + d, 1200, 1300 + d), 40, fill=(255, 255, 255, 150))
            g.rounded_rectangle((1030, 700 + d, 1200, 790 + d), 40, fill=self.acc + (170,))
        return l

    def base(self, t, mouth=0, dy=0):
        c = self.bg.copy(); self.stars(c, t); self.floor(c, t)
        if self.char:
            c.alpha_composite(self.char[mouth], (self.v['chx'], int(CHY + self.dy + dy)))
        return c

    def still(self, i):
        c = self.base(0.0, mouth=1 if i % 2 else 2)
        c.alpha_composite(self.peek(i)); c.alpha_composite(self.card(i)); c.alpha_composite(self.hint(i)); c.alpha_composite(self.top)
        return c.convert('RGB')


def render_slide(ctx, slides, i, opts):
    return Studio(ctx, slides, opts).still(i)


def render_all_slides(ctx, slides, opts):
    st = Studio(ctx, slides, opts)
    return [st.still(i) for i in range(len(slides))]


# ---------- відео ----------
def backout(p):
    p = max(0, min(1, p)); c1 = 1.70158; q = p - 1; return 1 + (c1 + 1) * q ** 3 + c1 * q ** 2


def ease(p):
    p = max(0, min(1, p)); return 1 - (1 - p) ** 3


def make_music(T, volume, starts, bpm=100, key=1.0):
    import numpy as np
    SR = 44100; n = int(T * SR) + SR; a = np.zeros(n)
    beat = 60 / bpm; tt = np.arange(int(0.25 * SR)) / SR
    kick = np.sin(2 * np.pi * (55 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
    hat = np.random.RandomState(1).randn(int(0.05 * SR)) * np.exp(-np.arange(int(0.05 * SR)) / SR * 90)
    chords = [[f * key for f in c] for c in ([220, 277, 330], [196, 247, 294], [175, 220, 262], [196, 247, 294])]
    b = 0; t0 = 0
    while t0 < T:
        i = int(t0 * SR)
        if b % 2 == 0: a[i:i + len(kick)] += kick * 0.5
        h = int((t0 + beat / 2) * SR); a[h:h + len(hat)] += hat * 0.06
        if b % 4 == 0:
            ch = chords[(b // 4) % 4]; L = int(beat * 4 * SR); x = np.arange(L) / SR
            env = np.minimum(1, x / 0.3) * np.exp(-x * 0.5)
            pad = sum(np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x) for f in ch) * env * 0.05
            m = max(0, min(L, n - i)); a[i:i + m] += pad[:m]
        b += 1; t0 += beat
    for s0 in starts:  # тиха «капелька» на появу слайда
        i = int(s0 * SR); x = np.arange(int(0.12 * SR)) / SR
        pop = np.sin(2 * np.pi * (900 - 3000 * x) * x) * np.exp(-x * 40) * 0.12
        a[i:i + len(pop)] += pop
    a = a[:int(T * SR)]; a = a / max(1e-9, np.max(np.abs(a))) * 0.35 * volume
    fi = int(1.0 * SR); a[-fi:] *= np.linspace(1, 0, fi)
    return a


def render_video(ctx, slides, opts, out_path, progress=None, cancel=None):
    st = Studio(ctx, slides, opts); N = st.N; FPS = 30
    v = st.v
    sec = float(opts.get('seconds', 2.8)) * v['tempo']
    DUR = [sec] * (N - 1) + [sec + 1.4]; TR = 0.4
    starts = [sum(DUR[:k]) for k in range(N)]; T = sum(DUR)
    cards = [st.card(i) for i in range(N)]; peeks = [st.peek(i) for i in range(N)]
    wav = None
    if opts.get('music', True):
        wav = os.path.join(ctx.tmp, 'music.wav')
        ctx.write_wav(wav, make_music(T, float(opts.get('music_volume', 100)) / 100.0, starts, v['bpm'], v['key']))
    vw = ctx.VideoWriter(out_path, FPS, wav)
    total = int(T * FPS)
    try:
        for f in range(total):
            if cancel and cancel():
                raise InterruptedError('Скасовано')
            t = f / FPS; i = max(k for k in range(N) if t >= starts[k]); lt = t - starts[i]
            e = backout(min(1, t / 0.45))
            mouth = [0, 1, 2, 1][int(t * 5) % 4] if (lt % 1.4) < 0.8 else 0
            c = st.base(t, mouth, (1 - e) * 400 + math.sin(t * 4) * 4)
            p = ease(lt / TR); mode = v['tr']
            if i > 0 and lt < TR:
                if mode == 'up':
                    c.alpha_composite(cards[i - 1], (0, int(-H * p)))
                else:
                    c.alpha_composite(cards[i - 1], (int(-W * p), 0))
            if i == 0 or (mode == 'zoom' and lt < 0.5):
                sc = backout(lt / 0.5) if i == 0 else 0.6 + 0.4 * backout(lt / 0.5)
                cc = cards[i]; bb = cc.getbbox(); cr = cc.crop(bb); s_ = max(0.02, sc)
                tr = cr.resize((max(1, int(cr.width * s_)), max(1, int(cr.height * s_))), Image.BILINEAR)
                c.alpha_composite(tr, (int((bb[0] + bb[2]) / 2 - tr.width / 2), int((bb[1] + bb[3]) / 2 - tr.height / 2)))
            elif mode == 'up':
                dyy = int(H * (1 - p)); c.alpha_composite(peeks[i], (0, dyy)); c.alpha_composite(cards[i], (0, dyy))
            else:
                dx = int(W * (1 - p)) if mode == 'swipe' else 0
                c.alpha_composite(peeks[i], (dx, 0)); c.alpha_composite(cards[i], (dx, 0))
            if lt > TR * 0.8:
                hl = st.hint(i, t)
                if lt < TR * 0.8 + 0.25:
                    q = (lt - TR * 0.8) / 0.25
                    hl.putalpha(hl.getchannel('A').point(lambda v: int(v * q)))
                c.alpha_composite(hl)
            c.alpha_composite(st.top)
            vw.write(c)
            if progress and f % 5 == 0:
                progress(f / total)
    finally:
        vw.close()
    if progress:
        progress(1.0)
