# DarkPrism

**DarkPrism by DarkLabs™** is a GPL-3.0-compliant community fork derived from [Fleasion](https://github.com/fleasion/Fleasion). It retains upstream history, the original license, and contributor attribution.

DarkPrism reuses Fleasion's profile manager, Replacer rule editor, conflict display, local asset preview/export pipeline, conversion tools, appearance controls, and tray foundations. The normal DarkPrism entry point is a separate local-workspace application; it does not start the legacy game-client proxy, modify client files, read browser credentials, or launch third-party clients.

## Current application tabs

- **Replacer** — original Fleasion JSON profile selector, nested rule editor, conditional filters, conflict display, import/export and PreJsons browser, operating on local creator profiles.
- **Asset Library** — import local image/audio/mesh/animation/model files into DarkPrism's own index, search and preview, then export supported formats through the upstream viewer and converter components.
- **Settings** — interface style, color theme, accent, close-to-tray behavior, app-data folders, and profile/asset paths.
- **Health** — local configuration, library-index, export-folder and workspace checks.
- **System tray** — dashboard, configs, exports, PreJsons, health check, About and Exit.

The Asset Library uses the existing Fleasion cache viewer as a local file browser. It does not scrape running-game traffic. Asset-name lookups are off by default. If an export needs a texture that is not already in the local library, DarkPrism does not fetch it using game credentials; import the file locally first.

## Explicit scope

This fork excludes live interception of Roblox Player or Sober traffic, TLS/session-key extraction, local CA installation, editing/deleting/locking game-client files, reading browser cookies or .ROBLOSECURITY, FastFlag injection/scanning, account-cookie storage, private-server/friend joining, and multi-instance game launching.

FastFlagProfiles/ remains a recognizable data folder for configuration layout compatibility, but it is not applied to a game client. Existing FastFlag profiles and account/session data are intentionally not migrated.

## Installation from source

The upstream source uses Python 3.15, uv, PySide6 and the libfleasion Rust/Python workspace.

Install the project environment with uv python install and uv sync --locked --group dev, then launch with uv run darkprism.

To build a standalone package on the current operating system, run uv run build. Use uv run build --clean for a clean rebuild.

Build outputs use DarkPrism names:

- Windows: dist/DarkPrism-v<version>-Windows.exe
- Linux: dist/DarkPrism-v<version>-Linux
- macOS: dist/DarkPrism.app

Native packaging still needs to be built and tested on each target OS. The source repository does not contain prebuilt installers.

## User data

DarkPrism stores its data separately from Fleasion:

- **Windows:** %LOCALAPPDATA%\\DarkPrism
- **macOS:** ~/Library/Application Support/DarkPrism
- **Linux:** $XDG_CONFIG_HOME/DarkPrism or ~/.config/DarkPrism

Expected folders include settings.json, configs/, FastFlagProfiles/, ScraperCache/, cache/, Exports/, PreJsons/, logs/, and migration_report.json.

### First-run migration

On first launch, DarkPrism checks the previous Fleasion user-data directory and copies local configs/ and PreJsons/ files into the new DarkPrism directory if those destinations do not already exist. It also migrates a small allowlist of appearance and layout preferences. It does not copy raw settings files, account credentials, browser cookies, FastFlag profiles, proxy certificates/traffic, client caches, or game-client files. The migration report records what was copied.

Config JSON files remain at the root of configs/; their asset directories may be nested up to ten levels. Existing relative paths are preserved.

## Development and tests

Use the upstream CONTRIBUTING.md for the Rust/Python build environment. The darkprism-rebrand branch runs the Windows, Linux and macOS package workflow and DarkPrism-specific scope/configuration tests.

Internal Python imports and the compiled Rust extension retain the fleasion namespace for compatibility with the upstream codebase. The installed command is darkprism.

## License and attribution

DarkPrism is a modified derivative of Fleasion and is distributed under **GNU GPL version 3**. See LICENSE for the full license. Preserve copyright notices and contributor credits, mark modified files, and provide the corresponding source when distributing binaries.

Upstream project: https://github.com/fleasion/Fleasion

DarkPrism fork: https://github.com/DarkPrism-2K12/Fleasion

**DarkLabs™ is not affiliated with or endorsed by Roblox Corporation.**
