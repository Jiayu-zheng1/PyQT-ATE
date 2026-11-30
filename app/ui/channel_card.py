"""现有 4 槽界面的自定义控件：单槽卡片与结果表。"""

from loguru import logger

from app.qt import QtGui, QTimer, QtWidgets


class Task_4Up(QtWidgets.QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.slot_Name = None
        self.slot_value = None
        self.Input_Qty = 0
        self.Failed_Qty = 0
        self.SNscan_home = None
        self.worker = None
        self.auto_mode = False
        self.timer = None
        self.elapsed_time = 0

    def bind(self, worker, log_handler, auto_mode):
        self.worker = worker
        self.auto_mode = auto_mode
        self.log_handler = log_handler

    def Init_controls(self):
        suffix = self.slot_Name[4:]
        self.ProgressUI_lab = self.parent().findChild(QtWidgets.QLabel, f"ProgressUI_home_{suffix}")
        self.SlotFrame_home = self.parent().findChild(QtWidgets.QFrame, f"SlotFrame_{suffix}")
        self.attributeUI_home = self.parent().findChild(
            QtWidgets.QTextBrowser, f"attributeUI_home_{suffix}"
        )
        self.testResultUI_home = self.parent().findChild(
            QtWidgets.QLabel, f"testResultUI_home_{suffix}"
        )
        self.Input_home = self.parent().findChild(QtWidgets.QLabel, f"Inoput_lab_{suffix}")
        self.Fai_home = self.parent().findChild(QtWidgets.QLabel, f"Fai_lab_{suffix}")
        self.Yeild_home = self.parent().findChild(QtWidgets.QLabel, f"Yeild_lab_{suffix}")
        self.errorcodeUI_home = self.parent().findChild(
            QtWidgets.QLabel, f"errorcodeUI_home_{suffix}"
        )
        self.testtime_home = self.parent().findChild(
            QtWidgets.QLabel, f"TimerText_home_{suffix}"
        )

    def update_home_lab(self, sn):
        self.SlotFrame_home.setStyleSheet(
            "QFrame { background-color: rgb(255,255,102);border-radius: 10px; }"
        )
        self.testResultUI_home.setText("Testing")
        self.attributeUI_home.append(f"DUT_SN:{sn or '-'}")

    def init_time(self):
        self.elapsed_time = 0
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_testTime)
        self.timer.setInterval(100)

    def update_testTime(self):
        self.elapsed_time += 0.1
        self.testtime_home.setText(f"TestTime : {self.elapsed_time:.1f}S")

    def update_testItem(self, testitem):
        self.ProgressUI_lab.setText(f"{testitem}")

    def updatemlbsn(self, mlbsn):
        self.attributeUI_home.append(f"MLB_SN : {mlbsn}")

    def updatemcufwver(self, mcufwver):
        self.attributeUI_home.append(f"MCU_FW : {mcufwver}")

    def updateError(self, error):
        self.errorcodeUI_home.setText(f"{error}")

    def update_test_Start(self, start):
        if self.timer is not None:
            self.timer.stop()
        self.Input_Qty += 1
        if start:
            self.SlotFrame_home.setStyleSheet(
                "QFrame { background-color: rgb(39,193,50);border-radius: 10px; }"
            )
            self.testResultUI_home.setText("PASS")
        else:
            self.SlotFrame_home.setStyleSheet(
                "QFrame { background-color: rgb(255,0,0);border-radius: 10px; }"
            )
            self.testResultUI_home.setText("Fail")
            self.Failed_Qty += 1
        pass_qty = self.Input_Qty - self.Failed_Qty
        yield_qty = round(pass_qty / self.Input_Qty * 100, 2)
        self.Input_home.setText(f"{self.Input_Qty}")
        self.Fai_home.setText(f"{self.Failed_Qty}")
        self.Yeild_home.setText(f"{yield_qty}%")

    def start_test(self, sn) -> bool:
        if not sn or self.worker is None:
            return False
        return self.worker.submit(sn)

    def on_unit_started(self, display_sn):
        self.Init_RunningTest()
        self.update_home_lab(display_sn)
        self.timer.start()

    def Init_RunningTest(self):
        self.attributeUI_home.clear()
        self.ProgressUI_lab.clear()
        self.errorcodeUI_home.clear()
        self.elapsed_time = 0

    def stop_Signal(self):
        if self.timer is not None:
            self.timer.stop()
        self.SlotFrame_home.setStyleSheet(
            "QFrame { background-color: rgb(217,217,217);border-radius: 10px; }"
        )
        if not self.auto_mode and self.SNscan_home is not None:
            self.SNscan_home.clear()
            self.SNscan_home.setReadOnly(False)


class Init_tabSlot(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.slot_Name = None
        self.slot_table = None
        self.steps = []
        self.limits = {}

    def bind(self, steps, limits):
        self.steps = steps
        self.limits = limits

    def init_Qtable(self):
        suffix = self.slot_Name[4:]
        table = self.slot_table.findChild(QtWidgets.QTableWidget, f"tableWidget_slot_{suffix}")
        headers = ["TestItem", "LowerLimit", "value", "UpperLimit", "Result"]
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setColumnWidth(0, 130)
        table.setColumnWidth(1, 130)
        table.setColumnWidth(2, 120)
        table.setColumnWidth(3, 120)
        table.setColumnWidth(4, 120)
        table.setRowCount(0)
        for step in self.steps:
            if not step.enable:
                continue
            limit = self.limits.get(step.item)
            if limit is None:
                continue
            row = table.rowCount()
            table.insertRow(row)
            table.setItem(row, 0, QtWidgets.QTableWidgetItem(step.item))
            table.setItem(row, 1, QtWidgets.QTableWidgetItem(limit.low))
            table.setItem(row, 2, QtWidgets.QTableWidgetItem(""))
            table.setItem(row, 3, QtWidgets.QTableWidgetItem(limit.high))
            table.setItem(row, 4, QtWidgets.QTableWidgetItem(""))
        table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        table.setStyleSheet("QTableWidget::item:selected { background-color: rgb(152,152,152); }")

    def _table(self):
        suffix = self.slot_Name[4:]
        return self.slot_table.findChild(
            QtWidgets.QTableWidget, f"tableWidget_slot_{suffix}"
        )

    def clear_all(self):
        table = self._table()
        text_browser = self.slot_table.findChild(
            QtWidgets.QWidget, f"attributeUI_slot_{self.slot_Name[4:]}"
        )
        log_ui = self.slot_table.findChild(
            QtWidgets.QWidget, f"msgUI_slot_{self.slot_Name[4:]}"
        )
        text_browser.clear()
        log_ui.clear()
        for row in range(table.rowCount()):
            table.setItem(row, 2, QtWidgets.QTableWidgetItem(""))
            table.setItem(row, 4, QtWidgets.QTableWidgetItem(""))

    def update_log(self, message):
        log_ui = self.slot_table.findChild(
            QtWidgets.QWidget, f"msgUI_slot_{self.slot_Name[4:]}"
        )
        log_ui.append(message)

    def update_test_value(self, test_item, value):
        table = self._table()
        for row in range(table.rowCount()):
            item = table.item(row, 0)
            if item and item.text() == test_item:
                table.setItem(row, 2, QtWidgets.QTableWidgetItem(value))
                break

    def update_test_result(self, test_item, result):
        table = self._table()
        for row in range(table.rowCount()):
            item = table.item(row, 0)
            if item and item.text() == test_item:
                table.setItem(row, 4, QtWidgets.QTableWidgetItem(result))
                break

    def update_test_Color(self, test_item, result):
        table = self._table()
        for row in range(table.rowCount()):
            item = table.item(row, 0)
            if item and item.text() == test_item:
                cell = table.item(row, 4)
                if cell is None:
                    cell = QtWidgets.QTableWidgetItem("")
                    table.setItem(row, 4, cell)
                if result == "Pass":
                    cell.setBackground(QtGui.QBrush(QtGui.QColor(39, 193, 50)))
                elif result == "Fail":
                    cell.setBackground(QtGui.QBrush(QtGui.QColor(255, 0, 0)))
                elif result == "None":
                    logger.info(f"Fail {test_item}Test results is None")
                    break

    def update_attribute(self, value):
        text_browser = self.slot_table.findChild(
            QtWidgets.QWidget, f"attributeUI_slot_{self.slot_Name[4:]}"
        )
        text_browser.setText(value)
