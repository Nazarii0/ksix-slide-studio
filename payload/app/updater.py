"""Оновлення програми й шаблонів.
Онлайн: беремо останній реліз із GitHub (файл update.zip).
З файлу: користувач обирає .zip (оновлення програми або шаблон)."""
import os, sys, json, shutil, zipfile, tempfile, urllib.request, ssl, subprocess

REPO = 'Nazarii0/ksix-slide-studio'
API = f'https://api.github.com/repos/{REPO}/releases/latest'
RELEASES_PAGE = f'https://github.com/{REPO}/releases/latest'
UA = {'User-Agent': 'KsixSlideStudio-updater', 'Accept': 'application/vnd.github+json'}


def vtuple(v):
    out = []
    for p in str(v).lstrip('vV').split('.'):
        try: out.append(int(p))
        except ValueError: out.append(0)
    return tuple(out + [0] * (3 - len(out)))


def _ctx():
    try:
        import certifi  # якщо є
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    try:
        return urllib.request.urlopen(req, timeout=timeout, context=_ctx())
    except ssl.SSLError:
        return urllib.request.urlopen(req, timeout=timeout, context=ssl._create_unverified_context())


def check_online():
    """→ dict(version, url, notes) або кидає помилку."""
    with _get(API) as r:
        rel = json.loads(r.read().decode('utf-8'))
    asset = next((a for a in rel.get('assets', []) if a.get('name') == 'update.zip'), None)
    if not asset:
        raise RuntimeError('У релізі немає файлу update.zip')
    return {'version': rel.get('tag_name', '0'), 'url': asset['browser_download_url'],
            'notes': rel.get('body') or '', 'page': rel.get('html_url', RELEASES_PAGE)}


def download(url, progress=None):
    fd, path = tempfile.mkstemp(suffix='.zip'); os.close(fd)
    with _get(url, timeout=60) as r, open(path, 'wb') as f:
        total = int(r.headers.get('Content-Length') or 0); done = 0
        while True:
            chunk = r.read(65536)
            if not chunk: break
            f.write(chunk); done += len(chunk)
            if progress and total: progress(done / total)
    return path


def inspect_zip(path):
    """Що всередині: 'update' (app/ + templates/) чи 'template' (папка з template.json)."""
    with zipfile.ZipFile(path) as z:
        names = [n.replace('\\', '/') for n in z.namelist()]
        for n in names:
            if n.startswith('/') or '..' in n.split('/'):
                raise RuntimeError('Підозрілий файл в архіві')
        if 'app/version.json' in names:
            info = json.loads(z.read('app/version.json').decode('utf-8'))
            return 'update', info
        tj = [n for n in names if n.endswith('template.json') and n.count('/') <= 1]
        if tj:
            meta = json.loads(z.read(tj[0]).decode('utf-8'))
            root = tj[0].rsplit('/', 1)[0] if '/' in tj[0] else ''
            return 'template', {'meta': meta, 'root': root}
    raise RuntimeError('Це не схоже на оновлення чи шаблон Слайд-студії')


def apply_update(zip_path, data_dir, engine_version):
    kind, info = inspect_zip(zip_path)
    if kind != 'update':
        raise RuntimeError('Це не оновлення програми')
    need = int(info.get('min_engine', 1))
    if need > engine_version:
        raise NeedsReinstall(info.get('version', '?'))
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(tmp)
    app_dir = os.path.join(data_dir, 'app'); backup = os.path.join(data_dir, 'app_backup')
    if os.path.isdir(backup): shutil.rmtree(backup, ignore_errors=True)
    if os.path.isdir(app_dir): shutil.move(app_dir, backup)
    shutil.move(os.path.join(tmp, 'app'), app_dir)
    src_t = os.path.join(tmp, 'templates')
    if os.path.isdir(src_t):
        for name in os.listdir(src_t):
            dst = os.path.join(data_dir, 'templates', name)
            if os.path.isdir(dst): shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(os.path.join(src_t, name), dst)
    shutil.rmtree(tmp, ignore_errors=True)
    return info.get('version', '?')


def install_template(zip_path, data_dir):
    kind, info = inspect_zip(zip_path)
    if kind != 'template':
        raise RuntimeError('Це не шаблон')
    meta, root = info['meta'], info['root']
    tid = ''.join(ch for ch in str(meta.get('id') or root or 'template') if ch.isalnum() or ch in '_-') or 'template'
    dst = os.path.join(data_dir, 'templates', tid)
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(tmp)
    src = os.path.join(tmp, root) if root else tmp
    if os.path.isdir(dst): shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst)
    shutil.rmtree(tmp, ignore_errors=True)
    return meta.get('name', tid)


class NeedsReinstall(Exception):
    pass


def restart():
    """Перезапуск програми після оновлення."""
    env = dict(os.environ); env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    if getattr(sys, 'frozen', False):
        args = [sys.executable]
    else:
        args = [sys.executable] + sys.argv
    kw = {}
    if sys.platform == 'win32':
        kw['creationflags'] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    subprocess.Popen(args, env=env, close_fds=True, **kw)
    os._exit(0)
