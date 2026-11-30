"""主窗口：装配配置、通道管理器与现有 4 槽界面。"""

import os
import sys
from datetime import datetime

from loguru import logger

from app.channels import ChannelManager
from app.config import ChannelConfig, write_channels
from app.qt import QtCore, QtGui, QtWidgets
from app.storage import LogHandler, LogManager
from app.ui.channel_card import Init_tabSlot, Task_4Up
from app.ui.generated_main_window import Ui_MainWindow_4Up


class MainWindow(QtWidgets.QMainWindow, Ui_MainWindow_4Up):
    def __init__(self, settings, config, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.test_config = config
        self.slot_pairs = {}
        self.manager = None
        self.initialized = False
        self.setupUi(self)
        self.logger = LogManager(settings.resolve(settings.get("app.log_dir", "data/logs")))
        self.logger.initialization_log()

    def show(self):
        super().show()
        if not self.initialized:
            self.Init_all_UI()
            self.initialized = True
        if self.manager is not None:
            self.manager.start()

    def Init_all_UI(self):
        self.Init_test_Result_UI()
        self.toolbuttinit()
        self.Init_SNlabel()
        self.lock()
        self.Connect_but()
        self.load_slot_config()
        self.init_config_ui()
        self.setup_signal()

    def Connect_but(self):
        self.unLockConfig_Button.clicked.connect(self.Unlock)
        self.LockConfig_Button.clicked.connect(self.lock)
        self.password_inputUI.returnPressed.connect(self.Unlock)
        self.SaveConfig_Button.clicked.connect(self.Save_test_config)
        self.SaveConfig_Button.clicked.connect(self.restart_application)
        for button in (self.log_butt_1, self.log_butt_2, self.log_butt_3, self.log_butt_4):
            button.clicked.connect(self.Open_log_file)
        for channel in (1, 2, 3, 4):
            edit = getattr(self, f"SNscan_home_{channel}")
            edit.returnPressed.connect(self.handle_snscan_return_pressed)

    def Init_test_Result_UI(self):
        for channel in (1, 2, 3, 4):
            label = getattr(self, f"testResultUI_home_{channel}")
            label.setFont(QtGui.QFont("Arial", 38))
            label.setText("Ready")

    def handle_snscan_return_pressed(self):
        current = self.focusWidget()
        order = [1, 2, 3, 4]
        for index, channel in enumerate(order):
            edit = getattr(self, f"SNscan_home_{channel}")
            if current == edit:
                edit.setReadOnly(True)
                next_channel = order[(index + 1) % len(order)]
                getattr(self, f"SNscan_home_{next_channel}").setFocus()
                break

    def Open_log_file(self):
        path = self.logger.log_path
        if path:
            QtGui.QDesktopServices.openUrl(
                QtCore.QUrl.fromLocalFile(os.path.abspath(path))
            )

    def restart_application(self):
        reply = QtWidgets.QMessageBox.question(
            self,
            "重启确认",
            "设置已保存，请重启应用程序",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            logger.info("Restarting application...")
            if self.manager is not None:
                self.manager.shutdown()
            python = sys.executable
            os.execl(python, python, *sys.argv)

    def toolbuttinit(self):
        for button in (self.log_butt_1, self.log_butt_2, self.log_butt_3, self.log_butt_4):
            button.setStyleSheet("background-color: transparent;")

    def Init_SNlabel(self):
        for channel in (1, 2, 3, 4):
            getattr(self, f"attributeUI_home_{channel}").setFont(
                QtGui.QFont("Arial", 13)
            )

    def sys_time(self):
        self.sysTime = QtCore.QTimer()
        self.sysTime.timeout.connect(self.update_sys_time)
        self.sysTime.start(1000)

    def init_config_ui(self):
        self.Test_name_lab.setText(str(self.settings.get("app.title", "ATE")))
        self.config_ContinueTest.setChecked(not self.settings.get_stop_on_fail())
        auto = self.settings.get_trigger() == "auto"
        self.config_Automatic.setChecked(auto)
        channels = {channel.channel: channel for channel in self.test_config.channels}
        for number in (1, 2, 3, 4):
            channel = channels.get(number)
            getattr(self, f"locationid_slot_{number}").setText(
                channel.port if channel else ""
            )
        self.config_StationID.setText(str(self.settings.get("app.station", "")))
        self.config_SFCID.setText(str(self.settings.get("sfc.station_id", "")))
        self.config_SFC_URL.setText(str(self.settings.get("sfc.endpoint", "")))
        self.config_Upload_SFC.setChecked(bool(self.settings.get("sfc.enabled", False)))
        if self.config_Upload_SFC.isChecked():
            self.Test_name_lab.setStyleSheet("color: rgb(26,122,255);")
        else:
            self.Test_name_lab.setStyleSheet("color: rgb(255,0,0);")

    def update_sys_time(self):
        self.sys_time_lab.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def lock(self):
        self.page_3.setEnabled(False)
        self.page_4.setEnabled(False)
        self.SaveConfig_Button.setEnabled(False)
        self.LoadConfig_Button.setEnabled(False)
        self.password_inputUI.clear()

    def Unlock(self):
        # 解锁密码从环境变量读取，避免凭据硬编码进仓库
        audit_password = os.environ.get("AUDIT_PASSWORD", "")
        if audit_password and self.password_inputUI.text() == audit_password:
            self.password_inputUI.clear()
            self.page_3.setEnabled(True)
            self.page_4.setEnabled(True)
            self.SaveConfig_Button.setEnabled(True)
            self.LoadConfig_Button.setEnabled(True)

    def Save_test_config(self):
        self.settings.set(
            "mode.trigger", "auto" if self.config_Automatic.isChecked() else "manual"
        )
        self.settings.set("mode.stop_on_fail", not self.config_ContinueTest.isChecked())
        self.settings.set("app.station", self.config_StationID.text().strip())
        self.settings.set("sfc.enabled", self.config_Upload_SFC.isChecked())
        self.settings.set("sfc.station_id", self.config_SFCID.text().strip())
        self.settings.set("sfc.endpoint", self.config_SFC_URL.text().strip())

        channels = []
        for channel in self.test_config.channels:
            port = getattr(self, f"locationid_slot_{channel.channel}").text().strip()
            channels.append(
                ChannelConfig(
                    channel=channel.channel,
                    enable=channel.enable,
                    port=port,
                    baudrate=channel.baudrate,
                    station=channel.station,
                    fixture=channel.fixture,
                )
            )
        self.test_config.channels = channels
        write_channels(
            self.settings.resolve(self.settings.get("config.channels", "config/channels.json")),
            channels,
        )
        self.settings.save()
        self.init_config_ui()

    def load_slot_config(self):
        self.slot_pairs = {}
        for channel in self.test_config.get_enabled_channels():
            slot = self.home.findChild(Task_4Up, f"SlotFrame_{channel.channel}")
            table = self.findChild(Init_tabSlot, f"tabSlot_{channel.channel}")
            if slot is None or table is None:
                logger.warning(f"界面缺少通道 {channel.channel} 的控件")
                continue
            slot.slot_Name = f"Slot{channel.channel}"
            slot.slot_value = channel.port
            table.slot_Name = slot.slot_Name
            table.slot_table = table
            table.bind(self.test_config.steps, self.test_config.limits)
            self.slot_pairs[channel.channel] = (slot, table)

        self.manager = ChannelManager(
            self.test_config,
            self.settings,
            log_factory=lambda channel: LogHandler(f"Slot{channel}"),
            parent=self,
        )

    def setup_signal(self):
        auto = self.settings.get_trigger() == "auto"
        for channel, (slot, table) in self.slot_pairs.items():
            worker = self.manager.worker(channel)
            if worker is None:
                continue
            slot.bind(worker, worker.log, auto)
            slot.Init_controls()
            slot.init_time()
            slot.SNscan_home = getattr(self, f"SNscan_home_{channel}")
            if auto:
                slot.SNscan_home.setReadOnly(True)
            table.init_Qtable()

            worker._Test_Value_UIsignal.connect(table.update_test_value)
            worker._Test_result_UIsignal.connect(table.update_test_result)
            worker._Test_Color_Uisignal.connect(table.update_test_Color)
            worker._Clear_Testall_signal.connect(table.clear_all)
            worker.tabel_attribute.connect(table.update_attribute)
            worker.log._Test_log_signal.connect(table.update_log)
            worker._set_TestItem_signal.connect(slot.update_testItem)
            worker._unit_started_signal.connect(slot.on_unit_started)
            worker._test_Status_Uisignal.connect(slot.update_test_Start)
            worker._mlbsn_signal.connect(slot.updatemlbsn)
            worker._mcufw_signal.connect(slot.updatemcufwver)
            worker._Error_signal.connect(slot.updateError)
            worker._stop_test_signal.connect(slot.stop_Signal)

            slot.SNscan_home.returnPressed.connect(
                lambda channel=channel: self.submit_scan(channel)
            )

    def submit_scan(self, channel):
        slot, _ = self.slot_pairs[channel]
        sn = slot.SNscan_home.text().strip()
        if not sn:
            return
        if not slot.start_test(sn):
            logger.info(f"通道 {channel} 当前不可提交: {sn}")

    def closeEvent(self, event):
        if self.manager is not None:
            self.manager.shutdown()
            self.manager = None
        super().closeEvent(event)
