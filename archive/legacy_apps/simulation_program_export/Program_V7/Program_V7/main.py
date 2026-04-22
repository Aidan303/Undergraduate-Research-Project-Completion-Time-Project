import csv
import os
from simulator import Simulator
from parameters import SimParameters, ParameterEditor
from merge import MergeWindow
from popup import PopupWindow, ProgressBar
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import QFileDialog, QTableWidgetItem
from statistics import stdev, mean
from exporter import Ui_Export_Dialog
import pandas
import numpy as np
import matplotlib.pyplot as plt
import scipy.stats as scistats

class Ui_MainWindow(object):

    def setup_ui(self, MainWindow):
        """Create UI Geometry; Connect Buttons."""
        self.sim = Simulator()
        
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(850, 550)
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")

        self.frame = QtWidgets.QFrame(self.centralwidget)
        self.frame.setGeometry(QtCore.QRect(30, 20, 381, 281))
        self.frame.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.graphImg = QtWidgets.QLabel(self.frame)
        self.graphImg.setGeometry(QtCore.QRect(0, 0, 381, 281))
        self.graphImg.setFrameShape(QtWidgets.QFrame.Box)
        self.graphImg.setAlignment(QtCore.Qt.AlignCenter)
        self.graphImg.setObjectName("graphImg")
        self.graphImg.setScaledContents(True)
        self.simulateButton = QtWidgets.QPushButton(self.centralwidget)
        self.simulateButton.setGeometry(QtCore.QRect(550, 190, 121, 41))
        self.simulateButton.setAutoFillBackground(False)
        self.simulateButton.setCheckable(False)
        self.simulateButton.setObjectName("simulateButton")
        self.line = QtWidgets.QFrame(self.centralwidget)
        self.line.setGeometry(QtCore.QRect(410, 230, 391, 21))
        self.line.setLineWidth(2)
        self.line.setFrameShape(QtWidgets.QFrame.HLine)
        self.line.setFrameShadow(QtWidgets.QFrame.Sunken)
        self.line.setObjectName("line")
        self.browseButton = QtWidgets.QPushButton(self.centralwidget)
        self.browseButton.setGeometry(QtCore.QRect(450, 20, 131, 41))
        self.browseButton.setObjectName("browseButton")
        self.parametersButton = QtWidgets.QPushButton(self.centralwidget)
        self.parametersButton.setGeometry(QtCore.QRect(450, 110, 131, 41))
        self.parametersButton.setObjectName("parametersButton")
        self.parametersLabel = QtWidgets.QLabel(self.centralwidget)
        self.parametersLabel.setGeometry(QtCore.QRect(590, 50, 200, 150))
        self.parametersLabel.setWordWrap(True)
        self.parametersLabel.setObjectName("parametersLabel")
        self.browseLabel = QtWidgets.QLabel(self.centralwidget)
        self.browseLabel.setGeometry(QtCore.QRect(590, 30, 200, 20))
        self.browseLabel.setObjectName("browseLabel")
        self.timesHeader = QtWidgets.QLabel(self.centralwidget)
        self.timesHeader.setGeometry(QtCore.QRect(420, 250, 400, 50))
        font = QtGui.QFont()
        font.setPointSize(14)
        self.timesHeader.setFont(font)
        self.timesHeader.setAlignment(QtCore.Qt.AlignCenter)
        self.timesHeader.setObjectName("timesHeader")
        self.spinBox = QtWidgets.QSpinBox(self.centralwidget)
        self.spinBox.setGeometry(QtCore.QRect(30, 320, 48, 24))
        self.spinBox.setObjectName("spinBox")
        self.spinBox.setRange(1, 999)
        self.fileLabel = QtWidgets.QLabel(self.centralwidget)
        self.fileLabel.setGeometry(QtCore.QRect(30, 300, 111, 21))
        self.fileLabel.setObjectName("fileLabel")
        self.exportButton = QtWidgets.QPushButton(self.centralwidget)
        self.exportButton.setGeometry(QtCore.QRect(50, 410, 131, 41))
        self.exportButton.setObjectName("exportButton")
        self.graphLabel = QtWidgets.QLabel(self.centralwidget)
        self.graphLabel.setGeometry(QtCore.QRect(70, 0, 300, 21))
        self.graphLabel.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.graphLabel.setAlignment(QtCore.Qt.AlignCenter)
        self.graphLabel.setObjectName("graphLabel")
        self.meanLabel = QtWidgets.QLabel(self.centralwidget)
        self.meanLabel.setGeometry(QtCore.QRect(200, 300, 200, 21))
        self.meanLabel.setObjectName("meanLabel")
        self.sdLabel = QtWidgets.QLabel(self.centralwidget)
        self.sdLabel.setGeometry(QtCore.QRect(320, 300, 200, 21))
        self.sdLabel.setObjectName("sdLabel")
        self.timesTable = QtWidgets.QTableWidget(self.centralwidget)
        self.timesTable.setEnabled(True)
        self.timesTable.setGeometry(QtCore.QRect(425, 300, 400, 220))
        self.timesTable.setAutoScrollMargin(16)
        self.timesTable.setShowGrid(True)
        self.timesTable.setGridStyle(QtCore.Qt.SolidLine)
        self.timesTable.setWordWrap(True)
        self.timesTable.setCornerButtonEnabled(True)
        self.timesTable.setObjectName("timesTable")
        self.timesTable.setColumnCount(1)
        self.timesTable.setRowCount(len(self.sim.outputData))
        for i in range(len(self.sim.outputData)):
            item = QtWidgets.QTableWidgetItem()
            self.timesTable.setVerticalHeaderItem(i, item)
        item = QtWidgets.QTableWidgetItem()
        self.timesTable.setHorizontalHeaderItem(0, item)
        self.mergeButton = QtWidgets.QPushButton(self.centralwidget)
        self.mergeButton.setGeometry(QtCore.QRect(250, 410, 131, 41))
        self.mergeButton.setObjectName("mergeButton")
        MainWindow.setCentralWidget(self.centralwidget)
        self.statusbar = QtWidgets.QStatusBar(MainWindow)
        self.statusbar.setObjectName("statusbar")
        MainWindow.setStatusBar(self.statusbar)

        QtCore.QMetaObject.connectSlotsByName(MainWindow)
        
        self.files = list()
        self.change_parameters(SimParameters().parameters)
        
        self.browseButton.clicked.connect(self.browse_files)
        self.simulateButton.clicked.connect(self.simulate)
        self.mergeButton.clicked.connect(self.open_merge)
        self.spinBox.valueChanged.connect(self.change_file)
        self.exportButton.clicked.connect(self.open_exporter)
        self.parametersButton.clicked.connect(self.open_parameters)
        
        self.retranslate_ui(MainWindow)
        os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
        MainWindow.setFixedSize(MainWindow.size())
        
    def browse_files(self):
        """Open the file browser to select and load .rcp files."""
        files = QFileDialog.getOpenFileNames(self.centralwidget, 'Select .rcp files...', os.getcwd(), 
                'Patterson files (*.rcp)')[0]
        
        if len(files) == 0:
            print("No files loaded.")
            return
        
        self.files = files
        
        if os.path.isfile("temp/all_times.csv"):
            os.remove("temp/all_times.csv")
            
        workerThread = BrowseWorker(files, self.sim, self.param)
        prog = ProgressBar("Loading Files...", workerThread)
        
        self.spinBox.setValue(1)
        self.load_file_data(self.sim.get_file_name(self.files[self.spinBox.value() - 1]))
        
        if len(self.files) > 1:
            fileLabel = "files"
        else:
            fileLabel = "file"
        self.browseLabel.setText(f"{len(self.files)} {fileLabel} loaded.")

    def open_merge(self):
        """Opens the merge window."""
        if len(self.files) > 0: 
            MergeWindow(self.sim, self)
        else:
            PopupWindow("A file must be loaded before you can merge.")
    
    def open_exporter(self):
        """Open the exporter window."""
        if self.param['advancedMode']:
            Ui_Export_Dialog(self.files, self.sim, self)
        else:
            try:
                import shutil
                dest = QtWidgets.QFileDialog.getSaveFileName(self.exportButton, 'Select export location.', os.getcwd(), 'CSV File (*.csv)')[0]
                if dest:
                    shutil.copy2("temp/all_times.csv", dest)
                    PopupWindow("File exported successfully.")
            except Exception as e:
                PopupWindow(f"ERROR during simple export:{e}");
                print("ERROR during simple export:", e) 
            
    def open_parameters(self):
        """Open the edit parameters window."""
        ParameterEditor(self.param, self)
        
    def change_parameters(self, param):
        """Change the parameters loaded into the program."""
        self.param = param
        if param['advancedMode']:
            self.graphImg.setText("No Simulation Loaded")
        else:
            self.graphImg.setText("Graphs only available in Advanced Mode")
        self.parametersLabel.setText(f"a = m / {param['a']}\nb = m * {param['b']}\nn = {param['n']}\nDistribution = {param['distribution']}\nAdvanced Mode = {param['advancedMode']}\nPercentile = {param['percentile']}")
        
    def change_file(self):
        """Change the file displayed in the program when the spinbox is used."""
        if len(self.files) == 0:
            return
        if self.spinBox.value() > len(self.files):
            self.spinBox.setValue(len(self.files))
            return
        self.load_file_data(self.sim.get_file_name(self.files[self.spinBox.value() - 1]))
    
    def show_times(self, filename):
        """Display the estimated and simulated completion times in the table."""
        try:
            #get data from all_times.csv
            completionTimes = []
            with open(f"temp/all_times.csv") as timesFile:
                reader = csv.reader(timesFile)
                for i, row in enumerate(reader):
                    if i == 0:
                        completionTimes.append(row)
                    if i == self.spinBox.value():
                        completionTimes.append(row)
                        break
            
            #populate the completion times table
            for i, v in enumerate(self.sim.outputData):
                self.timesTable.setItem(0, i, QTableWidgetItem(str(completionTimes[1][completionTimes[0].index(v)])))
            
            self.fileLabel.setText(f"File: {filename}")
            self.timesHeader.setText(filename)
        
        except Exception as e:
            PopupWindow(f"ERROR Loading Times File {filename}: {e}")
            print(e.__traceback__.tb_lineno)

    def simulate(self):
        """Run the simulation in a separate thread."""
        import time
        t1 = time.perf_counter()
        if not len(self.files) > 0:
            print("ERROR No file loaded!")
            PopupWindow("You must load a file before simulating.")
            return
        workerThread = SimWorker(self.files, self.sim, self.param)
        prog = ProgressBar("Simulating...", workerThread)
        if self.param['advancedMode']:
            self.make_sim_graph(self.sim.get_file_name(self.files[self.spinBox.value() - 1]))
        self.load_file_data(self.sim.get_file_name(self.files[self.spinBox.value() - 1]))
        PopupWindow(f"Simulation Completed in {round(time.perf_counter() - t1, 2)} seconds.")
        
    def make_sim_graph(self, filename):
        """Generate a histogram using exact simulated completion times, adding estimation graphs."""
        completionTimes = []
        with open(f"temp/all_times.csv") as timesFile:
            reader = csv.reader(timesFile)
            for i, row in enumerate(reader):
                if i == 0:
                    completionTimes.append(row)
                if i == self.spinBox.value():
                    completionTimes.append(row)
                    break
        a = float(completionTimes[1][completionTimes[0].index("Optimistic")])
        b = float(completionTimes[1][completionTimes[0].index("Pessimistic")])
        
        simData = pandas.read_csv(f"temp/sim_{filename}.csv", sep=',', index_col=0, )
        simData = simData['Completion Time']
        self.meanLabel.setText(f"Mean: {str(round(np.mean(simData), 2))}")
        self.sdLabel.setText(f"Std Dev:  {str(round(np.std(simData), 2))}")
        n_bins = 100
        hist, bins, _ = plt.hist(simData, bins=n_bins, color='black', label='Simulation')
        x = np.linspace(0, max(simData) + (b + a), 1000)
        #The scaling factor is calculated as the ratio of the total count of simulated data 
        #to the estimated total area covered by the histogram.
        scaling_factor = len(simData) * (max(simData) - min(simData)) / n_bins
        print("Total count of simulated data:", np.sum(hist * np.diff(bins)))
    
        #To create estimation graphs, generate PDFs and scale the results
        #Create PERT
        mean = float(completionTimes[1][completionTimes[0].index("PERT")])
        sd = float(completionTimes[1][completionTimes[0].index("PERT SD")])
        data = scistats.norm.pdf(x, mean, sd)
        data *= scaling_factor
        plt.plot(x, data, color='red', label='PERT')
        print("Area under the PERT PDF curve:", np.trapz(data, x))
        
        #BB/2
        alpha = float(completionTimes[1][completionTimes[0].index("BB/2 Alpha")])
        beta = float(completionTimes[1][completionTimes[0].index("BB/2 Beta")])
        data = scistats.beta.pdf(x, alpha, beta, loc=a, scale=(b-a))
        #data = scistats.beta.pdf(x, alpha, beta, loc=a)
        data *= scaling_factor
        plt.plot(x, data, color='green', label='Big Beta')
        print("Area under the Beta PDF curve:", np.trapz(data, x))
        
        #Big Lognormal
        mu = float(completionTimes[1][completionTimes[0].index("Lognormal Mu")])
        sigma = float(completionTimes[1][completionTimes[0].index("Lognormal Sigma")])
        data = scistats.lognorm.pdf(x, s=sigma, loc=a, scale=np.exp(mu, dtype=np.longdouble))
        data *= scaling_factor
        plt.plot(x, data, color='blue', label='Lognormal')
        print("Area under the Lognorm PDF curve:", np.trapz(data, x))
        #TODO: make a graph of an activity distribution to make sure it changes for triangular, beta, lognormal

        plt.legend()
        plt.ylabel('Frequency')
        plt.xlabel('Completion Time')
        plt.gca().set_xlim([0, b + a])
        plt.title(f'Simulated Completion Times for {filename} with Estimations')
        plt.savefig(f"temp/graph_{filename}.png")
        plt.clf()
        
    def make_kde_graph(self, filename):
        """Create Kernel Density Estimation Graphs of the 3 Estimation Distributions"""
        completionTimes = []
        with open(f"temp/all_times.csv") as timesFile:
            reader = csv.reader(timesFile)
            for i, row in enumerate(reader):
                if i == 0:
                    completionTimes.append(row)
                if i == self.spinBox.value():
                    completionTimes.append(row)
                    break
    
        #Create PERT
        mean = float(completionTimes[1][completionTimes[0].index("PERT")])
        sd = float(completionTimes[1][completionTimes[0].index("PERT SD")])
        data = pandas.Series(np.random.normal(mean, sd, 10000))
        data.plot.kde(color='red', label = 'PERT')
        
        #BB/2
        a = float(completionTimes[1][completionTimes[0].index("Optimistic")])
        b = float(completionTimes[1][completionTimes[0].index("Pessimistic")])
        alpha = float(completionTimes[1][completionTimes[0].index("BB/2 Alpha")])
        beta = float(completionTimes[1][completionTimes[0].index("BB/2 Beta")])
        data = pandas.Series(scistats.beta.rvs(alpha, beta, size=10000, loc=a, scale=(b-a)))
        bb2_percentile = scistats.beta.ppf(0.99, alpha, beta, loc=a, scale=(b-a))
        print(f"BB/2 99th Percentile: {bb2_percentile}")
        data.plot.kde(color='green', label = 'Big Beta')
        #Big Lognormal
        mu = float(completionTimes[1][completionTimes[0].index("Lognormal Mu")])
        sigma = float(completionTimes[1][completionTimes[0].index("Lognormal Sigma")])
        data = pandas.Series(scistats.lognorm.rvs(s=sigma, loc=a, size=10000, scale=np.exp(mu, dtype=np.longdouble)))
        lognorm_percentile = scistats.lognorm.ppf(0.99, s=sigma, loc=a, scale=np.exp(mu, dtype=np.longdouble))
        print(f"Lognormal 99th Percentile: {lognorm_percentile}")
        data.plot.kde(color='black', label = 'Lognormal')
        
        # data = pandas.Series(np.random.normal(mean, sd, 1000))
        # data.plot.kde(color='blue')
        
        plt.legend
        plt.ylabel('Frequency')
        plt.xlabel('Completion Time')
        plt.gca().set_xlim([0, b + a])
        plt.title(f'Estimated Completion Times for {filename}')
        plt.savefig(f"temp/graph_{filename}.png")
        self.graphImg.setPixmap(QtGui.QPixmap(f"temp/graph_{filename}.png"))
        plt.clf()
        
    def load_file_data(self, filename):
        """Load the completion times data and graph given a filename."""
        self.show_times(filename)
        if self.param['advancedMode']:
            if os.path.exists(f"temp/sim_{filename}.csv"):
                if not os.path.exists(f"temp/graph_{filename}.png"):
                    self.make_sim_graph(filename)
                self.graphImg.setPixmap(QtGui.QPixmap(f"temp/graph_{filename}.png"))
                data = pandas.read_csv(f"temp/sim_{filename}.csv", sep=',', index_col=0, )
                data = data['Completion Time']
                self.meanLabel.setText(f"Mean: {str(round(mean(data), 2))}")
                self.sdLabel.setText(f"Std Dev:  {str(round(stdev(data), 2))}")
            else:
                self.make_kde_graph(filename)

    def retranslate_ui(self, MainWindow):
        """Set all user-visible strings."""
        _translate = QtCore.QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "Patterson Simulator"))
        if self.param['advancedMode']:
            self.graphImg.setText(_translate("MainWindow", "No Simulation Loaded"))
        else:
            self.graphImg.setText(_translate("MainWindow", "Graphs only available in Advanced Mode"))
        self.simulateButton.setText(_translate("MainWindow", "Simulate!"))
        self.browseButton.setText(_translate("MainWindow", "Browse Files..."))
        self.parametersButton.setText(_translate("MainWindow", "Edit Parameters"))
        self.browseLabel.setText(_translate("MainWindow", "Select .rcp files to simulate"))
        self.timesHeader.setText(_translate("MainWindow", "Start a Simulation to Begin"))
        self.fileLabel.setText(_translate("MainWindow", "Current File:"))
        self.exportButton.setText(_translate("MainWindow", "Export..."))
        self.graphLabel.setText(_translate("MainWindow", "Only the current file\'s simulation is shown."))
        self.meanLabel.setText(_translate("MainWindow", "Mean:"))
        self.sdLabel.setText(_translate("MainWindow", "Std Dev:"))
        for i, v in enumerate(self.sim.outputData):
            item = self.timesTable.verticalHeaderItem(i)
            item.setText(_translate("MainWindow", v))
        item = self.timesTable.horizontalHeaderItem(0)
        item.setText(_translate("MainWindow", "Completion Time"))
        self.mergeButton.setText(_translate("MainWindow", "Merge..."))

class BrowseWorker(QtCore.QThread):
    progressUpdate = QtCore.pyqtSignal(int)
    
    def __init__(self, files, sim, param):
        self.files = files
        self.sim = sim
        self.param = param
        super().__init__()
        
    def run(self):
        """Display loading progress for each file being loaded."""
        for i, path in enumerate(self.files):
            self.progressUpdate.emit(int(i/len(self.files)*100))
            self.sim.compute_file(path, self.param)
        self.progressUpdate.emit(100)
        
class SimWorker(QtCore.QThread):
    progressUpdate = QtCore.pyqtSignal(int)
    
    def __init__(self, files, sim, param):
        self.files = files
        self.sim = sim
        self.param = param
        super().__init__()
    
    def run(self):
        """Display loading progress for each file being simulated."""
        for i, path in enumerate(self.files):
            self.progressUpdate.emit(int(i/len(self.files)*100))
            self.sim.run_simulation(path, self.param, i)
        self.progressUpdate.emit(100)

if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    MainWindow = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setup_ui(MainWindow)
    MainWindow.show()
    sys.exit(app.exec_())
