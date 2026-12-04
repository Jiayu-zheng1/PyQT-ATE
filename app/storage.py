"""日志：UI 信号与 loguru 文件/控制台双通道。"""

import datetime
import os
import shutil
import sys

from loguru import logger

from app.qt import QObject, Signal


class LogHandler(QObject):
    _Test_log_signal = Signal(str)

    def __init__(self, slot_name):
        super().__init__()
        self.slot_name = slot_name

    def info(self, message):
        text = str(message).strip()
        logger.info(f"[{self.slot_name}] {text}")
        self._Test_log_signal.emit(text)

    def flush(self):
        pass


class LogManager:
    def __init__(self, path_log):
        self.log_path = str(path_log)
        self.logname = None
        self.format = "{time:YYYY-MM-DD HH:mm:ss.SS} | {level:<5} | {message}"
        self.initialized = False

    def initialization_log(self):
        os.makedirs(self.log_path, exist_ok=True)
        if not self.initialized:
            logger.remove()
            logger.add(sys.stdout, format=self.format)
            self.path_logger()
            self.initialized = True

    def path_logger(self, sn=""):
        if hasattr(self, "log_file_path"):
            rename = os.path.join(self.log_path, f"{sn}{os.path.basename(self.log_file_path)}")
            if os.path.exists(self.log_file_path):
                shutil.move(self.log_file_path, rename)
            logger.remove(self.log_file_id)

        self.logname = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file_path = os.path.join(self.log_path, f"_{self.logname}.log")
        self.log_file_id = logger.add(
            self.log_file_path,
            rotation="1 day",
            encoding="utf-8",
            retention="90 days",
        )
