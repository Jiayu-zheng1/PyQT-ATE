import json
import os
import sys
from datetime import datetime

from loguru import logger
from New4Up_UI import Ui_MainWindow_4Up
from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QLineEdit, QMainWindow, QMessageBox
from Sparta_Log import logger_Methods
from SpartaSlot_Init import Init_tabSlot, Task_4Up


class MyUI(QMainWindow, Ui_MainWindow_4Up):
    _set_ContinueTest_signal = pyqtSignal()
    _set_Automatic_signal = pyqtSignal()
    def __init__(self):
        super().__init__()
        self.config_data = None
        self.load_Slot_config_path = os.path.join(os.path.dirname(__file__), 'sparta_config4up.json')
        self.setupUi(self)
        log_path = os.path.expanduser('~/Documents/Sparta_4upLog')
        self.logger = logger_Methods(log_path)
        self.logger.Initialization_log()

    def show(self):
        super().show()
        self.Init_all_UI()
    def Init_all_UI(self):
        self.Init_test_Result_UI()
        self.toolbuttinit()
        self.Init_SNlabel()
        self.lock()
        self.Connect_but()
        self.load_slot_config()
        self.init_Test_name()
        self.setup_signal()

    def Connect_but(self):
        self.unLockConfig_Button.clicked.connect(self.Unlock)
        self.LockConfig_Button.clicked.connect(self.lock)
        self.password_inputUI.returnPressed.connect(self.Unlock)
        self.SaveConfig_Button.clicked.connect(self.Save_test_config)
        self.SaveConfig_Button.clicked.connect(self.restart_application)
        self.log_butt_1.clicked.connect(self.Open_log_file)
        self.log_butt_2.clicked.connect(self.Open_log_file)
        self.log_butt_3.clicked.connect(self.Open_log_file)
        self.log_butt_4.clicked.connect(self.Open_log_file)
        self.SNscan_home_1.returnPressed.connect(self.handle_snscan_return_pressed)
        self.SNscan_home_2.returnPressed.connect(self.handle_snscan_return_pressed)
        self.SNscan_home_3.returnPressed.connect(self.handle_snscan_return_pressed)
        self.SNscan_home_4.returnPressed.connect(self.handle_snscan_return_pressed)

    def Init_test_Result_UI(self):
        self.testResultUI_home_1.setFont(QFont("Arial", 38))
        self.testResultUI_home_2.setFont(QFont("Arial", 38))
        self.testResultUI_home_3.setFont(QFont("Arial", 38))
        self.testResultUI_home_4.setFont(QFont("Arial", 38))
        self.testResultUI_home_1.setText("Ready")
        self.testResultUI_home_2.setText("Ready")
        self.testResultUI_home_3.setText("Ready")
        self.testResultUI_home_4.setText("Ready")

    def handle_snscan_return_pressed(self):
        current_widget = self.focusWidget()
        if current_widget == self.SNscan_home_1:
            self.SNscan_home_2.setFocus()
            self.SNscan_home_1.setReadOnly(True)
        elif current_widget == self.SNscan_home_2:
            self.SNscan_home_3.setFocus()
            self.SNscan_home_2.setReadOnly(True)
        elif current_widget == self.SNscan_home_3:
            self.SNscan_home_4.setFocus()
            self.SNscan_home_3.setReadOnly(True)
        elif current_widget == self.SNscan_home_4:
            self.SNscan_home_1.setFocus()
            self.SNscan_home_4.setReadOnly(True)

    def Open_log_file(self):
        print(1111)

    def restart_application(self):
        """重启当前应用程序"""
        # 弹出确认对话框
        reply = QMessageBox.question(self, '重启确认', '设置已保存请重启应用程序',
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            logger.info("Restarting application...")
            python = sys.executable
            os.execl(python, python, *sys.argv)




    def toolbuttinit(self):
        self.log_butt_1.setStyleSheet("background-color: transparent;")
        self.log_butt_2.setStyleSheet("background-color: transparent;")
        self.log_butt_3.setStyleSheet("background-color: transparent;")
        self.log_butt_4.setStyleSheet("background-color: transparent;")
    def Init_SNlabel(self):
        self.attributeUI_home_1.setFont(QFont("Arial", 13))
        self.attributeUI_home_2.setFont(QFont("Arial", 13))
        self.attributeUI_home_3.setFont(QFont("Arial", 13))
        self.attributeUI_home_4.setFont(QFont("Arial", 13))

    def SNscan_Ture(self):
        self.SNscan_home_1.setReadOnly(True)
        self.SNscan_home_2.setReadOnly(True)
        self.SNscan_home_3.setReadOnly(True)
        self.SNscan_home_4.setReadOnly(True)

    def sys_time(self):
        self.sysTime = QTimer()
        self.sysTime.timeout.connect(self.update_sys_time)
        self.sysTime.start(1000)

    def init_Test_name(self):
        self.Test_name_lab.setFont(QFont("Arial", 38))
        self.Test_name_lab.setText("B482_4Up_test Debug")
        expanded_path = os.path.expanduser(self.load_Slot_config_path)
        with open(expanded_path,'r') as file:
            self.config_data = json.load(file)
            try:
                self.config_ContinueTest.setChecked(self.config_data['isContinueTest'])
                self.config_Upload_SFC.setChecked(self.config_data['isUopOn'])
                self.config_Automatic.setChecked(self.config_data['isAutomaticTest'])
                self.config_SFCID.setText(self.config_data['SFC ID_IP'])
                self.locationid_slot_1.setText(self.config_data['Slot1'])
                self.locationid_slot_2.setText(self.config_data['Slot2'])
                self.locationid_slot_3.setText(self.config_data['Slot3'])
                self.locationid_slot_4.setText(self.config_data['Slot4'])
                self.config_StationID.setText(self.config_data['Station ID'])
                if self.config_data['isAutomaticTest'] == 2:
                    self.SNscan_Ture()
                if self.config_data['isUopOn'] == 2:
                    self.Test_name_lab.setStyleSheet("color: rgb(26,122,255);")
                else:
                    self.Test_name_lab.setStyleSheet("color: rgb(255,0,0);")
            except Exception as e:
                logger.error(f"Error in init_Test_name: {e}")



    def update_sys_time(self):
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.sys_time_lab.setText(current_time)

    def lock(self):
        self.page_3.setEnabled(False)
        self.page_4.setEnabled(False)
        self.SaveConfig_Button.setEnabled(False)
        self.LoadConfig_Button.setEnabled(False)
        self.password_inputUI.clear()

    def Unlock(self):
        # 解锁密码从环境变量读取，避免凭据硬编码进仓库
        audit_password = os.environ.get('AUDIT_PASSWORD', '')
        if audit_password and self.password_inputUI.text() == audit_password:
            self.password_inputUI.clear()
            self.page_3.setEnabled(True)
            self.page_4.setEnabled(True)
            self.SaveConfig_Button.setEnabled(True)
            self.LoadConfig_Button.setEnabled(True)


    def Save_test_config(self):
        mydict = {}
        mydict["isUopOn"] = self.config_Upload_SFC.checkState()
        mydict["isContinueTest"] = self.config_ContinueTest.checkState()
        mydict["isAutomaticTest"] = self.config_Automatic.checkState()
        mydict["SFC ID_IP"] = self.config_SFCID.text()
        mydict["Station ID"] = self.config_StationID.text()
        mydict["Slot1"] = self.locationid_slot_1.text()
        mydict["Slot2"] = self.locationid_slot_2.text()
        mydict["Slot3"] = self.locationid_slot_3.text()
        mydict["Slot4"] = self.locationid_slot_4.text()

        self.load_test_config(mydict)
    def load_test_config(self, mydict):
        expanded_path = os.path.expanduser(self.load_Slot_config_path)
        directory = os.path.dirname(expanded_path)
        if not os.path.exists(directory):
            os.makedirs(directory)
        if os.path.exists(expanded_path):
            with open(expanded_path, 'r') as file:
                 Config_data = json.load(file)
        else:
            Config_data = {}
        Config_data.update(mydict)

        with open(expanded_path, 'w') as file:
            json.dump(Config_data, file, indent=4)
        self.init_Test_name()

    def load_slot_config(self):
        self.slot_tabels = {}
        expanded_path = os.path.expanduser(self.load_Slot_config_path)
        with open(expanded_path, 'r') as file:
            config_data = json.load(file)
            for slot_name, slot_value in dict(config_data).items():
                if slot_name.startswith("Slot"):
                    slot_frame = self.home.findChild(Task_4Up,f"SlotFrame_{slot_name[4:]}")
                    slot_frame.slot_Name = slot_name
                    slot_frame.slot_value = slot_value
                    slot_tabel = self.findChild(Init_tabSlot,f"tabSlot_{slot_name[4:]}")
                    self.slot_tabels[slot_frame] = slot_tabel

    def setup_signal(self):
        for slot_frame, slot_tabel in self.slot_tabels.items():
            if slot_frame and slot_tabel:
                slot_frame.Taskstart()
                slot_tabel.slot_Name = slot_frame.slot_Name
                slot_tabel.slot_table = slot_tabel
                slot_tabel.starter()
                snscan = self.findChild(QLineEdit,f'SNscan_home_{slot_tabel.slot_Name[4:]}')
                slot_frame.testframe._Test_Value_UIsignal.connect(slot_tabel.update_test_value)
                slot_frame.testframe._Test_result_UIsignal.connect(slot_tabel.update_test_result)
                slot_frame.testframe.tabel_attribute.connect(slot_tabel.update_attribute)
                slot_frame.testframe._Test_Color_Uisignal.connect(slot_tabel.update_test_Color)
                slot_frame.testframe._Clear_Testall_signal.connect(slot_tabel.clear_all)
                slot_frame.testframe._stop_test_signal.connect(slot_frame.stop_test)
                slot_frame.testframe.log_handler._Test_log_signal.connect(slot_tabel.update_log)
                slot_frame.SNscan_home = snscan
                if self.config_data['isContinueTest'] == 0:
                    slot_frame.monitoring_thread.Automatic = False
                    snscan.returnPressed.connect(slot_frame.monitoring_thread.flag.set)
                else:
                    slot_frame.monitoring_thread.Automatic = True

                slot_frame.testframe._set_TestItem_signal.connect(slot_frame.update_testItem)
                slot_frame.testframe._test_Status_Uisignal.connect(slot_frame.update_test_Start)
                slot_frame.testframe._mlbsn_signal.connect(slot_frame.updatemlbsn)
                slot_frame.testframe._mcufw_signal.connect(slot_frame.updatemcufwver)
                slot_frame.testframe._Error_signal.connect(slot_frame.updateError)

    def show_UI(self):
        self.wan.show()
        self.min.exec_()

