"""通道检测器、Worker 线程与通道管理器。"""

import queue
import threading
import time

from loguru import logger

from app.comm import SerialTransport, find_usb_port, is_direct_port
from app.core.engine import TestEngine
from app.core.items import RunContext, read_mlbsn
from app.qt import QObject, QThread, Signal


class Detected:
    """侦测结果：DUT 出现在哪个串口、来自哪种信号。"""

    def __init__(self, port, sn, source):
        self.port = port
        self.sn = sn
        self.source = source


class Trigger:
    """在位侦测接口，子类必须实现 poll()。"""

    def poll(self, idle_for_ms):
        raise NotImplementedError("子类必须实现 poll()")

    def on_unit_finished(self):
        pass


class UsbPresenceDetector(Trigger):
    """保留原有的 USB 在位检测：absent -> present 边沿触发，测完要求先离位。"""

    def __init__(self, key, interval_ms=600, cooldown_ms=800):
        self.key = key
        self.interval_ms = max(100, int(interval_ms))
        self.cooldown_ms = max(0, int(cooldown_ms))
        self._present = False
        self._armed = True
        self._cool_until = 0.0
        self._last_poll = 0.0

    def poll(self, idle_for_ms=100):
        now = time.monotonic()
        if now < self._cool_until:
            return None
        if now - self._last_poll < self.interval_ms / 1000.0:
            return None
        self._last_poll = now
        port = find_usb_port(self.key)
        present = port is not None
        if present and not self._present and self._armed:
            self._present = True
            self._armed = False
            return Detected(port=port, sn=None, source="presence")
        self._present = present
        if not present and not self._armed:
            self._armed = True
        return None

    def on_unit_finished(self):
        self._cool_until = time.monotonic() + self.cooldown_ms / 1000.0
        self._armed = False


class ChannelWorker(QThread):
    _Clear_Testall_signal = Signal()
    _mlbsn_signal = Signal(str)
    _set_TestItem_signal = Signal(str)
    _Test_Value_UIsignal = Signal(str, str)
    _Test_result_UIsignal = Signal(str, str)
    _Test_Color_Uisignal = Signal(str, str)
    _test_Status_Uisignal = Signal(bool)
    _unit_started_signal = Signal(str)
    _Error_signal = Signal(str)
    _mcufw_signal = Signal(str)
    tabel_attribute = Signal(str)
    _stop_test_signal = Signal()

    def __init__(self, channel, config, settings, log_handler, trigger=None, parent=None):
        super().__init__(parent)
        self.channel = channel
        self.config = config
        self.settings = settings
        self.log = log_handler
        self.trigger = trigger
        self._queue = queue.Queue()
        self._stop = threading.Event()
        self._state_lock = threading.Lock()
        self._state = "IDLE"
        self.transport = None
        self.baudrate = channel.baudrate or settings.get_baudrate()

    def get_state(self):
        with self._state_lock:
            return self._state

    def submit(self, sn) -> bool:
        with self._state_lock:
            if self._state != "IDLE":
                return False
            self._state = "QUEUED"
        self._queue.put(str(sn or ""))
        return True

    def stop(self):
        self._stop.set()
        self._queue.put(None)
        self._close_transport()

    def run(self):
        logger.info(f"通道 {self.channel.channel} Worker 启动")
        while not self._stop.is_set():
            try:
                task = self._queue.get(timeout=0.1)
            except queue.Empty:
                if self.trigger is not None and self.get_state() == "IDLE":
                    try:
                        detected = self.trigger.poll(100)
                    except Exception as error:
                        logger.warning(f"通道 {self.channel.channel} 侦测异常: {error}")
                    else:
                        if detected:
                            self._execute(detected.port, detected.sn)
                continue
            if task is None:
                break
            self._execute(None, task)
            with self._state_lock:
                self._state = "IDLE"
        logger.info(f"通道 {self.channel.channel} Worker 退出")

    def _execute(self, port, sn):
        with self._state_lock:
            self._state = "RUNNING"
        unit = None
        try:
            resolved = port or self._resolve_port()
            if not resolved:
                return
            self._Clear_Testall_signal.emit()
            self._unit_started_signal.emit(str(sn or resolved))
            self.tabel_attribute.emit(f"DUT_SN : {sn or resolved}")
            self.transport = SerialTransport(
                resolved,
                self.baudrate,
                self.settings.get_read_timeout_s(),
                on_io=self._on_io,
            )
            self.log.info(f"打开串口: {resolved}")
            mlbsn = ""
            try:
                mlbsn = read_mlbsn(self.transport)
            except Exception as error:
                self.log.info(f"读取 MLB SN 失败: {error}")
            if mlbsn:
                self._mlbsn_signal.emit(mlbsn)
            ctx = RunContext(
                transport=self.transport,
                log=self.log,
                sn=str(sn or mlbsn or ""),
                channel=self.channel.channel,
            )
            engine = TestEngine(
                config=self.config,
                channel=self.channel,
                ctx=ctx,
                stop_event=self._stop,
                on_step_start=self._on_step_start,
                on_step_done=self._on_step_done,
            )
            unit = engine.run()
            self.log.info(f"测试结束: {unit.result}, SN={ctx.sn or '-'}")
            self._test_Status_Uisignal.emit(unit.result == "PASS")
        except Exception as error:
            logger.exception(f"通道 {self.channel.channel} 执行失败")
            self.log.info(f"测试异常: {error}")
            self._test_Status_Uisignal.emit(False)
        finally:
            self._close_transport()
            self._stop_test_signal.emit()
            if self.trigger is not None:
                self.trigger.on_unit_finished()
            with self._state_lock:
                self._state = "IDLE"

    def _resolve_port(self):
        port = (self.channel.port or "").strip()
        if is_direct_port(port):
            return port
        while not self._stop.is_set():
            found = find_usb_port(port)
            if found:
                return found
            logger.info(f"通道 {self.channel.channel} 等待设备: {port}")
            time.sleep(0.2)
        return None

    def _close_transport(self):
        transport = self.transport
        self.transport = None
        if transport is not None:
            try:
                transport.close()
            except Exception:
                pass

    def _on_io(self, direction, payload):
        logger.debug(f"[ch{self.channel.channel}] {direction} {payload!r}")

    def _on_step_start(self, spec):
        self.log.info(f"test_item: {spec.item}")
        self._set_TestItem_signal.emit(spec.item)

    def _on_step_done(self, result):
        value = "" if result.value is None else str(result.value)
        self._Test_Value_UIsignal.emit(result.item, value)
        verdict = "Pass" if result.passed else "Fail"
        self._Test_result_UIsignal.emit(result.item, verdict)
        self._Test_Color_Uisignal.emit(result.item, verdict)
        if result.item == "MCU_FW_Ver" and result.passed:
            self._mcufw_signal.emit(str(result.value))
        if not result.passed:
            self._Error_signal.emit(result.item)
        self.log.info(
            f"{result.item}: {result.verdict} value={value!r} "
            f"lower={result.low!r} upper={result.high!r} note={result.note}"
        )


class ChannelManager(QObject):
    def __init__(self, config, settings, log_factory, parent=None):
        super().__init__(parent)
        self.config = config
        self.settings = settings
        self.workers = {}
        for channel in config.get_enabled_channels():
            trigger = None
            if settings.get_trigger() == "auto" and not is_direct_port(channel.port):
                trigger = UsbPresenceDetector(
                    channel.port,
                    settings.get_detect_interval_ms(),
                    settings.get_detect_cooldown_ms(),
                )
            self.workers[channel.channel] = ChannelWorker(
                channel=channel,
                config=config,
                settings=settings,
                log_handler=log_factory(channel.channel),
                trigger=trigger,
                parent=self,
            )

    def worker(self, channel):
        return self.workers.get(channel)

    def submit(self, channel, sn):
        worker = self.worker(channel)
        if worker is None:
            return False
        return worker.submit(sn)

    def start(self):
        for worker in self.workers.values():
            if not worker.isRunning():
                worker.start()

    def shutdown(self):
        for worker in self.workers.values():
            worker.stop()
        for worker in self.workers.values():
            if not worker.wait(3000):
                logger.warning(f"通道 {worker.channel.channel} Worker 未在 3s 内退出")
