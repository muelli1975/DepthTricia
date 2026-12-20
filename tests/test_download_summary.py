from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from depthtricia import download_view

"""Regression checks for localized transfer totals and explicit consent."""
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch


def check_dialogs(view):
    class DownloadTest(unittest.TestCase):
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
                            accept, cancel = actions.winfo_children()
                            expected = (('Herunterladen und starten', 'Download and start') if rows else
                                        ('Einrichten und starten', 'Set up and start'))
                            self.assertEqual(accept.cget('text'), expected[lang == 'en'])
                            self.assertIsInstance(cancel, ttk.Button)
                            (accept if approve else cancel).invoke()
                        with patch.object(view.DownloadDialog, 'wait_window', drive):
                            self.assertEqual(view.confirm(root, rows, lang), approve)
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
