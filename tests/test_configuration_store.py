import json
from pathlib import Path

import pytest

from app import settings
from app.settings import ConfigurationError, ConfigurationStore, SafetyMargins, checkout_config_path


def test_checkout_path_is_independent_of_working_directory(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(tmp_path)
    assert checkout_config_path() == root / "conf" / "config.json"
    assert not (tmp_path / "conf").exists()


def test_checkout_path_rejects_an_installed_wheel(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(settings, "__file__", str(tmp_path / "site-packages" / "app" / "settings.py"))
    with pytest.raises(ConfigurationError, match="Standalone wheel installations are unsupported"):
        checkout_config_path()
    assert not (tmp_path / "site-packages" / "conf").exists()


def test_missing_configuration_is_created_with_defaults(tmp_path: Path) -> None:
    path = tmp_path / "conf" / "config.json"
    store = ConfigurationStore(path)
    assert store.load() == SafetyMargins()
    assert path.read_text(encoding="utf-8") == (
        '{\n  "schema_version": 1,\n  "safety_margins_mm": {\n'
        '    "top": 0.0,\n    "bottom": 0.0,\n    "left": 0.0,\n    "right": 0.0\n  }\n}\n'
    )
    limits = SafetyMargins(152.4, 152.4, 101.6, 101.6)
    assert store.save(limits) is None
    assert ConfigurationStore(path).load() == limits


@pytest.mark.parametrize(
    ("version", "top"),
    [(2, 0), (True, 0), (1.0, 0), (1, -0.1), (1, 152.5), (1, True), (1, "1"), (1, float("nan")), (1, float("inf"))],
)
def test_invalid_configuration_values_are_preserved(tmp_path: Path, version: object, top: object) -> None:
    path = tmp_path / "config.json"
    content = json.dumps(
        {"schema_version": version, "safety_margins_mm": {"top": top, "bottom": 0, "left": 0, "right": 0}}
    ).encode()
    path.write_bytes(content)
    with pytest.raises(ConfigurationError, match="Could not load settings"):
        ConfigurationStore(path).load()
    assert path.read_bytes() == content


@pytest.mark.parametrize("content", [b"\xff", b"{ broken", b"[]", b'{"schema_version": 1, "safety_margins_mm": {}}'])
def test_invalid_documents_can_be_recovered_without_data_loss(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "config.json"
    path.write_bytes(content)
    store = ConfigurationStore(path)
    with pytest.raises(ConfigurationError, match="Could not load settings"):
        store.load()
    assert list(tmp_path.iterdir()) == [path]
    assert path.read_bytes() == content

    backup = store.save(SafetyMargins(left=5))
    assert backup is not None
    assert backup.parent == path.parent
    assert backup.read_bytes() == content
    assert store.load() == SafetyMargins(left=5)


def test_unreadable_configuration_cannot_be_replaced(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.mkdir()
    store = ConfigurationStore(path)
    with pytest.raises(ConfigurationError, match="Could not load settings"):
        store.load()
    with pytest.raises(ConfigurationError, match="Could not save settings"):
        store.save(SafetyMargins())
    assert path.is_dir()
    assert list(tmp_path.iterdir()) == [path]
