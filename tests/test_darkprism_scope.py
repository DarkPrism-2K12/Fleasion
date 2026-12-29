from __future__ import annotations

from pathlib import Path

from fleasion.app.darkprism import _local_asset_id, asset_type_for_path
from fleasion.utils.roblox.asset_types import AssetType


def test_local_file_types_are_inferred_without_a_client() -> None:
    assert asset_type_for_path(Path("landscape.PNG")) is AssetType.Image
    assert asset_type_for_path(Path("music.ogg")) is AssetType.Audio
    assert asset_type_for_path(Path("character.glb")) is AssetType.Mesh
    assert asset_type_for_path(Path("walk.anim")) is AssetType.Animation


def test_local_asset_ids_are_stable_and_path_safe() -> None:
    path = Path("Texture folder/ground texture.png")
    first = _local_asset_id(path, b"same payload")
    second = _local_asset_id(path, b"same payload")

    assert first == second
    assert first.startswith("local_ground_texture_")
    assert "/" not in first
    assert "\\" not in first


def test_normal_entrypoint_never_imports_legacy_proxy_core() -> None:
    source_path = Path(__file__).parents[1] / "src" / "fleasion" / "__main__.py"
    source = source_path.read_text(encoding="utf-8")

    assert "run_darkprism_application" in source
    assert "fleasion.app.core" not in source
    assert "linux_proxy_helper_daemon" not in source
