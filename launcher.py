"""«Двигун» Слайд-студії. Збирається в .exe / .app один раз.
Сама програма (папка app/) і шаблони (templates/) лежать у папці даних користувача
і оновлюються кнопкою «Оновити» без перевстановлення."""
import os, sys, json, shutil, traceback

# Бібліотеки, які потрібні програмі й шаблонам (щоб збирач поклав їх у .exe)
import tkinter, tkinter.ttk, tkinter.filedialog, tkinter.messagebox  # noqa
import PIL, PIL.Image, PIL.ImageDraw, PIL.ImageFont, PIL.ImageFilter, PIL.ImageTk, PIL.ImageChops, PIL.ImageOps, PIL.ImageEnhance  # noqa
import numpy, imageio_ffmpeg  # noqa
import zipfile, urllib.request, urllib.parse, ssl, wave, subprocess, threading, math, random, time, re, tempfile  # noqa
import hashlib, importlib, importlib.util, datetime, webbrowser, platform, queue, io, struct, colorsys  # noqa
import functools, itertools, pathlib, glob, base64, textwrap, string, copy, csv, uuid, ctypes  # noqa
try:
    import certifi  # noqa
except Exception:
    pass

ENGINE_VERSION = 1
APP_NAME = 'KsixSlideStudio'


def data_dir():
    if sys.platform == 'win32':
        base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    elif sys.platform == 'darwin':
        base = os.path.expanduser('~/Library/Application Support')
    else:
        base = os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share')
    d = os.path.join(base, APP_NAME)
    os.makedirs(d, exist_ok=True)
    return d


def bundled_payload():
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, 'payload')


def read_ver(app_dir):
    try:
        with open(os.path.join(app_dir, 'version.json'), encoding='utf-8') as f:
            v = json.load(f)['version']
        return tuple(int(x) for x in v.split('.'))
    except Exception:
        return (0, 0, 0)


def ensure_payload(d):
    """Перший запуск або новіша версія всередині .exe → копіюємо в папку даних."""
    src = bundled_payload()
    app_dst = os.path.join(d, 'app')
    if read_ver(os.path.join(src, 'app')) > read_ver(app_dst) or not os.path.isdir(app_dst):
        if os.path.isdir(app_dst):
            shutil.rmtree(app_dst, ignore_errors=True)
        shutil.copytree(os.path.join(src, 'app'), app_dst)
        for name in os.listdir(os.path.join(src, 'templates')):
            dst = os.path.join(d, 'templates', name)
            if os.path.isdir(dst):
                shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(os.path.join(src, 'templates', name), dst)


def show_fatal(text, d):
    try:
        root = tkinter.Tk(); root.withdraw()
        backup = os.path.join(d, 'app_backup')
        if os.path.isdir(backup):
            if tkinter.messagebox.askyesno('Слайд-студія: помилка',
                                           'Програма не запустилася після оновлення.\nПовернути попередню версію?\n\n' + text[-1200:]):
                shutil.rmtree(os.path.join(d, 'app'), ignore_errors=True)
                shutil.copytree(backup, os.path.join(d, 'app'))
                tkinter.messagebox.showinfo('Слайд-студія', 'Готово. Запусти програму ще раз.')
        else:
            tkinter.messagebox.showerror('Слайд-студія: помилка', 'Скопіюй і надішли в чат:\n\n' + text[-1500:])
        root.destroy()
    except Exception:
        pass


def main():
    d = data_dir()
    try:
        ensure_payload(d)
        sys.path.insert(0, d)
        import app.main as m
        m.run(d, ENGINE_VERSION)
    except SystemExit:
        raise
    except Exception:
        tb = traceback.format_exc()
        try:
            with open(os.path.join(d, 'error.log'), 'w', encoding='utf-8') as f:
                f.write(tb)
        except Exception:
            pass
        show_fatal(tb, d)


if __name__ == '__main__':
    main()
