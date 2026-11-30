"""配置模型：限值、执行计划、通道表。"""

import csv
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

FLOAT = "float"
STR = "str"
BOOL = "bool"
ALLOWED_TYPES = {FLOAT, STR, BOOL}

TRUE_VALUES = {"1", "TRUE", "PASS", "PASSED", "OK", "Y", "YES", "ON"}
FALSE_VALUES = {"0", "FALSE", "FAIL", "FAILED", "NO", "N", "OFF", ""}


class ConfigError(Exception):
    """配置校验失败，携带完整问题清单。"""

    def __init__(self, issues):
        self.issues = list(issues)
        super().__init__("; ".join(self.issues))


class Limit:
    def __init__(self, item, low, high, unit, type, note=""):
        self.item = item
        self.low = low
        self.high = high
        self.unit = unit
        self.type = type
        self.note = note

    def judge(self, value, expected=None):
        """返回 (是否通过, 说明)。"""
        kind = self.type
        if kind == FLOAT:
            return self._judge_float(value)
        if kind == BOOL:
            return self._judge_bool(value)
        return self._judge_str(value, expected)

    def _judge_float(self, value):
        try:
            measured = Decimal(str(value).strip())
        except (InvalidOperation, ValueError, AttributeError):
            return False, f"无法解析为数值: {value!r}"
        try:
            low = Decimal(self.low.strip()) if self.low.strip() else None
            high = Decimal(self.high.strip()) if self.high.strip() else None
        except InvalidOperation:
            return False, f"限值不是数值: low={self.low!r} high={self.high!r}"
        if low is not None and measured < low:
            return False, f"{measured} < {low}"
        if high is not None and measured > high:
            return False, f"{measured} > {high}"
        return True, ""

    def _judge_bool(self, value):
        if isinstance(value, bool):
            return (True, "") if value else (False, "False")
        text = str(value).strip().upper() if value is not None else ""
        if text in TRUE_VALUES:
            return True, ""
        if text in FALSE_VALUES:
            return False, f"布尔值为假: {value!r}"
        return False, f"无法识别的布尔值: {value!r}"

    def _judge_str(self, value, expected):
        if value is None:
            return False, "值为空"
        text = str(value).strip()
        if expected is not None and str(expected).strip() != "":
            expected_text = str(expected).strip()
            return (text == expected_text, f"{text!r} != {expected_text!r}" if text != expected_text else "")
        if text == "":
            return False, "值为空"
        return True, ""


class StepSpec:
    def __init__(self, order, item, enable, timeout_ms=3000, retry=0, sync="", args=None):
        self.order = order
        self.item = item
        self.enable = enable
        self.timeout_ms = timeout_ms
        self.retry = retry
        self.sync = sync
        self.args = {} if args is None else args


class ChannelConfig:
    def __init__(self, channel, enable, port, baudrate, station="", fixture=""):
        self.channel = channel
        self.enable = enable
        self.port = port
        self.baudrate = baudrate
        self.station = station
        self.fixture = fixture


class TestConfig:
    def __init__(
        self,
        steps,
        limits,
        channels,
        topology="multi",
        trigger="manual",
        stop_on_fail=True,
        warnings=None,
    ):
        self.steps = steps
        self.limits = limits
        self.channels = channels
        self.topology = topology
        self.trigger = trigger
        self.stop_on_fail = stop_on_fail
        self.warnings = [] if warnings is None else warnings

    def get_enabled_steps(self):
        return [step for step in self.steps if step.enable]

    def get_enabled_channels(self):
        return [channel for channel in self.channels if channel.enable]

    def limit_for(self, item):
        return self.limits[item]


def _read_csv(path: Path, required, issues):
    if not path.exists():
        issues.append(f"CSV 文件不存在: {path}")
        return []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            headers = set(reader.fieldnames or [])
            missing = [column for column in required if column not in headers]
            if missing:
                issues.append(f"{path.name} 缺少列: {', '.join(missing)}")
                return []
            return list(reader)
    except OSError as error:
        issues.append(f"无法读取 {path}: {error}")
        return []


def _parse_int(text, default, label, issues):
    if isinstance(text, bool):
        return int(text)
    if isinstance(text, int):
        return text
    text = str(text or "").strip()
    if text == "":
        return default
    try:
        return int(text)
    except ValueError:
        issues.append(f"{label} 不是整数: {text!r}")
        return default


def load_limits(path: Path):
    issues = []
    rows = _read_csv(path, ["item", "low", "high", "unit", "type", "note"], issues)
    limits = {}
    for line_no, row in enumerate(rows, start=2):
        item = (row.get("item") or "").strip()
        if not item:
            issues.append(f"{path.name}:{line_no} item 为空")
            continue
        if item in limits:
            issues.append(f"{path.name}:{line_no} item 重复: {item}")
            continue
        kind = (row.get("type") or "").strip().lower()
        if kind not in ALLOWED_TYPES:
            issues.append(f"{path.name}:{line_no} type 非法: {kind!r}")
            continue
        limits[item] = Limit(
            item=item,
            low=(row.get("low") or "").strip(),
            high=(row.get("high") or "").strip(),
            unit=(row.get("unit") or "").strip(),
            type=kind,
            note=(row.get("note") or "").strip(),
        )
    return limits, issues


def load_steps(path: Path, warnings):
    issues = []
    rows = _read_csv(path, ["order", "item", "enable", "timeout_ms", "retry", "sync", "args"], issues)
    steps = []
    seen_orders = set()
    for line_no, row in enumerate(rows, start=2):
        item = (row.get("item") or "").strip()
        if not item:
            issues.append(f"{path.name}:{line_no} item 为空")
            continue
        order = _parse_int(row.get("order"), -1, f"{path.name}:{line_no} order", issues)
        if order in seen_orders:
            issues.append(f"{path.name}:{line_no} order 重复: {order}")
        seen_orders.add(order)
        raw_enable = (row.get("enable") or "").strip().upper()
        if raw_enable not in {"Y", "N"}:
            warnings.append(f"{path.name}:{line_no} enable={raw_enable!r} 按 N 处理")
        enable = raw_enable == "Y"
        timeout_ms = _parse_int(row.get("timeout_ms"), 3000, f"{path.name}:{line_no} timeout_ms", issues)
        retry = _parse_int(row.get("retry"), 0, f"{path.name}:{line_no} retry", issues)
        raw_args = (row.get("args") or "").strip()
        args = {}
        if raw_args:
            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError as error:
                issues.append(f"{path.name}:{line_no} args 不是合法 JSON: {error}")
            else:
                if not isinstance(args, dict):
                    issues.append(f"{path.name}:{line_no} args 必须是对象")
                    args = {}
        steps.append(
            StepSpec(
                order=order,
                item=item,
                enable=enable,
                timeout_ms=max(0, timeout_ms),
                retry=max(0, retry),
                sync=(row.get("sync") or "").strip(),
                args=args,
            )
        )
    return steps, issues


def load_channels(path: Path, default_baudrate: int, warnings):
    issues = []
    if not path.exists():
        return [], [f"通道配置不存在: {path}"]
    try:
        with path.open("r", encoding="utf-8") as file:
            raw = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        return [], [f"无法读取通道配置 {path}: {error}"]
    rows = raw.get("channels") if isinstance(raw, dict) else raw
    if not isinstance(rows, list):
        return [], [f"{path.name} 顶层必须是 channels 数组"]

    channels = []
    seen_channels = set()
    seen_ports = set()
    for index, row in enumerate(rows, start=1):
        label = f"{path.name}[{index}]"
        if not isinstance(row, dict):
            issues.append(f"{label} 必须是对象")
            continue
        channel = _parse_int(row.get("channel"), -1, f"{label} channel", issues)
        if channel <= 0:
            issues.append(f"{label} channel 必须从 1 开始")
            continue
        if channel in seen_channels:
            issues.append(f"{label} channel 重复: {channel}")
        seen_channels.add(channel)

        raw_enable = row.get("enable", False)
        if isinstance(raw_enable, bool):
            enable = raw_enable
        else:
            text = str(raw_enable).strip().upper()
            if text not in {"Y", "N"}:
                warnings.append(f"{label} enable={raw_enable!r} 按 N 处理")
            enable = text == "Y"

        port = str(row.get("port") or "").strip()
        if enable and not port:
            issues.append(f"{label} port 为空")
        if enable and port and port in seen_ports:
            issues.append(f"{label} port 重复: {port}")
        seen_ports.add(port)
        baudrate = _parse_int(row.get("baudrate"), default_baudrate, f"{label} baudrate", issues)
        channels.append(
            ChannelConfig(
                channel=channel,
                enable=enable,
                port=port,
                baudrate=baudrate or default_baudrate,
                station=str(row.get("station") or "").strip(),
                fixture=str(row.get("fixture") or "").strip(),
            )
        )
    return channels, issues


def load_test_config(settings, registered=None):
    """加载三张 CSV 并校验；返回 TestConfig。"""
    issues = []
    warnings = []
    steps_path = settings.resolve(settings.get("config.steps", "config/main.csv"))
    limits_path = settings.resolve(settings.get("config.limits", "config/limits.csv"))
    channels_path = settings.resolve(settings.get("config.channels", "config/channels.json"))

    limits, limit_issues = load_limits(limits_path)
    steps, step_issues = load_steps(steps_path, warnings)
    channels, channel_issues = load_channels(
        channels_path, settings.get_baudrate(), warnings
    )
    issues.extend(limit_issues + step_issues + channel_issues)

    if settings.get_topology() == "single":
        issues.append("当前版本仅支持 multi 拓扑，mode.topology=single 暂未实现")

    missing_disabled = []
    for step in steps:
        if not step.enable:
            if registered is not None and step.item not in registered:
                missing_disabled.append(step.item)
            continue
        if step.item not in limits:
            issues.append(f"启用项缺少限值: {step.item}")
        if registered is not None and step.item not in registered:
            issues.append(f"启用项未实现（不在 TEST_ITEMS）: {step.item}")
        if step.sync:
            warnings.append(f"跨通道同步尚未实现，忽略 {step.item} 的 sync={step.sync!r}")
    if missing_disabled:
        warnings.append(f"未启用的测试项没有实现: {', '.join(missing_disabled)}")

    enabled = [channel.channel for channel in channels if channel.enable]
    if not enabled:
        issues.append("没有启用的通道")

    if issues:
        raise ConfigError(issues)

    steps.sort(key=lambda step: step.order)
    return TestConfig(
        steps=steps,
        limits=limits,
        channels=channels,
        topology=settings.get_topology(),
        trigger=settings.get_trigger(),
        stop_on_fail=settings.get_stop_on_fail(),
        warnings=warnings,
    )


def write_channels(path: Path, channels) -> None:
    """把通道表写回 JSON，供配置页保存使用。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "channels": [
            {
                "channel": channel.channel,
                "enable": bool(channel.enable),
                "port": channel.port,
                "baudrate": channel.baudrate,
                "station": channel.station,
                "fixture": channel.fixture,
            }
            for channel in sorted(channels, key=lambda item: item.channel)
        ]
    }
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=4)
        file.write("\n")
