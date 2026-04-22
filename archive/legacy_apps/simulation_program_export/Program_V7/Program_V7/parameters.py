from PyQt5 import QtCore, QtGui, QtWidgets
from popup import PopupWindow

class SimParameters:
    def __init__(self):
        """Attempt to load saved parameters from the sim_config.json file."""
        import os
        try:
            self.parameters = { 
            'a': 2, 
            'b': 2, 
            'distribution': 'triangular', 
            'n': 1000,
            'advancedMode': False,
            'percentile': 0.99
            }
            if (os.path.isfile("sim_config.json")):
                import json
                temp = None
                with open("sim_config.json", 'r') as file:
                    temp = json.load(file)
                for p in self.parameters.keys():
                    if p not in temp:
                        return
                self.parameters = temp

        except Exception as e:
            PopupWindow(f"ERROR Loading sim_config.json: {e}")
            print("ERROR Loading sim_config.json: ", e)     

class ParameterEditor(object):
    def __init__(self, param, mainObject):
        self.param = param
        self.mainProg = mainObject
        Dialog = QtWidgets.QDialog()
        ui = self
        ui.setup_ui(Dialog)
        Dialog.show()
        Dialog.exec_()   

    def setup_ui(self, Dialog):
        """Create UI geometry; Connect Buttons."""
        Dialog.setObjectName("Dialog")
        Dialog.resize(300, 300)
        self.aLabel = QtWidgets.QLabel(Dialog)
        self.aLabel.setGeometry(QtCore.QRect(50, 10, 100, 20))
        self.aLabel.setObjectName("aLabel")
        self.aInput = QtWidgets.QTextEdit(Dialog)
        self.aInput.setGeometry(QtCore.QRect(150, 10, 80, 30))
        self.aInput.setObjectName("aInput")
        self.bLabel = QtWidgets.QLabel(Dialog)
        self.bLabel.setGeometry(QtCore.QRect(50, 50, 100, 20))
        self.bLabel.setObjectName("bLabel")
        self.bInput = QtWidgets.QTextEdit(Dialog)
        self.bInput.setGeometry(QtCore.QRect(150, 50, 80, 30))
        self.bInput.setObjectName("bInput")
        self.nLabel = QtWidgets.QLabel(Dialog)
        self.nLabel.setGeometry(QtCore.QRect(50, 95, 100, 20))
        self.nLabel.setObjectName("nLabel")
        self.nInput = QtWidgets.QTextEdit(Dialog)
        self.nInput.setGeometry(QtCore.QRect(150, 90, 80, 30))
        self.nInput.setObjectName("nInput")
        self.pLabel = QtWidgets.QLabel(Dialog)
        self.pLabel.setGeometry(QtCore.QRect(50, 135, 100, 20))
        self.pLabel.setObjectName("pLabel")
        self.pInput = QtWidgets.QTextEdit(Dialog)
        self.pInput.setGeometry(QtCore.QRect(150, 135, 80, 30))
        self.pInput.setObjectName("pInput")
        self.distLabel = QtWidgets.QLabel(Dialog)
        self.distLabel.setGeometry(QtCore.QRect(50, 175, 100, 20))
        self.distLabel.setObjectName("distLabel")
        self.distDropDown = QtWidgets.QComboBox(Dialog)
        self.distDropDown.setObjectName("distDropDown")
        self.distDropDown.setGeometry(QtCore.QRect(150, 175, 110, 30))
        self.distDropDown.addItem("triangular")
        self.distDropDown.addItem("beta")
        self.distDropDown.addItem("lognormal")
        self.advancedCheckBox = QtWidgets.QCheckBox(Dialog)
        self.advancedCheckBox.setGeometry(QtCore.QRect(50, 210, 150, 20))
        self.advancedCheckBox.setObjectName("advancedCheckBox")
        self.saveButton = QtWidgets.QPushButton(Dialog)
        self.saveButton.setGeometry(QtCore.QRect(20, 240, 111, 41))
        self.saveButton.setObjectName("saveButton")
        self.cancelButton = QtWidgets.QPushButton(Dialog)
        self.cancelButton.setGeometry(QtCore.QRect(170, 240, 111, 41))
        self.cancelButton.setObjectName("cancelButton")

        self.retranslate_ui(Dialog)
        QtCore.QMetaObject.connectSlotsByName(Dialog)
        
        self.aInput.textChanged.connect(lambda: self.is_field_valid(self.aInput))
        self.bInput.textChanged.connect(lambda: self.is_field_valid(self.bInput))
        self.nInput.textChanged.connect(lambda: self.change_n(self.nInput))
        self.pInput.textChanged.connect(lambda: self.change_percentile(self.pInput))
        self.cancelButton.clicked.connect(Dialog.close)
        self.saveButton.clicked.connect(lambda: self.save_parameters(Dialog))
        
    def close_event(self):
        """Emit the closed event to communicate with other classes."""
        self.finished.emit()
        
    def is_field_valid(self, inputField):
        """Ensures text input into fields are valid floats."""
        if inputField.toPlainText() == '':
            return False
        try:
            f=float(inputField.toPlainText())
            return True
        except ValueError:
            inputField.undo()
            return False
            
    def change_n(self, inputField):
        """Advise user about program limitations."""
        if self.is_field_valid(inputField):
            if float(inputField.toPlainText()) > 5000000:
                PopupWindow("Warning: Running over 5,000,000 simulations may take a very long time.")
           
    def change_percentile(self, inputField):
        """Ensure the percentile is bound by the range [0, 1]."""
        if self.is_field_valid(inputField):
            val = float(inputField.toPlainText())
            if val > 1:
                inputField.setText("1")
            elif val < 0:
                inputField.setText("0")
        
    def check_field(self, inputField):
        """Check that a field is populated."""
        if inputField.toPlainText() == '':
            PopupWindow("All input fields must be filled.")
            return False
        return True
    
    def save_parameters(self, Dialog):
        """Save desired parameters to the config.json file."""
        if not (self.check_field(self.aInput) and self.check_field(self.bInput) 
        and self.check_field(self.nInput) and self.check_field(self.pInput)):
            return
        self.param = { 
        'a': float(self.aInput.toPlainText()), 
        'b': float(self.bInput.toPlainText()), 
        'distribution': str(self.distDropDown.currentText()), 
        'n': int(self.nInput.toPlainText()),
        'advancedMode': self.advancedCheckBox.isChecked(),
        'percentile': float(self.pInput.toPlainText())
        }
        self.mainProg.change_parameters(self.param)
        import json #convert to json
        try:
            with open("sim_config.json", 'w', newline='') as file:
                json.dump(self.param, file)
        except Exception as e:
            PopupWindow(f"ERROR Saving sim_config.json: {e}")
            print("ERROR Saving sim_config.json:", e)
        #TODO: should we compute all times again - call to main?
            #also update label on main
        Dialog.close()
        
    def retranslate_ui(self, Dialog):
        """Set all user-visible strings."""
        _translate = QtCore.QCoreApplication.translate
        Dialog.setWindowTitle(_translate("Dialog", "Edit Sim Parameters"))
        self.aLabel.setText(_translate("Dialog", "a = m / "))
        self.aInput.setText(_translate("Dialog", str(self.param['a'])))
        self.bLabel.setText(_translate("Dialog", "b = m * "))
        self.bInput.setText(_translate("Dialog", str(self.param['b'])))
        self.nLabel.setText(_translate("Dialog", "n = "))
        self.nInput.setText(_translate("Dialog", str(self.param['n'])))
        self.pLabel.setText(_translate("Dialog", "percentile = "))
        self.pInput.setText(_translate("Dialog", str(self.param['percentile'])))
        self.distLabel.setText(_translate("Dialog", "Distribution:"))
        self.distDropDown.setCurrentText(str(self.param['distribution']))
        self.advancedCheckBox.setText(_translate("Dialog", "Advanced Mode"))
        self.advancedCheckBox.setChecked(self.param['advancedMode'])
        self.saveButton.setText(_translate("Dialog", "Save"))
        self.cancelButton.setText(_translate("Dialog", "Close"))
    