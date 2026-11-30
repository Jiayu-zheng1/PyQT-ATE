"""装配入口：setting.json -> 配置校验 -> ChannelManager -> UI。"""

import sys

from app.config import ConfigError, load_test_config
from app.core.items import TEST_ITEMS
from app.qt import QtWidgets, exec_app
from app.settings import SettingsError, load_settings
from app.ui.main_window import MainWindow


def main():
    app = QtWidgets.QApplication(sys.argv)
    try:
        settings = load_settings()
        config = load_test_config(settings, registered=set(TEST_ITEMS))
    except (SettingsError, ConfigError) as error:
        print(f"启动配置校验失败: {error}", file=sys.stderr)
        for issue in getattr(error, "issues", [str(error)]):
            print(f"  - {issue}", file=sys.stderr)
        return 1

    for warning in config.warnings:
        print(f"警告: {warning}", file=sys.stderr)

    window = MainWindow(settings, config)
    window.sys_time()
    window.show()
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
