from PyQt5 import QtCore, QtGui, QtWidgets, Qt
from popup import PopupWindow

class Ui_Export_Dialog(object):
    
    def __init__(self, files, sim, mainObject): 
        self.mainProg = mainObject
        self.sim = sim
        Dialog = QtWidgets.QDialog()
        ui = self
        ui.setup_ui(Dialog)
        self.populate_file_list(files)
        Dialog.show()
        Dialog.exec_()
    
    def setup_ui(self, Dialog):
        """Create UI Geometry; Connect Buttons."""
        Dialog.setObjectName("Dialog")
        Dialog.resize(370, 250)
        self.selectLabel = QtWidgets.QLabel(Dialog)
        self.selectLabel.setGeometry(QtCore.QRect(0, 0, 370, 20))
        self.selectLabel.setObjectName("selectLabel")
        self.selectLabel.setAlignment(Qt.Qt.AlignCenter)
        self.exportButton = QtWidgets.QPushButton(Dialog)
        self.exportButton.setGeometry(QtCore.QRect(20, 200, 111, 41))
        self.exportButton.setObjectName("exportButton")
        self.exportButton.setEnabled(False)
        self.listWidget = QtWidgets.QListWidget(Dialog)
        self.listWidget.setGeometry(QtCore.QRect(40, 30, 121, 141))
        self.listWidget.setObjectName("fileList")
        self.listWidget.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.graphsCheckBox = QtWidgets.QCheckBox(Dialog)
        self.graphsCheckBox.setGeometry(QtCore.QRect(180, 130, 100, 20))
        self.graphsCheckBox.setObjectName("graphsCheckBox")
        self.timesCheckBox = QtWidgets.QCheckBox(Dialog)
        self.timesCheckBox.setGeometry(QtCore.QRect(180, 50, 160, 20))
        self.timesCheckBox.setObjectName("timesCheckBox")
        self.simCheckBox = QtWidgets.QCheckBox(Dialog)
        self.simCheckBox.setGeometry(QtCore.QRect(180, 90, 105, 20))
        self.simCheckBox.setObjectName("simCheckBox")
        self.closeButton = QtWidgets.QPushButton(Dialog)
        self.closeButton.setGeometry(QtCore.QRect(240, 200, 111, 41))
        self.closeButton.setObjectName("closeButton")
        self.allButton = QtWidgets.QPushButton(Dialog)
        self.allButton.setGeometry(QtCore.QRect(130, 200, 111, 41))
        self.allButton.setObjectName("allButton")

        self.retranslate_ui(Dialog)
        QtCore.QMetaObject.connectSlotsByName(Dialog)
        
        self.exportButton.clicked.connect(self.export_files)
        self.closeButton.clicked.connect(Dialog.close)
        self.listWidget.itemSelectionChanged.connect(self.items_changed)
        self.graphsCheckBox.stateChanged.connect(self.items_changed)
        self.simCheckBox.stateChanged.connect(self.items_changed)
        self.timesCheckBox.stateChanged.connect(self.items_changed)
        self.allButton.clicked.connect(self.select_all)

    def retranslate_ui(self, Dialog):
        """Set all user-visible strings."""
        _translate = QtCore.QCoreApplication.translate
        Dialog.setWindowTitle(_translate("Dialog", "Export Files"))
        self.selectLabel.setText(_translate("Dialog", "Select the files you want to export."))
        self.exportButton.setText(_translate("Dialog", "Export"))
        self.graphsCheckBox.setText(_translate("Dialog", "Graphs"))
        self.timesCheckBox.setText(_translate("Dialog", "Completion Times"))
        self.simCheckBox.setText(_translate("Dialog", "Simulations"))
        self.closeButton.setText(_translate("Dialog", "Close"))
        self.allButton.setText(_translate("Dialog", "Select All"))
        
    def populate_file_list(self, files):
        """Add every estimated file to the export list."""
        for path in files:
            self.listWidget.addItem(self.sim.get_file_name(path))
        
    def items_changed(self):
        """Check that an export can be made after changing file selection."""
        if len([item.text() for item in self.listWidget.selectedItems()]) > 0:
            if self.num_checked() > 0:
                self.exportButton.setEnabled(True)
                return
        self.exportButton.setEnabled(False)
    
    def num_checked(self):
        """Sum the number of selection check boxes checked."""
        return self.timesCheckBox.isChecked() + self.simCheckBox.isChecked() + self.graphsCheckBox.isChecked()
        
    def select_all(self):
        """Select all available files for exporting."""
        self.graphsCheckBox.setChecked(True)
        self.timesCheckBox.setChecked(True)
        self.simCheckBox.setChecked(True)
        for i in range(self.listWidget.count()):
            item = self.listWidget.item(i)
            item.setSelected(True)
    
    def export_files(self, Dialog):
        """Export desired files as either a csv or zip containing multiple files."""
        #TODO: check that files are selected?
        #TODO: show that export is loading
        try:
            import os
            import shutil
            import zipfile
            items = [item.text() for item in self.listWidget.selectedItems()]
            if (len(self.listWidget.selectedItems()) == 1 or self.timesCheckBox.isChecked()) and self.num_checked() == 1 :
            #export 1 file
                if self.timesCheckBox.isChecked():
                    saveLoc = QtWidgets.QFileDialog.getSaveFileName(self.exportButton, 'Select export location.', os.getcwd(), 'Times File (*.csv)')[0]
                    sourceFile = "temp/temp_file.csv"
                    self.edit_times_file(items)
                elif self.simCheckBox.isChecked():
                    if not os.path.exists(f"temp/sim_{items[0]}.csv"):
                        PopupWindow(f"Sim file for {items[0]} not found.")
                        return
                    saveLoc = QtWidgets.QFileDialog.getSaveFileName(self.exportButton, 'Select export location.', os.getcwd(), 'Sim File (*.csv)')[0]
                    sourceFile = f"temp/sim_{items[0]}.csv"
                elif self.graphsCheckBox.isChecked():
                    
                    saveLoc = QtWidgets.QFileDialog.getSaveFileName(self.exportButton, 'Select export location.', os.getcwd(), 'Image (*.png)')[0]
                    sourceFile = f"temp/graph_{items[0]}.png"
                if not saveLoc:
                    return
                shutil.copy2(sourceFile, saveLoc)
            else:
            #export multiple files in a zip
                saveLoc = QtWidgets.QFileDialog.getSaveFileName(self.exportButton, 'Select export location.', os.getcwd(), 'Zip Files (*.zip)')[0]
                if not saveLoc:
                    return
                with zipfile.ZipFile(saveLoc, 'w', zipfile.ZIP_DEFLATED) as z:
                    if self.timesCheckBox.isChecked():
                        self.edit_times_file(items)
                        z.write("temp/temp_file.csv", arcname="all_times.csv")
                    for item in items:
                        if self.simCheckBox.isChecked():
                            if os.path.exists(f"temp/sim_{item}.csv"):
                                z.write(f"temp/sim_{item}.csv", arcname=f"sim_{item}.csv")
                            else:
                                PopupWindow(f"Sim file for {item} not found. Did you run the simulation?")
                                return
                        if self.graphsCheckBox.isChecked():
                            if not os.path.exists(f"temp/graph_{item}.png"):    
                                if os.path.exists(f"temp/sim_{item}.csv"):
                                    self.mainProg.make_advanced_graph(item)
                                else:
                                    self.mainProg.make_simple_graph(item)
                            z.write(f"temp/graph_{item}.png", arcname=f"graph_{item}.png")
            if os.path.isfile("temp/temp_file.csv"):
                os.remove("temp/temp_file.csv")
            PopupWindow("File exported successfully.")  #TODO: fix graph exports
        except Exception as e:
            PopupWindow(f"ERROR exporting files: {e}")
            print(f"ERROR exporting files: {e} (Line {e.__traceback__.tb_lineno})")

    def edit_times_file(self, items):
        """Make the all_times.csv file store only selected rows."""
        import csv #copy all_times file data to list
        import shutil
        lines = []
        shutil.copyfile("temp/all_times.csv", "temp/temp_file.csv")
        with open("temp/temp_file.csv", 'r') as file:
            reader = csv.reader(file)
            lines = list(reader)
        for i, line in enumerate(lines):
            if i == 0:
                continue
            if line[0] not in items:
                lines.remove(line) #remove rows if line[0] not in items
        with open("temp/temp_file.csv", 'w', newline='') as file:
            file.truncate
            writer = csv.writer(file)
            writer.writerows(lines)