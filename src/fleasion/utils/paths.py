"""Application paths and constants."""

import os
import sys
from pathlib import Path

from fleasion.metadata import APP_METADATA

# Legacy process identifiers remain for configuration migration only.
if sys.platform == 'darwin':
    _roblox_process = 'RobloxPlayer'
    _roblox_studio_process = 'RobloxStudio'
elif sys.platform.startswith('linux'):
    _roblox_process = 'sober'
    _roblox_studio_process = 'RobloxStudioBeta.exe'
else:
    _roblox_process = 'RobloxPlayerBeta.exe'
    _roblox_studio_process = 'RobloxStudioBeta.exe'
ROBLOX_PROCESS = _roblox_process
ROBLOX_STUDIO_PROCESS = _roblox_studio_process

# Network interception is not part of the DarkPrism fork's supported scope.
PROXY_TARGET_HOST = ''
PROXY_PORT = 0
MACOS_PROXY_BACKEND_PORT = 0
MACOS_PROXY_HELPER_CONTROL_PORT = 0
STRIPPABLE_ASSET_TYPES = set()

ICON_FILENAME = 'darkprismlogo.icns' if sys.platform == 'darwin' else 'darkprismlogo.ico'

_LOCAL_APPDATA_OVERRIDE_ARG = '--darkprism-user-localappdata='
_USER_HOME_ENV = 'DARKPRISM_USER_HOME'


def _get_user_home() -> Path:
    value = os.environ.get(_USER_HOME_ENV)
    if value:
        return Path(os.path.expandvars(value)).expanduser()
    return Path.home()


def _get_local_appdata() -> Path:
    """Return the intended interactive user's local application-data directory."""
    for arg in sys.argv[1:]:
        if arg.startswith(_LOCAL_APPDATA_OVERRIDE_ARG):
            value = arg.split('=', 1)[1].strip().strip('"')
            if value:
                return Path(os.path.expandvars(value))

    if sys.platform == 'darwin':
        return USER_HOME / 'Library' / 'Application Support'

    local_appdata = os.environ.get('LOCALAPPDATA')
    if local_appdata:
        return Path(local_appdata)

    if sys.platform == 'win32':
        return Path.home() / 'AppData' / 'Local'

    return USER_HOME


def _get_config_dir() -> Path:
    """Return DarkPrism's application-data directory."""
    if sys.platform.startswith('linux'):
        xdg_config_home = os.environ.get('XDG_CONFIG_HOME')
        if xdg_config_home:
            return Path(os.path.expandvars(xdg_config_home)).expanduser() / 'DarkPrism'
        return USER_HOME / '.config' / 'DarkPrism'
    return LOCAL_APPDATA / 'DarkPrism'


USER_HOME = _get_user_home()
LOCAL_APPDATA = _get_local_appdata()

# Retained as inert compatibility constants for legacy modules. DarkPrism
# must never read, delete, lock, or modify these third-party client files.
STORAGE_DB = USER_HOME / '.darkprism-disabled' / 'rbx-storage.db'
STORAGE_DB_GDK = STORAGE_DB

CONFIG_DIR = _get_config_dir()
APP_CACHE_DIR = CONFIG_DIR / 'cache'
FFLAG_CATALOG_CACHE_FILENAME = 'fflag_browser.json'
CONFIG_FILE = CONFIG_DIR / 'settings.json'
CONFIGS_FOLDER = CONFIG_DIR / 'configs'
FASTFLAG_PROFILES_FOLDER = CONFIG_DIR / 'FastFlagProfiles'
LOGS_DIR = CONFIG_DIR / 'logs'
LOG_FILE = LOGS_DIR / 'darkprism.log'
FFLAG_SCANS_DIR = CONFIG_DIR / 'fflag_scans'
SCRAPER_CACHE_DIR = CONFIG_DIR / 'ScraperCache'
EXPORTS_DIR = CONFIG_DIR / 'Exports'
CONVERTED_MESHES_DIR = APP_CACHE_DIR / 'converted_meshes'

# Third-party account/session management is not enabled in this fork.
ACCOUNTS_FILE = CONFIG_DIR / 'accounts.json'
ACCOUNTS_KEY_FILE = CONFIG_DIR / 'accounts.key'

# Inert compatibility path; no CA is generated or installed.
PROXY_CA_DIR = CONFIG_DIR / 'proxy_ca'
PROXY_TRAFFIC_FILE = CONFIG_DIR / 'proxy_traffic.json'

PREJSONS_DIR = CONFIG_DIR / 'PreJsons'
ORIGINALS_DIR = PREJSONS_DIR / 'originals'
REPLACEMENTS_DIR = PREJSONS_DIR / 'replacements'

MODIFICATIONS_JSON = CONFIG_DIR / 'modifications.json'
MOD_ORIGINALS_DIR = CONFIG_DIR / 'ModOriginals'
MOD_CACHE_DIR = CONFIG_DIR / 'ModCache'


def get_icon_path() -> Path | None:
    """Get the path to the DarkPrism application icon file."""
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).parent.parent))
    candidates = (
        ('darkprismlogo.icns', 'darkprismlogo.ico')
        if sys.platform == 'darwin'
        else ('darkprismlogo.ico', 'darkprismlogo.icns')
    )
    for filename in candidates:
        path = base / filename
        if path.exists():
            return path
    return None
