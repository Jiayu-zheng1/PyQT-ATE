"""setting.json 的加载、校验与写回。"""

import copy
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SETTING_PATH = PROJECT_ROOT / "setting.json"

DEFAULTS = {
    "app": {
        "title": "ATE Multi-Channel Test Station",
        "operator_default": "",
        "station": "",
        "log_dir": "data/logs",
        "db_path": "data/ate.db",
    },
    "config": {
        "steps": "config/main.csv",
        "limits": "config/limits.csv",
        "channels": "config/channels.json",
    },
    "mode": {
        "topology": "multi",
        "trigger": "manual",
        "stop_on_fail": True,
        "single_channel": 1,
    },
    "detect": {
        "probe_cmd": "",
        "expect": "",
        "interval_ms": 600,
        "cooldown_ms": 800,
        "confirm_times": 1,
        "timeout_ms": 300,
    },
    "serial": {
        "baudrate": 115200,
        "read_timeout_ms": 50,
        "reconnect_attempts": 3,
    },
    "sn": {"source": "manual", "seq_prefix": "SN"},
    "ui": {"columns": 2, "log_max_lines": 2000, "confirm_on_stop": True},
    "sfc": {
        "enabled": False,
        "station_id": "",
        "endpoint": "",
        "timeout_s": 5,
        "retry_max": 20,
        "backoff_s": 2,
    },
}


class SettingsError(Exception):
    """setting.json 无法读取或结构非法。"""


def _deep_merge(base, override):
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


class Settings:
    def __init__(self, path, data=None):
        self.path = path
        self.data = {} if data is None else data
        # 路径基准在构造时确定，之后不会变化
        self.base_dir = path.parent

    def get(self, dotted: str, default=None):
        current = self.data
        for key in dotted.split("."):
            if not isinstance(current, dict) or key not in current:
                return default
            current = current[key]
        return current

    def set(self, dotted: str, value) -> None:
        current = self.data
        keys = dotted.split(".")
        for key in keys[:-1]:
            current = current.setdefault(key, {})
        current[keys[-1]] = value

    def resolve(self, relative: str) -> Path:
        path = Path(relative)
        if not path.is_absolute():
            path = self.base_dir / path
        return path.resolve()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(self.data, file, ensure_ascii=False, indent=4)
            file.write("\n")

    def get_trigger(self) -> str:
        return "auto" if str(self.get("mode.trigger", "manual")).lower() == "auto" else "manual"

    def get_topology(self) -> str:
        return "single" if str(self.get("mode.topology", "multi")).lower() == "single" else "multi"

    def get_stop_on_fail(self) -> bool:
        return bool(self.get("mode.stop_on_fail", True))

    def get_baudrate(self) -> int:
        return int(self.get("serial.baudrate", 115200))

    def get_read_timeout_s(self) -> float:
        return max(1, int(self.get("serial.read_timeout_ms", 50))) / 1000.0

    def get_detect_interval_ms(self) -> int:
        return int(self.get("detect.interval_ms", 600))

    def get_detect_cooldown_ms(self) -> int:
        return int(self.get("detect.cooldown_ms", 800))


def load_settings(path=None) -> Settings:
    setting_path = Path(path) if path else DEFAULT_SETTING_PATH
    if not setting_path.exists():
        raise SettingsError(f"配置文件不存在: {setting_path}")
    try:
        with setting_path.open("r", encoding="utf-8") as file:
            raw = json.load(file)
    except json.JSONDecodeError as error:
        raise SettingsError(f"setting.json 语法错误: {error}") from error
    if not isinstance(raw, dict):
        raise SettingsError("setting.json 顶层必须是对象")
    return Settings(path=setting_path.resolve(), data=_deep_merge(DEFAULTS, raw))
