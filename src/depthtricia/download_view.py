"""Bilingual download consent and selection summary for portable applications."""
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


class DownloadList(ttk.Frame):
    def __init__(self, parent, language, height=3):
        super().__init__(parent)
        self.language = language
        german = language == 'de'
        self.table = ttk.Treeview(self, columns=('component', 'size'), show='headings',
                                  height=height, selectmode='browse', takefocus=True)
        self.table.heading('component', text='Komponente' if german else 'Component', anchor='w')
        self.table.heading('size', text='Downloadgröße' if german else 'Download size', anchor='e')
        self.table.column('component', anchor='w', width=290, minwidth=100)
        self.table.column('size', anchor='e', width=135, stretch=False)
        self.table.grid(row=0, column=0, sticky='nsew')
        scroll = ttk.Scrollbar(self, orient='vertical', command=self.table.yview)
        scroll.grid(row=0, column=1, sticky='ns')
        self.table.configure(yscrollcommand=scroll.set)
        self.columnconfigure(0, weight=1)
        self.total_font = font.nametofont('TkDefaultFont', self).copy()
        self.total_font.configure(weight='bold')
        self.total = ttk.Label(self, anchor='e', font=self.total_font)
        self.total.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(3, 0))

    def update_rows(self, rows):
        german = self.language == 'de'
        self.table.delete(*self.table.get_children())
        for label, size in rows:
            amount = ('Größe unbekannt' if german else 'Size unknown') if size is None else format_size(size, self.language)
            self.table.insert('', 'end', values=(label, amount))
        prefix = 'Download gesamt' if german else 'Total download'
        self.total.configure(text=f'{prefix}   {summary(rows, self.language)}')


class DownloadDialog(simpledialog.Dialog):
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
        self.configure(background='#202020')
        master.configure(background='#202020')
        text = ('Für diesen Auftrag müssen folgende Komponenten heruntergeladen werden.' if self.german else
                'The following components must be downloaded for this job.') if self.rows else (
                'Die vorhandenen Dateien müssen für diesen Auftrag eingerichtet werden.' if self.german else
                'The existing files must be set up for this job.')
        tk.Label(master, text=text, wraplength=480, justify='left', anchor='w',
                 bg='#202020', fg='#f2f2f2').pack(fill='x', padx=8, pady=6)
        if self.rows:
            listing = DownloadList(master, self.language, height=min(7, len(self.rows)))
            listing.pack(fill='both', expand=True, padx=8)
            listing.update_rows(self.rows)
        if self.note:
            tk.Label(master, text=self.note, wraplength=480, justify='left', bg='#202020',
                     fg='#b8b8b8').pack(anchor='w', padx=8, pady=5)

    def buttonbox(self):
        actions = tk.Frame(self, bg='#202020')
        actions.pack(fill='x', padx=12, pady=8)
        text = ('Herunterladen und starten' if self.german else 'Download and start') if self.rows else (
                'Einrichten und starten' if self.german else 'Set up and start')
        ttk.Button(actions, text=text, command=self.ok).pack(side='right')
        cancel = ttk.Button(actions, text='Abbrechen' if self.german else 'Cancel', command=self.cancel)
        cancel.pack(side='right', padx=6)
        self.initial_focus = cancel
        self.bind('<Escape>', self.cancel)

    def apply(self):
        self.result = True


def confirm(parent, rows, language, note=''):
    return bool(DownloadDialog(parent, rows, language, note).result)
