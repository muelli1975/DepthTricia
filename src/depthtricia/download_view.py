"""Bilingual download consent and selection summary for portable applications."""
from . import ui_standard as ui
from .dialog_buttons import DialogButton
import sys
import tkinter as tk
from pathlib import PurePosixPath
from tkinter import font, simpledialog, ttk


def format_size(size, language):
    for divisor, unit in ((10**9, 'GB'), (10**6, 'MB'), (1000, 'kB')):
        if size >= divisor:
            number = f'{size / divisor:.1f}'
            return f'{number.replace(".", ",") if language == "de" else number} {unit}'
    return f'{size} {"Byte" if language == "de" else "bytes"}'


def summary(rows, language):
    sizes = [size for _, size in rows]
    unknown = sizes.count(None)
    total = sum(size for size in sizes if size is not None)
    if not unknown:
        return format_size(total, language)
    if unknown == len(sizes):
        return 'Noch unbekannt' if language == 'de' else 'Size unknown'
    if language == 'de':
        label = 'Komponente unbekannter Größe' if unknown == 1 else 'Komponenten unbekannter Größe'
    else:
        label = 'component of unknown size' if unknown == 1 else 'components of unknown size'
    return f'{format_size(total, language)} + {unknown} {label}'


def component_rows(files):
    """Callers deduplicate by the full catalogue path before formatting labels."""
    rows = []
    for path, size in files.items():
        if size == 0:
            continue
        name = PurePosixPath(path).name
        if name.startswith('cudart-llama-'):
            name = 'CUDA Runtime'
        elif name.startswith('llama-') and name.endswith('.zip'):
            name = 'llama.cpp · ' + ('CUDA' if 'cuda' in name else 'CPU')
        rows.append((name, size))
    return rows


class DownloadList(tk.Frame):
    """Wrap component names at the actual column width and keep the total fixed."""
    def __init__(self, parent, language, height=3, *, preload=True):
        super().__init__(parent, background='#202020')
        from .app_dialogs import configure_dialog_styles
        configure_dialog_styles(self)
        self.language = language
        german = language == 'de'
        self.rows = []
        self.face = font.nametofont('TkDefaultFont', self)
        self.bold = self.face.copy()
        self.bold.configure(weight='bold')
        line = self.face.metrics('linespace')
        self.column = column = tk.Frame(self, background='#202020')
        column.pack(fill='x', padx=ui.GAP_CONTROL, pady=(ui.GAP_LABEL, ui.GAP_LABEL))
        left = ('Ausstehende Downloads' if german else 'Pending downloads') if preload else (
            'Komponente' if german else 'Component')
        tk.Label(column, text=left, font=self.bold, background='#202020',
                 foreground='#c6a95e', anchor='w', padx=0, borderwidth=0).pack(side='left')
        tk.Label(column, text='Downloadgröße' if german else 'Download size', font=self.bold,
                 background='#202020', foreground='#c6a95e', padx=0, borderwidth=0).pack(side='right')
        area = tk.Frame(self, background='#181818')
        area.pack(fill='x')
        self.canvas = tk.Canvas(area, bg='#181818', highlightthickness=0, borderwidth=0,
                                height=6+(line + 5)*height, width=self.face.measure('0')*45,
                                takefocus=True, yscrollincrement=max(1,line//2))
        self.bar = ttk.Scrollbar(area, orient='vertical', command=self.canvas.yview, style='Dialog.Vertical.TScrollbar')
        self.canvas.pack(side='left', fill='both', expand=True)
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.canvas.bind('<Configure>', lambda _: self.draw())
        for event, units in (('<Up>',-1),('<Down>',1),('<Button-4>',-3),('<Button-5>',3)):
            self.canvas.bind(event, lambda _, units=units: self.scroll(units))
        self.canvas.bind('<MouseWheel>', lambda e: self.scroll(-3 if e.delta > 0 else 3))
        self.total = tk.Label(self, anchor='e', justify='right', font=self.bold,
                              bg='#202020', fg='#f2f2f2', padx=0, borderwidth=0)
        self.total.pack(fill='x', padx=ui.GAP_CONTROL, pady=(ui.GAP_LABEL, ui.GAP_LABEL))
        self.update_rows([])

    def scroll(self, units):
        self.canvas.yview_scroll(units, 'units')
        return 'break'

    def draw(self):
        canvas = self.canvas
        width = canvas.winfo_width()
        if width < 10:
            return
        german = self.language == 'de'
        unknown = 'Größe unbekannt' if german else 'Size unknown'
        amounts = [unknown if size is None else format_size(size,self.language) for _,size in self.rows]
        size_width = max((self.face.measure(text) for text in amounts), default=0)
        height = canvas.winfo_height()

        def paint(available):
            canvas.delete('all')
            name_width = max(1, available - size_width - 28)
            y = 3
            for (name, _), amount in zip(self.rows, amounts):
                item = canvas.create_text(8, y, text=name, width=name_width, font=self.face,
                                          fill='#f2f2f2', anchor='nw', tags='name')
                number = canvas.create_text(available-8, y, text=amount, font=self.face,
                                            fill='#f2f2f2', anchor='ne', tags='amount')
                y = max(canvas.bbox(item)[3],canvas.bbox(number)[3]) + 4
            return y

        # Measure at the full width first. A scrollbar must never make itself
        # necessary by taking space away from an otherwise fitting file name.
        end = paint(width)
        gutter = self.bar.winfo_reqwidth() if end > height else 0
        if gutter:
            self.bar.place(relx=1, y=0, relheight=1, anchor='ne')
            self.bar.lift()
            end = paint(width - gutter)
        else:
            self.bar.place_forget()
            canvas.yview_moveto(0)
        self.column.pack_configure(padx=(ui.GAP_CONTROL, 8 + gutter))
        self.total.pack_configure(padx=(ui.GAP_CONTROL, 8 + gutter))
        self.total.configure(wraplength=max(1, width - gutter - 16))
        canvas.configure(scrollregion=(0, 0, width, max(end, height)))

    def update_rows(self, rows):
        if self.rows != rows:
            self.rows = list(rows)
            self.canvas.yview_moveto(0)
            self.draw()
        prefix = 'Download gesamt' if self.language == 'de' else 'Total download'
        self.total.configure(text=f'{prefix}   {summary(rows, self.language)}')


def refresh_download_caption(window):
    """Refresh this dialog's native frame on older Windows compositors."""
    if sys.platform != 'win32' or sys.getwindowsversion().build >= 22000:
        return
    import ctypes
    from ctypes import wintypes
    from .titlebar import restyle_tk_titlebar

    def refresh():
        if not window.winfo_ismapped() or not restyle_tk_titlebar(window):
            return
        hwnd = int(window.tk.call('wm', 'frame', window._w), 0)
        user = ctypes.WinDLL('user32', winmode=0x00000800)
        user.GetActiveWindow.restype = wintypes.HWND
        message = user.SendMessageW
        message.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        message.restype = wintypes.LPARAM
        # WM_NCACTIVATE redraws the non-client area without moving keyboard focus.
        active = user.GetActiveWindow() == hwnd
        if active:
            message(hwnd, 0x0086, 0, 0)
        message(hwnd, 0x0086, int(active), 0)

    pending = None

    def schedule(event):
        nonlocal pending
        if event.widget is window:
            if pending is not None:
                window.after_cancel(pending)
            # The shared titlebar handler repeats its repaint after 100 ms.
            pending = window.after(125, refresh)

    def cancel(event):
        if event.widget is window and pending is not None:
            window.after_cancel(pending)

    window.bind('<Map>', schedule, add='+')
    window.bind('<FocusIn>', schedule, add='+')
    window.bind('<Destroy>', cancel, add='+')


class DownloadDialog(ui.DialogPlacement, simpledialog.Dialog):
    def __init__(self, parent, rows, language, note=''):
        self.rows = rows
        self.language = language
        self.note = note
        self.german = language == 'de'
        title = ('Download erforderlich' if self.german else 'Download required') if rows else (
            'Lokale Pakete einrichten' if self.german else 'Set up local packages')
        previous = parent.grab_current()
        try:
            super().__init__(parent, title)
        finally:
            if previous is not None and previous.winfo_exists():
                previous.grab_set()

    def body(self, master):
        from .titlebar import set_program_icon
        set_program_icon(self)
        from .app_dialogs import configure_dialog_styles
        configure_dialog_styles(self)
        refresh_download_caption(self)
        self.configure(background='#202020')
        master.configure(background='#202020')
        text = ('Für diesen Auftrag müssen folgende Komponenten heruntergeladen werden.' if self.german else
                'The following components must be downloaded for this job.') if self.rows else (
                'Die vorhandenen Dateien müssen für diesen Auftrag eingerichtet werden.' if self.german else
                'The existing files must be set up for this job.')
        tk.Label(master, text=text, wraplength=480, justify='left', anchor='w',
                 bg='#202020', fg='#f2f2f2').pack(fill='x', padx=ui.GAP_CONTROL, pady=ui.HALF_CONTROL)
        if self.rows:
            listing = DownloadList(master, self.language, height=max(3, min(7, len(self.rows))), preload=False)
            listing.pack(fill='both', expand=True, padx=ui.GAP_CONTROL)
            listing.update_rows(self.rows)
        if self.note:
            tk.Label(master, text=self.note, wraplength=480, justify='left', bg='#202020',
                     fg='#b8b8b8').pack(anchor='w', padx=ui.GAP_CONTROL, pady=ui.HALF_CONTROL)

    def buttonbox(self):
        actions = tk.Frame(self, bg='#202020')
        actions.pack(fill='x', padx=ui.INSET, pady=ui.GAP_CONTROL)
        text = ('Herunterladen und starten' if self.german else 'Download and start') if self.rows else (
                'Einrichten und starten' if self.german else 'Set up and start')
        cancel = DialogButton(actions, text='Abbrechen' if self.german else 'Cancel', command=self.cancel)
        accept = DialogButton(actions, text=text, command=self.ok)
        accept.pack(side='right')
        cancel.pack(side='right', padx=ui.HALF_CONTROL)
        self.initial_focus = cancel
        self.bind('<Escape>', self.cancel)

    def apply(self):
        self.result = True


def confirm(parent, rows, language, note=''):
    return bool(DownloadDialog(parent, rows, language, note).result)
