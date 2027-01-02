"""Exercise the real GUI without importing a model or downloading anything."""
from dataclasses import asdict
from pathlib import Path
import tempfile



def check_opening(window, icon_path):
    """Check the opening frame and repeat after CTk's delayed icon timer."""
    import sys
    if sys.platform != 'win32':
        return
    import ctypes
    from ctypes import wintypes
    import tkinter as tk

    user = ctypes.windll.user32
    gdi = ctypes.windll.gdi32
    class IconInfo(ctypes.Structure):
        _fields_ = [('icon', wintypes.BOOL), ('x', wintypes.DWORD), ('y', wintypes.DWORD),
                    ('mask', wintypes.HBITMAP), ('color', wintypes.HBITMAP)]
    user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.SendMessageW.restype = ctypes.c_ssize_t
    user.GetIconInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(IconInfo)]
    gdi.GetBitmapBits.argtypes = [wintypes.HBITMAP, wintypes.LONG, ctypes.c_void_p]
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]

    def pixels(widget, size):
        frame = int(str(widget.tk.call('wm', 'frame', widget)), 0)
        handle = user.SendMessageW(frame, 0x7f, size, 0)  # WM_GETICON
        info = IconInfo()
        assert handle and user.GetIconInfo(handle, ctypes.byref(info)), 'Missing window icon'
        try:
            count = gdi.GetBitmapBits(info.color, 0, None)
            assert count > 0
            bits = ctypes.create_string_buffer(count)
            assert gdi.GetBitmapBits(info.color, count, bits) == count
            return bits.raw
        finally:
            gdi.DeleteObject(info.color)
            gdi.DeleteObject(info.mask)

    window.update_idletasks()
    first_geometry = window.geometry()
    first_icons = [pixels(window, i) for i in (0, 1)]
    reference = tk.Toplevel(window.master)
    reference.withdraw()
    try:
        reference.iconbitmap(str(icon_path))
        assert first_icons == [pixels(reference, i) for i in (0, 1)], 'Wrong opening icon'
    finally:
        reference.destroy()
    elapsed = tk.BooleanVar(window, False)
    window.after(350, lambda: elapsed.set(True))
    window.wait_variable(elapsed)
    assert window.geometry() == first_geometry, (window.geometry(), first_geometry)
    assert [pixels(window, i) for i in (0, 1)] == first_icons, 'Icon changed after opening'


def check_actions(app, directory, locale):
    from .download_view import DownloadDialog, confirm
    import tkinter as tk

    def snapshot(w):
        return w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()

    def surface(w, expected):
        canvas = w._canvas
        actual = (canvas.itemcget("inner_parts", "fill"),
                  canvas.itemcget("standard04", "outline"), w._text_label.cget("fg"))
        assert actual == expected, (actual, expected)
        assert len(canvas.find_withtag("standard04")) == 1

    footer = app.start_button, app.cancel_button
    geometry = [snapshot(w) for w in footer]
    from .theme import INPUT_BG, BORDER, RADIUS_CONTROL, RADIUS_PANEL, PANEL
    panels = [w for w in app.main_area.winfo_children()
              if hasattr(w, "_fg_color") and w.cget("fg_color") == PANEL]
    assert len(panels) == 3, panels
    assert all(w.cget("corner_radius") == RADIUS_PANEL == 0 for w in panels)
    checks = app.use_depth_cache_check, app.input_subfolder_check, app.original_size_check
    selected = [w.get() for w in checks]
    for running in (False, True, False):
        app._set_processing_controls(running)
        app.update()
        for w in (*footer, app.clear_temp_button):
            w._canvas.event_generate("<Leave>")
        app.update()
        assert [snapshot(w) for w in footer] == geometry
        assert [w.get() for w in checks] == selected
        for widget in checks:
            # Check the painted parts. CTk option values may differ from
            # the actual surface after a theme or enabled-state change.
            canvas = widget._canvas
            # The common renderer hides CTk's original drawing and uses a single glyph.
            image = canvas.itemcget('indicator', 'image')
            assert image and canvas.itemcget('indicator', 'state') != 'hidden'
            size = int(canvas.tk.call('image', 'width', image))
            fill = (68, 68, 68) if running else (156, 124, 56)
            if not widget.get():
                fill = (32, 32, 32)
            assert canvas.tk.call(image, 'get', size//3, size//3) == fill
            if widget.get():
                tick = (184, 184, 184) if running else (242, 242, 242)
                assert any(canvas.tk.call(image, 'get', x, y) == tick
                           for y in range(size//3, 3*size//4)
                           for x in range(size//4, 3*size//4))
            assert widget.cget("checkbox_width") == widget.cget("checkbox_height") == 24
            assert widget.cget("corner_radius") == 2
        for slider in (app.deviation_slider, app.window_position_slider):
            assert slider.cget("fg_color") == "#333333"
            assert slider.cget("progress_color") == ("#333333" if running else "#9c7c38")
        for field in (app.input_file_entry, app.input_folder_entry, app.output_entry):
            assert field.cget("fg_color") == INPUT_BG and field.cget("border_color") == BORDER
            assert field.cget("corner_radius") == RADIUS_CONTROL == 0
        for item in (*checks, app.deviation_slider, app.window_position_slider, app.clear_temp_button):
            assert (item.cget("state")=="disabled") == running, (item,running)
        assert app.start_button.role == "start" and app.cancel_button.role == "danger"
        assert app.clear_temp_button.role == "danger"
        dark = ("#181818","#333333","#727272")
        red = ("#181818","#7f3939","#f2f2f2")
        surface(app.start_button, dark if running else ("#181818","#9c7c38","#c6a95e"))
        surface(app.cancel_button, red if running else dark)
        surface(app.clear_temp_button, dark if running else red)
        app.start_button._canvas.event_generate("<Enter>")
        app.update()
        surface(app.start_button, dark if running else ("#c6a95e","#c6a95e","#111111"))
        app.start_button._canvas.event_generate("<Leave>")
        app.update()
        print("CONTROLS",locale, running,geometry,flush=True)

    def escape(dialog_type, result):
        dialog = next((w for w in app.winfo_children() if isinstance(w,dialog_type)
                       and w.winfo_viewable()), None)
        if dialog is None:
            app.after(50, lambda: escape(dialog_type,result))
            return
        result.append(dialog.title())
        dialog.focus_force()
        dialog.event_generate("<Escape>",when="tail")

    for rows in ([("DA2",12345), ("DA3",None)], []):
        titles = []
        app.after(150, lambda: escape(DownloadDialog,titles))
        assert not confirm(app, rows, locale)
        assert len(titles)==1
    # Only use a temporary project and a private sentinel for cancellation.
    source = directory/"input"
    source.mkdir()
    target = directory/"working directory"
    scratch = target/"_temp"
    scratch.mkdir(parents=True)
    sentinel = scratch/"keep.bin"
    sentinel.write_bytes(b"keep")
    app.input_folder.set(str(source))
    app.use_input_subfolder.set(False)
    app.output_folder.set(str(target))
    assert app._get_output_dir()==target
    titles = []
    app.after(200, lambda: escape(tk.Toplevel,titles))
    app.clear_temp_button.invoke()
    assert len(titles)==1 and sentinel.read_bytes()==b"keep"
    app.use_input_subfolder.set(True)
    assert app._get_output_dir()==source/"output"
    print("CANCELLED",locale, "download, local setup, temporary file deletion",flush=True)


def check(app_dir: Path, *, screenshot_dir: Path | None = None):
    import customtkinter as ctk
    from .config import BUILTIN_PRESETS
    from .gui import DepthTriciaApp
    from .settings import load_settings
    report = []
    for locale in ('de', 'en'):
        with tempfile.TemporaryDirectory(prefix='depthtricia-gui-') as folder:
            settings = Path(folder) / 'settings.json'
            settings.write_text('{"language": "' + locale + '"}')
            app = DepthTriciaApp(app_dir, settings_path=settings)
            callback_errors = []
            def record_error(exc_type, error, trace):
                import traceback
                callback_errors.append(''.join(traceback.format_exception(exc_type, error, trace)))
            app.report_callback_exception = record_error
            try:
                app.update()
                if locale == "de":
                    assert app.input_file_button.cget("text") == "Auswählen …"
                    assert app.input_subfolder_check.cget("text") == "Unterordner im Eingabeordner verwenden"
                check_actions(app, Path(folder), locale)
                app._set_processing_controls(True)
                for widget in (app.preset_menu, app.original_size_check, app.photos_button, app.input_subfolder_check, app.use_depth_cache_check):
                    assert widget.cget('state') == 'disabled', 'Processing controls are not locked'
                from .theme import TEXT_DISABLED
                assert app.preset_menu.cget('text_color_disabled') == TEXT_DISABLED
                assert app.language_menu.cget('text_color_disabled') == TEXT_DISABLED
                for box in (app.original_size_check, app.use_depth_cache_check):
                    assert box.cget("state") == "disabled"
                    expected = "#444444" if box.get() else "#202020"
                    assert box._canvas.itemcget("inner_parts", "fill").lower() == expected
                    assert box._text_label.cget("fg").lower() == TEXT_DISABLED
                app._set_processing_controls(False)
                for key, profile in BUILTIN_PRESETS.items():
                    label = next(label for label, entry in app.preset_choices.items() if entry == ('builtin', key))
                    app._choose_preset(label)
                    assert app.current_profile() == profile
                    assert f'{profile.edge_x}/{profile.edge_y}' in app.preset_info.cget('text')
                app._choose_preset(next(label for label, entry in app.preset_choices.items() if entry == ('builtin', 'standard')))
                assert app.model_id == 'da3' and app.device_id == 'auto'
                import tkinter as tk
                import time
                def check_focus(expected):
                    deadline = time.monotonic()+1
                    while True:
                        app.update()
                        if app.focus_get() is expected:
                            return
                        assert expected.winfo_exists(), ("destroyed before focus", expected, actions)
                        assert time.monotonic() < deadline, (app.focus_get(), expected, actions)
                        time.sleep(.01)

                actions = []
                menu = app.preset_menu
                previous = menu.cget("command")
                def dispatch(label):
                    actions.append(label)
                    previous(label)
                menu.configure(command=dispatch)
                def native_commands():
                    dropdown = menu._dropdown_menu
                    return tuple(str(dropdown.entrycget(i, "command"))
                                 for i in range(dropdown.index("end") + 1))
                tk.Misc.focus_set(app.preset_menu)
                check_focus(app.preset_menu)
                for action in ("preset.create","preset.edit"):
                    for iteration in range(6):
                        actions.clear()
                        registered = native_commands()
                        assert registered and all(registered)
                        selected = menu.get()
                        before_profile = app.current_profile()
                        tk.Menu.invoke(menu._dropdown_menu, list(menu.cget("values")).index(app.tr(action)))
                        # A DPI or font update between activations may refresh
                        # native entries. Check the command itself in isolation.
                        assert native_commands() == registered, (registered, native_commands())
                        dialog = app.preset_dialog
                        check_focus(dialog.name_entry._entry)
                        assert dialog.title() == app.tr(action)
                        assert actions == [app.tr(action)], actions
                        assert menu.get() == selected and before_profile == app.current_profile()
                        fields = [w for w in dialog.winfo_children()
                                  if isinstance(w, (ctk.CTkEntry, ctk.CTkComboBox, ctk.CTkOptionMenu))]
                        assert len(fields) == 6
                        for field in fields:
                            assert field.cget("corner_radius") == 0
                            assert field.winfo_ismapped() and field.winfo_width() > 1
                            before = field.winfo_geometry()
                            field._canvas.event_generate("<Enter>")
                            app.update()
                            field._canvas.event_generate("<Leave>")
                            app.update()
                            assert field.winfo_geometry() == before
                        # Once a different field owns focus, finishing the
                        # opening sequence may not redirect the next keystroke.
                        if iteration == 0 and app.tk.call("tk", "windowingsystem") == "win32":
                            last = next(field._entry for field in fields
                                        if isinstance(field, ctk.CTkEntry) and field is not dialog.name_entry)
                            def entry_rectangles():
                                app.update_idletasks()
                                return [(w.winfo_geometry(), w._entry.winfo_geometry())
                                        for w in fields if isinstance(w, ctk.CTkEntry)]

                            before_focus = entry_rectangles()
                            last.focus_set()
                            check_focus(last)
                            assert entry_rectangles() == before_focus
                            until = time.monotonic() + .14
                            while time.monotonic() < until:
                                app.update()
                                assert app.focus_get() is last
                                time.sleep(.005)
                            dialog.name_entry.focus_set()
                            check_focus(dialog.name_entry._entry)
                            assert entry_rectangles() == before_focus
                        unchanged = app.current_profile(), dict(app.depth_presets)
                        dialog.name_entry.insert(0, "Uncommitted")
                        assert dialog.name.get().startswith("Uncommitted")
                        # A rapid reopen must not dispatch the previous dialog's
                        # title-bar callbacks into another widget's focus command.
                        obsolete = {dialog.after(60000, lambda: None),
                                    dialog.model_menu.after(60000, lambda: None)}
                        independent = app.after(60000, lambda: None)
                        dialog.name_entry._entry.event_generate("<Escape>")
                        check_focus(menu)
                        timers = set(app.tk.splitlist(app.tk.call('after', 'info')))
                        assert not timers.intersection(obsolete)
                        assert independent in timers
                        app.after_cancel(independent)
                        assert not callback_errors, callback_errors
                        assert not dialog.winfo_exists()
                        assert unchanged == (app.current_profile(), app.depth_presets)
                        assert actions == [app.tr(action)], actions
                        assert menu.get() == selected and before_profile == app.current_profile()
                        print("EDITOR ROUND TRIP",locale,action,iteration,flush=True)
                menu.configure(command=previous)
                app.edit_presets(create=True)
                app.update()
                dialog = app.preset_dialog
                check_opening(dialog, app_dir / "assets/depthtricia.ico")
                for model, value in [('da2', 518), ('da3', 504), ('depthpro', 1536)]:
                    from .model_catalog import DEPTH_MODELS
                    dialog.choose_model(DEPTH_MODELS[model])
                    assert f'({value})' in dialog.model_default_label
                    if model != 'depthpro':
                        dialog.resolution.set(dialog.model_default_label)
                        assert dialog.settings().resolution == 0
                assert dialog.res_menu.cget('state') == 'disabled'
                assert dialog.res_menu.cget("corner_radius") == 0
                dialog.choose_model(DEPTH_MODELS['da3'])
                entry = dialog.res_menu._entry
                entry.focus_force()
                app.update()
                assert dialog.res_menu.cget("corner_radius") == 0
                assert app.focus_get() is entry
                entry.selection_range(0, "end")
                for key in "1344":
                    entry.event_generate(f"<KeyPress-{key}>")
                    entry.event_generate(f"<KeyRelease-{key}>")
                assert dialog.settings().resolution == 1344, dialog.resolution.get()
                entry.event_generate("<Tab>")
                app.update()
                assert app.focus_get() is not entry
                dialog.edge_x.set("8")
                dialog.edge_y.set("8")
                dialog.resolution.set("4096")
                assert dialog.settings().resolution == 4096
                own_name = 'Standard' + ' very long custom preset name' * 4
                dialog.name.set(own_name)
                previous_values = list(app.preset_menu.cget("values"))
                dialog.save()
                # Opening the editor must keep the current menu alive. A real
                # addition still needs a fresh, selectable and unique item.
                entries = app.preset_menu.cget("values")
                assert len(entries) == len(previous_values) + 1
                own_label = app.preset_menu.get()
                assert entries.count(own_label) == 1
                assert app.preset_choices[own_label] == ("own", own_name)
                assert len(native_commands()) == len(entries)
                assert app.active_preset == own_name and app.depth_preset.resolution == 4096
                assert app.preset_menu.cget('width') == 220
                app.original_size.set(True)
                app.save_depth_map.set(True)
                # Let Tk restore the owner after saving the preset. Open the
                # next dialog through the focused button, as a user would.
                check_focus(menu)
                tk.Misc.focus_set(app.photos_button)
                check_focus(app.photos_button)
                app.photos_button.event_generate("<KeyPress-Return>")
                app.photos_button.event_generate("<KeyRelease-Return>")
                app.update()
                dialog = app.grab_current()
                assert dialog and dialog.winfo_viewable()
                check_focus(dialog.sbs)
                assert dialog.sbs._focused and dialog.sbs._canvas.find_withtag("standard04")
                assert "Standard04Keys" in dialog.sbs.bindtags()
                print("OUTPUT FOCUS", locale, "SBS", flush=True)
                dialog.sbs.set(dialog.labels['png16'])
                dialog.ana_box.invoke()
                dialog.cross_box.invoke()
                dialog.apply_button.invoke()
                assert app.photos.sbs == 'png16' and not app.photos.enabled
                dialog = app._open_photos()
                dialog.reset_button.invoke()
                dialog.cancel_button.invoke()
                assert app.photos.sbs == 'png16' and not app.photos.enabled
                dialog = app._open_photos()
                dialog.reset_button.invoke()
                dialog.apply_button.invoke()
                assert app.photos.sbs == 'jpg95' and app.photos.enabled and not app.save_cross.get()
                app.save_depth_map.set(True)
                app.save_cross.set(True)
                app.gray_anaglyph.set(True)
                app._save_paths()
                saved = load_settings(settings)
                assert saved['original_size'] and saved['save_depth_map'] and saved['save_cross'] and saved['gray_anaglyph']
                assert saved['depth_presets'][own_name] == asdict(app.current_profile())
                for scale, geometry in ((1.0, '1280x880'), (1.0, '1100x700'), (1.25, '1280x880'), (1.5, '1280x880')):
                    ctk.set_widget_scaling(scale)
                    ctk.set_window_scaling(scale)
                    app.geometry(geometry)
                    settled = ctk.BooleanVar(value=False)
                    app.after(1200, lambda: settled.set(True))
                    app.wait_variable(settled)
                    app.update()
                    expected = [round(int(value) * scale) for value in geometry.split('x')]
                    assert [app.winfo_width(), app.winfo_height()] == expected, 'Window resize did not settle'
                    assert app.preset_info.winfo_rootx() + app.preset_info.winfo_width() <= app.language_menu.winfo_rootx(), 'Header overlaps language menu'
                    assert '\n' not in app.preset_info.cget('text'), 'Preset settings must stay on one line'
                    row = int(app.preset_info.grid_info()["row"])
                    assert row in (0, 1)
                    if row == 0:
                        assert app.preset_info.winfo_rooty() == app.preset_menu.winfo_rooty()
                    else:
                        assert app.preset_info.winfo_rooty() >= app.preset_menu.winfo_rooty()+app.preset_menu.winfo_height()
                    label = app.preset_info._label
                    assert "4096 px" in label.cget("text") and "8/8" in label.cget("text")
                    assert label.winfo_reqwidth() <= label.winfo_width(), (label.winfo_reqwidth(), label.winfo_width())
                    assert own_name in app.preset_menu.get()
                    print("HEADER", locale, scale, geometry, row, label.winfo_width(), flush=True)
                    if app.main_scrollbar.winfo_ismapped():
                        y = app.start_button.winfo_rooty()
                        canvas = app.main_canvas
                        canvas.yview_moveto(0)
                        app.update()
                        canvas.event_generate("<MouseWheel>",delta=-120)
                        app.update()
                        assert canvas.yview()[0]>0
                        assert app.start_button.winfo_rooty()==y
                        canvas.yview_moveto(0)
                        app.update()
                    assert app.original_size_check.winfo_rootx() == app.photos_button.winfo_rootx(), 'Output options must align on the left'
                    assert app.original_size_check.winfo_rooty() + app.original_size_check.winfo_height() < app.photos_button.winfo_rooty(), 'Output options must be stacked'
                    for widget in (app.preset_menu, app.language_menu, app.original_size_check, app.photos_button, app.defaults_button, app.clear_temp_button):
                        assert widget.winfo_rootx() >= app.winfo_rootx(), 'Control clipped on the left'
                        assert widget.winfo_rootx() + widget.winfo_width() <= app.winfo_rootx() + app.winfo_width(), 'Control clipped on the right'
                    if geometry == '1280x880':
                        assert not app.main_scrollbar.winfo_ismapped(), 'Default window must not need scrolling'
                        assert app.main_area.winfo_reqheight() <= app.main_canvas.winfo_height(), 'Default window clips its cards'
                        top = app.main_canvas.winfo_rooty()
                        bottom = top + app.main_canvas.winfo_height()
                        def check_bounds(parent):
                            for widget in parent.winfo_children():
                                if widget.__class__.__name__.startswith('CTk') and widget.winfo_ismapped():
                                    assert widget.winfo_rooty() >= top, 'Control clipped above the viewport'
                                    assert widget.winfo_rooty() + widget.winfo_height() <= bottom, 'Control clipped below the viewport'
                                check_bounds(widget)
                        check_bounds(app.main_area)
                        if screenshot_dir is not None and scale == 1.0:
                            from PIL import ImageGrab
                            screenshot_dir.mkdir(parents=True, exist_ok=True)
                            app.attributes('-topmost', True)
                            app.lift()
                            visible = ctk.BooleanVar(value=False)
                            app.after(200, lambda: visible.set(True))
                            app.wait_variable(visible)
                            app.update()
                            ImageGrab.grab(bbox=(app.winfo_rootx(), app.winfo_rooty(),
                                app.winfo_rootx() + app.winfo_width(), app.winfo_rooty() + app.winfo_height())
                            ).save(screenshot_dir / f'depthtricia-{locale}.png')
                            app.attributes('-topmost', False)
                    if app.main_area.winfo_height() > app.main_canvas.winfo_height():
                        assert app.main_scrollbar.winfo_ismapped(), 'Small window cannot reach all controls'
                    report.append(dict(locale=locale, scale=scale, geometry=geometry,
                        window=[app.winfo_width(), app.winfo_height()], content_height=app.main_area.winfo_height(),
                        viewport_height=app.main_canvas.winfo_height()))
                assert not callback_errors, callback_errors
            finally:
                for callback in app.tk.call('after', 'info'):
                    app.after_cancel(callback)
                app.destroy()
                ctk.set_widget_scaling(1.0)
                ctk.set_window_scaling(1.0)
    return report
