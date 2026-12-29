from __future__ import annotations

import sys
from types import ModuleType

import pytest

from fleasion import __main__ as entrypoint
from fleasion.app.cli import parse_application_args


def _install_darkprism_shell(monkeypatch: pytest.MonkeyPatch, calls: list[str]) -> None:
    app_module = ModuleType("fleasion.app.darkprism")
    app_module.__dict__["run_darkprism_application"] = lambda: calls.append("darkprism")
    monkeypatch.setitem(sys.modules, "fleasion.app.darkprism", app_module)


def test_main_starts_darkprism_shell(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    _install_darkprism_shell(monkeypatch, calls)

    monkeypatch.setattr(entrypoint.sys, "argv", ["darkprism"])

    entrypoint.main()

    assert calls == ["darkprism"]


def test_legacy_helper_argument_never_starts_helper(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    _install_darkprism_shell(monkeypatch, calls)

    monkeypatch.setattr(
        entrypoint.sys,
        "argv",
        ["darkprism", "--linux-proxy-helper", "--backend-port", "8443"],
    )
    helper_module = ModuleType("fleasion.linux_proxy_helper_daemon")
    monkeypatch.setitem(sys.modules, "fleasion.linux_proxy_helper_daemon", helper_module)

    entrypoint.main()

    assert calls == ["darkprism"]
    assert entrypoint.sys.argv == ["darkprism", "--linux-proxy-helper", "--backend-port", "8443"]


def test_application_arguments_ignore_qt_arguments() -> None:
    args = parse_application_args(
        ["--no-dashboard", "--proxy-debug-mode", "full", "-style", "Fusion"]
    )

    assert args.no_dashboard is True
    assert args.proxy_debug_mode == "full"
