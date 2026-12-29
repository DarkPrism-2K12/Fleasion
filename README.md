# DarkPrism

**DarkPrism by DarkLabs™** is a GPL-3.0-compliant community fork derived from [Fleasion](https://github.com/fleasion/Fleasion). It retains upstream history and contributor attribution.

DarkPrism is being adapted as a desktop asset workspace and configuration manager. This fork does not enable interception or modification of Roblox Player, Roblox Studio, Sober, or other third-party game clients. Network interception, local CA installation, client-file/cache modification, FastFlag injection, account-cookie extraction, and multi-instance client launching are disabled or excluded.

## Project status

This is an in-progress fork/rebrand. Internal Python import paths remain `fleasion` for compatibility with the upstream Rust/Python extension while the installed distribution and user-facing identity are DarkPrism.

## Features retained for the permitted workspace

- Original profile/configuration data model and JSON configuration format.
- Replacer-style rule organization and profile management for local creator workspaces.
- Local asset library, import, metadata, preview, and export components where independent of third-party client interception.
- Image, audio, mesh, and animation inspection tools where supported by the installed build.
- Community pack and PreJsons organization, subject to content licensing and package validation.
- Desktop preferences, appearance, tray, and local application diagnostics as these are decoupled from client modification.

Features that rely on intercepting a third-party game client are not part of the supported DarkPrism feature set.

## User data

DarkPrism stores its application data separately from Fleasion:

- Windows: `%LOCALAPPDATA%\\DarkPrism`
- macOS: `~/Library/Application Support/DarkPrism`
- Linux: `$XDG_CONFIG_HOME/DarkPrism` or `~/.config/DarkPrism`

Expected data folders: `settings.json`, `configs/`, `FastFlagProfiles/`, `ScraperCache/`, `cache/`, `Exports/`, `PreJsons/`, and `logs/`.

Do not copy account tokens, browser cookies, private keys, or third-party client cache files into this directory.

## Configuration compatibility

The fork retains upstream JSON profile structures where compatible. The app's internal import package remains `fleasion`; this is intentional until the Rust extension and all internal imports can be migrated and tested as a separate change.

## Development

The upstream project currently targets Python 3.15 and uses uv, PySide6, and the `libfleasion` workspace crate. Follow upstream CONTRIBUTING.md for environment setup, with the DarkPrism scope restrictions above.

## License and attribution

DarkPrism is a modified derivative of Fleasion and is distributed under **GNU GPL version 3**. See LICENSE for the complete license text. Preserve copyright notices, upstream contributor credits, and corresponding-source obligations in any redistribution.

Upstream project: https://github.com/fleasion/Fleasion

DarkPrism fork: https://github.com/DarkPrism-2K12/Fleasion

DarkLabs™ is not affiliated with or endorsed by Roblox Corporation.
