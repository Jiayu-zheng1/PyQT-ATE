import sys

from PyQt5.QtWidgets import QApplication
from SpartaUI import MyUI

if __name__ == '__main__':

    app = QApplication(sys.argv)
    window = MyUI()
    window.sys_time()
    window.show()
    sys.exit(app.exec_())