import sys

if getattr(sys, 'frozen', False):
    import os
    try:
        os.chdir(os.path.dirname(sys.executable))
    except Exception:
        pass

from PyQt5 import QtWidgets
from launcher import Launcher


def main():
    app = QtWidgets.QApplication(sys.argv)
    w = Launcher()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
