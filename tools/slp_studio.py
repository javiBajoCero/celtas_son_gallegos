"""
SLP Studio - view and edit Age of Empires II HD graphics (.slp sprites).

Run:  python slp_studio.py      (or double-click run_slp_studio.bat)
Needs: Python 3.8+ and Pillow  (pip install pillow)

Everything you save goes into this repository's  resources/_common/drs/graphics
folder (or wherever you choose with "Save as"). The game folder is only read.
"""
import json
import os
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slp as slplib  # noqa: E402

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(TOOLS_DIR)
MOD_GRAPHICS = os.path.join(REPO_DIR, 'resources', '_common', 'drs', 'graphics')
CONFIG_FILE = os.path.join(TOOLS_DIR, 'game_path.txt')
DEFAULT_PALETTE = os.path.join(TOOLS_DIR, 'default-palette.pal')

BACKGROUNDS = {
    'Grass': (62, 110, 46),
    'Black': (0, 0, 0),
    'White': (255, 255, 255),
    'Grey': (128, 128, 128),
    'Checker': None,
}
PLAYERS = ['1 Blue', '2 Red', '3 Green', '4 Yellow', '5 Cyan', '6 Purple', '7 Grey', '8 Orange']


# ------------------------------------------------------------ game detection
def _valid_game(path):
    return path and os.path.isdir(os.path.join(path, 'resources', '_common', 'drs'))


def find_game_folder():
    """Return the Age2HD folder (the one containing 'resources') or None."""
    if os.path.isfile(CONFIG_FILE):
        p = open(CONFIG_FILE, encoding='utf-8').read().strip()
        if _valid_game(p):
            return p
    rel = os.path.abspath(os.path.join(REPO_DIR, '..', '..', '..', '..', 'common', 'Age2HD'))
    if _valid_game(rel):
        return rel
    libs = []
    try:
        import winreg
        for hive, key in ((winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam'),
                          (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam')):
            try:
                with winreg.OpenKey(hive, key) as k:
                    for name in ('SteamPath', 'InstallPath'):
                        try:
                            libs.append(winreg.QueryValueEx(k, name)[0])
                        except OSError:
                            pass
            except OSError:
                pass
    except ImportError:
        pass
    libs += [r'C:\Program Files (x86)\Steam', r'C:\Program Files\Steam']
    seen = set()
    for steam in list(libs):
        vdf = os.path.join(steam, 'steamapps', 'libraryfolders.vdf')
        if os.path.isfile(vdf):
            import re
            for m in re.finditer(r'"path"\s+"([^"]+)"', open(vdf, encoding='utf-8', errors='ignore').read()):
                libs.append(m.group(1).replace('\\\\', '\\'))
    for lib in libs:
        lib = os.path.normpath(lib)
        if lib in seen:
            continue
        seen.add(lib)
        p = os.path.join(lib, 'steamapps', 'common', 'Age2HD')
        if _valid_game(p):
            return p
    return None


def slp_sort_key(name):
    base = os.path.splitext(name)[0]
    return (0, int(base), name) if base.isdigit() else (1, 0, name.lower())


# ---------------------------------------------------------------- the app
class Studio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('SLP Studio - Celtas son Gallegos')
        self.geometry('1280x800')
        self.minsize(900, 600)

        self.game_dir = find_game_folder()
        self.palette = None
        self.palette_name = ''
        self.load_palette()

        self.source = tk.StringVar(value='game' if self.game_dir else 'mod')
        self.other_dir = None
        self.files = []
        self.slp = None
        self.slp_path = None
        self.dirty = False
        self.frame_idx = tk.IntVar(value=0)
        self.playing = False
        self.fps = tk.IntVar(value=10)
        self.fpd = tk.IntVar(value=0)          # frames per direction (0 = all)
        self.direction = tk.IntVar(value=0)
        self.player = tk.StringVar(value=PLAYERS[0])
        self.zoom = tk.StringVar(value='2x')
        self.bg = tk.StringVar(value='Grass')
        self.show_hotspot = tk.BooleanVar(value=True)
        self.show_shadow = tk.BooleanVar(value=True)
        self.show_outline = tk.BooleanVar(value=False)
        self.hotspot_mode = False
        self.filter_text = tk.StringVar()
        self.edit_tmp = None
        self._tkimg = None
        self._cache = {}

        self.build_ui()
        self.refresh_files()
        self.protocol('WM_DELETE_WINDOW', self.on_close)

    # ------------------------------------------------------------ palette
    def load_palette(self):
        candidates = []
        if self.game_dir:
            candidates.append(os.path.join(self.game_dir, 'resources', '_common', 'drs', 'interface', '50500.bina'))
        candidates.append(DEFAULT_PALETTE)
        for p in candidates:
            try:
                self.palette = slplib.load_palette(p)
                self.palette_name = 'game palette (50500)' if p != DEFAULT_PALETTE else 'built-in AoE2 palette'
                return
            except Exception:
                continue
        self.palette = slplib.grayscale_palette()
        self.palette_name = 'GREYSCALE (no palette found)'

    # ------------------------------------------------------------------ UI
    def build_ui(self):
        top = ttk.Frame(self, padding=4)
        top.pack(side='top', fill='x')
        ttk.Label(top, text='Browse:').pack(side='left')
        ttk.Radiobutton(top, text='Game graphics', variable=self.source, value='game',
                        command=self.refresh_files).pack(side='left')
        ttk.Radiobutton(top, text='Mod graphics (this repo)', variable=self.source, value='mod',
                        command=self.refresh_files).pack(side='left')
        ttk.Radiobutton(top, text='Other folder...', variable=self.source, value='other',
                        command=self.pick_other).pack(side='left')
        ttk.Button(top, text='Set game folder...', command=self.pick_game).pack(side='left', padx=8)
        self.game_label = ttk.Label(top, foreground='#555')
        self.game_label.pack(side='left')

        main = ttk.PanedWindow(self, orient='horizontal')
        main.pack(fill='both', expand=True)

        # file list
        left = ttk.Frame(main, padding=4)
        main.add(left, weight=0)
        ttk.Label(left, text='Search (id or name):').pack(anchor='w')
        e = ttk.Entry(left, textvariable=self.filter_text)
        e.pack(fill='x')
        self.filter_text.trace_add('write', lambda *_: self.fill_list())
        lf = ttk.Frame(left)
        lf.pack(fill='both', expand=True, pady=4)
        self.listbox = tk.Listbox(lf, width=28, activestyle='dotbox', exportselection=False)
        sb = ttk.Scrollbar(lf, command=self.listbox.yview)
        self.listbox.config(yscrollcommand=sb.set)
        self.listbox.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        self.listbox.bind('<<ListboxSelect>>', self.on_select)
        self.count_label = ttk.Label(left, foreground='#555')
        self.count_label.pack(anchor='w')
        ttk.Label(left, text='* = file is in the mod', foreground='#555').pack(anchor='w')

        # canvas + playback
        center = ttk.Frame(main)
        main.add(center, weight=1)
        cf = ttk.Frame(center)
        cf.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(cf, bg='#3e6e2e', highlightthickness=0, cursor='crosshair')
        hs = ttk.Scrollbar(cf, orient='horizontal', command=self.canvas.xview)
        vs = ttk.Scrollbar(cf, orient='vertical', command=self.canvas.yview)
        self.canvas.config(xscrollcommand=hs.set, yscrollcommand=vs.set)
        self.canvas.grid(row=0, column=0, sticky='nsew')
        vs.grid(row=0, column=1, sticky='ns')
        hs.grid(row=1, column=0, sticky='ew')
        cf.rowconfigure(0, weight=1)
        cf.columnconfigure(0, weight=1)
        self.canvas.bind('<Button-1>', self.on_canvas_click)
        self.canvas.bind('<Configure>', lambda e: self.redraw())

        pb = ttk.Frame(center, padding=(4, 4, 4, 0))
        pb.pack(fill='x')
        self.play_btn = ttk.Button(pb, text='Play', width=6, command=self.toggle_play)
        self.play_btn.pack(side='left')
        ttk.Button(pb, text='<', width=3, command=lambda: self.step(-1)).pack(side='left')
        ttk.Button(pb, text='>', width=3, command=lambda: self.step(1)).pack(side='left')
        self.scale = ttk.Scale(pb, from_=0, to=0, orient='horizontal',
                               command=lambda v: self.set_frame(int(float(v))))
        self.scale.pack(side='left', fill='x', expand=True, padx=6)
        pb2 = ttk.Frame(center, padding=(4, 2, 4, 0))
        pb2.pack(fill='x')
        ttk.Label(pb2, text='FPS').pack(side='left')
        ttk.Spinbox(pb2, from_=1, to=60, width=4, textvariable=self.fps).pack(side='left')
        ttk.Label(pb2, text='   Frames per direction (0 = all)').pack(side='left')
        ttk.Spinbox(pb2, from_=0, to=500, width=5, textvariable=self.fpd,
                    command=self.redraw).pack(side='left')
        ttk.Label(pb2, text='   Direction').pack(side='left')
        ttk.Spinbox(pb2, from_=0, to=15, width=4, textvariable=self.direction,
                    command=self.on_direction).pack(side='left')
        self.info = ttk.Label(center, padding=(6, 0, 6, 6), foreground='#333')
        self.info.pack(fill='x')

        # right side controls
        right = ttk.Frame(main, padding=6, width=240)
        main.add(right, weight=0)
        view = ttk.LabelFrame(right, text='View', padding=6)
        view.pack(fill='x')
        self._row(view, 'Player colour', lambda p: ttk.Combobox(p, values=PLAYERS, textvariable=self.player,
                                                               state='readonly', width=11))
        self._row(view, 'Zoom', lambda p: ttk.Combobox(p, values=['1x', '2x', '3x', '4x', '6x', '8x'],
                                                       textvariable=self.zoom, state='readonly', width=11))
        self._row(view, 'Background', lambda p: ttk.Combobox(p, values=list(BACKGROUNDS), textvariable=self.bg,
                                                             state='readonly', width=11))
        for var in (self.player, self.zoom, self.bg):
            var.trace_add('write', lambda *_: self.redraw(clear_cache=True))
        for text, var in (('Show hotspot', self.show_hotspot), ('Show shadow', self.show_shadow),
                          ('Show outlines', self.show_outline)):
            ttk.Checkbutton(view, text=text, variable=var,
                            command=lambda: self.redraw(clear_cache=True)).pack(anchor='w')

        ed = ttk.LabelFrame(right, text='Edit current frame', padding=6)
        ed.pack(fill='x', pady=8)
        for text, cmd in (('Edit in Paint...', self.edit_external),
                          ('Re-import edited frame', self.reimport_external),
                          ('Replace frame from PNG...', self.replace_frame),
                          ('Set hotspot (click image)', self.start_hotspot),
                          ('Add frame from PNG...', self.add_frame),
                          ('Delete frame', self.delete_frame)):
            ttk.Button(ed, text=text, command=cmd).pack(fill='x', pady=1)

        io = ttk.LabelFrame(right, text='Import / export', padding=6)
        io.pack(fill='x')
        for text, cmd in (('Export frame as PNG...', self.export_frame),
                          ('Export all frames...', self.export_all),
                          ('New SLP from PNG folder...', self.import_folder)):
            ttk.Button(io, text=text, command=cmd).pack(fill='x', pady=1)

        sv = ttk.LabelFrame(right, text='Save', padding=6)
        sv.pack(fill='x', pady=8)
        ttk.Button(sv, text='Save into mod', command=self.save_to_mod).pack(fill='x', pady=1)
        ttk.Button(sv, text='Save as...', command=self.save_as).pack(fill='x', pady=1)
        ttk.Label(right, text='Tip: "Edit in Paint" uses magenta\n(255,0,255) for transparent and\n'
                              'purple (128,0,128) for shadow.\nPlayer-1 blue becomes player colour.',
                  foreground='#555', justify='left').pack(anchor='w', pady=6)
        self.update_game_label()

    def _row(self, parent, label, make_widget):
        f = ttk.Frame(parent)
        f.pack(fill='x', pady=1)
        ttk.Label(f, text=label, width=12).pack(side='left')
        make_widget(f).pack(side='left')

    def update_game_label(self):
        g = self.game_dir or 'NOT FOUND - click "Set game folder"'
        self.game_label.config(text=f'Game: {g}   |   Palette: {self.palette_name}')

    # ------------------------------------------------------------- files
    def current_dir(self):
        s = self.source.get()
        if s == 'game':
            return os.path.join(self.game_dir, 'resources', '_common', 'drs', 'graphics') if self.game_dir else None
        if s == 'mod':
            return MOD_GRAPHICS
        return self.other_dir

    def refresh_files(self):
        d = self.current_dir()
        self.files = []
        if d and os.path.isdir(d):
            self.files = sorted((f for f in os.listdir(d) if f.lower().endswith('.slp')), key=slp_sort_key)
        elif self.source.get() == 'game':
            self.info.config(text='Game folder not found. Click "Set game folder..." and pick the Age2HD folder.')
        mod_files = set(os.listdir(MOD_GRAPHICS)) if os.path.isdir(MOD_GRAPHICS) else set()
        self.mod_files = {f.lower() for f in mod_files}
        self.fill_list()

    def fill_list(self):
        q = self.filter_text.get().strip().lower()
        self.shown = [f for f in self.files if q in f.lower()]
        self.listbox.delete(0, 'end')
        for f in self.shown:
            mark = '* ' if f.lower() in self.mod_files else '   '
            self.listbox.insert('end', mark + f)
        self.count_label.config(text=f'{len(self.shown)} of {len(self.files)} files')

    def pick_other(self):
        d = filedialog.askdirectory(title='Folder with .slp files')
        if d:
            self.other_dir = d
        self.refresh_files()

    def pick_game(self):
        d = filedialog.askdirectory(title='Select the Age2HD folder (the one that contains "resources")')
        if not d:
            return
        if not _valid_game(d):
            messagebox.showerror('Not the game folder',
                                 'That folder has no resources\\_common\\drs inside.\n'
                                 'Pick ...\\steamapps\\common\\Age2HD')
            return
        self.game_dir = d
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            f.write(d)
        self.load_palette()
        self.update_game_label()
        self.source.set('game')
        self.refresh_files()

    def on_select(self, _e=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        if not self.confirm_discard():
            return
        self.open_slp(os.path.join(self.current_dir(), self.shown[sel[0]]))

    def open_slp(self, path):
        try:
            s = slplib.SLP.load(path)
        except Exception as ex:
            messagebox.showerror('Cannot open', f'{os.path.basename(path)}:\n{ex}')
            return
        self.slp = s
        self.slp_path = path
        self.dirty = False
        self._cache.clear()
        self.stop()
        self.frame_idx.set(0)
        self.update_scale()
        self.redraw()

    def confirm_discard(self):
        if self.dirty:
            return messagebox.askyesno('Unsaved changes', 'Discard unsaved changes to this sprite?')
        return True

    def on_close(self):
        if self.confirm_discard():
            self.destroy()

    # ------------------------------------------------------------ playback
    def update_scale(self):
        n = len(self.slp.frames) if self.slp else 1
        self.scale.config(to=max(0, n - 1))

    def frame_range(self):
        n = len(self.slp.frames)
        fpd = self.fpd.get() if self.fpd.get() > 0 else n
        start = min(self.direction.get() * fpd, max(0, n - 1))
        return start, min(n, start + fpd)

    def on_direction(self):
        if self.slp:
            self.set_frame(self.frame_range()[0])

    def set_frame(self, i):
        if not self.slp:
            return
        i = max(0, min(i, len(self.slp.frames) - 1))
        self.frame_idx.set(i)
        self.scale.set(i)
        self.redraw()

    def step(self, d):
        if not self.slp:
            return
        a, b = self.frame_range()
        i = self.frame_idx.get() + d
        if i >= b:
            i = a
        if i < a:
            i = b - 1
        self.set_frame(i)

    def toggle_play(self):
        if self.playing:
            self.stop()
        else:
            self.playing = True
            self.play_btn.config(text='Pause')
            self.tick()

    def stop(self):
        self.playing = False
        self.play_btn.config(text='Play')

    def tick(self):
        if not self.playing or not self.slp:
            return
        self.step(1)
        self.after(int(1000 / max(1, self.fps.get())), self.tick)

    # ------------------------------------------------------------ drawing
    def player_no(self):
        return PLAYERS.index(self.player.get()) + 1

    def zoom_factor(self):
        return int(self.zoom.get().rstrip('x'))

    def render(self, i):
        key = (i, self.player_no(), self.show_shadow.get(), self.show_outline.get())
        if key not in self._cache:
            fr = self.slp.frames[i]
            self._cache[key] = slplib.frame_to_image(
                fr, self.palette, self.player_no(),
                shadow_alpha=110 if self.show_shadow.get() else 0,
                show_outline=self.show_outline.get())
        return self._cache[key]

    def redraw(self, clear_cache=False):
        if clear_cache:
            self._cache.clear()
        c = self.canvas
        c.delete('all')
        bgname = self.bg.get()
        rgb = BACKGROUNDS.get(bgname)
        c.config(bg='#%02x%02x%02x' % rgb if rgb else '#bbbbbb')
        if not self.slp or not self.slp.frames:
            self.info.config(text='Pick a sprite on the left.' if not self.slp else 'This SLP has no frames.')
            return
        i = self.frame_idx.get()
        fr = self.slp.frames[i]
        z = self.zoom_factor()
        img = self.render(i)
        if rgb is None:
            bg = _checker(img.size)
            bg.alpha_composite(img)
            img = bg
        if z != 1:
            img = img.resize((fr.width * z, fr.height * z), Image.NEAREST)
        cw, ch = max(c.winfo_width(), 1), max(c.winfo_height(), 1)
        ox = max(10, (cw - img.width) // 2)
        oy = max(10, (ch - img.height) // 2)
        self._offset = (ox, oy)
        self._tkimg = ImageTk.PhotoImage(img)
        c.create_image(ox, oy, image=self._tkimg, anchor='nw')
        c.create_rectangle(ox - 1, oy - 1, ox + img.width, oy + img.height, outline='#ffffff', dash=(2, 3))
        if self.show_hotspot.get():
            hx, hy = ox + fr.hotspot[0] * z, oy + fr.hotspot[1] * z
            c.create_line(hx - 12, hy, hx + 13, hy, fill='#ff2020', width=2)
            c.create_line(hx, hy - 12, hx, hy + 13, fill='#ff2020', width=2)
        c.config(scrollregion=(0, 0, max(cw, img.width + 2 * ox), max(ch, img.height + 2 * oy)))
        name = os.path.basename(self.slp_path) if self.slp_path else '(new sprite)'
        star = ' *UNSAVED*' if self.dirty else ''
        mode = '   >> CLICK THE IMAGE TO PLACE THE HOTSPOT <<' if self.hotspot_mode else ''
        self.info.config(text=f'{name}{star}   frame {i + 1}/{len(self.slp.frames)}   '
                              f'{fr.width}x{fr.height} px   hotspot {fr.hotspot}{mode}')
        self.title(f'SLP Studio - {name}{star}')

    # ------------------------------------------------------------- editing
    def need_slp(self):
        if not self.slp:
            messagebox.showinfo('No sprite', 'Open a sprite first.')
            return False
        return True

    def mark_dirty(self):
        self.dirty = True
        self._cache.clear()
        self.update_scale()
        self.redraw()

    def start_hotspot(self):
        if self.need_slp():
            self.hotspot_mode = True
            self.redraw()

    def on_canvas_click(self, e):
        if not self.hotspot_mode or not self.slp:
            return
        z = self.zoom_factor()
        x = int((self.canvas.canvasx(e.x) - self._offset[0]) // z)
        y = int((self.canvas.canvasy(e.y) - self._offset[1]) // z)
        self.slp.frames[self.frame_idx.get()].hotspot = (x, y)
        if self.slp.frames and messagebox.askyesno('Hotspot', f'Hotspot set to {x},{y}.\n'
                                                               'Use the same hotspot for ALL frames?'):
            for f in self.slp.frames:
                f.hotspot = (x, y)
        self.hotspot_mode = False
        self.mark_dirty()

    def _png_to_frame(self, path, hotspot=None):
        img = Image.open(path)
        return slplib.image_to_frame(img, self.palette, hotspot=hotspot)

    def replace_frame(self):
        if not self.need_slp():
            return
        p = filedialog.askopenfilename(filetypes=[('Images', '*.png *.bmp *.gif *.tga'), ('All', '*.*')])
        if not p:
            return
        old = self.slp.frames[self.frame_idx.get()]
        fr = self._png_to_frame(p, old.hotspot)
        fr.properties = old.properties
        self.slp.frames[self.frame_idx.get()] = fr
        self.mark_dirty()

    def add_frame(self):
        if not self.slp:
            self.slp = slplib.SLP()
            self.slp_path = None
        p = filedialog.askopenfilename(filetypes=[('Images', '*.png *.bmp *.gif *.tga'), ('All', '*.*')])
        if not p:
            return
        hs = self.slp.frames[self.frame_idx.get()].hotspot if self.slp.frames else None
        self.slp.frames.insert(self.frame_idx.get() + 1 if self.slp.frames else 0, self._png_to_frame(p, hs))
        self.mark_dirty()
        self.set_frame(self.frame_idx.get() + 1 if len(self.slp.frames) > 1 else 0)

    def delete_frame(self):
        if not self.need_slp() or len(self.slp.frames) <= 1:
            messagebox.showinfo('Delete frame', 'A sprite needs at least one frame.')
            return
        del self.slp.frames[self.frame_idx.get()]
        self.frame_idx.set(min(self.frame_idx.get(), len(self.slp.frames) - 1))
        self.mark_dirty()

    def edit_external(self):
        if not self.need_slp():
            return
        fr = self.slp.frames[self.frame_idx.get()]
        d = tempfile.mkdtemp(prefix='slpstudio_')
        self.edit_tmp = (os.path.join(d, 'frame_edit.png'), self.frame_idx.get())
        slplib.frame_to_keyed_image(fr, self.palette, 1).save(self.edit_tmp[0])
        try:
            os.startfile(self.edit_tmp[0], 'edit')     # Windows: opens MS Paint (or your editor)
        except Exception:
            try:
                os.startfile(self.edit_tmp[0])
            except Exception:
                messagebox.showinfo('Edit', f'Open this file in your image editor:\n{self.edit_tmp[0]}')
        messagebox.showinfo('Edit in Paint',
                            'Edit the image, SAVE it (keep PNG), then click\n"Re-import edited frame".\n\n'
                            'Magenta = transparent, purple = shadow,\nplayer-1 blue = player colour.')

    def reimport_external(self):
        if not self.edit_tmp or not self.slp:
            messagebox.showinfo('Re-import', 'Use "Edit in Paint..." first.')
            return
        path, idx = self.edit_tmp
        old = self.slp.frames[idx]
        fr = self._png_to_frame(path, old.hotspot)
        fr.properties = old.properties
        self.slp.frames[idx] = fr
        self.frame_idx.set(idx)
        self.mark_dirty()

    # ------------------------------------------------------ import/export
    def base_name(self):
        return os.path.splitext(os.path.basename(self.slp_path))[0] if self.slp_path else 'sprite'

    def export_frame(self):
        if not self.need_slp():
            return
        i = self.frame_idx.get()
        p = filedialog.asksaveasfilename(defaultextension='.png', initialfile=f'{self.base_name()}_{i:03d}.png',
                                         filetypes=[('PNG', '*.png')])
        if p:
            slplib.frame_to_image(self.slp.frames[i], self.palette, self.player_no()).save(p)

    def export_all(self):
        if not self.need_slp():
            return
        d = filedialog.askdirectory(title='Folder to export frames into')
        if not d:
            return
        d = os.path.join(d, self.base_name())
        os.makedirs(d, exist_ok=True)
        meta = {'source': os.path.basename(self.slp_path or ''), 'frames': []}
        for i, fr in enumerate(self.slp.frames):
            name = f'frame_{i:03d}.png'
            slplib.frame_to_image(fr, self.palette, 1).save(os.path.join(d, name))
            meta['frames'].append({'file': name, 'hotspot': list(fr.hotspot), 'properties': fr.properties})
        with open(os.path.join(d, 'frames.json'), 'w') as f:
            json.dump(meta, f, indent=1)
        messagebox.showinfo('Exported', f'{len(self.slp.frames)} frames written to\n{d}\n\n'
                                        'Edit them, then use "New SLP from PNG folder".')

    def import_folder(self):
        if not self.confirm_discard():
            return
        d = filedialog.askdirectory(title='Folder with frame PNGs (and optional frames.json)')
        if not d:
            return
        meta_path = os.path.join(d, 'frames.json')
        frames = []
        if os.path.isfile(meta_path):
            meta = json.load(open(meta_path))
            for m in meta['frames']:
                fr = self._png_to_frame(os.path.join(d, m['file']), tuple(m.get('hotspot', (0, 0))))
                fr.properties = m.get('properties', 0x18)
                frames.append(fr)
        else:
            for name in sorted(f for f in os.listdir(d) if f.lower().endswith('.png')):
                frames.append(self._png_to_frame(os.path.join(d, name)))
        if not frames:
            messagebox.showerror('Import', 'No PNG files found.')
            return
        self.slp = slplib.SLP(frames)
        self.slp_path = None
        self.frame_idx.set(0)
        self.mark_dirty()
        messagebox.showinfo('Imported', f'{len(frames)} frames imported. Use "Save into mod" or "Save as".')

    def save_to_mod(self):
        if not self.need_slp():
            return
        from tkinter import simpledialog
        name = os.path.basename(self.slp_path) if self.slp_path else ''
        name = simpledialog.askstring('Save into mod', 'File name in the mod (graphic id, e.g. 2275.slp):',
                                      initialvalue=name or '.slp', parent=self)
        if not name:
            return
        if not name.lower().endswith('.slp'):
            name += '.slp'
        os.makedirs(MOD_GRAPHICS, exist_ok=True)
        target = os.path.join(MOD_GRAPHICS, name)
        if os.path.exists(target) and os.path.abspath(target) != os.path.abspath(self.slp_path or ''):
            if not messagebox.askyesno('Overwrite?', f'{name} already exists in the mod. Overwrite it?'):
                return
        self._write(target)

    def save_as(self):
        if not self.need_slp():
            return
        p = filedialog.asksaveasfilename(defaultextension='.slp', initialdir=MOD_GRAPHICS,
                                         initialfile=os.path.basename(self.slp_path or 'sprite.slp'),
                                         filetypes=[('SLP sprite', '*.slp')])
        if p:
            self._write(p)

    def _write(self, path):
        game_gfx = os.path.join(self.game_dir, 'resources') if self.game_dir else None
        if game_gfx and os.path.abspath(path).lower().startswith(os.path.abspath(game_gfx).lower()):
            messagebox.showerror('Not allowed', 'SLP Studio never writes into the game folder.\n'
                                                'Save into the mod; install_mod.bat copies it over safely.')
            return
        try:
            self.slp.save(path)
        except Exception as ex:
            messagebox.showerror('Save failed', str(ex))
            return
        self.slp_path = path
        self.dirty = False
        self.refresh_files()
        self.redraw()
        messagebox.showinfo('Saved', f'Saved {os.path.basename(path)}')


def _checker(size, cell=8):
    tile = Image.new('RGBA', (cell * 2, cell * 2), (200, 200, 200, 255))
    tile.paste((150, 150, 150, 255), (cell, 0, cell * 2, cell))
    tile.paste((150, 150, 150, 255), (0, cell, cell, cell * 2))
    img = Image.new('RGBA', size)
    for y in range(0, size[1], cell * 2):
        for x in range(0, size[0], cell * 2):
            img.paste(tile, (x, y))
    return img


if __name__ == '__main__':
    app = Studio()
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        app.after(100, lambda: app.open_slp(sys.argv[1]))
    app.mainloop()
