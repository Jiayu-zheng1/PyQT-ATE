"""测试项映射表与串口指令解析。"""

import re
import time

from app.comm import CommError
from app.core.result import Measurement, StepResult

verRex = re.compile(r"Application\s\W\d\d\W\S\s(\w*)")
uvpRex = re.compile(r"Reset Count:\s(\d+)")
socRex = re.compile(r"soc\s\W+(\w+)\W")
btRex = re.compile(r"NRF (\w*)\s*\w*\s(\w*)\W*\w*\s(\w*)")
AquilaRex = re.compile(r"chip\w\w=(\Sx\S\S)\S*")
fgsnRex = re.compile(r"\| (\S*)")
hwidRex = re.compile(r"HW (\w*) -")
voltageRex = re.compile(r"voltageCalibrated : (\w*) mV")
temperatureRex = re.compile(r"temperature : (\w*\W\w) C")
mlbsnRex = re.compile(r"\|\s(\S+)\W\s+\w*\s\S\w+\s\w+\W+(\w+)")


class ParseError(CommError):
    """应答格式不符合预期。"""


class RunContext:
    """一次测试运行的上下文，由通道线程创建后传给每个测试项。"""

    def __init__(self, transport, log, sn, channel):
        self.transport = transport
        self.log = log
        self.sn = sn
        self.channel = channel


def _search(pattern, data, label):
    match = pattern.search(data or "")
    if not match:
        raise ParseError(f"{label} 解析失败", raw=data or "")
    return match


class BaseTestItem:
    name = ""

    def __init__(self, spec, limit, ctx):
        self.spec = spec
        self.limit = limit
        self.ctx = ctx

    def measure(self):
        raise NotImplementedError("子类必须实现 measure()")

    def _request(self, cmd):
        timeout_s = self.spec.timeout_ms / 1000.0 if self.spec.timeout_ms > 0 else 3.0
        return self.ctx.transport.request(cmd, timeout_s)

    def run(self) -> StepResult:
        started = time.perf_counter()
        attempts = max(0, self.spec.retry) + 1
        last_error = None
        for _ in range(attempts):
            try:
                measurement = self.measure()
            except Exception as error:  # 单项失败不向 Worker 线程外传播
                last_error = error
                self.ctx.log.info(f"{self.name} 失败: {error}")
                continue
            expected = measurement.expected
            if expected is None:
                expected = self.spec.args.get("expect")
            passed, note = self.limit.judge(measurement.value, expected)
            if measurement.note:
                note = f"{note}; {measurement.note}".strip("; ")
            return StepResult(
                item=self.name,
                value=measurement.value,
                raw=measurement.raw,
                low=self.limit.low,
                high=self.limit.high,
                unit=self.limit.unit,
                verdict="PASS" if passed else "FAIL",
                elapsed_ms=int((time.perf_counter() - started) * 1000),
                note=note,
            )

        raw = getattr(last_error, "raw", "")
        return StepResult(
            item=self.name,
            value=None,
            raw=raw,
            low=self.limit.low,
            high=self.limit.high,
            unit=self.limit.unit,
            verdict="FAIL",
            elapsed_ms=int((time.perf_counter() - started) * 1000),
            note=str(last_error) if last_error else "无测量结果",
        )


class Info_CheckDUT(BaseTestItem):
    name = "Info_CheckDUT"

    def measure(self):
        if not self.ctx.transport.is_open():
            raise CommError("DUT 未连接")
        return Measurement(value="PASSED")


class Check_FGSN(BaseTestItem):
    name = "Check_FGSN"

    def measure(self):
        data = self._request("ds get -s SERIAL_FG")
        fgsn = _search(fgsnRex, data, "FGSN").group(1)
        value = "PASSED" if fgsn == self.ctx.sn else "FAILED"
        return Measurement(value=value, raw=data)


class MCU_FW_Ver(BaseTestItem):
    name = "MCU_FW_Ver"

    def measure(self):
        data = self._request("sys version")
        value = _search(verRex, data, "MCU 版本").group(1)
        return Measurement(value=value, raw=data)


class Info_UVPCheck(BaseTestItem):
    name = "Info_UVPCheck"

    def measure(self):
        data = self._request("stylus stats")
        value = _search(uvpRex, data, "UVP").group(1)
        return Measurement(value=value, raw=data)


class Info_SOC(BaseTestItem):
    name = "Info_SOC"

    def measure(self):
        data = self._request("pmu status")
        value = int(_search(socRex, data, "SOC").group(1))
        return Measurement(value=value, raw=data)


class BT_FW_Ver(BaseTestItem):
    name = "BT_FW_Ver"

    def measure(self):
        data = self._request("bt version")
        match = _search(btRex, data, "BT 版本")
        pre, app, fw = match.group(1), match.group(2), match.group(3)
        if pre == app == fw:
            return Measurement(value=f"v{fw}", raw=data)
        return Measurement(
            value=None,
            raw=data,
            note=f"BRF:{pre}, AFU:{app}, FW:{fw} 不一致",
        )


class CheckAquilaID(BaseTestItem):
    name = "CheckAquilaID"

    def measure(self):
        self._request("power stim on")
        data = self._request("stim rev")
        value = _search(AquilaRex, data, "Aquila ID").group(1)
        return Measurement(value=value, raw=data)


class Check_HWID(BaseTestItem):
    name = "Check_HWID"

    def measure(self):
        data = self._request("sys banner")
        value = _search(hwidRex, data, "HWID").group(1)
        return Measurement(value=value, raw=data)


class Read_Voltage(BaseTestItem):
    name = "Read_Voltage"

    def measure(self):
        data = self._request("pmu status")
        value = _search(voltageRex, data, "电压").group(1)
        return Measurement(value=value, raw=data)


class Read_Temperature(BaseTestItem):
    name = "Read_Temperature"

    def measure(self):
        data = self._request("pmu status")
        value = _search(temperatureRex, data, "温度").group(1)
        return Measurement(value=value, raw=data)


def read_mlbsn(transport, timeout_s=3.0):
    data = transport.request("ds get -s SERIAL_MS", timeout_s)
    match = _search(mlbsnRex, data, "MLB SN")
    return f"{match.group(1)}{match.group(2)}"


# 显式映射表：CSV 的 item 列 -> 测试项类，代码中唯一的查找来源
TEST_ITEMS: dict[str, type[BaseTestItem]] = {
    "Info_CheckDUT": Info_CheckDUT,
    "Check_FGSN": Check_FGSN,
    "MCU_FW_Ver": MCU_FW_Ver,
    "Info_UVPCheck": Info_UVPCheck,
    "Info_SOC": Info_SOC,
    "BT_FW_Ver": BT_FW_Ver,
    "CheckAquilaID": CheckAquilaID,
    "Check_HWID": Check_HWID,
    "Read_Voltage": Read_Voltage,
    "Read_Temperature": Read_Temperature,
}


def registered_names():
    return set(TEST_ITEMS)
