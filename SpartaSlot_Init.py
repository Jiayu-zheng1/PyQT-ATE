import os
import re
import subprocess as sub
import threading
import time

import pandas as pd
from loguru import logger
from PyQt5.QtCore import QThread, QTimer, pyqtSignal
from PyQt5.QtGui import QBrush, QColor
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QWidget,
)
from Sparta_Log import LogHandler
from SpartaFrame import TestFrame


class Task_4Up(QFrame):
    def __init__(self,pareat = None):
        super().__init__(pareat)
        self.slot_Name = None
        self.slot_value = None
        self.slot_iD = None
        self.Input_Qty = 0
        self.Failed_Qty = 0
        self.SNscan_home = None
        csv_path = os.path.join(os.path.dirname(__file__), 'Limits.csv')
        self.testframe = TestFrame(csv_path,self.slot_Name)
        self.log_handler = LogHandler(self.slot_Name)  # 创建 LogHandler 实例
        self.testframe.log_handler = self.log_handler


    def Init_controls(self):
        self.ProgressUI_lab = self.parent().findChild(QLabel, f'ProgressUI_home_{self.slot_Name[4:]}')
        self.SlotFrame_home = self.parent().findChild(QFrame, f'SlotFrame_{self.slot_Name[4:]}')
        self.attributeUI_home =  self.parent().findChild(QTextBrowser, f'attributeUI_home_{self.slot_Name[4:]}')
        self.testResultUI_home = self.parent().findChild(QLabel, f'testResultUI_home_{self.slot_Name[4:]}')
        self.Input_home = self.parent().findChild(QLabel,f'Inoput_lab_{self.slot_Name[4:]}')
        self.Fai_home = self.parent().findChild(QLabel,f'Fai_lab_{self.slot_Name[4:]}')
        self.Yeild_home = self.parent().findChild(QLabel,f'Yeild_lab_{self.slot_Name[4:]}')
        self.errorcodeUI_home = self.parent().findChild(QLabel, f'errorcodeUI_home_{self.slot_Name[4:]}')
        self.testtime_home = self.parent().findChild(QLabel, f'TimerText_home_{self.slot_Name[4:]}')


    def update_home_lab(self,ports):
        self.SlotFrame_home.setStyleSheet("QFrame { background-color: rgb(255,255,102);border-radius: 10px; }")
        self.testResultUI_home.setText('Testing')
        self.attributeUI_home.append(f'DUT_SN:{ports[-11:-1]}')

    def init_time(self):
        self.elapsed_time = 0
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_testTime)
        self.timer.setInterval(100)

    def update_testTime(self):
        self.elapsed_time += 0.1
        self.testtime_home.setText(f'TestTime : {self.elapsed_time:.1f}S')

    def update_testItem(self,testitem):
        self.ProgressUI_lab.setText(f'{testitem}')
    def updatemlbsn(self,mlbsn):
        self.attributeUI_home.append(f'MLB_SN : {mlbsn}')
    def updatemcufwver(self,mcufwver):
        self.attributeUI_home.append(f'MCU_FW : {mcufwver}')
    def updateError(self,error):
        self.errorcodeUI_home.setText(f'{error}')
    def update_test_Start(self,start):

        self.timer.stop()
        self.Input_Qty += 1
        if start:
            self.SlotFrame_home.setStyleSheet("QFrame { background-color: rgb(39,193,50);border-radius: 10px; }")
            self.testResultUI_home.setText('PASS')
        else:
            self.SlotFrame_home.setStyleSheet("QFrame { background-color: rgb(255,0,0);border-radius: 10px; }")
            self.testResultUI_home.setText('Fail')
            self.Failed_Qty += 1
        pass_qty = self.Input_Qty - self.Failed_Qty
        yield_qty = round(pass_qty / self.Input_Qty * 100, 2)
        self.Input_home.setText(f'{self.Input_Qty}')
        self.Fai_home.setText(f'{self.Failed_Qty}')
        self.Yeild_home.setText(f'{yield_qty}%')


    def testStart(self,ports):
        if self.testframe.port is None:
            self.Init_RunningTest()
            self.update_home_lab(ports)
            self.testframe.port = ports
            self.testframe.slot_Value = self.slot_value
            self.testframe.slot_Name = self.slot_Name
            self.testframe.start()
            self.monitoring_thread.flag.clear()

    def stop_test(self):
        self.testframe.port = None
        self.monitoring_thread.flag.set()

    def Init_RunningTest(self):
        self.attributeUI_home.clear()
        self.ProgressUI_lab.clear()
        self.errorcodeUI_home.clear()
        self.elapsed_time = 0
        self.timer.start()


    def stop_Signal(self):
        self.testframe.port = None
        self.SlotFrame_home.setStyleSheet("QFrame { background-color: rgb(217,217,217);border-radius: 10px; }")
        self.monitoring_thread.flag.clear()
        if not self.monitoring_thread.Automatic:
            self.SNscan_home.clear()
            self.SNscan_home.setReadOnly(False)


    def Taskstart(self):
        self.Init_controls()
        self.init_time()
        self.monitoring_thread = Monitoring_Thread(self.slot_value)
        self.monitoring_thread.start()
        self.monitoring_thread._Running_Start_signal.connect(self.testStart)
        self.monitoring_thread._Stop_Start_signal.connect(self.stop_Signal)



class Init_tabSlot(QWidget):
    def __init__(self):
        super().__init__()
        self.slot_Name = None
        self.slot_table = None


    def init_Qtable(self):
        csv_file = pd.read_csv('Limits.csv',dtype=str)
        csv_file.fillna('', inplace=True)
        table = self.slot_table.findChild(QTableWidget,f'tableWidget_slot_{self.slot_Name[4:]}')
        headers = ['TestItem', 'LowerLimit', 'value', 'UpperLimit', 'Result']
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setColumnWidth(0, 130)
        table.setColumnWidth(1, 130)
        table.setColumnWidth(2, 120)
        table.setColumnWidth(3, 120)
        table.setColumnWidth(4, 120)
        for index, row in  csv_file.iterrows():
            if row['Running'] == 'Y':
                table.insertRow(table.rowCount())  # 插入新行到末尾
                table.setItem(table.rowCount() - 1, 0, QTableWidgetItem(str(row['TestItem'])))
                table.setItem(table.rowCount() - 1, 1, QTableWidgetItem(str(row['LowerLimit'])))
                table.setItem(table.rowCount() - 1, 2, QTableWidgetItem(str(row['value'])))
                table.setItem(table.rowCount() - 1, 3, QTableWidgetItem(str(row['UpperLimit'])))
                table.setItem(table.rowCount() - 1, 5, QTableWidgetItem(str(row['Result'])))
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setStyleSheet("QTableWidget::item:selected { background-color: rgb(152,152,152); }")

    def clear_all(self):
        table = self.slot_table.findChild(QTableWidget, f'tableWidget_slot_{self.slot_Name[4:]}')
        TextBrowser = self.slot_table.findChild(QWidget, f'attributeUI_slot_{self.slot_Name[4:]}')
        Log_UI =  self.slot_table.findChild(QWidget, f'msgUI_slot_{self.slot_Name[4:]}')
        TextBrowser.clear()
        Log_UI.clear()
        rowCount = table.rowCount()
        for i in range(rowCount):
            table.setItem(i, 2, QTableWidgetItem(""))
            table.setItem(i, 4, QTableWidgetItem(""))

    def update_log(self, message):

        LogUI = self.slot_table.findChild(QWidget, f'msgUI_slot_{self.slot_Name[4:]}')
        LogUI.append(message)

    def is_text_browser_empty(self, test):
        content = test.toPlainText()
        return content.strip() == ''


    def update_test_value(self, test_item, value):
        table = self.slot_table.findChild(QTableWidget, f'tableWidget_slot_{self.slot_Name[4:]}')
        for row in range(table.rowCount()):
            item = table.item(row, 0)  # 假设第一列存储 TestItem
            if item and item.text() == test_item:
                table.setItem(row,2, QTableWidgetItem(value))
                break
    def update_test_result(self, test_item, result):
        table = self.slot_table.findChild(QTableWidget, f'tableWidget_slot_{self.slot_Name[4:]}')
        for row in range(table.rowCount()):
            item = table.item(row, 0)  # 假设第一列存储 TestItem
            if item and item.text() == test_item:
                table.setItem(row, 4, QTableWidgetItem(result))
                break
    def update_test_Color(self,test_item, result):
        table = self.slot_table.findChild(QTableWidget, f'tableWidget_slot_{self.slot_Name[4:]}')
        for row in range(table.rowCount()):
            item = table.item(row, 0)
            if item and item.text() == test_item:
                if result == "Pass":
                    table.item(row, 4).setBackground(QBrush(QColor(39,193,50)))
                elif result == "Fail":
                    table.item(row, 4).setBackground(QBrush(QColor(255, 0, 0)))
                elif result == "None":
                    logger.info(f'Fail {test_item}Test results is None')
                    break

    def update_attribute(self,ports):
        TextBrowser = self.slot_table.findChild(QWidget, f'attributeUI_slot_{self.slot_Name[4:]}')
        TextBrowser.setText(f'DUT_SN:{ports[-11:-1]}')

    def starter(self):
        self.init_Qtable()


class Monitoring_Thread(QThread):
    _Running_Start_signal = pyqtSignal(str)
    _Stop_Start_signal = pyqtSignal(str)

    def __init__(self,slot_value):
        super().__init__()
        self.stop_run = True
        self.slot_value = slot_value
        self.Automatic = True
        self.flag = threading.Event()
        self.device = None
    def run(self):
        self.stop_run = True
        cmd = 'ioreg -itrc IOSerialBSDClient -w0 | grep -A 15 -i ' + self.slot_value
        serialRex = re.compile(
            self.slot_value + r'[\s\S]+?\"IOCalloutDevice\" = \"(/dev/cu\.(usbmodem\w+|pencil\w*|Pencil\w*|Configuration\w*))\"')
        while self.stop_run:
            if not self.Automatic:
                self.flag.wait()
            p = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE)
            stdout, stderr = p.communicate()
            if stdout:
                portMo = serialRex.search(stdout.decode())
                if portMo:
                    if not self.device:
                        self.device = portMo.group(1)
                        self._Running_Start_signal.emit(self.device)
            else:
                if self.device:
                    self._Stop_Start_signal.emit('')
                    self.device = None

            time.sleep(0.6)


    def check_flag(self):
        self.flag.set()

    def stop(self):
        self.stop_run = True
        self.detection_started = False  # 停止侦测

    def toggle_mode(self):
        self.Automatic = not self.Automatic
        if self.Automatic:
            self.detection_started = False  # 重置侦测状态




