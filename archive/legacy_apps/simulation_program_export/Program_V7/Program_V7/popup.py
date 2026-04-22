from PyQt5 import QtCore, QtGui, QtWidgets, Qt

LINE_LIMIT = 70

class PopupWindow(object):
    def __init__(self, message):
        #format long messages to fit within a readable dialog box
        if (len(message) > LINE_LIMIT):
            for i in range(1, int(len(message) / LINE_LIMIT) + 1):
                loc = i * LINE_LIMIT
                while (message[loc] != ' '):    #ensure a newline is only added between words
                    loc += 1
                    if loc >= LINE_LIMIT: 
                        break
                if loc >= LINE_LIMIT: 
                        break
                message = message[:loc] + '\n' + message[loc:]
        
        Dialog = QtWidgets.QDialog()
        ui = self
        ui.setup_ui(Dialog, message)
        Dialog.show()
        Dialog.exec_()

    def setup_ui(self, Dialog, message):
        """Create UI Geometry; Connect Buttons."""
        Dialog.setObjectName("Dialog")
        Dialog.resize(10, 10)
        self.textLabel = QtWidgets.QLabel(Dialog)
        self.textLabel.setGeometry(QtCore.QRect(10, 0, 100, 100))
        self.textLabel.setObjectName("textLabel")
        self.textLabel.setAlignment(Qt.Qt.AlignCenter)
        self.okButton = QtWidgets.QPushButton(Dialog)
        self.okButton.setGeometry(QtCore.QRect(190, 50, 100, 40))
        self.okButton.setObjectName("okButton")
        
        self.retranslate_ui(Dialog, message)
        QtCore.QMetaObject.connectSlotsByName(Dialog)
        
        self.okButton.clicked.connect(Dialog.close)
        
    def retranslate_ui(self, Dialog, message):
        """Set all user-visible strings."""
        _translate = QtCore.QCoreApplication.translate
        Dialog.setWindowTitle(_translate("Dialog", "Message"))
        self.textLabel.setText(_translate("Dialog", message))
        self.okButton.setText(_translate("Dialog", "Okay"))
    
        Qt.QApplication.processEvents()
        self.textLabel.adjustSize()
        self.okButton.setGeometry(QtCore.QRect(int(self.textLabel.size().width() / 2) - 50, int(self.textLabel.size().height() + 10), 100, 40))
        Dialog.adjustSize()
        size = Dialog.size()
        Dialog.resize(size.width() + 10, size.height() + 5)
       
class ProgressBar():
    def __init__(self, title, workerThread):
        """Connect to the simulation worker thread to track progress."""
        workerThread.progressUpdate.connect(self.set_progress)
        workerThread.start()
        Dialog = QtWidgets.QDialog()
        self.dialog = Dialog
        self.title = title
        ui = self
        ui.setup_ui(Dialog)
        Dialog.show()
        Dialog.exec_()
    
    def setup_ui(self, Dialog):
        """Create UI Geometry; Connect Buttons."""
        Dialog.setObjectName("Dialog")
        Dialog.resize(400, 50)
        self.progressBar = QtWidgets.QProgressBar(Dialog)
        self.progressBar.setGeometry(QtCore.QRect(10, 10, 370, 30))
        self.retranslate_ui(Dialog)
        QtCore.QMetaObject.connectSlotsByName(Dialog)
        
    def retranslate_ui(self, Dialog):
        """Set user-visible strings."""
        _translate = QtCore.QCoreApplication.translate
        Dialog.setWindowTitle(_translate("Dialog", self.title))
        
    def set_progress(self, newValue):
        """Grow the progress bar; Close upon completion."""
        self.progressBar.setValue(newValue)
        if (newValue >= 100):
            self.dialog.done(0)