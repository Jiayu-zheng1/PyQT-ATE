"""测试结果数据结构。"""


class Measurement:
    """单个测试项测到的值。"""

    def __init__(self, value=None, raw="", expected=None, note=""):
        self.value = value
        self.raw = raw
        self.expected = expected
        self.note = note


class StepResult:
    """单个测试步骤的最终结果。"""

    def __init__(self, item, value, raw, low, high, unit, verdict, elapsed_ms, note=""):
        self.item = item
        self.value = value
        self.raw = raw
        self.low = low
        self.high = high
        self.unit = unit
        self.verdict = verdict
        self.elapsed_ms = elapsed_ms
        self.note = note
        # 判定结果在构造时算出，避免每次读取都重新比较
        self.passed = verdict == "PASS"


class UnitResult:
    """一个 DUT 的完整测试结果。"""

    def __init__(
        self,
        sn,
        station,
        channel,
        fixture,
        start_ts,
        end_ts="",
        result="",
        steps=None,
        log_path="",
        operator="",
    ):
        self.sn = sn
        self.station = station
        self.channel = channel
        self.fixture = fixture
        self.start_ts = start_ts
        self.end_ts = end_ts
        self.result = result
        self.steps = [] if steps is None else steps
        self.log_path = log_path
        self.operator = operator
