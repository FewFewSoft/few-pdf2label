import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import NamedTuple, cast


class SafetyMargins(NamedTuple):
    top: float = 0.0
    bottom: float = 0.0
    left: float = 0.0
    right: float = 0.0


_MARGIN_LIMITS = {"top": 152.4, "bottom": 152.4, "left": 101.6, "right": 101.6}


class ConfigurationError(Exception):
    pass


def checkout_config_path() -> Path:
    root = Path(__file__).resolve().parents[1]
    if not ((root / "pyproject.toml").is_file() and (root / "uv.lock").is_file()):
        raise ConfigurationError(
            "Settings require a source checkout with a writable conf directory. "
            "Install and launch from the source checkout with uv. Standalone wheel installations are unsupported."
        )
    return root / "conf" / "config.json"


def _validated_margins(data: object) -> SafetyMargins:
    if not isinstance(data, dict) or data.keys() != _MARGIN_LIMITS.keys():
        raise ValueError("Expected top, bottom, left and right safety margins.")
    fields = cast(dict[str, object], data)
    values: list[float] = []
    for side, limit in _MARGIN_LIMITS.items():
        value = fields[side]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= limit:
            raise ValueError(f"The {side} safety margin must be a number from 0 to {limit} mm.")
        values.append(float(value))
    return SafetyMargins(*values)


def _decode(contents: bytes) -> SafetyMargins:
    data: object = json.loads(contents.decode("utf-8"))
    if not isinstance(data, dict) or data.keys() != {"schema_version", "safety_margins_mm"}:
        raise ValueError("Expected schema_version and safety_margins_mm.")
    fields = cast(dict[str, object], data)
    version = fields["schema_version"]
    if isinstance(version, bool) or not isinstance(version, int) or version != 1:
        raise ValueError("Expected schema version 1.")
    return _validated_margins(fields["safety_margins_mm"])


class ConfigurationStore:
    def __init__(self, path: Path) -> None:
        self.path = path.absolute()

    def load(self) -> SafetyMargins:
        try:
            contents = self._read()
            if contents is None:
                defaults = SafetyMargins()
                self._write(defaults)
                return defaults
            return _decode(contents)
        except (OSError, ValueError, RecursionError) as error:
            raise ConfigurationError(f"Could not load settings from {self.path}\n{error}") from error

    def save(self, margins: SafetyMargins) -> Path | None:
        """Save accepted settings and return the backup path if an invalid file was preserved."""
        try:
            contents = self._read()
            backup = None
            if contents is not None:
                try:
                    _decode(contents)
                except (ValueError, RecursionError):
                    backup = self._write_sibling(contents, ".invalid")
            self._write(margins)
            return backup
        except (OSError, ValueError) as error:
            raise ConfigurationError(f"Could not save settings to {self.path}\n{error}") from error

    def _read(self) -> bytes | None:
        try:
            return self.path.read_bytes()
        except FileNotFoundError:
            if self.path.is_symlink():
                raise
            return None

    def _write(self, margins: SafetyMargins) -> None:
        fields = _validated_margins(margins._asdict())._asdict()
        data = {"schema_version": 1, "safety_margins_mm": fields}
        contents = (json.dumps(data, indent=2, allow_nan=False) + "\n").encode("utf-8")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._write_sibling(contents, ".tmp")
        try:
            os.replace(temporary, self.path)
        except OSError:
            temporary.unlink(missing_ok=True)
            raise

    def _write_sibling(self, contents: bytes, suffix: str) -> Path:
        sibling = NamedTemporaryFile(dir=self.path.parent, prefix=f"{self.path.name}.", suffix=suffix, delete=False)
        path = Path(sibling.name)
        try:
            with sibling:
                sibling.write(contents)
                sibling.flush()
                os.fsync(sibling.fileno())
        except OSError:
            path.unlink(missing_ok=True)
            raise
        return path
