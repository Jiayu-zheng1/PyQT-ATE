import re
import time

from DUT import DUT

verRex = re.compile(r'Application\s\W\d\d\W\S\s(\w*)')
uvpRex =re.compile(r'Reset Count:\s(\d+)')
socRex = re.compile(r'soc\s\W+(\w+)\W')
btRex = re.compile(r'NRF (\w*)\s*\w*\s(\w*)\W*\w*\s(\w*)')
AquilaRex = re.compile(r'chip\w\w=(\Sx\S\S)\S*')
fgsnRex = re.compile(r'\| (\S*)')
hwidRex = re.compile(r'HW (\w*) -')
valtageRex = re.compile(r'voltageCalibrated : (\w*) mV')
temperatureRex = re.compile(r'temperature : (\w*\W\w) C')
mlbsnRex = re.compile(r'\|\s(\S+)\W\s+\w*\s\S\w+\s\w+\W+(\w+)')


class TestItem:
    def __init__(self,ports,log_handler):
        self.FGSN = None
        self.dut = None
        self.ScanSN = None
        self.ports = ports
        self.log_handler = log_handler


    def connent_dut(self,timeout=5):
        print(self.ports)
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                ports = self.ports
                dut = DUT(self.log_handler)
                dut.open_get_port(port=ports, baudrate=115200)
                if dut.ser and dut.ser.isOpen():
                    self.log_handler.info("====DUT connection is successful=====")
                    self.dut = dut
                    return True

            except Exception:
                self.log_handler.info('open serial Fail')
            time.sleep(2)
        self.log_handler.info("连接超时")
        return False


    def close_dut(self):
        if self.dut is not None:
            self.dut.close_port()
            self.log_handler.info('DUT has been shut down ')
            self.dut = None

    def Info_CheckDUT(self):
        if self.dut is None:
            self.connent_dut()
        if self.dut:
            return 'PASSED'
        else:
            self.log_handler.info('DUT connection Fail')

    def Check_FGSN(self):
        fgsn = ''
        cmd = 'ds get -s SERIAL_FG'
        data = self.dut.read_Write(cmd)
        if data:
            value = fgsnRex.search(data)
            fgsn = value.group(1)
            if fgsn:
                self.FGSN = fgsn
                if self.FGSN == self.ScanSN:
                  return 'PASSED'
                else:
                  return 'FAILED'
            else:
                self.log_handler.info('FGSN is None')
                return 'FAILED'

    def read_mlbsn(self):
        if self.dut is None:
            self.connent_dut()
        data = self.dut.read_Write('ds get -s SERIAL_MS  ')
        if data:
            mlbsn = f'{mlbsnRex.search(data).group(1)}{mlbsnRex.search(data).group(2)}'
            return mlbsn
        else:
            return None

    def MCU_FW_Ver(self):
        mcuver = ''
        cmd = "sys version"
        data = self.dut.read_Write(cmd)
        if data:
            value = verRex.search(data)
            mcuver = value.group(1)
        else:
            mcuver = None
        return mcuver

    def Info_UVPCheck(self):
        uvpver = ''
        cmd = 'stylus stats'
        data = self.dut.read_Write(cmd)
        if data:
            uvpver = uvpRex.search(data).group(1)
            return uvpver
        else:
            return None

    def Info_SOC (self):
        cmd = 'pmu status'
        data1 = self.dut.read_Write(cmd)
        time.sleep(0.1)
        if data1:
            socver = int(socRex.search(data1).group(1))
            return socver
        else:
            return None

    def BT_FW_Ver(self):
        bt_fwver = ''
        cmd = 'bt version'
        data = self.dut.read_Write(cmd)
        if data:
            N = btRex.search(data).group(1)
            A = btRex.search(data).group(2)
            bt_fwver = btRex.search(data).group(3)
            if N  == A == bt_fwver :
                return f'v{bt_fwver}'
            else:
                self.log_handler.info(f'BRF:{N},AFU:{A},FW:{bt_fwver}')
                return None

    def CheckAquilaID(self):
        AquilaID = ''
        self.dut.read_Write('power stim on')
        data = self.dut.read_Write('stim rev')
        if data:
            AquilaID = AquilaRex.search(data).group(1)
            return AquilaID
        else:
            self.log_handler.info('AquilaID is None')
            return None


    def Check_HWID(self):
        hwid = ''
        cmd = 'sys banner'
        data = self.dut.read_Write(cmd)
        if data:
            hwid = hwidRex.search(data).group(1)
            return hwid
        else:
            self.log_handler.info('HWID is None')
            return None


    def Read_Voltage(self):
        voltage = ''
        cmd = 'pmu status'
        data = self.dut.read_Write(cmd)
        if data:
            voltage = valtageRex.search(data).group(1)
            return voltage
        else:
            self.log_handler.info('voltage is None')
            return None

    def Read_Temperature(self):
        temperature = ''
        cmd = 'pmu status'
        data = self.dut.read_Write(cmd)
        if data:
            temperature = temperatureRex.search(data).group(1)
            return temperature
        else:
            self.log_handler.info('temperature is None')
            return None







if __name__ == '__main__':
    print(1111111)
    test = TestItem()
    test.Info_CheckDUT()
    test.Check_HWID()
    time.sleep(5)












