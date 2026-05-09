# -*- coding: utf-8 -*-
import os
import sys
import shutil
import subprocess
import shlex

from PyQt5 import QtWidgets, QtCore, QtGui

from constants import DEFAULT_DIR, VERSION, VERSION_URL, PLUGIN_DEFS, ASPECT_RESOLUTIONS
from utils import file_exists, dir_exists

IS_WINDOWS = sys.platform == "win32"
from settings import load as load_settings, save as save_settings, delete as delete_settings, set_first_run_done
from plugins import PluginManager
import updater


class Launcher(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BetterCof – Launcher")
        self.setFixedSize(720, 900)
        self.setWindowFlags(self.windowFlags() & ~QtCore.Qt.WindowMaximizeButtonHint)
        self._apply_styles()
        self._set_icon()
        self._logs = []
        self._plugins = PluginManager(log_cb=self._log)
        self._build_ui()

    # ── UI construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        # Header
        header = QtWidgets.QHBoxLayout()
        header.setSpacing(10)
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base, "Cof_simon.ico")
        icon_lbl = QtWidgets.QLabel()
        if os.path.isfile(icon_path):
            pm = QtGui.QPixmap(icon_path)
            icon_lbl.setPixmap(pm.scaled(36, 36, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
        title = QtWidgets.QLabel("BetterCof")
        title.setObjectName("AppTitle")
        subtitle = QtWidgets.QLabel("Cry of Fear Launcher")
        subtitle.setObjectName("AppSubtitle")
        title_box = QtWidgets.QVBoxLayout()
        title_box.setSpacing(0)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addWidget(icon_lbl)
        header.addLayout(title_box)
        header.addStretch(1)
        root.addLayout(header)

        tabs = QtWidgets.QTabWidget()
        root.addWidget(tabs)
        tabs.addTab(self._build_main_tab(),     "Main")
        tabs.addTab(self._build_advanced_tab(), "Advanced Settings")
        tabs.addTab(self._build_plugins_tab(),  "Plugins")
        tabs.addTab(self._build_config_tab(),   "Configuration")

        # Footer
        footer_container = QtWidgets.QWidget()
        footer_container.setObjectName("FooterContainer")
        footer_container.setMaximumHeight(14)
        footer = QtWidgets.QHBoxLayout(footer_container)
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(0)
        self.footer_log = QtWidgets.QLabel("")
        self.footer_log.setObjectName("FooterLogLabel")
        self.footer_log.setAlignment(QtCore.Qt.AlignLeft)
        footer.addWidget(self.footer_log)
        footer.addStretch(1)
        footer_lbl = QtWidgets.QLabel(
            f"BetterCof — Version {VERSION} — developed by caixa — special thanks to ntxn"
        )
        footer_lbl.setObjectName("FooterLabel")
        footer_lbl.setAlignment(QtCore.Qt.AlignRight)
        footer.addWidget(footer_lbl)
        root.addWidget(footer_container)

        self._init_defaults()
        self._update_preview()
        self._load_from_settings()
        self._update_preview()
        try:
            self._first_run_welcome()
        except Exception:
            pass
        self._first_run_check()
        try:
            self._refresh_plugin_states()
        except Exception:
            pass
        try:
            QtCore.QTimer.singleShot(800, self._check_for_update)
        except Exception:
            pass

    def _build_main_tab(self):
        tab = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(tab)

        # Resolution
        gb_res = QtWidgets.QGroupBox("Resolution")
        res_grid = QtWidgets.QGridLayout(gb_res)
        self.cmb_aspect = QtWidgets.QComboBox()
        self.cmb_aspect.addItems(ASPECT_RESOLUTIONS.keys())
        res_grid.addWidget(QtWidgets.QLabel("Aspect Ratio"), 0, 0)
        res_grid.addWidget(self.cmb_aspect, 0, 1, 1, 3)

        self.cmb_presets = QtWidgets.QComboBox()
        res_grid.addWidget(QtWidgets.QLabel("Preset"), 1, 0)
        res_grid.addWidget(self.cmb_presets, 1, 1, 1, 3)

        self.edit_w = QtWidgets.QLineEdit()
        self.edit_w.setValidator(QtGui.QIntValidator(1, 10000, self))
        self.edit_h = QtWidgets.QLineEdit()
        self.edit_h.setValidator(QtGui.QIntValidator(1, 10000, self))
        res_grid.addWidget(QtWidgets.QLabel("Width"),  2, 0)
        res_grid.addWidget(self.edit_w, 2, 1)
        res_grid.addWidget(QtWidgets.QLabel("Height"), 2, 2)
        res_grid.addWidget(self.edit_h, 2, 3)

        self.chk_windowed = QtWidgets.QCheckBox("Windowed")
        self.chk_windowed.setChecked(True)
        res_grid.addWidget(self.chk_windowed, 3, 0, 1, 4)

        self.chk_cap_native = QtWidgets.QCheckBox("Cap to native resolution")
        self.chk_cap_native.setChecked(True)
        res_grid.addWidget(self.chk_cap_native, 4, 0, 1, 4)

        self.cmb_aspect.currentTextChanged.connect(self._update_resolution_presets)
        self.cmb_presets.currentTextChanged.connect(self._on_preset_changed)

        screen = QtWidgets.QApplication.primaryScreen().size()
        self.edit_w.setText(str(screen.width()))
        self.edit_h.setText(str(screen.height()))
        self.cmb_aspect.setCurrentText("16:9")
        self._update_resolution_presets()
        self.cmb_presets.setCurrentText("1920 x 1080")

        self._apply_shadow(gb_res)
        v.addWidget(gb_res)

        # Graphics
        gb_gfx = QtWidgets.QGroupBox("Graphics")
        gfx_v = QtWidgets.QVBoxLayout(gb_gfx)
        self.chk_gl    = QtWidgets.QCheckBox("Enable GL Rendering")
        self.chk_16bit = QtWidgets.QCheckBox("Enable 16-bit (BPP)")
        gfx_v.addWidget(self.chk_gl)
        gfx_v.addWidget(self.chk_16bit)
        self._apply_shadow(gb_gfx)
        v.addWidget(gb_gfx)

        # Miscellaneous
        gb_misc = QtWidgets.QGroupBox("Miscellaneous")
        misc_grid = QtWidgets.QGridLayout(gb_misc)
        misc_grid.addWidget(QtWidgets.QLabel("Heapsize"), 0, 0)
        self.spin_heap = QtWidgets.QSpinBox()
        self.spin_heap.setRange(256000, 8192000)
        self.spin_heap.setSingleStep(128000)
        self.spin_heap.setValue(1536000)
        misc_grid.addWidget(self.spin_heap, 0, 1)
        self.chk_nointro  = QtWidgets.QCheckBox("No Intro Video")
        self.chk_2dmenu   = QtWidgets.QCheckBox("2D Menu")
        self.chk_2dmenu.setChecked(True)
        self.chk_rawinput = QtWidgets.QCheckBox("Enable Raw Input")
        misc_grid.addWidget(self.chk_nointro,  1, 0, 1, 2)
        misc_grid.addWidget(self.chk_2dmenu,   2, 0, 1, 2)
        misc_grid.addWidget(self.chk_rawinput, 3, 0, 1, 2)
        self._apply_shadow(gb_misc)
        v.addWidget(gb_misc)

        # Quick actions
        tools = QtWidgets.QToolBar()
        act_reset_saves = QtWidgets.QAction("Reset Saves", self)
        act_reset_stats = QtWidgets.QAction("Reset Unlocks", self)
        act_reset_saves.triggered.connect(lambda: self._on_reset(True))
        act_reset_stats.triggered.connect(lambda: self._on_reset(False))
        tools.addAction(act_reset_saves)
        tools.addAction(act_reset_stats)
        v.addWidget(tools)

        # Arguments preview
        gb_args = QtWidgets.QGroupBox("Arguments")
        args_v = QtWidgets.QVBoxLayout(gb_args)
        self.preview_args = QtWidgets.QLineEdit()
        self.preview_args.setReadOnly(True)
        self.preview_args.setPlaceholderText("cof.exe -game cryoffear -w 1920 -h 1080 ...")
        self.edit_custom = QtWidgets.QLineEdit()
        self.edit_custom.setPlaceholderText("Custom arguments (e.g., -console -someflag=value)")
        args_v.addWidget(QtWidgets.QLabel("Preview (CMD-style, no path):"))
        args_v.addWidget(self.preview_args)
        args_v.addWidget(QtWidgets.QLabel("Add custom arguments:"))
        args_v.addWidget(self.edit_custom)
        self._apply_shadow(gb_args)
        v.addWidget(gb_args)

        btns = QtWidgets.QHBoxLayout()
        self.btn_run  = QtWidgets.QPushButton("Run")
        self.btn_run.setObjectName("PrimaryButton")
        self.btn_quit = QtWidgets.QPushButton("Quit")
        self.btn_quit.setObjectName("GhostButton")
        self.btn_run.clicked.connect(self._on_launch)
        self.btn_quit.clicked.connect(self.close)
        btns.addWidget(self.btn_run)
        btns.addWidget(self.btn_quit)
        v.addLayout(btns)

        for sig in [self.cmb_presets.currentTextChanged, self.edit_w.textChanged, self.edit_h.textChanged]:
            sig.connect(lambda _: self._update_preview())
        for chk in [self.chk_windowed, self.chk_2dmenu, self.chk_16bit, self.chk_gl, self.chk_rawinput, self.chk_nointro]:
            chk.toggled.connect(lambda _: self._update_preview())
        self.spin_heap.valueChanged.connect(lambda _: self._update_preview())
        self.edit_custom.textChanged.connect(lambda _: self._update_preview())

        return tab

    def _build_advanced_tab(self):
        tab = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(tab)
        v.setSpacing(10)

        # ── Toggle row — same style as plugin rows ────────────────────────
        gb_toggle = QtWidgets.QGroupBox("Apply on Launch")
        toggle_grid = QtWidgets.QGridLayout(gb_toggle)
        toggle_grid.setColumnStretch(0, 1)
        toggle_lbl = QtWidgets.QLabel("Advanced Settings")
        self.lbl_adv_status = QtWidgets.QLabel("Inactive")
        self.lbl_adv_status.setFixedWidth(68)
        self.lbl_adv_status.setStyleSheet("color: #888;")
        self.btn_adv_toggle = QtWidgets.QPushButton("Enable")
        self.btn_adv_toggle.setFixedWidth(94)
        self.btn_adv_toggle.setCheckable(True)
        self.btn_adv_toggle.toggled.connect(self._on_adv_toggle)
        toggle_grid.addWidget(toggle_lbl,          0, 0)
        toggle_grid.addWidget(self.lbl_adv_status, 0, 1)
        toggle_grid.addWidget(self.btn_adv_toggle, 0, 2)
        self._apply_shadow(gb_toggle)
        v.addWidget(gb_toggle)

        # ── Settings form ─────────────────────────────────────────────────
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        form_widget = QtWidgets.QWidget()
        adv_grid = QtWidgets.QGridLayout(form_widget)
        row = 0

        def lbl(text): return QtWidgets.QLabel(text)

        adv_grid.addWidget(lbl("Co-op name"), row, 0)
        self.adv_name = QtWidgets.QLineEdit()
        adv_grid.addWidget(self.adv_name, row, 1); row += 1

        adv_grid.addWidget(lbl("Co-op language (0-7)"), row, 0)
        self.adv_language = QtWidgets.QSpinBox()
        self.adv_language.setRange(0, 7)
        adv_grid.addWidget(self.adv_language, row, 1); row += 1

        adv_grid.addWidget(lbl("Brightness boost"), row, 0)
        self.adv_brightness = QtWidgets.QDoubleSpinBox()
        self.adv_brightness.setRange(0.0, 5.0); self.adv_brightness.setSingleStep(0.1)
        adv_grid.addWidget(self.adv_brightness, row, 1); row += 1

        adv_grid.addWidget(lbl("Contrast"), row, 0)
        self.adv_contrast = QtWidgets.QDoubleSpinBox()
        self.adv_contrast.setRange(0.0, 5.0); self.adv_contrast.setSingleStep(0.1)
        adv_grid.addWidget(self.adv_contrast, row, 1); row += 1

        def add_chk(text):
            nonlocal row
            chk = QtWidgets.QCheckBox(text)
            adv_grid.addWidget(chk, row, 0, 1, 2); row += 1
            return chk

        self.adv_screenblur       = add_chk("Screen blur (gl_screenblur)")
        self.adv_bump             = add_chk("Bump maps (gl_bump)")
        self.adv_specular         = add_chk("Specular maps (gl_specular)")
        self.adv_highspecular     = add_chk("High quality specular (gl_highspecular)")
        self.adv_cg_water         = add_chk("Water shader (cg_water)")
        self.adv_weather          = add_chk("Weather effects (r_weather)")
        self.adv_ripples          = add_chk("Water ripples (cl_ripples)")
        self.adv_subtitles        = add_chk("Subtitles (cl_subtitles)")
        self.adv_cheapweaponsmoke = add_chk("Cheap gunsmoke (cl_cheapweaponsmoke)")
        self.adv_noiseeffect      = add_chk("Screen grain effect (cl_noiseeffect)")
        self.adv_vignette         = add_chk("Vignette effect (cl_vignette)")
        self.adv_propdistance     = add_chk("Prop fade distance (cl_propdistance)")
        self.adv_nodoubletapdodge = add_chk("Disable double-tap dodging (cl_nodoubletapdodge)")
        self.adv_bloodeffects     = add_chk("Blood particles (cl_bloodeffects)")
        self.adv_posteffects      = add_chk("Black and white effect (gl_posteffects)")
        self.adv_cameraeffect     = add_chk("Camera and scope effect (cl_cameraeffect)")

        adv_grid.addWidget(lbl("Max gunsmoke particles (cl_smokeparticlelimit)"), row, 0)
        self.adv_smokeparticlelimit = QtWidgets.QSpinBox()
        self.adv_smokeparticlelimit.setRange(0, 10000)
        self.adv_smokeparticlelimit.setValue(100)
        adv_grid.addWidget(self.adv_smokeparticlelimit, row, 1); row += 1

        adv_grid.addWidget(lbl("Screen grain amount (0.0-1.0) (cl_noiseamount)"), row, 0)
        self.adv_noiseamount = QtWidgets.QDoubleSpinBox()
        self.adv_noiseamount.setRange(0.0, 1.0)
        self.adv_noiseamount.setSingleStep(0.05)
        adv_grid.addWidget(self.adv_noiseamount, row, 1); row += 1

        scroll.setWidget(form_widget)
        v.addWidget(scroll)
        return tab

    def _build_plugins_tab(self):
        tab = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(tab)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(8)

        self._pl_widgets = {}

        gb_simon = QtWidgets.QGroupBox("Simon Plugins  —  only one active at a time")
        simon_grid = QtWidgets.QGridLayout(gb_simon)
        simon_grid.setColumnStretch(0, 1)
        for i, p in enumerate(p for p in PLUGIN_DEFS if p["group"] == "simon"):
            self._pl_widgets[p["id"]] = self._make_plugin_row(simon_grid, i, p)
        self._apply_shadow(gb_simon)
        v.addWidget(gb_simon)

        gb_other = QtWidgets.QGroupBox("Other Plugins")
        other_grid = QtWidgets.QGridLayout(gb_other)
        other_grid.setColumnStretch(0, 1)
        other_row = 0
        for p in (p for p in PLUGIN_DEFS if p["group"] != "simon"):
            pid = p["id"]
            self._pl_widgets[pid] = self._make_plugin_row(other_grid, other_row, p)
            other_row += 1
            if pid == "bunnymodxt":
                note = QtWidgets.QLabel("⚠  Incompatible with Rebuilt Simon 1.2.3 (uses cdCrashRpt)")
                note.setObjectName("PluginNote")
                other_grid.addWidget(note, other_row, 0, 1, 5)
                other_row += 1
        self._apply_shadow(gb_other)
        v.addWidget(gb_other)

        refresh_btn = QtWidgets.QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_plugin_states)
        v.addWidget(refresh_btn)
        v.addStretch(1)
        return tab

    def _make_plugin_row(self, grid, row_idx, p):
        pid = p["id"]
        name_lbl   = QtWidgets.QLabel(p["name"])
        cached_lbl = QtWidgets.QLabel("Not cached"); cached_lbl.setFixedWidth(96)
        active_lbl = QtWidgets.QLabel("Inactive");   active_lbl.setFixedWidth(68)
        dl_btn  = QtWidgets.QPushButton("Download"); dl_btn.setFixedWidth(94)
        act_btn = QtWidgets.QPushButton("Activate"); act_btn.setFixedWidth(94)
        dl_btn.clicked.connect(lambda _, pid=pid: self._on_plugin_download(pid))
        act_btn.clicked.connect(lambda _, pid=pid: self._on_plugin_toggle(pid))
        grid.addWidget(name_lbl,   row_idx, 0)
        grid.addWidget(cached_lbl, row_idx, 1)
        grid.addWidget(active_lbl, row_idx, 2)
        grid.addWidget(dl_btn,     row_idx, 3)
        grid.addWidget(act_btn,    row_idx, 4)
        return {"cached_lbl": cached_lbl, "active_lbl": active_lbl,
                "dl_btn": dl_btn, "act_btn": act_btn}

    def _build_config_tab(self):
        tab = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(tab)

        gb_dir = QtWidgets.QGroupBox("Game Directory")
        dir_layout = QtWidgets.QHBoxLayout(gb_dir)
        self.edit_dir = QtWidgets.QLineEdit(DEFAULT_DIR)
        self.edit_dir.setPlaceholderText("Path to Cry of Fear folder")
        self.btn_browse = QtWidgets.QPushButton("Browse...")
        self.btn_browse.clicked.connect(self._on_browse)
        dir_layout.addWidget(self.edit_dir)
        dir_layout.addWidget(self.btn_browse)
        self._apply_shadow(gb_dir)
        v.addWidget(gb_dir)

        btn_save  = QtWidgets.QPushButton("Save launcher configuration")
        btn_reset = QtWidgets.QPushButton("Reset to defaults")
        btn_save.clicked.connect(self._save_to_settings)
        btn_reset.clicked.connect(self._reset_defaults)
        v.addWidget(btn_save)
        v.addWidget(btn_reset)

        # CoFLauncher integration
        gb_cof = QtWidgets.QGroupBox("CoFLauncher Integration")
        cof_v = QtWidgets.QVBoxLayout(gb_cof)
        if IS_WINDOWS:
            cof_info = QtWidgets.QLabel(
                "Replace CoFLauncher.exe so Steam launches BetterCof directly.\n"
                "A backup is saved as CoFLauncher_backup.exe."
            )
            cof_info.setObjectName("CofInfoLabel")
            cof_info.setWordWrap(True)
            cof_v.addWidget(cof_info)
            cof_btns = QtWidgets.QHBoxLayout()
            btn_replace = QtWidgets.QPushButton("Replace CoFLauncher.exe")
            btn_restore = QtWidgets.QPushButton("Restore original")
            btn_replace.clicked.connect(self._offer_launcher_replace)
            btn_restore.clicked.connect(self._restore_original_launcher)
            cof_btns.addWidget(btn_replace)
            cof_btns.addWidget(btn_restore)
            cof_v.addLayout(cof_btns)
        else:
            note = QtWidgets.QLabel(
                "Not available on Linux — launch the game from Steam directly."
            )
            note.setObjectName("CofInfoLabel")
            note.setWordWrap(True)
            cof_v.addWidget(note)
        self._apply_shadow(gb_cof)
        v.addWidget(gb_cof)

        v.addStretch(1)
        credits = QtWidgets.QLabel("developed by caixa — special thanks to ntxn")
        credits.setAlignment(QtCore.Qt.AlignRight)
        v.addWidget(credits)
        return tab

    # ── Advanced Settings toggle ─────────────────────────────────────────────

    def _on_adv_toggle(self, checked: bool):
        if checked:
            self.lbl_adv_status.setText("Active")
            self.lbl_adv_status.setStyleSheet("color: #4caf50; font-weight: bold;")
            self.btn_adv_toggle.setText("Disable")
        else:
            self.lbl_adv_status.setText("Inactive")
            self.lbl_adv_status.setStyleSheet("color: #888;")
            self.btn_adv_toggle.setText("Enable")
        self._update_preview()

    def _adv_enabled(self) -> bool:
        return self.btn_adv_toggle.isChecked()

    # ── CoFLauncher integration ──────────────────────────────────────────────

    def _offer_launcher_replace(self):
        if not getattr(sys, "frozen", False):
            QtWidgets.QMessageBox.information(
                self, "Dev Mode",
                "Launcher replacement is only available in the compiled .exe."
            )
            return
        dir_path = self.edit_dir.text().strip() or DEFAULT_DIR
        original = os.path.join(dir_path, "CoFLauncher.exe")
        backup   = os.path.join(dir_path, "CoFLauncher_backup.exe")

        has_original = file_exists(original)
        has_backup   = file_exists(backup)

        if has_backup:
            QtWidgets.QMessageBox.information(
                self, "Already Replaced",
                "CoFLauncher.exe has already been replaced.\n"
                "Use 'Restore original' to undo it first."
            )
            return

        if has_original:
            msg = (
                "This will replace CoFLauncher.exe with BetterCof so Steam launches it directly.\n\n"
                f"A backup will be saved as:\n{backup}\n\nContinue?"
            )
        else:
            msg = (
                "CoFLauncher.exe was not found — BetterCof will create it so Steam can launch it directly.\n\n"
                "No backup needed (original did not exist).\n\nContinue?"
            )

        ret = QtWidgets.QMessageBox.question(
            self, "Replace CoFLauncher.exe", msg,
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        if ret != QtWidgets.QMessageBox.Yes:
            return
        try:
            if has_original:
                shutil.copy2(original, backup)
            shutil.copy2(sys.executable, original)
            done_msg = (
                "CoFLauncher.exe has been replaced.\nBackup saved as CoFLauncher_backup.exe."
                if has_original else
                "CoFLauncher.exe has been created successfully."
            )
            self._log("CoFLauncher.exe replaced" + (" — backup saved" if has_original else " — created fresh"))
            QtWidgets.QMessageBox.information(self, "Done", done_msg)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to replace launcher:\n{e}")

    def _restore_original_launcher(self):
        dir_path = self.edit_dir.text().strip() or DEFAULT_DIR
        backup   = os.path.join(dir_path, "CoFLauncher_backup.exe")
        original = os.path.join(dir_path, "CoFLauncher.exe")
        if not file_exists(backup):
            QtWidgets.QMessageBox.warning(
                self, "Not Found",
                "CoFLauncher_backup.exe not found.\n"
                "The original launcher was never replaced, or the backup was deleted."
            )
            return
        try:
            shutil.copy2(backup, original)
            self._log("CoFLauncher.exe restored from backup")
            QtWidgets.QMessageBox.information(self, "Restored", "CoFLauncher.exe has been restored.")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to restore launcher:\n{e}")

    # ── Plugin actions ───────────────────────────────────────────────────────

    def _on_plugin_download(self, plugin_id):
        self._plugins.install(plugin_id)
        self._refresh_plugin_states()

    def _on_plugin_toggle(self, plugin_id):
        dir_path = self.edit_dir.text().strip() or DEFAULT_DIR
        if self._plugins.is_active(plugin_id, dir_path):
            self._plugins.deactivate(plugin_id, dir_path)
        else:
            self._plugins.activate(plugin_id, dir_path, parent_widget=self)
        self._refresh_plugin_states()

    def _refresh_plugin_states(self):
        dir_path = self.edit_dir.text().strip() or DEFAULT_DIR
        if not hasattr(self, "_pl_widgets"):
            return
        active_simon = self._plugins.active_simon_id(dir_path)
        for pid, w in self._pl_widgets.items():
            cached = self._plugins.is_cached(pid)
            active = self._plugins.is_active(pid, dir_path)
            p = self._plugins.get_def(pid)
            w["cached_lbl"].setText("Cached ✓" if cached else "Not cached")
            w["cached_lbl"].setStyleSheet("color: #4fc3f7;" if cached else "color: #888;")
            w["active_lbl"].setText("Active" if active else "Inactive")
            w["active_lbl"].setStyleSheet("color: #4caf50; font-weight: bold;" if active else "color: #888;")
            w["dl_btn"].setText("Re-download" if cached else "Download")
            w["act_btn"].setText("Deactivate" if active else "Activate")
            w["act_btn"].setEnabled(cached or active)
            w["act_btn"].setToolTip("")
            if pid == "bunnymodxt" and not active and active_simon:
                ap = self._plugins.get_def(active_simon)
                if ap["crashrpt"] == "cd":
                    w["act_btn"].setEnabled(False)
                    w["act_btn"].setToolTip(f"Incompatible with {ap['name']}")
        self._log("Plugin states refreshed")

    # ── Launch ───────────────────────────────────────────────────────────────

    def _on_launch(self):
        dir_path = self.edit_dir.text().strip() or DEFAULT_DIR
        dir_path = os.path.normpath(dir_path)
        if getattr(sys, "frozen", False):
            try:
                os.chdir(dir_path)
            except Exception:
                pass
        self._log("Starting game...")
        try:
            self.showMinimized()
        except Exception:
            pass
        if not dir_exists(dir_path):
            QtWidgets.QMessageBox.critical(self, "Error", "Game directory does not exist.")
            return
        cof_path = os.path.join(dir_path, "cof.exe")
        if not file_exists(cof_path):
            QtWidgets.QMessageBox.critical(self, "Error", "cof.exe not found in selected directory.")
            return
        try:
            w = int(self.edit_w.text()) if self.edit_w.text() else 1920
            h = int(self.edit_h.text()) if self.edit_h.text() else 1080
        except ValueError:
            QtWidgets.QMessageBox.critical(self, "Error", "Invalid resolution.")
            return
        self._write_cfg(dir_path)
        self._save_to_settings()
        flags  = self._collect_flags(w, h)
        custom = self._parse_custom_args()
        try:
            if IS_WINDOWS:
                cmd = [cof_path] + flags + custom
                self._log(f"Launching: {' '.join(cmd)}")
                env = None
                if getattr(sys, "frozen", False):
                    env = os.environ.copy()
                    cl_dlls = os.path.join(dir_path, "cryoffear", "cl_dlls")
                    addons  = os.path.join(dir_path, "cryoffear", "addons")
                    new_path = dir_path
                    if os.path.isdir(cl_dlls):
                        new_path = cl_dlls + os.pathsep + new_path
                    if os.path.isdir(addons):
                        new_path = addons + os.pathsep + new_path
                    current = env.get("PATH", "")
                    if new_path not in current:
                        env["PATH"] = new_path + os.pathsep + current
                subprocess.Popen(cmd, cwd=dir_path, creationflags=0x00000010, env=env)
            else:
                # Linux: Steam+Proton handles the Windows exe
                cmd = ["steam", "-applaunch", "223710"] + flags + custom
                self._log(f"Launching via Steam: {' '.join(cmd)}")
                subprocess.Popen(cmd)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to start the game.\n{e}")
            self._log("Launch failed")

    def _on_reset(self, reset_saves: bool):
        dir_path = self.edit_dir.text().strip() or DEFAULT_DIR
        if not dir_exists(dir_path):
            QtWidgets.QMessageBox.critical(self, "Error", "Game directory does not exist.")
            return
        stats_dir = os.path.join(dir_path, "cryoffear")
        if not dir_exists(stats_dir):
            QtWidgets.QMessageBox.critical(self, "Error", "'cryoffear' folder not found.")
            return
        exe = os.path.join(stats_dir, "StatsReset.exe")
        if not file_exists(exe):
            QtWidgets.QMessageBox.critical(self, "Error", "StatsReset.exe not found.")
            return
        msg = "This will reset ALL saves." if reset_saves else "This will reset ALL unlocks/extras."
        if QtWidgets.QMessageBox.question(
            self, "Confirm Reset", msg + "\nAre you sure?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.Cancel,
            QtWidgets.QMessageBox.Cancel,
        ) != QtWidgets.QMessageBox.Yes:
            return
        if not IS_WINDOWS:
            QtWidgets.QMessageBox.information(self, "Not supported",
                "Save/unlock reset is not supported on Linux.")
            return
        try:
            subprocess.Popen([exe, "-save" if reset_saves else "-stats"], cwd=stats_dir)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to run StatsReset.exe.\n{e}")

    # ── Browse ───────────────────────────────────────────────────────────────

    def _on_browse(self):
        start = self.edit_dir.text().strip() or DEFAULT_DIR
        if not dir_exists(start):
            start = DEFAULT_DIR
        fn, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select cof.exe", start, "Executable (*.exe)"
        )
        if not fn:
            return
        self.edit_dir.setText(os.path.dirname(fn))
        dir_path = self.edit_dir.text().strip()
        if dir_path and file_exists(os.path.join(dir_path, "cof.exe")):
            was_first_run = not getattr(self, "first_run_done", False)
            set_first_run_done()
            self.first_run_done = True
            if was_first_run:
                # Only offer launcher replacement on first-time setup
                QtCore.QTimer.singleShot(200, lambda: self._offer_launcher_replace_first_run(dir_path))

    def _offer_launcher_replace_first_run(self, dir_path):
        if not IS_WINDOWS or not getattr(sys, "frozen", False):
            return
        original = os.path.join(dir_path, "CoFLauncher.exe")
        backup   = os.path.join(dir_path, "CoFLauncher_backup.exe")
        has_original = file_exists(original)
        has_backup   = file_exists(backup)

        if has_backup:
            return

        if has_original:
            extra = "A backup will be saved as CoFLauncher_backup.exe.\n\n"
        else:
            extra = "CoFLauncher.exe doesn't exist yet — it will be created fresh.\n\n"

        ret = QtWidgets.QMessageBox.question(
            self, "Replace CoFLauncher.exe",
            "Do you want to replace CoFLauncher.exe with BetterCof?\n\n"
            "This lets Steam launch BetterCof directly when you click Play.\n"
            + extra +
            "You can also do this later from the Configuration tab.",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        if ret != QtWidgets.QMessageBox.Yes:
            return
        try:
            if has_original:
                shutil.copy2(original, backup)
            shutil.copy2(sys.executable, original)
            done_msg = (
                "CoFLauncher.exe has been replaced.\nBackup saved as CoFLauncher_backup.exe."
                if has_original else
                "CoFLauncher.exe has been created successfully."
            )
            self._log("CoFLauncher.exe replaced" + (" — backup saved" if has_original else " — created fresh"))
            QtWidgets.QMessageBox.information(self, "Done", done_msg)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to replace launcher:\n{e}")

    # ── Resolution ───────────────────────────────────────────────────────────

    def _update_resolution_presets(self):
        aspect = self.cmb_aspect.currentText()
        self.cmb_presets.clear()
        presets = ASPECT_RESOLUTIONS.get(aspect, [])
        if presets:
            for w, h in presets:
                self.cmb_presets.addItem(f"{w} x {h}")
            self.cmb_presets.setCurrentIndex(len(presets) // 2)
            self._on_preset_changed(self.cmb_presets.currentText())
        else:
            self.cmb_presets.addItem("Custom")

    def _on_preset_changed(self, text):
        if text == "Custom":
            return
        try:
            w, h = text.replace(" ", "").split("x")
            self.edit_w.setText(w)
            self.edit_h.setText(h)
            self._update_preview()
        except Exception:
            pass

    # ── Flags / preview ──────────────────────────────────────────────────────

    def _collect_flags(self, w: int, h: int):
        screen = QtWidgets.QApplication.primaryScreen().size()
        if self.chk_cap_native.isChecked():
            w = min(w, screen.width())
            h = min(h, screen.height())
        flags = [
            "-game", "cryoffear",
            "-gl" if self.chk_gl.isChecked() else "-hw",
            "-heapsize", str(self.spin_heap.value()),
            "-w", str(w), "-h", str(h),
        ]
        flags.append("-windowed" if self.chk_windowed.isChecked() else "-fullscreen")
        if self.chk_nointro.isChecked():
            flags.append("-novid")
        if self.chk_2dmenu.isChecked():
            flags.append("-no3dmenu")
        flags.append("-16bpp" if self.chk_16bit.isChecked() else "-32bpp")
        flags.append("-noforcemparms" if self.chk_rawinput.isChecked() else "-noforcemaccel")
        if self._adv_enabled():
            flags += ["-exec", "bc_advancedsettings.cfg"]
        return flags

    def _parse_custom_args(self):
        text = (self.edit_custom.text() or "").strip()
        if not text:
            return []
        try:
            return shlex.split(text)
        except Exception:
            return [p for p in text.split(" ") if p]

    def _update_preview(self):
        try:
            w = int(self.edit_w.text()) if self.edit_w.text() else 1920
            h = int(self.edit_h.text()) if self.edit_h.text() else 1080
        except Exception:
            w, h = 1920, 1080
        flags  = self._collect_flags(w, h)
        custom = self._parse_custom_args()
        def _q(a):
            return f'"{a}"' if " " in a and not (a.startswith('"') and a.endswith('"')) else a
        self.preview_args.setText(" ".join(["cof.exe"] + [_q(a) for a in flags + custom]))

    # ── Settings load / save ─────────────────────────────────────────────────

    def _init_defaults(self):
        self.first_run_done = False
        self.btn_adv_toggle.setChecked(False)
        self.adv_name.setText("")
        self.adv_language.setValue(0)
        self.adv_brightness.setValue(0.0)
        self.adv_contrast.setValue(0.0)
        for chk in self._adv_checkboxes():
            chk.setChecked(False)
        self.adv_smokeparticlelimit.setValue(100)
        self.adv_noiseamount.setValue(0.0)

    def _adv_checkboxes(self):
        return [
            self.adv_screenblur, self.adv_bump, self.adv_specular, self.adv_highspecular,
            self.adv_cg_water, self.adv_weather, self.adv_ripples, self.adv_subtitles,
            self.adv_cheapweaponsmoke, self.adv_noiseeffect, self.adv_vignette,
            self.adv_propdistance, self.adv_nodoubletapdodge, self.adv_bloodeffects,
            self.adv_posteffects, self.adv_cameraeffect,
        ]

    def _load_from_settings(self):
        s = load_settings()
        self.first_run_done = s["first_run_done"]
        if s["dir"]:
            self.edit_dir.setText(s["dir"])
        self.edit_w.setText(str(s["w"]))
        self.edit_h.setText(str(s["h"]))
        self.chk_windowed.setChecked(s["windowed"])
        self.chk_gl.setChecked(s["gl"])
        self.chk_16bit.setChecked(s["bpp16"])
        self.chk_2dmenu.setChecked(s["menu2d"])
        self.chk_rawinput.setChecked(s["raw"])
        self.spin_heap.setValue(s["heap"])
        self.edit_custom.setText(s["custom"])
        self.btn_adv_toggle.setChecked(s["adv_enabled"])
        self.adv_name.setText(s["adv_name"])
        self.adv_language.setValue(s["adv_language"])
        self.adv_brightness.setValue(s["adv_brightness"])
        self.adv_contrast.setValue(s["adv_contrast"])
        adv_bool_keys = [
            "adv_screenblur", "adv_bump", "adv_specular", "adv_highspecular",
            "adv_cg_water", "adv_weather", "adv_ripples", "adv_subtitles",
            "adv_cheapweaponsmoke", "adv_noiseeffect", "adv_vignette",
            "adv_propdistance", "adv_nodoubletapdodge", "adv_bloodeffects",
            "adv_posteffects", "adv_cameraeffect",
        ]
        for key, chk in zip(adv_bool_keys, self._adv_checkboxes()):
            chk.setChecked(s[key])
        self.adv_smokeparticlelimit.setValue(s["adv_smokeparticlelimit"])
        self.adv_noiseamount.setValue(s["adv_noiseamount"])

    def _save_to_settings(self):
        adv_bool_keys = [
            "adv_screenblur", "adv_bump", "adv_specular", "adv_highspecular",
            "adv_cg_water", "adv_weather", "adv_ripples", "adv_subtitles",
            "adv_cheapweaponsmoke", "adv_noiseeffect", "adv_vignette",
            "adv_propdistance", "adv_nodoubletapdodge", "adv_bloodeffects",
            "adv_posteffects", "adv_cameraeffect",
        ]
        data = {
            "first_run_done": getattr(self, "first_run_done", False),
            "dir":     self.edit_dir.text().strip(),
            "w":       int(self.edit_w.text() or "1920"),
            "h":       int(self.edit_h.text() or "1080"),
            "windowed": self.chk_windowed.isChecked(),
            "gl":      self.chk_gl.isChecked(),
            "bpp16":   self.chk_16bit.isChecked(),
            "menu2d":  self.chk_2dmenu.isChecked(),
            "raw":     self.chk_rawinput.isChecked(),
            "heap":    int(self.spin_heap.value()),
            "custom":  self.edit_custom.text(),
            "adv_enabled":            self._adv_enabled(),
            "adv_name":               self.adv_name.text(),
            "adv_language":           int(self.adv_language.value()),
            "adv_brightness":         self.adv_brightness.value(),
            "adv_contrast":           self.adv_contrast.value(),
            "adv_smokeparticlelimit": int(self.adv_smokeparticlelimit.value()),
            "adv_noiseamount":        self.adv_noiseamount.value(),
        }
        for key, chk in zip(adv_bool_keys, self._adv_checkboxes()):
            data[key] = chk.isChecked()
        save_settings(data)
        self._log("Changes saved")

    def _reset_defaults(self):
        delete_settings()
        self.edit_dir.setText(DEFAULT_DIR)
        self.cmb_presets.setCurrentText("1920 x 1080")
        self.edit_w.setText("1920")
        self.edit_h.setText("1080")
        self.chk_windowed.setChecked(True)
        self.chk_gl.setChecked(True)
        self.chk_16bit.setChecked(False)
        self.chk_2dmenu.setChecked(True)
        self.chk_rawinput.setChecked(True)
        self.spin_heap.setValue(1536000)
        self.edit_custom.setText("")
        self.btn_adv_toggle.setChecked(False)
        self.adv_name.setText("")
        self.adv_language.setValue(0)
        self.adv_brightness.setValue(0.0)
        self.adv_contrast.setValue(0.0)
        for chk in self._adv_checkboxes():
            chk.setChecked(False)
        self.adv_smokeparticlelimit.setValue(100)
        self.adv_noiseamount.setValue(0.0)
        self._update_preview()
        self._save_to_settings()

    # ── CFG write ────────────────────────────────────────────────────────────

    def _write_cfg(self, dir_path: str):
        try:
            cfg_dir  = os.path.join(dir_path, "cryoffear")
            os.makedirs(cfg_dir, exist_ok=True)
            cfg_path = os.path.join(cfg_dir, "bc_advancedsettings.cfg")
            lines = []
            if self._adv_enabled():
                nm = (self.adv_name.text() or "").strip()
                if nm:
                    lines.append(f'name "{nm.replace(chr(34), chr(92)+chr(34))}"')
                lines += [
                    f"cl_coop_language {int(self.adv_language.value())}",
                    f"gl_brightness {self.adv_brightness.value():.2f}",
                    f"gl_contrast {self.adv_contrast.value():.2f}",
                    f"gl_screenblur {int(self.adv_screenblur.isChecked())}",
                    f"gl_bump {int(self.adv_bump.isChecked())}",
                    f"gl_specular {int(self.adv_specular.isChecked())}",
                    f"gl_highspecular {int(self.adv_highspecular.isChecked())}",
                    f"cg_water {int(self.adv_cg_water.isChecked())}",
                    f"r_weather {int(self.adv_weather.isChecked())}",
                    f"cl_ripples {int(self.adv_ripples.isChecked())}",
                    f"cl_subtitles {int(self.adv_subtitles.isChecked())}",
                    f"cl_cheapweaponsmoke {int(self.adv_cheapweaponsmoke.isChecked())}",
                    f"cl_smokeparticlelimit {int(self.adv_smokeparticlelimit.value())}",
                    f"cl_noiseeffect {int(self.adv_noiseeffect.isChecked())}",
                    f"cl_noiseamount {self.adv_noiseamount.value():.2f}",
                    f"cl_vignette {int(self.adv_vignette.isChecked())}",
                    f"cl_propdistance {int(self.adv_propdistance.isChecked())}",
                    f"cl_nodoubletapdodge {int(self.adv_nodoubletapdodge.isChecked())}",
                    f"cl_bloodeffects {int(self.adv_bloodeffects.isChecked())}",
                    f"gl_posteffects {int(self.adv_posteffects.isChecked())}",
                    f"cl_cameraeffect {int(self.adv_cameraeffect.isChecked())}",
                    "r_dynamic 1",
                    "gl_overbright 0",
                ]
            else:
                lines = ["r_dynamic 1", "gl_overbright 0"]
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except Exception:
            pass

    # ── First run ────────────────────────────────────────────────────────────

    def _first_run_check(self):
        try:
            if getattr(self, "first_run_done", False):
                return
            dir_path = self.edit_dir.text().strip() or DEFAULT_DIR
            if not (dir_exists(dir_path) and file_exists(os.path.join(dir_path, "cof.exe"))):
                QtWidgets.QMessageBox.information(self, "Path required",
                    "Select the Cry of Fear folder (cof.exe).")
                self._on_browse()
        except Exception:
            pass

    def _first_run_welcome(self):
        if not getattr(self, "first_run_done", False):
            QtWidgets.QMessageBox.information(self, "Welcome",
                "Welcome to BetterCof. Select the game folder (cof.exe).")
            self._on_browse()

    # ── Update checker ───────────────────────────────────────────────────────

    def _check_for_update(self):
        if not IS_WINDOWS or not getattr(sys, "frozen", False):
            return
        remote_v, latest_url = updater.fetch_update_info(VERSION_URL)
        if remote_v and latest_url and updater.is_newer(remote_v, VERSION):
            res = QtWidgets.QMessageBox.question(
                self, "Update Available",
                f"A new version of BetterCof is available!\n\n"
                f"  Current:  v{VERSION}\n"
                f"  Latest:   v{remote_v}\n\n"
                "Do you want to update now?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                QtWidgets.QMessageBox.Yes,
            )
            if res == QtWidgets.QMessageBox.Yes:
                updater.download_and_swap(latest_url, log=self._log)
                QtCore.QTimer.singleShot(50, QtWidgets.QApplication.quit)

    # ── Utilities ────────────────────────────────────────────────────────────

    def _apply_shadow(self, widget):
        effect = QtWidgets.QGraphicsDropShadowEffect(self)
        effect.setBlurRadius(16)
        effect.setOffset(0, 4)
        effect.setColor(QtGui.QColor(0, 0, 0, 120))
        widget.setGraphicsEffect(effect)

    def _log(self, message: str):
        try:
            msg = (message or "").strip()
            self._logs.append(msg)
            if len(self._logs) > 50:
                self._logs = self._logs[-50:]
            if hasattr(self, "footer_log"):
                self.footer_log.setText(msg)
        except Exception:
            pass

    def _set_icon(self):
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base, "Cof_simon.ico")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QtGui.QIcon(icon_path))

    def closeEvent(self, event):
        try:
            self._save_to_settings()
        finally:
            super().closeEvent(event)

    # ── Stylesheet ───────────────────────────────────────────────────────────

    def _apply_styles(self):
        BG       = "#12121f"
        BG_CARD  = "#1a1a2e"
        BG_INPUT = "#0d0d1a"
        BORDER   = "#2e2e4a"
        BORDER_H = "#4a4a70"
        ACCENT   = "#4fc3f7"
        FG       = "#e0e0e0"
        FG_DIM   = "#888888"

        self.setStyleSheet(f"""
        QWidget {{
            background-color: {BG_CARD};
            color: {FG};
            font-family: 'Segoe UI', Arial;
            font-size: 13px;
        }}
        QLabel {{ background: transparent; border: none; }}
        QLabel#AppTitle    {{ font-size: 24px; font-weight: bold; color: #ffffff; }}
        QLabel#AppSubtitle {{ font-size: 11px; color: {FG_DIM}; }}
        QLabel#FooterLabel    {{ font-size: 10px; color: #555; }}
        QLabel#FooterLogLabel {{ font-size: 10px; color: {ACCENT}; }}
        QLabel#PluginNote     {{ font-size: 11px; color: #f5a623; }}
        QLabel#CofInfoLabel   {{ font-size: 11px; color: {FG_DIM}; }}

        QGroupBox {{
            border: 1px solid {BORDER};
            border-radius: 6px;
            margin-top: 14px;
            padding-top: 18px;
            background-color: {BG_CARD};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 10px; padding: 2px 6px;
            color: {ACCENT}; font-weight: bold; font-size: 12px;
            background-color: {BG_CARD};
        }}

        QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
            background-color: {BG_INPUT}; border: 1px solid {BORDER};
            border-radius: 5px; padding: 6px 8px; color: {FG};
            selection-background-color: #2a4a6a;
        }}
        QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover, QComboBox:hover {{ border-color: {BORDER_H}; }}
        QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{ border-color: {ACCENT}; }}
        QComboBox QAbstractItemView {{
            background-color: {BG_INPUT}; border: 1px solid {BORDER};
            selection-background-color: {BORDER_H}; color: {FG}; outline: none;
        }}

        QCheckBox {{ spacing: 8px; background: transparent; }}
        QCheckBox::indicator {{
            width: 16px; height: 16px;
            border: 1px solid {BORDER_H}; border-radius: 3px;
            background-color: {BG_INPUT};
        }}
        QCheckBox::indicator:hover   {{ border-color: {ACCENT}; }}
        QCheckBox::indicator:checked {{ background-color: {ACCENT}; border-color: {ACCENT}; }}

        QToolBar {{ background: transparent; border: none; spacing: 6px; }}
        QToolBar QToolButton {{
            background-color: {BG_INPUT}; border: 1px solid {BORDER};
            border-radius: 5px; padding: 7px 14px; color: {FG};
        }}
        QToolBar QToolButton:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}

        QPushButton {{
            background-color: {BG_INPUT}; border: 1px solid {BORDER};
            border-radius: 5px; padding: 9px 18px; color: {FG};
        }}
        QPushButton:hover   {{ border-color: {ACCENT}; color: {ACCENT}; }}
        QPushButton:pressed {{ background-color: {BG}; }}
        QPushButton:disabled {{ color: #444; border-color: {BORDER}; }}

        QPushButton#PrimaryButton {{
            background-color: #0d7377; border: 1px solid #0d9e9e;
            color: #ffffff; font-weight: bold; padding: 10px 24px;
        }}
        QPushButton#PrimaryButton:hover   {{ background-color: #0f8f8f; }}
        QPushButton#PrimaryButton:pressed {{ background-color: #0a5c5f; }}

        QPushButton#GhostButton {{
            background: transparent; border: 1px solid {BORDER}; color: {FG_DIM};
        }}
        QPushButton#GhostButton:hover {{ border-color: {BORDER_H}; color: {FG}; }}

        QTabWidget::pane {{
            border: 1px solid {BORDER}; background-color: {BG_CARD}; top: -1px;
        }}
        QTabBar::tab {{
            background-color: {BG}; border: 1px solid {BORDER};
            border-bottom: none; border-top-left-radius: 5px; border-top-right-radius: 5px;
            padding: 8px 16px; margin-right: 3px; color: {FG_DIM};
        }}
        QTabBar::tab:hover    {{ color: {FG}; border-color: {BORDER_H}; }}
        QTabBar::tab:selected {{
            background-color: {BG_CARD}; color: {ACCENT};
            border-color: {ACCENT}; border-bottom: 1px solid {BG_CARD};
        }}
        QTabBar::tab:!selected {{ margin-top: 2px; }}

        QScrollBar:vertical {{ background: {BG}; width: 10px; margin: 0; }}
        QScrollBar::handle:vertical {{
            background: {BORDER_H}; border-radius: 5px; min-height: 20px;
        }}
        QScrollBar::handle:vertical:hover {{ background: #6a6a9a; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        QScrollArea {{ border: none; background: transparent; }}
        QScrollArea > QWidget > QWidget {{ background: transparent; }}
        """)
