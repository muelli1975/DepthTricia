from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from depthtricia import download_view

"""Regression checks for localized transfer totals and explicit consent."""
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch


def assert_dark_caption(window):
    """Sample the visible native caption after Windows finishes painting it."""
    import ctypes
    from ctypes import wintypes
    import time
    window.lift()
    window.update()
    user = ctypes.WinDLL('user32')
    hwnd = wintypes.HWND(int(window.tk.call('wm', 'frame', window._w), 0))
    user.SetForegroundWindow(hwnd)
    for _ in range(12):
        window.update()
        time.sleep(.04)
    rect = wintypes.RECT()
    assert user.GetWindowRect(hwnd, ctypes.byref(rect))
    y = (rect.top + window.winfo_rooty()) // 2
    user.GetDC.restype = wintypes.HDC
    dc = user.GetDC(None)
    assert dc
    try:
        gdi = ctypes.WinDLL('gdi32')
        gdi.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
        gdi.GetPixel.restype = wintypes.DWORD
        colors = [gdi.GetPixel(dc, rect.left + (rect.right-rect.left)*pct//100, y)
                  for pct in range(45, 70)]
        assert all(rgb != 0xffffffff for rgb in colors)
        assert sum(max(rgb & 255, (rgb >> 8) & 255, (rgb >> 16) & 255) <= 64
                   for rgb in colors) > len(colors)//2, colors
    finally:
        user.ReleaseDC(None, wintypes.HDC(dc))


def check_dialogs(view):
    class DownloadTest(unittest.TestCase):
        @unittest.skipUnless(__import__('sys').platform == 'win32', 'native Windows caption')
        def test_native_download_caption(self):
            from depthtricia.titlebar import install_tk_titlebars
            root = tk.Tk()
            self.addCleanup(root.destroy)
            install_tk_titlebars(root)
            root.update()
            def drive(dialog, window):
                assert_dark_caption(dialog)
                dialog.cancel()
            with patch.object(view.DownloadDialog, 'wait_window', drive):
                self.assertFalse(view.confirm(root, [('Model', 2000)], 'de'))

        def test_amounts(self):
            self.assertEqual(view.format_size(999, 'de'), '999 Byte')
            self.assertEqual(view.format_size(1000, 'de'), '1,0 kB')
            self.assertEqual(view.format_size(1_000_000, 'en'), '1.0 MB')
            rows = [('Qwen', 2707513696), ('llama.cpp', 377856069), ('CUDA', 391443627)]
            self.assertEqual(view.summary(rows, 'de'), '3,5 GB')
            self.assertEqual(view.summary([('runtime', None)], 'de'), 'Noch unbekannt')
            self.assertEqual(view.summary([('model', 1200000), ('runtime', None)], 'en'),
                             '1.2 MB + 1 component of unknown size')

        def test_dialog_actions(self):
            root = tk.Tk()
            self.addCleanup(root.destroy)
            root.update()
            for lang in ('de', 'en'):
                for rows in ([], [('Runtime', None), ('Model', 1200000)]):
                    for approve in (True, False):
                        def drive(dialog, window):
                            actions = dialog.initial_focus.master
                            cancel, accept = actions.winfo_children()
                            self.assertIs(cancel, dialog.initial_focus)
                            expected = (('Herunterladen und starten', 'Download and start') if rows else
                                        ('Einrichten und starten', 'Set up and start'))
                            self.assertEqual(accept.cget('text'), expected[lang == 'en'])
                            self.assertIsInstance(cancel, ttk.Button)
                            (accept if approve else cancel).invoke()
                        with patch.object(view.DownloadDialog, 'wait_window', drive):
                            self.assertEqual(view.confirm(root, rows, lang), approve)
        def test_scrollbar_only_for_overflow_and_amounts_align(self):
            root = tk.Tk()
            self.addCleanup(root.destroy)
            root.geometry('470x400')
            short = [('Modell', 6938040682), ('Laufzeit', 2054382457), ('Entpacker', 600064)]
            for lang in ('de', 'en'):
                panel = view.DownloadList(root, lang)
                panel.pack(fill='x')
                for rows, overflow in ((short, False), (short * 7, True), (short[:1], False), ([],False)):
                    panel.update_rows(rows)
                    root.update()
                    self.assertEqual(bool(panel.bar.winfo_ismapped()), overflow)
                    if overflow:
                        self.assertEqual(panel.bar.winfo_rootx() + panel.bar.winfo_width(),
                                         panel.canvas.winfo_rootx() + panel.canvas.winfo_width())
                    else:
                        self.assertEqual(panel.canvas.yview(), (0.0, 1.0))
                    heading = panel.column.winfo_children()[-1]
                    right = heading.winfo_rootx() + heading.winfo_width()
                    self.assertEqual(panel.total.winfo_rootx() + panel.total.winfo_width(), right)
                    for number in panel.canvas.find_withtag('amount'):
                        self.assertEqual(panel.canvas.winfo_rootx() + panel.canvas.coords(number)[0], right)
                panel.destroy()

        def test_wrapped_names_and_fixed_total(self):
            root = tk.Tk()
            self.addCleanup(root.destroy)
            rows = [('Gemeinsame Laufzeit · ' + 'checkpoint-extension_1234567890' * 4, None)]
            rows.extend((f'Component {i}', 1500000+i) for i in range(26))
            for language in ('de', 'en'):
                for scale in (1.0, 1.5, 2.0):
                    root.tk.call('tk', 'scaling', scale)
                    for width in (410, 650):
                        root.geometry(f'{width}x420')
                        panel = view.DownloadList(root, language)
                        panel.pack(fill='x')
                        panel.update_rows(rows)
                        root.update()
                        names, amounts = [panel.canvas.find_withtag(t) for t in ('name','amount')]
                        self.assertEqual(len(names),len(rows))
                        self.assertEqual(len(amounts),len(rows))
                        for name, amount in zip(names,amounts):
                            left = panel.canvas.bbox(name)
                            right = panel.canvas.bbox(amount)
                            self.assertGreaterEqual(left[0],0)
                            self.assertLess(left[2], right[0])
                            self.assertLessEqual(right[2],panel.canvas.winfo_width())
                        first = panel.canvas.bbox(names[0])
                        self.assertGreater(first[3]-first[1],panel.face.metrics('linespace'))
                        y = panel.total.winfo_rooty()
                        panel.canvas.yview_moveto(1)
                        root.update()
                        self.assertLess(panel.canvas.canvasy(0),panel.canvas.bbox(names[-1])[3])
                        self.assertGreaterEqual(panel.canvas.canvasy(panel.canvas.winfo_height()),panel.canvas.bbox(names[-1])[3])
                        self.assertEqual(panel.total.winfo_rooty(),y)
                        self.assertLessEqual(y+panel.total.winfo_height(),root.winfo_rooty()+root.winfo_height())
                        panel.destroy()

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(DownloadTest)
    return unittest.TextTestRunner().run(suite).wasSuccessful()

if __name__ == '__main__':
    sys.exit(0 if check_dialogs(download_view) else 1)
