import datetime
import os
import shutil
import sys

from loguru import logger
from PyQt5.QtCore import QObject, pyqtSignal


class LogHandler(QObject):
    _Test_log_signal = pyqtSignal(str)
    def __init__(self,slot_name):
        super().__init__()
        self.slot_name = slot_name

    def info(self, message):
        self._Test_log_signal.emit(message.strip())

    def flush(self):
        pass


class logger_Methods:
    def __init__(self, path_log):
        self.log_path = path_log
        self.logname = None
        self.format = '{time:YYYY-MM-DD HH:mm:ss.SS} | {level:<5} | {message}'
        self.logger_Initialization_log = False

    def Initialization_log(self):
        os.makedirs(self.log_path, exist_ok=True)
        if not self.logger_Initialization_log:
            logger.remove()
            logger.add(sys.stdout, format=self.format)
            self.path_logger()
            self.logger_Initialization_log = True

    def path_logger(self,sn=''):
        if hasattr(self,'log_file_path'):
            rename = os.path.join(self.log_path, f"{sn}{self.log_file_path.split('/')[-1]}")
            shutil.move(self.log_file_path, rename)
            logger.remove(self.log_file_id)

        self.logname = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file_path = os.path.join(self.log_path, f'_{self.logname}.log')
        self.log_file_id = logger.add(self.log_file_path, rotation="1 day", encoding="utf-8", retention="90 days")


