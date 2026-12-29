"""DarkPrism's non-intercepting desktop application entry point.

This fork reuses Fleasion's GPL-3.0 profile editor and asset inspection
components, but does not start a game-client proxy, modify client files,
read browser credentials, or launch third-party clients.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QCloseEvent, QIcon, QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QMenu,
    QPushButton,
    QStyle,
    QSystemTrayIcon,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from fleasion.appearance import ACCENT_KEYS, COLOR_MODES, STYLES
from fleasion.cache.cache_manager import CacheManager
from fleasion.config import ConfigFolderWatcher
from fleasion.config.app_config import AppConfig
from fleasion.gui.cache_viewer.tab import CacheViewerTab
from fleasion.gui.replacer_tab import ReplacerTab
from fleasion.gui.theme import ThemeManager
from fleasion.localization import apply_language_direction, set_language
from fleasion.metadata import APP_METADATA
from fleasion.utils.paths import (
    APP_CACHE_DIR,
    CONFIG_DIR,
    CONFIGS_FOLDER,
    EXPORTS_DIR,
    FASTFLAG_PROFILES_FOLDER,
    LOCAL_APPDATA,
    LOGS_DIR,
    PREJSONS_DIR,
    SCRAPER_CACHE_DIR,
    USER_HOME,
    get_icon_path,
)
from fleasion.utils.roblox.asset_types import AssetType


# Supported local file formats; unknown extensions remain importable as Model
# payloads so users can still inspect/export their raw data.
_EXTENSION_TYPES: dict[str, AssetType] = {
    ".png": AssetType.Image,
    ".jpg": AssetType.Image,
    ".jpeg": AssetType.Image,
    ".webp": AssetType.Image,
    ".bmp": AssetType.Image,
    ".gif": AssetType.Image,
    ".tga": AssetType.Image,
    ".dds": AssetType.Image,
    ".ktx": AssetType.Image,
    ".ktx2": AssetType.Image,
    ".wav": AssetType.Audio,
    ".mp3": AssetType.Audio,
    ".ogg": AssetType.Audio,
    ".flac": AssetType.Audio,
    ".m4a": AssetType.Audio,
    ".opus": AssetType.Audio,
    ".obj": AssetType.Mesh,
    ".mesh": AssetType.Mesh,
    ".glb": AssetType.Mesh,
    ".gltf": AssetType.Mesh,
    ".anim": AssetType.Animation,
    ".rbxm": AssetType.Model,
    ".rbxmx": AssetType.Model,
    ".fbx": AssetType.Model,
    ".json": AssetType.FontFace,
}

_MAX_IMPORT_BYTES = 256 * 1024 * 1024


def asset_type_for_path(path: Path) -> AssetType:
    """Return a best-effort Fleasion asset type for a local file extension."""
    return _EXTENSION_TYPES.get(path.suffix.casefold(), AssetType.Model)


def _local_asset_id(path: Path, payload: bytes) -> str:
    """Build a stable, filesystem-safe local asset identifier."""
    stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", path.stem).strip("_")[:36] or "asset"
    digest = hashlib.sha256(payload).hexdigest()[:20]
    return f"local_{stem}_{digest}"


def _legacy_config_directory() -> Path:
    """Locate the previous Fleasion user-data directory without touching the game client."""
    if sys.platform.startswith("linux"):
        import os

        config_home = Path(os.environ.get("XDG_CONFIG_HOME", USER_HOME / ".config")).expanduser()
        return config_home / "Fleasion"
    return LOCAL_APPDATA / "FleasionNT"


def _copy_legacy_tree(source: Path, destination: Path, *, max_total_bytes: int = 1_073_741_824) -> int:
    """Copy regular user files without following symlinks or overwriting DarkPrism data."""
    if not source.is_dir() or destination.exists():
        return 0

    copied_bytes = 0
    destination.mkdir(parents=True, exist_ok=True)
    for item in sorted(source.rglob("*")):
        if item.is_symlink():
            continue
        relative = item.relative_to(source)
        if len(relative.parts) > 11:
            continue
        target = destination / relative
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        if not item.is_file():
            continue
        size = item.stat().st_size
        if size <= 0 or size > _MAX_IMPORT_BYTES or copied_bytes + size > max_total_bytes:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
        copied_bytes += size
    return copied_bytes


def _migrate_legacy_fleasion_data() -> dict[str, object]:
    """Import local profiles/presets once; never copy secrets or client configuration."""
    report_path = CONFIG_DIR / "migration_report.json"
    if report_path.exists():
        return {}

    legacy_root = _legacy_config_directory()
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    copied: dict[str, int] = {}
    for folder_name, destination in (
        ("configs", CONFIGS_FOLDER),
        ("PreJsons", PREJSONS_DIR),
    ):
        source = legacy_root / folder_name
        if source.exists():
            copied[folder_name] = _copy_legacy_tree(source, destination)

    safe_settings: dict[str, object] = {}
    legacy_settings = legacy_root / "settings.json"
    if not (CONFIG_DIR / "settings.json").exists() and legacy_settings.is_file():
        try:
            stored = json.loads(legacy_settings.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            stored = {}
        safe_keys = {
            "appearance_style",
            "color_mode",
            "accent_color",
            "custom_accent_color",
            "audio_volume",
            "obj_show_grid",
            "obj_show_wireframe",
            "open_dashboard_on_launch",
            "close_to_tray",
            "show_names",
            "show_creator_id",
            "export_naming",
            "last_config",
            "enabled_configs",
        }
        if isinstance(stored, dict):
            safe_settings = {key: stored[key] for key in safe_keys if key in stored}

    report = {
        "migration_version": 1,
        "source": str(legacy_root),
        "completed_at": datetime.now(UTC).isoformat(),
        "copied_folders": copied,
        "not_migrated": [
            "settings and credentials other than selected visual preferences",
            "FastFlagProfiles",
            "accounts and browser cookies",
            "proxy certificates and traffic",
            "third-party game-client caches and files",
            "client modifications and file locks",
        ],
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return safe_settings


def _open_directory(path: Path) -> None:
    """Open an application-owned folder in the platform file manager."""
    path.mkdir(parents=True, exist_ok=True)
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve())))


class LocalAssetLibrary(QWidget):
    """Offline importer and viewer backed by DarkPrism's own asset cache."""

    def __init__(
        self,
        cache_manager: CacheManager,
        app_config: AppConfig,
        replacer_tab: ReplacerTab,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.cache_manager = cache_manager
        self.app_config = app_config
        self.replacer_tab = replacer_tab

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        toolbar = QHBoxLayout()
        self.import_button = QPushButton("Import assets")
        self.import_button.clicked.connect(self.import_assets)
        toolbar.addWidget(self.import_button)

        self.open_cache_button = QPushButton("Open asset storage")
        self.open_cache_button.clicked.connect(lambda: _open_directory(SCRAPER_CACHE_DIR))
        toolbar.addWidget(self.open_cache_button)

        self.open_packs_button = QPushButton("Community presets")
        self.open_packs_button.clicked.connect(self.replacer_tab.open_prejsons_browser)
        toolbar.addWidget(self.open_packs_button)

        self.clear_button = QPushButton("Clear local library")
        self.clear_button.clicked.connect(self.clear_library)
        toolbar.addWidget(self.clear_button)
        toolbar.addStretch()
        root.addLayout(toolbar)

        self.notice = QLabel(
            "Offline asset library. Imports are copied into DarkPrism storage; "
            "nothing is read from or written to a running game client."
        )
        self.notice.setWordWrap(True)
        root.addWidget(self.notice)

        self.viewer = CacheViewerTab(
            cache_manager,
            None,
            self,
            app_config.settings,
            layout=app_config.layout,
            defer_setup=True,
        )
        # Local IDs should not trigger remote name lookups.
        self.viewer.set_show_names(False)
        for _ in self.viewer.build_ui():
            pass
        self.viewer.set_proxy_features_enabled(False)
        self.viewer.replacer_tab = replacer_tab
        root.addWidget(self.viewer, 1)

    def import_assets(self) -> None:
        """Copy selected local assets into the managed cache and index them."""
        filenames, _ = QFileDialog.getOpenFileNames(
            self,
            "Import local assets",
            str(Path.home()),
            "Supported assets (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.tga *.dds "
            "*.ktx *.ktx2 *.wav *.mp3 *.ogg *.flac *.m4a *.opus *.obj *.mesh "
            "*.glb *.gltf *.anim *.rbxm *.rbxmx *.fbx *.json);;All files (*)",
        )
        if not filenames:
            return

        imported = 0
        failures: list[str] = []
        for filename in filenames:
            path = Path(filename)
            try:
                size = path.stat().st_size
                if size <= 0 or size > _MAX_IMPORT_BYTES:
                    raise ValueError("File is empty or exceeds the 256 MiB import limit")
                payload = path.read_bytes()
                asset_type = asset_type_for_path(path)
                asset_id = _local_asset_id(path, payload)
                stored = self.cache_manager.store_asset(
                    asset_id,
                    int(asset_type),
                    payload,
                    url=f"local://{path.name}",
                    metadata={
                        "source": "darkprism-local-import",
                        "filename": path.name,
                        "original_path": str(path.resolve()),
                        "imported_at": datetime.now(UTC).isoformat(),
                    },
                )
                if not stored:
                    raise OSError("Asset storage rejected the file")
                imported += 1
            except (OSError, ValueError) as exc:
                failures.append(f"{path.name}: {exc}")

        self.cache_manager.save_index()
        self.viewer._refresh_assets()
        summary = f"Imported {imported} asset(s)."
        if failures:
            summary += "\n\nCould not import:\n" + "\n".join(failures[:12])
            QMessageBox.warning(self, "Import completed with warnings", summary)
        else:
            QMessageBox.information(self, "Import complete", summary)

    def clear_library(self) -> None:
        answer = QMessageBox.question(
            self,
            "Clear local library",
            "Delete all assets stored in DarkPrism's local asset library? "
            "This does not delete the original files.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.cache_manager.delete_everything()
        self.viewer._refresh_assets()

    def shutdown(self) -> None:
        self.viewer.shutdown()


class SettingsPage(QWidget):
    """Settings that only affect DarkPrism itself."""

    def __init__(self, app_config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        settings = app_config.settings
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)

        title = QLabel("DarkPrism settings")
        title.setObjectName("PageTitle")
        root.addWidget(title)

        appearance = QFormLayout()
        self.style_combo = self._combo(STYLES, settings.appearance_style)
        self.style_combo.currentTextChanged.connect(
            lambda value: setattr(settings, "appearance_style", value)
        )
        appearance.addRow("Interface style", self.style_combo)

        self.theme_combo = self._combo(COLOR_MODES, settings.color_mode)
        self.theme_combo.currentTextChanged.connect(
            lambda value: setattr(settings, "color_mode", value)
        )
        appearance.addRow("Color theme", self.theme_combo)

        self.accent_combo = self._combo(ACCENT_KEYS, settings.accent_color)
        self.accent_combo.currentTextChanged.connect(
            lambda value: setattr(settings, "accent_color", value)
        )
        appearance.addRow("Accent color", self.accent_combo)
        root.addLayout(appearance)

        self.close_to_tray = QCheckBox("Close to system tray")
        self.close_to_tray.setChecked(settings.close_to_tray)
        self.close_to_tray.toggled.connect(
            lambda value: setattr(settings, "close_to_tray", value)
        )
        root.addWidget(self.close_to_tray)

        self.open_on_launch = QCheckBox("Show dashboard when DarkPrism starts")
        self.open_on_launch.setChecked(settings.open_dashboard_on_launch)
        self.open_on_launch.toggled.connect(
            lambda value: setattr(settings, "open_dashboard_on_launch", value)
        )
        root.addWidget(self.open_on_launch)

        root.addSpacing(12)
        folders = (
            ("Application data", CONFIG_DIR),
            ("JSON configurations", CONFIGS_FOLDER),
            ("Community presets", PREJSONS_DIR),
            ("FastFlag profiles (stored only)", FASTFLAG_PROFILES_FOLDER),
            ("Asset storage", SCRAPER_CACHE_DIR),
            ("Exports", EXPORTS_DIR),
            ("Logs", LOGS_DIR),
            ("Preview cache", APP_CACHE_DIR),
        )
        for label, path in folders:
            row = QHBoxLayout()
            text = QLabel(f"{label}: {path}")
            text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            row.addWidget(text, 1)
            button = QPushButton("Open")
            button.clicked.connect(lambda _checked=False, folder=path: _open_directory(folder))
            row.addWidget(button)
            root.addLayout(row)
        root.addStretch()

    @staticmethod
    def _combo(values: tuple[str, ...] | list[str], current: str) -> QComboBox:
        combo = QComboBox()
        combo.addItems(list(values))
        index = combo.findText(current)
        if index >= 0:
            combo.setCurrentIndex(index)
        return combo


class HealthPage(QWidget):
    """Local-only diagnostics for DarkPrism storage and configuration."""

    def __init__(self, app_config: AppConfig, cache_manager: CacheManager) -> None:
        super().__init__()
        self.app_config = app_config
        self.cache_manager = cache_manager
        root = QVBoxLayout(self)
        title = QLabel("Health check")
        title.setObjectName("PageTitle")
        root.addWidget(title)
        self.report = QLabel()
        self.report.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.report.setWordWrap(True)
        root.addWidget(self.report)
        run = QPushButton("Run health check")
        run.clicked.connect(self.refresh)
        root.addWidget(run)
        root.addStretch()
        self.refresh()

    def refresh(self) -> None:
        checks = [
            ("Application folder", CONFIG_DIR.is_dir()),
            ("Configuration folder", CONFIGS_FOLDER.is_dir()),
            ("Profiles readable", bool(self.app_config.profiles.names())),
            ("Asset index readable", isinstance(self.cache_manager.index.get("assets"), dict)),
            ("Export folder", EXPORTS_DIR.is_dir()),
        ]
        lines = ["DarkPrism local health report", ""]
        lines.extend(
            f"{'PASS' if passed else 'FAIL'}  {name}" for name, passed in checks
        )
        lines.extend(
            [
                "",
                f"Profiles: {len(self.app_config.profiles.names())}",
                f"Local assets: {len(self.cache_manager.list_assets())}",
                "",
                "Client proxy, client-file repair, account-cookie access, and FastFlag "
                "injection are not part of this build.",
            ]
        )
        self.report.setText("\n".join(lines))


class DarkPrismWindow(QMainWindow):
    """DarkPrism's safe desktop shell around Fleasion's reusable local tools."""

    def __init__(self, app: QApplication, app_config: AppConfig) -> None:
        super().__init__()
        self.app = app
        self.app_config = app_config
        self._quitting = False
        self.setWindowTitle(f"{APP_METADATA.name} — DarkLabs™")
        self.resize(1280, 820)

        if icon_path := get_icon_path():
            self.setWindowIcon(QIcon(str(icon_path)))

        cache_manager = CacheManager(app_config.settings)
        self.cache_manager = cache_manager

        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("DarkPrismTabs")
        self.setCentralWidget(self.tabs)

        self.replacer = ReplacerTab(app_config, launch_roblox=None, parent=self.tabs)
        # This enables editing and exporting local JSON profiles only. The
        # application entry point never starts a client proxy or launcher.
        self.replacer.set_proxy_features_enabled(True)
        notice_page = QWidget()
        notice_layout = QVBoxLayout(notice_page)
        notice = QLabel(
            "Profiles and replacement rules are editable and exportable as local JSON. "
            "This DarkPrism build does not apply them by intercepting a third-party client."
        )
        notice.setWordWrap(True)
        notice_layout.addWidget(notice)
        notice_layout.addWidget(self.replacer, 1)
        self.tabs.addTab(notice_page, "Replacer")

        self.library = LocalAssetLibrary(cache_manager, app_config, self.replacer, self.tabs)
        self.tabs.addTab(self.library, "Asset Library")

        self.settings_page = SettingsPage(app_config, self.tabs)
        self.tabs.addTab(self.settings_page, "Settings")

        self.health_page = HealthPage(app_config, cache_manager)
        self.tabs.addTab(self.health_page, "Health")

        self.statusBar().showMessage(
            f"DarkPrism {APP_METADATA.version_label}  |  Local workspace mode"
        )

        self.tray: QSystemTrayIcon | None = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            icon = self.windowIcon()
            if icon.isNull():
                icon = self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
            self.tray = QSystemTrayIcon(icon, self)
            menu = self._build_tray_menu()
            self.tray.setContextMenu(menu)
            self.tray.activated.connect(self._tray_activated)
            self.tray.show()

        self.folder_watcher = ConfigFolderWatcher(app_config.profiles, parent=app)
        self.folder_watcher.configs_changed.connect(self.replacer.refresh_configs_from_disk)
        app.aboutToQuit.connect(self.folder_watcher.stop)
        app.aboutToQuit.connect(self.library.shutdown)
        app.aboutToQuit.connect(app_config.file.flush)
        app.aboutToQuit.connect(cache_manager.save_index)

    def _build_tray_menu(self):
        menu = QMenu(self)
        open_action = QAction("Open DarkPrism", self)
        open_action.triggered.connect(self.show_dashboard)
        menu.addAction(open_action)

        configs_action = QAction("Open Configs", self)
        configs_action.triggered.connect(lambda: _open_directory(CONFIGS_FOLDER))
        menu.addAction(configs_action)

        exports_action = QAction("Open Exports", self)
        exports_action.triggered.connect(lambda: _open_directory(EXPORTS_DIR))
        menu.addAction(exports_action)

        presets_action = QAction("Open PreJsons", self)
        presets_action.triggered.connect(lambda: _open_directory(PREJSONS_DIR))
        menu.addAction(presets_action)

        health_action = QAction("Health Check", self)
        health_action.triggered.connect(lambda: self.tabs.setCurrentWidget(self.health_page))
        menu.addAction(health_action)

        about_action = QAction("About DarkPrism", self)
        about_action.triggered.connect(self.show_about)
        menu.addAction(about_action)

        menu.addSeparator()
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.exit_application)
        menu.addAction(exit_action)
        return menu

    def _tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_dashboard()

    def show_dashboard(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def exit_application(self) -> None:
        self._quitting = True
        self.app.quit()

    def closeEvent(self, event: QCloseEvent) -> None:
        if (
            not self._quitting
            and self.tray is not None
            and self.app_config.settings.close_to_tray
        ):
            self.hide()
            event.ignore()
            return
        self._quitting = True
        super().closeEvent(event)

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            "About DarkPrism",
            "<b>DarkPrism by DarkLabs™</b><br>"
            f"Version {APP_METADATA.version_label}<br><br>"
            "A GPL-3.0-compliant derivative of Fleasion. "
            "Original contributors retain their attribution and copyright notices.<br><br>"
            "Upstream project: github.com/fleasion/Fleasion<br>"
            "License: GNU GPL version 3.0",
        )


def run_darkprism_application() -> None:
    """Start the non-intercepting DarkPrism desktop application."""
    QApplication.setApplicationName(APP_METADATA.name)
    QApplication.setApplicationDisplayName(APP_METADATA.name)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    migrated_preferences = _migrate_legacy_fleasion_data()
    app_config = AppConfig.load()
    available_profiles = set(app_config.profiles.names())
    for key, value in migrated_preferences.items():
        if key == "last_config" and value not in available_profiles:
            continue
        if key == "enabled_configs" and isinstance(value, list):
            value = [name for name in value if isinstance(name, str) and name in available_profiles]
        try:
            setattr(app_config.settings, key, value)
        except (TypeError, ValueError):
            continue
    if migrated_preferences:
        app_config.file.flush()
    FASTFLAG_PROFILES_FOLDER.mkdir(parents=True, exist_ok=True)
    set_language(app_config.settings.language)
    apply_language_direction(app)
    ThemeManager.follow(app_config.settings)

    window = DarkPrismWindow(app, app_config)
    window.show()
    raise SystemExit(app.exec())
