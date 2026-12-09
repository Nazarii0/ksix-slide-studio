"""Crypto Ksix · Слайд-студія — головне вікно."""
import os, sys, json, threading, queue, tempfile, datetime, subprocess, re, traceback, webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk

from . import engine, updater

APP_DIR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(APP_DIR, 'version.json'), encoding='utf-8') as _f:
    VERSION = json.load(_f)['version']

BG, PANEL, CARD, FIELD, LINE = '#15161a', '#1b1c21', '#1f2127', '#111216', '#33363e'
TXT, MUTED, RED, RED_D = '#f2f2f4', '#a3a6b0', '#e81e28', '#3a1216'
PREV_W, PREV_H = 270, 480


def desktop_dir():
    if sys.platform == 'win32':
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf)
            if buf.value: return buf.value
        except Exception:
            pass
    d = os.path.join(os.path.expanduser('~'), 'Desktop')
    return d if os.path.isdir(d) else os.path.expanduser('~')


def open_path(p):
    try:
        if sys.platform == 'win32': os.startfile(p)
        elif sys.platform == 'darwin': subprocess.Popen(['open', p])
        else: subprocess.Popen(['xdg-open', p])
    except Exception:
        pass


def safe_name(s):
    s = re.sub(r'[\\/:*?"<>|\n\r\t]+', ' ', s or '').strip()
    return (s or 'video')[:60]


# ---------- копіювання / вставка ----------
# Tk не розуміє Ctrl+C/V, коли увімкнена українська чи російська розкладка,
# тому розпізнаємо клавішу за фізичною кнопкою і за кириличною літерою на ній.
_KEYS = {
    'c': '<<Copy>>', 'v': '<<Paste>>', 'x': '<<Cut>>', 'a': 'all', 'z': '<<Undo>>',
    'Cyrillic_es': '<<Copy>>', 'Cyrillic_em': '<<Paste>>', 'Cyrillic_che': '<<Cut>>', 'Cyrillic_ef': 'all', 'Cyrillic_ya': '<<Undo>>',
}
_WIN_CODES = {67: '<<Copy>>', 86: '<<Paste>>', 88: '<<Cut>>', 65: 'all', 90: '<<Undo>>'}
_MAC_CODES = {8: '<<Copy>>', 9: '<<Paste>>', 7: '<<Cut>>', 0: 'all', 6: '<<Undo>>'}


def _select_all(w):
    if isinstance(w, tk.Text):
        w.tag_add('sel', '1.0', 'end-1c'); w.mark_set('insert', 'end-1c'); w.see('insert')
    else:
        w.select_range(0, 'end'); w.icursor('end')


def _clip_action(e):
    w = e.widget
    if not isinstance(w, (tk.Entry, tk.Text)):
        return None
    act = _KEYS.get(e.keysym) or _KEYS.get(e.keysym.lower() if len(e.keysym) == 1 else '')
    if act is None:
        if sys.platform == 'win32': act = _WIN_CODES.get(e.keycode)
        elif sys.platform == 'darwin': act = _MAC_CODES.get((e.keycode >> 24) & 0xFF) or _MAC_CODES.get(e.keycode)
    if act is None:
        return None
    if act == 'all':
        _select_all(w)
    elif act == '<<Undo>>':
        if isinstance(w, tk.Text):
            try: w.edit_undo()
            except tk.TclError: pass
    else:
        w.event_generate(act)
    return 'break'


def install_clipboard(root):
    mod = 'Command' if sys.platform == 'darwin' else 'Control'
    for cls in ('Entry', 'Text'):
        root.bind_class(cls, f'<{mod}-KeyPress>', _clip_action, add='+')
        if sys.platform == 'darwin':  # на Mac також Ctrl
            root.bind_class(cls, '<Control-KeyPress>', _clip_action, add='+')
        btn = '<Button-2>' if sys.platform == 'darwin' else '<Button-3>'
        root.bind_class(cls, btn, _context_menu, add='+')
        if sys.platform == 'darwin':
            root.bind_class(cls, '<Control-Button-1>', _context_menu, add='+')


def _context_menu(e):
    w = e.widget
    w.focus_set()
    m = tk.Menu(w, tearoff=0, bg='#22242a', fg='#f2f2f4', activebackground='#e81e28', activeforeground='white')
    m.add_command(label='Вирізати', command=lambda: w.event_generate('<<Cut>>'))
    m.add_command(label='Копіювати', command=lambda: w.event_generate('<<Copy>>'))
    m.add_command(label='Вставити', command=lambda: w.event_generate('<<Paste>>'))
    m.add_separator()
    m.add_command(label='Виділити все', command=lambda: _select_all(w))
    try: m.tk_popup(e.x_root, e.y_root)
    finally: m.grab_release()
    return 'break'


class SlideRow:
    def __init__(self, app, parent, idx):
        self.app = app; self.idx = idx
        self.frame = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=LINE, padx=10, pady=8)
        self.num = tk.Label(self.frame, text=str(idx + 1), bg=RED, fg='white', font=('Segoe UI', 11, 'bold'), width=3)
        self.num.grid(row=0, column=0, rowspan=2, sticky='n', padx=(0, 10))
        self.head = tk.Entry(self.frame, bg=FIELD, fg=TXT, insertbackground=TXT, relief='flat', font=('Segoe UI', 10, 'bold'),
                             highlightthickness=1, highlightbackground=LINE, highlightcolor=RED, width=22)
        self.head.grid(row=0, column=1, sticky='w', ipady=4)
        self.tag = tk.Label(self.frame, text='', bg=CARD, fg=MUTED, font=('Segoe UI', 9))
        self.tag.grid(row=0, column=2, sticky='e')
        self.text = tk.Text(self.frame, height=2, undo=True, bg=FIELD, fg=TXT, insertbackground=TXT, relief='flat', wrap='word',
                            font=('Segoe UI', 11), highlightthickness=1, highlightbackground=LINE, highlightcolor=RED, padx=8, pady=6)
        self.text.grid(row=1, column=1, columnspan=2, sticky='we', pady=(6, 0))
        self.frame.columnconfigure(1, weight=1)
        for w in (self.head, self.text):
            w.bind('<FocusIn>', lambda e: app.select(self.idx))
            w.bind('<KeyRelease>', lambda e: app.changed())

    def get(self):
        return {'head': self.head.get().strip(), 'text': self.text.get('1.0', 'end').strip()}

    def set(self, d):
        self.head.delete(0, 'end'); self.head.insert(0, d.get('head', ''))
        self.text.delete('1.0', 'end'); self.text.insert('1.0', d.get('text', ''))

    def mark(self, selected, tag):
        self.frame.configure(highlightbackground=RED if selected else LINE, bg='#22161a' if selected else CARD)
        self.tag.configure(text=tag, bg='#22161a' if selected else CARD)


class App:
    def __init__(self, root, data_dir, engine_version):
        self.root, self.data_dir, self.engine_version = root, data_dir, engine_version
        self.tmp = tempfile.mkdtemp(prefix='kss_')
        self.q = queue.Queue(); self.busy = False; self.cancel_flag = False
        self.sel = 0; self.preview_job = None; self.preview_token = 0
        self.settings_path = os.path.join(data_dir, 'settings.json')
        self.settings = self.load_settings()
        root.title(f'Crypto Ksix · Слайд-студія  v{VERSION}')
        root.configure(bg=BG); root.geometry('1360x900'); root.minsize(1180, 760)
        self.style()
        self.templates, errs = engine.load_templates(os.path.join(data_dir, 'templates'), self.tmp)
        self.build()
        if errs:
            messagebox.showwarning('Шаблони', 'Не вдалося завантажити:\n' + '\n'.join(errs))
        if not self.templates:
            messagebox.showerror('Шаблони', 'Немає жодного шаблону. Натисни «Оновити».')
        else:
            tid = self.settings.get('template')
            t = next((x for x in self.templates if x.id == tid), self.templates[0])
            self.tpl_var.set(t.name); self.on_template(first=True)
        root.protocol('WM_DELETE_WINDOW', self.on_close)
        root.after(100, self.pump)
        root.after(1500, lambda: self.check_updates(silent=True))

    # ---------- налаштування ----------
    def load_settings(self):
        try:
            with open(self.settings_path, encoding='utf-8') as f: return json.load(f)
        except Exception: return {}

    def save_settings(self):
        try:
            s = self.settings
            if self.tpl:
                s['template'] = self.tpl.id
                s.setdefault('opts', {})[self.tpl.id] = self.read_opts()
            s['slides'] = [r.get() for r in self.rows]
            s['fmt'] = self.fmt_var.get(); s['out_dir'] = self.out_dir; s['variants'] = self.variants
            with open(self.settings_path, 'w', encoding='utf-8') as f: json.dump(s, f, ensure_ascii=False, indent=1)
        except Exception:
            pass

    # ---------- вигляд ----------
    def style(self):
        st = ttk.Style(self.root)
        try: st.theme_use('clam')
        except Exception: pass
        st.configure('.', background=BG, foreground=TXT, fieldbackground=FIELD, bordercolor=LINE, font=('Segoe UI', 10))
        st.configure('Panel.TFrame', background=PANEL)
        st.configure('TCombobox', fieldbackground=FIELD, background=PANEL, foreground=TXT, arrowcolor=TXT, selectbackground=FIELD, selectforeground=TXT)
        st.map('TCombobox', fieldbackground=[('readonly', FIELD)], foreground=[('readonly', TXT)])
        st.configure('Red.Horizontal.TProgressbar', troughcolor='#2c2f37', background=RED, bordercolor='#2c2f37', lightcolor=RED, darkcolor=RED)
        st.configure('Vertical.TScrollbar', background=PANEL, troughcolor=BG, arrowcolor=MUTED, bordercolor=BG)
        self.root.option_add('*TCombobox*Listbox.background', FIELD)
        self.root.option_add('*TCombobox*Listbox.foreground', TXT)
        self.root.option_add('*TCombobox*Listbox.selectBackground', RED)

    def btn(self, parent, text, cmd, primary=False, **kw):
        b = tk.Button(parent, text=text, command=cmd, relief='flat', cursor='hand2', bd=0,
                      bg=RED if primary else '#2a2c33', fg='white', activebackground='#ff3a44' if primary else '#3a3d46',
                      activeforeground='white', font=('Segoe UI', 12 if primary else 10, 'bold'),
                      padx=22 if primary else 12, pady=10 if primary else 6, **kw)
        return b

    def label(self, parent, text, small=True, bg=PANEL):
        return tk.Label(parent, text=text, bg=bg, fg=MUTED if small else TXT, font=('Segoe UI', 9, 'bold') if small else ('Segoe UI', 10), anchor='w')

    def build(self):
        r = self.root
        top = tk.Frame(r, bg='#0f1013', height=48); top.pack(fill='x')
        tk.Label(top, text='Crypto Ksix · Слайд-студія', bg='#0f1013', fg=TXT, font=('Segoe UI', 12, 'bold')).pack(side='left', padx=16, pady=10)
        tk.Label(top, text=f'версія {VERSION}', bg='#0f1013', fg=MUTED).pack(side='left')
        self.btn(top, 'Оновити', lambda: self.check_updates(False)).pack(side='right', padx=(6, 14), pady=8)
        self.btn(top, 'Додати шаблон / оновлення з файлу', self.import_file).pack(side='right', pady=8)

        bottom = tk.Frame(r, bg='#0f1013'); bottom.pack(side='bottom', fill='x')
        body = tk.Frame(r, bg=BG); body.pack(fill='both', expand=True)

        # ліва колонка
        left = tk.Frame(body, bg=PANEL, width=310, padx=16, pady=14); left.pack(side='left', fill='y'); left.pack_propagate(False)
        self.label(left, 'ШАБЛОН').pack(fill='x')
        self.tpl_var = tk.StringVar()
        self.tpl_box = ttk.Combobox(left, textvariable=self.tpl_var, state='readonly', values=[t.name for t in self.templates])
        self.tpl_box.pack(fill='x', pady=(4, 2), ipady=3)
        self.tpl_box.bind('<<ComboboxSelected>>', lambda e: self.on_template())
        self.tpl_desc = tk.Label(left, text='', bg=PANEL, fg=MUTED, wraplength=270, justify='left', font=('Segoe UI', 9))
        self.tpl_desc.pack(fill='x', pady=(0, 12))

        self.label(left, 'КІЛЬКІСТЬ СЛАЙДІВ').pack(fill='x')
        cnt = tk.Frame(left, bg=PANEL); cnt.pack(fill='x', pady=(4, 12))
        self.btn(cnt, '−', lambda: self.set_count(len(self.rows) - 1), width=3).pack(side='left')
        self.count_lbl = tk.Label(cnt, text='7', bg=PANEL, fg=TXT, font=('Segoe UI', 18, 'bold')); self.count_lbl.pack(side='left', expand=True)
        self.btn(cnt, '+', lambda: self.set_count(len(self.rows) + 1), width=3).pack(side='right')

        self.var_frame = tk.Frame(left, bg=PANEL); self.var_frame.pack(fill='x')
        self.label(self.var_frame, 'СКІЛЬКИ РІЗНИХ ВІДЕО (ВАРІАНТІВ)').pack(fill='x')
        vr = tk.Frame(self.var_frame, bg=PANEL); vr.pack(fill='x', pady=(4, 2))
        self.variants = int(self.settings.get('variants', 1))
        self.btn(vr, '−', lambda: self.set_variants(self.variants - 1), width=3).pack(side='left')
        self.var_lbl = tk.Label(vr, text=str(self.variants), bg=PANEL, fg=TXT, font=('Segoe UI', 18, 'bold')); self.var_lbl.pack(side='left', expand=True)
        self.btn(vr, '+', lambda: self.set_variants(self.variants + 1), width=3).pack(side='right')
        tk.Label(self.var_frame, text='Один сценарій → кілька відео з іншим\nкольором, розміщенням, переходами й музикою', bg=PANEL, fg=MUTED,
                 justify='left', font=('Segoe UI', 9)).pack(fill='x', pady=(0, 8))
        self.prev_var = 0

        self.opts_frame = tk.Frame(left, bg=PANEL); self.opts_frame.pack(fill='x')
        self.opt_vars = {}

        self.label(left, 'ЗБЕРЕГТИ ЯК').pack(fill='x', pady=(12, 4))
        self.fmt_var = tk.StringVar(value=self.settings.get('fmt', 'both'))
        fr = tk.Frame(left, bg=PANEL); fr.pack(fill='x')
        for val, txt in (('video', 'Відео'), ('png', 'PNG'), ('both', 'Обидва')):
            tk.Radiobutton(fr, text=txt, value=val, variable=self.fmt_var, indicatoron=0, bg='#2a2c33', fg=TXT, selectcolor=RED_D,
                           activebackground='#3a3d46', activeforeground=TXT, relief='flat', bd=0, padx=10, pady=6,
                           font=('Segoe UI', 10, 'bold'), cursor='hand2').pack(side='left', expand=True, fill='x', padx=2)

        # права колонка: перегляд
        right = tk.Frame(body, bg=PANEL, width=330, padx=16, pady=14); right.pack(side='right', fill='y'); right.pack_propagate(False)
        self.label(right, 'ПЕРЕГЛЯД').pack(fill='x')
        self.prev_lbl = tk.Label(right, bg='#0d0e11', width=PREV_W, height=PREV_H, text='…', fg=MUTED)
        self.prev_lbl.pack(pady=(8, 10))
        nav = tk.Frame(right, bg=PANEL); nav.pack()
        self.btn(nav, '◀', lambda: self.select(self.sel - 1)).pack(side='left')
        self.pos_lbl = tk.Label(nav, text='1 / 7', bg=PANEL, fg=TXT, font=('Segoe UI', 11, 'bold'), width=8); self.pos_lbl.pack(side='left')
        self.btn(nav, '▶', lambda: self.select(self.sel + 1)).pack(side='left')
        self.var_btn = self.btn(right, 'Варіант 1', self.next_prev_var); self.var_btn.pack(pady=(8, 0))
        self.dur_lbl = tk.Label(right, text='', bg=PANEL, fg=MUTED); self.dur_lbl.pack(pady=(10, 0))
        tk.Label(right, text='Слово в *зірочках* стане\nчервоною плашкою', bg=PANEL, fg=MUTED, justify='center').pack(pady=(10, 0))

        # центр: сценарій
        mid = tk.Frame(body, bg=BG, padx=18, pady=14); mid.pack(side='left', fill='both', expand=True)
        hdr = tk.Frame(mid, bg=BG); hdr.pack(fill='x')
        tk.Label(hdr, text='Сценарій', bg=BG, fg=TXT, font=('Segoe UI', 16, 'bold')).pack(side='left')
        self.btn(hdr, 'Приклад', self.fill_example).pack(side='right', padx=(6, 0))
        self.btn(hdr, 'Вставити сценарій з чату', self.paste_dialog).pack(side='right')
        wrap = tk.Frame(mid, bg=BG); wrap.pack(fill='both', expand=True, pady=(10, 0))
        self.canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(wrap, orient='vertical', command=self.canvas.yview)
        self.rows_frame = tk.Frame(self.canvas, bg=BG)
        self.rows_frame.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.cwin = self.canvas.create_window((0, 0), window=self.rows_frame, anchor='nw')
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(self.cwin, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side='left', fill='both', expand=True); sb.pack(side='right', fill='y')
        self.canvas.bind_all('<MouseWheel>', self.on_wheel)
        self.canvas.bind_all('<Button-4>', lambda e: self.canvas.yview_scroll(-2, 'units'))
        self.canvas.bind_all('<Button-5>', lambda e: self.canvas.yview_scroll(2, 'units'))
        self.rows = []

        # низ
        self.out_dir = self.settings.get('out_dir') or os.path.join(desktop_dir(), 'Готові відео')
        f1 = tk.Frame(bottom, bg='#0f1013'); f1.pack(side='left', padx=16, pady=12)
        tk.Label(f1, text='Папка збереження', bg='#0f1013', fg=MUTED, font=('Segoe UI', 9)).pack(anchor='w')
        self.out_lbl = tk.Label(f1, text=self.out_dir, bg='#0f1013', fg=TXT, font=('Segoe UI', 10, 'bold'), width=34, anchor='w')
        self.out_lbl.pack(anchor='w')
        self.btn(bottom, 'Змінити', self.choose_dir).pack(side='left')
        self.btn(bottom, 'Відкрити папку', lambda: (os.makedirs(self.out_dir, exist_ok=True), open_path(self.out_dir))).pack(side='left', padx=6)
        self.make_btn = self.btn(bottom, 'Створити', self.make, primary=True); self.make_btn.pack(side='right', padx=16, pady=10)
        pf = tk.Frame(bottom, bg='#0f1013'); pf.pack(side='left', fill='x', expand=True, padx=12)
        self.status = tk.Label(pf, text='Готово до роботи', bg='#0f1013', fg=MUTED, anchor='w'); self.status.pack(fill='x')
        self.pbar = ttk.Progressbar(pf, style='Red.Horizontal.TProgressbar', maximum=1.0); self.pbar.pack(fill='x', pady=(4, 0))

    def on_wheel(self, e):
        w = e.widget
        if isinstance(w, tk.Text):  # у полі тексту — прокручуємо список, якщо текст короткий
            pass
        self.canvas.yview_scroll(int(-e.delta / 120) if abs(e.delta) >= 120 else (-1 if e.delta > 0 else 1), 'units')

    # ---------- шаблон і опції ----------
    def on_template(self, first=False):
        if not first and self.tpl:
            self.settings.setdefault('opts', {})[self.tpl.id] = self.read_opts()
        name = self.tpl_var.get()
        self.tpl = next(t for t in self.templates if t.name == name)
        self.tpl_desc.configure(text=self.tpl.meta.get('description', ''))
        if self.max_variants() > 1: self.var_frame.pack(fill='x', before=self.opts_frame)
        else: self.var_frame.pack_forget()
        self.set_variants(self.variants); self.update_var_btn()
        for w in self.opts_frame.winfo_children(): w.destroy()
        self.opt_vars = {}
        saved = self.settings.get('opts', {}).get(self.tpl.id, {})
        for o in self.tpl.options:
            k, typ = o['key'], o.get('type', 'text'); val = saved.get(k, o.get('default'))
            if typ == 'bool':
                v = tk.BooleanVar(value=bool(val))
                tk.Checkbutton(self.opts_frame, text=o['label'], variable=v, bg=PANEL, fg=TXT, selectcolor=FIELD, activebackground=PANEL,
                               activeforeground=TXT, anchor='w', font=('Segoe UI', 10), command=self.changed, cursor='hand2', highlightthickness=0, bd=0).pack(fill='x', pady=1)
            elif typ == 'float':
                v = tk.DoubleVar(value=float(val))
                row = tk.Frame(self.opts_frame, bg=PANEL); row.pack(fill='x', pady=(6, 0))
                self.label(row, o['label'].upper()).pack(side='left')
                vl = tk.Label(row, bg=PANEL, fg=TXT, font=('Segoe UI', 9, 'bold')); vl.pack(side='right')
                def upd(*_, v=v, vl=vl, o=o):
                    st = o.get('step', 0.1); x = round(round(v.get() / st) * st, 2); v.set(x)
                    vl.configure(text=(f'{x:g}'.replace('.', ','))); self.update_duration()
                tk.Scale(self.opts_frame, variable=v, from_=o.get('min', 0), to=o.get('max', 10), resolution=o.get('step', 0.1),
                         orient='horizontal', showvalue=0, bg=PANEL, fg=TXT, troughcolor='#2c2f37', highlightthickness=0,
                         activebackground=RED, sliderrelief='flat', bd=0, command=upd).pack(fill='x')
                upd()
            elif typ == 'text2':
                self.label(self.opts_frame, o['label'].upper()).pack(fill='x', pady=(6, 2))
                t = tk.Text(self.opts_frame, height=2, bg=FIELD, fg=TXT, insertbackground=TXT, relief='flat', font=('Segoe UI', 10, 'bold'),
                            highlightthickness=1, highlightbackground=LINE, highlightcolor=RED, padx=6, pady=4)
                t.insert('1.0', val or ''); t.pack(fill='x'); t.bind('<KeyRelease>', lambda e: self.changed())
                v = t
            else:
                self.label(self.opts_frame, o['label'].upper()).pack(fill='x', pady=(6, 2))
                v = tk.StringVar(value=val or '')
                e = tk.Entry(self.opts_frame, textvariable=v, bg=FIELD, fg=TXT, insertbackground=TXT, relief='flat', font=('Segoe UI', 10, 'bold'),
                             highlightthickness=1, highlightbackground=LINE, highlightcolor=RED)
                e.pack(fill='x', ipady=4); e.bind('<KeyRelease>', lambda ev: self.changed())
            self.opt_vars[k] = (typ, v)
        slides = self.settings.get('slides') if first else [r.get() for r in self.rows]
        if not slides: slides = self.tpl.example()
        lo, hi = self.tpl.slide_limits()
        slides = (slides + [{'head': '', 'text': ''}] * lo)[:max(lo, min(hi, len(slides)))]
        self.build_rows(slides)

    def max_variants(self):
        return int(self.tpl.meta.get('variants', 1)) if self.tpl else 1

    def set_variants(self, n):
        self.variants = max(1, min(self.max_variants(), n)); self.var_lbl.configure(text=str(self.variants))
        if self.prev_var >= self.variants:
            self.prev_var = 0; self.update_var_btn(); self.schedule_preview(50)

    def variant_name(self, k):
        names = getattr(self.tpl.mod, 'VARIANTS', None)
        return names[k]['name'] if names and k < len(names) else str(k + 1)

    def update_var_btn(self):
        if self.max_variants() <= 1 or self.variants <= 1:
            self.var_btn.configure(text=f'Варіант 1 з 1')
        else:
            self.var_btn.configure(text=f'Варіант {self.prev_var + 1} з {self.variants}: {self.variant_name(self.prev_var)}  ▸')

    def next_prev_var(self):
        self.prev_var = (self.prev_var + 1) % max(1, self.variants); self.update_var_btn(); self.schedule_preview(50)

    def read_opts(self):
        out = {}
        for k, (typ, v) in self.opt_vars.items():
            out[k] = v.get('1.0', 'end').strip() if typ == 'text2' else v.get()
        return out

    # ---------- слайди ----------
    def build_rows(self, slides):
        for r in self.rows: r.frame.destroy()
        self.rows = []
        for i, s in enumerate(slides):
            row = SlideRow(self, self.rows_frame, i); row.set(s); row.frame.pack(fill='x', pady=4); self.rows.append(row)
        self.sel = min(self.sel, len(self.rows) - 1)
        self.refresh_marks(); self.changed()

    def set_count(self, n):
        if not self.tpl: return
        lo, hi = self.tpl.slide_limits(); n = max(lo, min(hi, n))
        cur = [r.get() for r in self.rows]
        if n == len(cur): return
        if n > len(cur):  # додаємо перед фіналом
            final = cur[-1]; body = cur[:-1]
            while len(body) + 1 < n: body.append({'head': f'КРОК {len(body)}', 'text': ''})
            new = body + [final]
        else:
            new = cur[:n - 1] + [cur[-1]]
        self.build_rows(new)

    def refresh_marks(self):
        n = len(self.rows)
        for i, r in enumerate(self.rows):
            r.num.configure(text=str(i + 1))
            r.idx = i
            r.mark(i == self.sel, 'хук' if i == 0 else ('фінал' if i == n - 1 else ''))
        self.count_lbl.configure(text=str(n)); self.pos_lbl.configure(text=f'{self.sel + 1} / {n}')
        self.update_duration()

    def update_duration(self):
        if not hasattr(self, 'rows') or not self.rows: return
        try:
            sec = float(self.opt_vars['seconds'][1].get()) if 'seconds' in self.opt_vars else 2.8
            tot = sec * (len(self.rows) - 1) + sec + 1.4
            self.dur_lbl.configure(text=f'Тривалість відео: {tot:.1f} с'.replace('.', ','))
        except Exception:
            pass

    def select(self, i):
        if not self.rows: return
        i = max(0, min(len(self.rows) - 1, i))
        if i != self.sel:
            self.sel = i; self.refresh_marks(); self.schedule_preview(50)

    def slides(self):
        return [r.get() for r in self.rows]

    def changed(self):
        self.refresh_marks(); self.schedule_preview()

    # ---------- перегляд ----------
    def schedule_preview(self, delay=600):
        if self.preview_job: self.root.after_cancel(self.preview_job)
        self.preview_job = self.root.after(delay, self.render_preview)

    def render_preview(self):
        self.preview_job = None
        if not self.tpl or not self.rows: return
        self.preview_token += 1; tok = self.preview_token
        tpl, slides, opts, i = self.tpl, self.slides(), dict(self.read_opts(), variant=self.prev_var), self.sel
        def work():
            try:
                im = tpl.mod.render_slide(tpl.ctx, slides, i, opts).resize((PREV_W, PREV_H), Image.LANCZOS)
                self.q.put(('preview', tok, im))
            except Exception as e:
                self.q.put(('preview_err', tok, str(e)))
        threading.Thread(target=work, daemon=True).start()

    def pump(self):
        try:
            while True:
                msg = self.q.get_nowait(); kind = msg[0]
                if kind == 'preview' and msg[1] == self.preview_token:
                    self.prev_img = ImageTk.PhotoImage(msg[2]); self.prev_lbl.configure(image=self.prev_img, text='', width=PREV_W, height=PREV_H)
                elif kind == 'preview_err' and msg[1] == self.preview_token:
                    self.prev_lbl.configure(image='', text='Помилка перегляду:\n' + msg[2][:200], wraplength=250)
                elif kind == 'progress':
                    self.pbar['value'] = msg[1]; self.status.configure(text=msg[2])
                elif kind == 'done':
                    self.finish(msg[1], msg[2])
                elif kind == 'call':
                    msg[1]()
        except queue.Empty:
            pass
        self.root.after(80, self.pump)

    # ---------- створення ----------
    def choose_dir(self):
        d = filedialog.askdirectory(initialdir=self.out_dir if os.path.isdir(self.out_dir) else desktop_dir())
        if d: self.out_dir = d; self.out_lbl.configure(text=d); self.save_settings()

    def make(self):
        if self.busy:
            self.cancel_flag = True; self.status.configure(text='Скасовую…'); return
        if not self.tpl: return
        slides = self.slides()
        empty = [str(i + 1) for i, s in enumerate(slides) if not s['text']]
        if empty and not messagebox.askyesno('Порожні слайди', f'Слайди без тексту: {", ".join(empty)}. Все одно створити?'):
            return
        self.save_settings()
        opts = self.read_opts(); fmt = self.fmt_var.get(); tpl = self.tpl
        stamp = datetime.datetime.now().strftime('%Y-%m-%d_%H-%M')
        base = safe_name(opts.get('series_title') or tpl.name) + '_' + stamp
        os.makedirs(self.out_dir, exist_ok=True)
        self.busy = True; self.cancel_flag = False
        self.make_btn.configure(text='Скасувати', bg='#555')
        out_dir = self.out_dir; nvar = self.variants if self.max_variants() > 1 else 1
        def prog(p, text): self.q.put(('progress', p, text))
        def work():
            try:
                results = []
                for vi in range(nvar):
                    o = dict(opts, variant=vi); nm = base + (f'_v{vi + 1}' if nvar > 1 else '')
                    tag = f' (відео {vi + 1} з {nvar})' if nvar > 1 else ''
                    if fmt in ('png', 'both'):
                        prog(vi / nvar, 'Малюю PNG-слайди…' + tag)
                        pdir = os.path.join(out_dir, nm + '_слайди'); os.makedirs(pdir, exist_ok=True)
                        if hasattr(tpl.mod, 'render_all_slides'):
                            ims = tpl.mod.render_all_slides(tpl.ctx, slides, o)
                        else:
                            ims = [tpl.mod.render_slide(tpl.ctx, slides, i, o) for i in range(len(slides))]
                        for i, im in enumerate(ims): im.save(os.path.join(pdir, f'slide_{i + 1}.png'))
                        results.append(pdir)
                    if fmt in ('video', 'both'):
                        path = os.path.join(out_dir, nm + '.mp4')
                        tpl.mod.render_video(tpl.ctx, slides, o, path,
                                             progress=lambda p, vi=vi: prog((vi + p) / nvar, f'Створюю відео… {int(p * 100)}%' + tag),
                                             cancel=lambda: self.cancel_flag)
                        results.append(path)
                self.q.put(('done', True, results))
            except InterruptedError:
                self.q.put(('done', False, 'Скасовано'))
            except Exception:
                self.q.put(('done', False, traceback.format_exc()))
        threading.Thread(target=work, daemon=True).start()

    def finish(self, ok, res):
        self.busy = False; self.make_btn.configure(text='Створити', bg=RED)
        if ok:
            self.pbar['value'] = 1.0
            self.status.configure(text=f'Готово! Файлів: {len(res)}  ·  ' + os.path.basename(res[-1]), fg='#8be28b')
            if messagebox.askyesno('Готово', 'Готово! Відкрити папку з результатом?'): open_path(self.out_dir)
        else:
            self.pbar['value'] = 0
            self.status.configure(text=res if res == 'Скасовано' else 'Помилка', fg=MUTED if res == 'Скасовано' else '#ff8a90')
            if res != 'Скасовано':
                self.show_error('Не вдалося створити', res)

    def show_error(self, title, text):
        w = tk.Toplevel(self.root); w.title(title); w.configure(bg=PANEL); w.geometry('700x400')
        tk.Label(w, text='Скопіюй цей текст і надішли в чат, я виправлю:', bg=PANEL, fg=TXT).pack(anchor='w', padx=12, pady=8)
        t = tk.Text(w, bg=FIELD, fg=TXT, font=('Consolas', 9)); t.insert('1.0', text); t.pack(fill='both', expand=True, padx=12, pady=(0, 12))

    # ---------- сценарій ----------
    def fill_example(self):
        if self.tpl and messagebox.askyesno('Приклад', 'Замінити поточний сценарій прикладом?'):
            self.build_rows(self.tpl.example())

    def paste_dialog(self):
        w = tk.Toplevel(self.root); w.title('Вставити сценарій'); w.configure(bg=PANEL); w.geometry('720x520'); w.transient(self.root)
        tk.Label(w, text='Встав сценарій: один рядок = один слайд.\nМожна так: «КРОК 1 | текст» або «КРОК 1: текст». Слово в *зірочках* підсвітиться.',
                 bg=PANEL, fg=TXT, justify='left').pack(anchor='w', padx=14, pady=10)
        t = tk.Text(w, undo=True, bg=FIELD, fg=TXT, insertbackground=TXT, font=('Segoe UI', 11), wrap='word', relief='flat', padx=8, pady=8)
        t.pack(fill='both', expand=True, padx=14)
        try: t.insert('1.0', self.root.clipboard_get())
        except Exception: pass
        def ok():
            sl = engine.parse_script(t.get('1.0', 'end'))
            if not sl: return
            lo, hi = self.tpl.slide_limits()
            if len(sl) > hi:
                messagebox.showwarning('Забагато', f'Максимум {hi} слайдів, зайві відкину.'); sl = sl[:hi - 1] + [sl[-1]]
            while len(sl) < lo: sl.insert(-1, {'head': f'КРОК {len(sl)}', 'text': ''})
            self.sel = 0; self.build_rows(sl); w.destroy()
        self.btn(w, 'Розкласти по слайдах', ok, primary=True).pack(pady=12)

    # ---------- оновлення ----------
    def check_updates(self, silent):
        def work():
            try:
                info = updater.check_online()
            except Exception as e:
                if not silent:
                    self.q.put(('call', lambda: messagebox.showwarning('Оновлення', f'Не вдалося перевірити оновлення.\nПеревір інтернет.\n\n{e}')))
                return
            if updater.vtuple(info['version']) <= updater.vtuple(VERSION):
                if not silent:
                    self.q.put(('call', lambda: messagebox.showinfo('Оновлення', f'У тебе остання версія ({VERSION}).')))
                return
            self.q.put(('call', lambda: self.offer_update(info)))
        threading.Thread(target=work, daemon=True).start()

    def offer_update(self, info):
        notes = (info.get('notes') or '').strip()
        if not messagebox.askyesno('Є оновлення', f'Нова версія {info["version"].lstrip("v")} (зараз {VERSION}).\n\n{notes[:600]}\n\nОновити зараз?'):
            return
        self.status.configure(text='Завантажую оновлення…', fg=MUTED)
        def work():
            try:
                p = updater.download(info['url'], lambda x: self.q.put(('progress', x, f'Завантажую оновлення… {int(x * 100)}%')))
                self.q.put(('call', lambda: self.apply_zip(p, info)))
            except Exception as e:
                self.q.put(('call', lambda: messagebox.showerror('Оновлення', f'Не вдалося завантажити:\n{e}')))
        threading.Thread(target=work, daemon=True).start()

    def apply_zip(self, path, info=None):
        try:
            ver = updater.apply_update(path, self.data_dir, self.engine_version)
        except updater.NeedsReinstall as e:
            if messagebox.askyesno('Потрібна нова програма', f'Версія {e} потребує перевстановлення програми (раз у раз так буває).\nВідкрити сторінку завантаження?'):
                webbrowser.open((info or {}).get('page', updater.RELEASES_PAGE))
            return
        except Exception as e:
            messagebox.showerror('Оновлення', str(e)); return
        self.save_settings()
        messagebox.showinfo('Оновлено', f'Оновлено до версії {ver}. Програма перезапуститься.')
        updater.restart()

    def import_file(self):
        p = filedialog.askopenfilename(title='Обери файл шаблону або оновлення', filetypes=[('Архів', '*.zip'), ('Усі файли', '*.*')])
        if not p: return
        try:
            kind, _ = updater.inspect_zip(p)
            if kind == 'update':
                self.apply_zip(p)
            else:
                name = updater.install_template(p, self.data_dir)
                self.save_settings()
                messagebox.showinfo('Шаблон', f'Шаблон «{name}» додано. Програма перезапуститься.')
                updater.restart()
        except Exception as e:
            messagebox.showerror('Помилка', str(e))

    def on_close(self):
        self.save_settings(); self.root.destroy()


def run(data_dir, engine_version=1):
    root = tk.Tk()
    install_clipboard(root)
    try:
        ico = os.path.join(APP_DIR, 'icon.png')
        if os.path.exists(ico):
            root.iconphoto(True, ImageTk.PhotoImage(Image.open(ico)))
    except Exception:
        pass
    App.tpl = None
    App(root, data_dir, engine_version)
    root.mainloop()
