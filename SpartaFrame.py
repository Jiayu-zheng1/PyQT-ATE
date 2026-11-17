import json
import os
import time

import pandas as pd
from PyQt5.QtCore import QThread, pyqtSignal
from TestItem import TestItem


class TestFrame(QThread):

    _Test_Value_UIsignal = pyqtSignal(str, str)
    _Test_result_UIsignal = pyqtSignal(str, str)
    _Test_Color_Uisignal = pyqtSignal(str, str)
    _test_Status_Uisignal = pyqtSignal(bool)
    _Clear_Testall_signal = pyqtSignal()
    _mlbsn_signal = pyqtSignal(str)
    _Error_signal = pyqtSignal(str)
    _set_TestItem_signal = pyqtSignal(str)
    _mcufw_signal = pyqtSignal(str)
    tabel_attribute = pyqtSignal(str)
    _stop_test_signal = pyqtSignal()

    def __init__(self,csv_file,slot_Name):
        super().__init__()
        self.UpperLimit = {}
        self.LowerLimit = {}
        self.test_items = []
        self.port = None
        self.csv_file = csv_file
        self.test_unit = None
        self.slot_Value = None
        self.slot_Name = slot_Name
        self.test_status = True
        self.log_handler = None
        self.load_Slot_config_path = os.path.join(os.path.dirname(__file__), 'sparta_config4up.json')
        expanded_path = os.path.expanduser(self.load_Slot_config_path)
        with open(expanded_path, 'r') as file:
            self.config_data = json.load(file)

    def load_test_items(self):
        try:
            df =  pd.read_csv(self.csv_file,dtype=str)
            df.fillna('', inplace=True)
            for index, row in df.iterrows():
                if row["Running"] == "Y":
                    test_item = row["TestItem"]
                    self.test_items.append(test_item)
                    self.LowerLimit[test_item] = row["LowerLimit"]
                    self.UpperLimit[test_item] = row["UpperLimit"]

        except Exception as e:
            self.log_handler.info(f"Error loading test items: {e}")

    def run(self):
        self.test_Start = True
        try:
            self._Clear_Testall_signal.emit()
            time.sleep(1)
            self.tabel_attribute.emit(f'DUT_SN : {self.port[-11:-1]}')
            self.test_unit = TestItem(self.port,self.log_handler)
            self.load_test_items()
            mlbsn = self.test_unit.read_mlbsn()
            self.log_handler.info(f"=========> mlbsn: {mlbsn}")
            self._mlbsn_signal.emit(mlbsn)
            for test_item in self.test_items:
                self.log_handler.info(f'test_item: {test_item}')
                self._set_TestItem_signal.emit(test_item)
                try:

                    self.Lower_limit = self.LowerLimit[test_item]
                    self.Upper_limit = self.UpperLimit[test_item]
                    self.Value = self.run_test_function(test_item)
                    if self.Value:
                        if test_item == "MCU_FW_Ver":
                            self._mcufw_signal.emit(self.Value)
                        if self.Lower_limit in ["No Empty", "Empty", "Ture", "ON",] or self.Upper_limit in ["No Empty", "Empty",
                                                                                                          "Ture", "ON"]:

                            self._Test_Value_UIsignal.emit(test_item, str(self.Value))
                            self._Test_result_UIsignal.emit(test_item, 'Pass')
                            self._Test_Color_Uisignal.emit(test_item, "Pass")
                            self.log_handler.info(f'=========>result: PASSED \nValue: {self.Value} Lower_limit: {self.Lower_limit} Upper_limit: {self.Upper_limit}',)

                        elif  isinstance(self.Lower_limit, int) and isinstance(self.Upper_limit, int):
                            if str(self.Lower_limit) <= self.Value <= str(self.Upper_limit):
                                self._Test_Value_UIsignal.emit(test_item, str(self.Value))
                                self._Test_result_UIsignal.emit(test_item, "Pass")
                                self._Test_Color_Uisignal.emit(test_item, "Pass")
                                self.log_handler.info(
                                    f'=========>result: PASSED \nValue: {self.Value} Lower_limit: {self.Lower_limit} Upper_limit: {self.Upper_limit}', )
                            else:
                                self._Test_Value_UIsignal.emit(test_item, str(self.Value))
                                self._Test_result_UIsignal.emit(test_item, "Fail")
                                self._Test_Color_Uisignal.emit(test_item, "Fail")
                                self.log_handler.info(
                                    f'=========>result: Failed \nValue: {self.Value} Lower_limit: {self.Lower_limit} Upper_limit: {self.Upper_limit}', )
                                self.test_status = False

                        elif isinstance(self.Value,int):
                            if int(self.Lower_limit) < self.Value < int(self.Upper_limit) or int(self.Lower_limit) == self.Value == int(self.Upper_limit):
                                self._Test_Value_UIsignal.emit(test_item, str(self.Value))
                                self._Test_result_UIsignal.emit(test_item, "Pass")
                                self._Test_Color_Uisignal.emit(test_item, "Pass")
                                self.log_handler.info(
                                    f'=========>result: PASSED  Value: {self.Value} Lower_limit: {self.Lower_limit} Upper_limit: {self.Upper_limit}', )
                            else:
                               self._Test_Value_UIsignal.emit()
                               self.test_Start = False

                        else:
                            if self.Lower_limit < self.Value < self.Upper_limit or self.Lower_limit == self.Value == self.Upper_limit:
                                self._Test_Value_UIsignal.emit(test_item, str(self.Value))
                                self._Test_result_UIsignal.emit(test_item, "Pass")
                                self._Test_Color_Uisignal.emit(test_item, "Pass")
                                self.log_handler.info(
                                    f'=========>result: PASSED  Value: {self.Value} Lower_limit: {self.Lower_limit} Upper_limit: {self.Upper_limit}', )
                            else:
                                self._Test_Value_UIsignal.emit(test_item, str(self.Value))
                                self._Test_result_UIsignal.emit(test_item, "Fail")
                                self._Test_Color_Uisignal.emit(test_item, "Fail")
                                self.log_handler.info(
                                    f'=========>result: Failed Value: {self.Value} Lower_limit: {self.Lower_limit} Upper_limit: {self.Upper_limit}', )
                                self._Error_signal.emit(f'{test_item}')
                                self.test_status = False
                    else:
                            self._Test_Value_UIsignal.emit(test_item, "None")
                            self._Test_result_UIsignal.emit(test_item, "Fail")
                            self._Test_Color_Uisignal.emit(test_item, "Fail")
                            self._Error_signal.emit(f'{test_item}')
                            self.log_handler.info(
                                f'=========>result: Failed Value: {self.Value} Lower_limit: {self.Lower_limit} Upper_limit: {self.Upper_limit}', )
                            self.test_status = False
                    self.log_handler.info(f'{self.test_Start}')
                    if self.config_data["isContinueTest"] == 0  and not self.test_status:
                        self.test_status = False
                        self.stop_signal()
                        return



                except Exception as e:
                    self.log_handler.info(f" =========> Error running test item {test_item}: {e}")
                    self.test_status = False
                    self._Error_signal.emit(f'{test_item}')

        except Exception as e:
            self.log_handler.info(f"=========>Error running: {e}")
            self.test_status = False
        self.stop_signal()


    def run_test_function(self, test_item):
        try:
            test_function = getattr(self.test_unit, test_item)
            return test_function()
        except Exception as e:
            self.log_handler.info(f"=========>Error running test function for {test_item}: {e}")
            self.test_status = False
            self._Error_signal.emit(f'{test_item}')


    def stop_signal(self):
        self._test_Status_Uisignal.emit(self.test_status)
        self.test_status = True
        self.test_unit.close_dut()
        self.test_items.clear()
        self._stop_test_signal.emit()

