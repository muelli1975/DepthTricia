"""Keyboard and modal results for application-owned dialogs."""
from pathlib import Path
import sys
import tkinter as tk
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from depthtricia import app_dialogs as dialogs


class DialogTest(unittest.TestCase):
    def setUp(self):
        try:
            self.window = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.window.destroy)
        self.window.update()

    def drive(self, callback):
        def interact(dialog, window=None):
            self.assertIs(window, dialog)
            callback(dialog)
        return patch.object(dialogs.ActionDialog, 'wait_window', interact)

    def test_first_visible_confirmation(self):
        if __package__:
            from .tk_opening import observe_tk
        else:
            from tk_opening import observe_tk
        for language in ('de', 'en'):
            opened = []
            with self.drive(opened.append), observe_tk(self.window, dialogs.ActionDialog, static=True):
                dialogs.askyesno('Test', 'Example', parent=self.window,
                                 language=language, action=('Löschen', 'Delete'))
            opened.pop().cancel()
            self.window.update()

    def test_confirm_and_cancel_in_either_language(self):
        for language, approved, cancelled in [('de','Löschen','Abbrechen'),('en','Delete','Cancel')]:
            for confirm in (True, False):
                def action(dialog):
                    cancel = dialog.initial_focus
                    accept = cancel.master.children['accept']
                    self.assertEqual(cancel['text'], cancelled)
                    self.assertEqual(accept['text'], approved)
                    (accept if confirm else cancel).invoke()
                with self.drive(action):
                    self.assertEqual(dialogs.askyesno('Test', 'Example', parent=self.window,
                                     language=language, action=('Löschen','Delete')), confirm)

    def test_solid_focus_and_hover_on_dialog_actions(self):
        from tkinter import ttk
        from depthtricia.dialog_buttons import DialogButton

        style = ttk.Style(self.window)
        original = style.theme_use()
        dialogs.configure_dialog_styles(self.window)
        parent = tk.Toplevel(self.window)
        for role in ('Download.Dialog.TButton', 'Dialog.TButton', 'Primary.Dialog.TButton'):
            with self.subTest(role=role):
                button = DialogButton(parent, style=role)
                button.pack()
                self.window.update()
                name = button.cget('style')
                self.assertIn('DialogAction.border', str(style.layout(name)))
                for state, edge, bevel in [
                    ((), '#333333', '#181818'),
                    (('focus',), '#c6a95e', '#181818'),
                    (('active',), '#9c7c38', '#9c7c38'),
                    (('focus', 'active'), '#c6a95e', '#9c7c38'),
                    (('focus', 'active', 'user1'), '#9c7c38', '#9c7c38'),
                    (('disabled', 'active'), '#333333', '#181818'),
                ]:
                    self.assertEqual(style.lookup(name, 'bordercolor', state), edge)
                    for option in ('darkcolor', 'lightcolor'):
                        self.assertEqual(style.lookup(name, option, state), bevel)
        self.assertEqual(style.theme_use(), original)

    def test_return_focus_only_to_an_available_owner_control(self):
        for change in ('keep', 'disable', 'destroy', 'redirect'):
            with self.subTest(change=change):
                button = tk.Button(self.window, text='Start')
                other = tk.Entry(self.window)
                button.pack()
                other.pack()
                self.window.update()
                button.focus_force()
                self.window.update()
                self.assertIs(self.window.focus_get(), button)

                def dismiss(dialog):
                    if change == 'disable':
                        button.configure(state='disabled')
                    elif change == 'destroy':
                        button.destroy()
                    dialog.cancel()
                    if change == 'redirect':
                        other.focus_set()

                with self.drive(dismiss):
                    dialogs.showerror('Test', 'Error', parent=self.window)
                self.window.update()
                expected = {'keep': button, 'redirect': other}.get(change, self.window)
                self.assertIs(self.window.focus_get(), expected)
                if button.winfo_exists():
                    button.destroy()
                other.destroy()

    def test_name_and_escape(self):
        for save in (True, False):
            def action(dialog):
                self.assertIs(dialog.initial_focus, dialog.entry)
                dialog.entry.insert(0, 'Mein Preset')
                dialog.entry.focus_force()
                dialog.update()
                dialog.entry.event_generate('<Return>' if save else '<Escape>')
            with self.drive(action):
                self.assertEqual(dialogs.askstring('Preset', 'Name', parent=self.window,
                                 language='de'), 'Mein Preset' if save else None)


if __name__ == '__main__':
    unittest.main()
