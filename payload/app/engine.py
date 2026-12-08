"""Спільний «двигун» для шаблонів: шрифти, запис відео через ffmpeg, завантаження шаблонів."""
import os, sys, json, subprocess, importlib.util, wave

W, H = 1080, 1920
APP_DIR = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(APP_DIR, 'fonts')


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return 'ffmpeg'


def _no_window():
    if sys.platform == 'win32':
        return {'creationflags': 0x08000000}  # CREATE_NO_WINDOW
    return {}


class VideoWriter:
    """Пише кадри PIL (RGB/RGBA 1080x1920) у MP4. audio_wav — шлях до wav або None."""

    def __init__(self, path, fps=30, audio_wav=None, size=(W, H)):
        self.size = size
        cmd = [ffmpeg_exe(), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', f'{size[0]}x{size[1]}', '-r', str(fps), '-i', '-']
        if audio_wav:
            cmd += ['-i', audio_wav]
        cmd += ['-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
                '-movflags', '+faststart']
        if audio_wav:
            cmd += ['-c:a', 'aac', '-b:a', '160k', '-shortest']
        cmd += [path]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE, **_no_window())

    def write(self, img):
        if img.mode != 'RGB':
            img = img.convert('RGB')
        self.proc.stdin.write(img.tobytes())

    def close(self):
        self.proc.stdin.close()
        err = self.proc.stderr.read().decode('utf-8', 'ignore')
        code = self.proc.wait()
        if code != 0:
            raise RuntimeError('ffmpeg: ' + err[-800:])


def write_wav(path, samples, sr=44100):
    """samples — numpy масив float у межах -1..1 (моно)."""
    import numpy as np
    a = (np.clip(samples, -1, 1) * 32767).astype(np.int16)
    w = wave.open(path, 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(a.tobytes()); w.close()


class Ctx:
    """Те, що отримує шаблон: його папка, шрифти, запис відео."""
    W, H = W, H
    VideoWriter = VideoWriter
    write_wav = staticmethod(write_wav)

    def __init__(self, tdir, tmp_dir):
        self.dir = tdir
        self.tmp = tmp_dir
        self._fonts = {}

    def asset(self, name):
        return os.path.join(self.dir, 'assets', name)

    def font(self, name, size):
        from PIL import ImageFont
        key = (name, size)
        if key not in self._fonts:
            p = self.asset(name)
            if not os.path.exists(p):
                p = os.path.join(FONTS_DIR, name)
            self._fonts[key] = ImageFont.truetype(p, size)
        return self._fonts[key]


class Template:
    def __init__(self, tdir, meta, module):
        self.dir, self.meta, self.mod = tdir, meta, module
        self.id = meta.get('id', os.path.basename(tdir))
        self.name = meta.get('name', self.id)
        self.version = meta.get('version', '1.0')

    @property
    def options(self):
        return self.meta.get('options', [])

    def defaults(self):
        return {o['key']: o.get('default') for o in self.options}

    def slide_limits(self):
        return self.meta.get('min_slides', 3), self.meta.get('max_slides', 12)

    def example(self):
        return self.meta.get('example', [])


def load_templates(templates_dir, tmp_dir):
    out, errors = [], []
    if not os.path.isdir(templates_dir):
        return out, errors
    for name in sorted(os.listdir(templates_dir)):
        tdir = os.path.join(templates_dir, name)
        mpath = os.path.join(tdir, 'template.json')
        if not os.path.isfile(mpath):
            continue
        try:
            with open(mpath, encoding='utf-8') as f:
                meta = json.load(f)
            entry = os.path.join(tdir, meta.get('entry', 'template.py'))
            spec = importlib.util.spec_from_file_location('kss_tpl_' + name, entry)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            t = Template(tdir, meta, mod)
            t.ctx = Ctx(tdir, tmp_dir)
            out.append(t)
        except Exception as e:  # зламаний шаблон не валить програму
            errors.append(f'{name}: {e}')
    out.sort(key=lambda t: t.meta.get('order', 100))
    return out, errors


def parse_script(text, n_default=None):
    """Розбирає сценарій з чату на слайди.
    Формати рядка: «ЗАГОЛОВОК | текст», «ЗАГОЛОВОК: текст» або просто «текст»."""
    import re
    slides = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r'^(слайд\s*)?\d+[\.\)]\s*', '', line, flags=re.I)  # «1. ...», «Слайд 2) ...»
        head, body = None, line
        if '|' in line:
            head, body = [s.strip() for s in line.split('|', 1)]
        else:
            m = re.match(r'^([^:*]{1,22}):\s+(.+)$', line)
            if m and m.group(1).upper() == m.group(1):
                head, body = m.group(1).strip(), m.group(2).strip()
        slides.append({'head': head, 'text': body})
    n = len(slides)
    for i, s in enumerate(slides):
        if not s['head']:
            s['head'] = 'СХЕМА' if i == 0 else ('ФІНАЛ' if i == n - 1 else f'КРОК {i}')
    return slides
