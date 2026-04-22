from PyQt5 import QtCore, QtGui, QtWidgets, Qt
from popup import PopupWindow
from PyQt5.QtWidgets import QFileDialog

class MergeWindow(object):
    #purpose: to merge two all_times.csv datasets, adding rows of new data and filling/overwriting rows of old data.
    def __init__(self, sim, mainObject):
        self.overwrite_existing = False
        self.other_data = list()
        self.sim = sim
        self.main = mainObject
        
        Dialog = QtWidgets.QDialog()
        ui = self
        ui.setup_ui(Dialog)
        Dialog.show()
        Dialog.exec_()

    def setup_ui(self, Dialog):
        """Create UI Geometry; Connect Buttons."""
        Dialog.setObjectName("Dialog")
        Dialog.resize(380, 220)
        
        self.textLabel = QtWidgets.QLabel(Dialog)
        self.textLabel.setGeometry(QtCore.QRect(20, 10, 200, 20))
        self.textLabel.setObjectName("textLabel")

        self.browseButton = QtWidgets.QPushButton(Dialog)
        self.browseButton.setGeometry(QtCore.QRect(20, 35, 100, 40))
        self.browseButton.setObjectName("browseButton")
        self.fileLabel = QtWidgets.QLabel(Dialog)
        self.fileLabel.setGeometry(QtCore.QRect(150, 45, 300, 20))
        self.fileLabel.setObjectName("fileLabel")
        
        self.radioButtonLabel = QtWidgets.QLabel(Dialog)
        self.radioButtonLabel.setGeometry(QtCore.QRect(20, 80, 350, 50))
        self.radioButtonLabel.setObjectName("radioLabel")
        
        self.radioButton_existing = QtWidgets.QRadioButton(Dialog)
        self.radioButton_existing.setGeometry(QtCore.QRect(20, 110, 200, 40))
        self.radioButton_imported = QtWidgets.QRadioButton(Dialog)
        self.radioButton_imported.setGeometry(QtCore.QRect(20, 135, 200, 40))
        self.radioButton_imported.setChecked(True)
        self.radioButton_existing.toggled.connect(self.existing_selected)
        self.radioButton_imported.toggled.connect(self.imported_selected)
        
        self.closeButton = QtWidgets.QPushButton(Dialog)
        self.closeButton.setGeometry(QtCore.QRect(30, 175, 100, 40))
        self.closeButton.setObjectName("closeButton")
        self.mergeButton = QtWidgets.QPushButton(Dialog)
        self.mergeButton.setGeometry(QtCore.QRect(250, 175, 100, 40))
        self.mergeButton.setObjectName("mergeButton")

        self.retranslate_ui(Dialog)
        QtCore.QMetaObject.connectSlotsByName(Dialog)
        
        self.closeButton.clicked.connect(Dialog.close)
        self.mergeButton.clicked.connect(self.merge)
        self.browseButton.clicked.connect(self.browse)
        
    def merge(self):
        """Perform the merge operation, overwrite all_times.csv, and load the merged data into the program."""
        if len(self.other_data) <= 1:
            PopupWindow("Select a file to merge.")
            return
        import csv
        try:
            with open(f"temp/all_times.csv", 'r') as timesFile:
                reader = csv.reader(timesFile)
                lines = list(reader)
                other_filenames = [x[0] for x in self.other_data[1:]]
                for i, line in enumerate(lines):
                    if i == 0:
                        continue
                    if line[0] in other_filenames:    #if a line should be overwritten...
                        if not self.overwrite_existing:  #overwrite imported data
                            self.other_data[other_filenames.index(line[0])] = lines[i]
                            print(f"Overwritten: {line[0]}")
                    else:
                        self.other_data.append(line)
            with open(f"temp/all_times.csv", 'w', newline = '') as timesFile:
                timesFile.truncate()
                writer = csv.writer(timesFile)
                writer.writerows(self.other_data)
                filenames = [x[0] for x in self.other_data[1:]]
                self.main.files = filenames
                self.other_data = []
            self.main.change_file()
            PopupWindow("Data Merged Successfully")
                
        except Exception as e:
            PopupWindow(f"ERROR Merging Files: {e}")
            
    def browse(self, Dialog):
        """Open the file explorer to select an all_times.csv file."""
        import os
        import csv
        filename = QFileDialog.getOpenFileName(caption='Select file to merge...', directory=os.getcwd(), 
                filter='Comma Separated Values (*.csv)')[0]
        if len(filename) == 0:
            print("No files loaded.")
            return
        try:
            with open(filename, 'r') as file:
                if not file:
                    return
                reader = csv.reader(file)
                lines = list(reader)
                if len(lines) <= 1:
                    PopupWindow("Loaded file has no data!")
                    return
                if len(lines[0]) != len(self.sim.outputData):
                    PopupWindow("Loaded file is not in the proper format!")
                    return
                for i, col in enumerate(self.sim.outputData):
                    if lines[0][i] != col:
                        PopupWindow("Loaded file is not in the proper format!")
                        return
                self.other_data = lines
                self.fileLabel.setText(self.sim.get_file_name(filename))
        except Exception as e:
            PopupWindow(f"ERROR opening file to merge: {e}")
        
    def existing_selected(self):
        """Set the merge operation to overwrite rows already in all_times.csv"""
        self.overwrite_existing = True
        
    def imported_selected(self):
        """Set the merge operation to overwrite rows from the imported file"""
        self.overwrite_existing = False
        
    def retranslate_ui(self, Dialog):
        """Set all user-visible strings."""
        _translate = QtCore.QCoreApplication.translate
        Dialog.setWindowTitle(_translate("Dialog", "Merge Data"))
        self.textLabel.setText(_translate("Dialog", "Import data to merge."))
        self.closeButton.setText(_translate("Dialog", "Close"))
        self.mergeButton.setText(_translate("Dialog", "Merge"))
        self.fileLabel.setText(_translate("Dialog", "(No file Loaded)"))
        self.browseButton.setText(_translate("Dialog", "Browse..."))
        self.radioButton_existing.setText(_translate("Dialog", "Existing Data"))
        self.radioButton_imported.setText(_translate("Dialog", "Imported Data"))
        self.radioButtonLabel.setText(_translate("Dialog", "Overwrite rows with matching filenames in..."))