import time

import serial
from loguru import logger
from serial.tools import list_ports


def get_ports():
    ports = list(list_ports.grep(r'/dev/cu\.(usbmodem\w+|pencil\w*|Pencil\w*|Configuration\w*)'))
    logger.info(f'get_ports:{ports[0].device}')
    return ports

class DUT:
    def __init__(self,log_handler):
        self.ser: serial.Serial = None
        self.log_handler = log_handler
    def open_get_port(self, port, baudrate = 115200):
        self.ser = serial.Serial(port=port, baudrate=baudrate, timeout=0.1)
        time.sleep(0.01)
        self.ser.write(b'\n')


    def read_cmd(self):
        buffr = b''
        while True:
            data = self.ser.read_all()
            if data:
                buffr += data
            if data.endswith(b'[3G'):
                break
        return buffr.decode()

    def clear_data(self):
        while True:
            data =self.ser.readall()
            if not data:
                break

    def send_cmd(self, cmd):
        self.clear_data()
        self.ser.write((cmd+'\n').encode())
        self.log_handler.info(f'send_cmd:{cmd}')

    def close_port(self):
        if self.ser and self.ser.is_open:
            self.ser.close()

    def read_Write(self,cmd):
        self.send_cmd(cmd)
        time.sleep(0.01)
        return self.read_cmd()




if __name__ == '__main__':

     while True:
        dut = DUT()
        ports = get_ports()
        dut.open_get_port(port=ports[0].device, baudrate=115200)
        cmd = input('cmd:')
        dut.send_cmd(cmd)
        time.sleep(0.01)

