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
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(DownloadTest)
    return unittest.TextTestRunner().run(suite).wasSuccessful()

if __name__ == '__main__':
    sys.exit(0 if check_dialogs(download_view) else 1)
