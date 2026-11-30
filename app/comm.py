"""串口传输层：命令下发、结束符读取、超时与设备发现。"""

import re
import subprocess
import threading
import time

import serial


class CommError(Exception):
    """串口通信失败。"""

    def __init__(self, message, raw=""):
        self.raw = raw
        super().__init__(message)


class DeviceTimeout(CommError):
    """在超时时间内没有收到结束符。"""


class Transport:
    """串口操作接口，子类必须实现下列方法。"""

    def send(self, cmd):
        raise NotImplementedError("子类必须实现 send()")

    def request(self, cmd, timeout_s):
        raise NotImplementedError("子类必须实现 request()")

    def is_open(self):
        raise NotImplementedError("子类必须实现 is_open()")

    def close(self):
        raise NotImplementedError("子类必须实现 close()")


class SerialTransport(Transport):
    """pyserial 实现；每次 request 写入命令并读到 [3G 结束符。"""

    PROMPT = b"[3G"

    def __init__(self, port, baudrate=115200, read_timeout_s=0.05, on_io=None):
        self.port = port
        self._lock = threading.RLock()
        self._on_io = on_io
        try:
            self._ser = serial.Serial(port=port, baudrate=baudrate, timeout=read_timeout_s)
        except serial.SerialException as error:
            raise CommError(f"打开串口失败 {port}: {error}") from error
        self._ser.write(b"\n")

    def is_open(self):
        return bool(self._ser and self._ser.is_open)

    def _log(self, direction, payload):
        if self._on_io:
            self._on_io(direction, payload)

    def _clear_input(self):
        try:
            while self._ser.read_all():
                pass
        except serial.SerialException as error:
            raise CommError(f"串口读取失败: {error}") from error

    def send(self, cmd: str) -> None:
        with self._lock:
            if not self.is_open():
                raise CommError("串口未打开")
            self._clear_input()
            try:
                self._ser.write((cmd + "\n").encode("utf-8"))
                self._ser.flush()
            except serial.SerialException as error:
                raise CommError(f"串口写入失败: {error}") from error
            self._log("TX", cmd)

    def request(self, cmd: str, timeout_s: float) -> str:
        with self._lock:
            self.send(cmd)
            return self._read_until(timeout_s)

    def _read_until(self, timeout_s: float) -> str:
        deadline = time.monotonic() + max(0.1, timeout_s)
        buffer = bytearray()
        while time.monotonic() < deadline:
            try:
                chunk = self._ser.read(self._ser.in_waiting or 1)
            except serial.SerialException as error:
                raise CommError(f"串口读取失败: {error}") from error
            if chunk:
                buffer.extend(chunk)
                if bytes(buffer).endswith(self.PROMPT):
                    text = buffer.decode("utf-8", errors="replace")
                    self._log("RX", text)
                    return text
        raw = buffer.decode("utf-8", errors="replace")
        self._log("RX", raw)
        raise DeviceTimeout(f"等待 {self.PROMPT!r} 超时，已收到 {len(buffer)} 字节", raw=raw)

    def close(self) -> None:
        try:
            if self._ser and self._ser.is_open:
                self._ser.close()
        except serial.SerialException:
            pass


def is_direct_port(port: str) -> bool:
    """判断配置里写的是设备路径还是自动侦测用的 USB 标识。"""
    port = (port or "").strip()
    return port.startswith("/dev/") or bool(re.fullmatch(r"COM\d+", port, re.IGNORECASE))


def find_usb_port(key: str, timeout_s: float = 2.0):
    """按 USB 标识在 ioreg 输出中查找 /dev/cu.* 设备路径。"""
    key = (key or "").strip()
    if not key:
        return None
    pattern = re.compile(
        re.escape(key)
        + r'[\s\S]+?"IOCalloutDevice" = "(/dev/cu\.(?:usbmodem\w+|pencil\w*|Pencil\w*|Configuration\w*))"'
    )
    try:
        result = subprocess.run(
            ["ioreg", "-itrc", "IOSerialBSDClient", "-w0"],
            capture_output=True,
            timeout=timeout_s,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if not result.stdout:
        return None
    match = pattern.search(result.stdout.decode("utf-8", errors="replace"))
    return match.group(1) if match else None
