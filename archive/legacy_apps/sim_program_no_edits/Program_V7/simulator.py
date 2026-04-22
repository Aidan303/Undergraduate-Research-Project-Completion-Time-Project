import copy
import os
import csv
import shutil
import atexit
import gc
from math import sqrt, log, exp
import numpy as np
import csim

from popup import PopupWindow
import scipy.stats as scistats

readme = "If you are reading this, the Patterson Simulation program has failed to delete this temporary directory. \nThis directory holds data files created during simulations for efficient memory management and exporting, and is supposed to be deleted after the program terminates. \nIT IS SAFE TO DELETE THIS DIRECTORY."

class Simulator:
    def __init__(self):
        """Register temporary director for cleanup; define output data."""
        atexit.register(self.cleanup_temp_dir)
        self.outputData = [
            "Filepath", "Optimistic", "CPM", 
            "PERT", "PERT SD", "PERT (99%)", 
            "BB/2 Alpha", "BB/2 Beta", "BB/2 Mean", "BB/2 SD", "BB/2 (99%)", 
            "Lognormal Mu", "Lognormal Sigma", "Lognormal Mean", "Lognormal SD", "Lognormal (99%)", 
            "Pessimistic", "Number of Paths", "Average Nodes/Path", 
            "Sim Min", "Sim Mean", "Sim SD", "Sim Mode", "Sim Median", "Sim Skewness", "Sim 99%", "Sim Max", "Sim Time (Seconds)", 
            "a = ml / ", "b = ml * ", "Activity Distribution", "Number of Simulations", "Percentile"
            ]

    def create_temp_file(self, csvdata, fileName, prefix):
        """Create a temporary csv data file."""
        try:
            csvdata = [[str(value) for value in row] for row in csvdata]
            if os.path.exists("temp"):
                with open(f"temp/{prefix}_{fileName}.csv", 'w', newline='') as file:
                    writer = csv.writer(file)
                    writer.writerows(csvdata)
            else:
                os.makedirs("temp")
                #TODO: check that file doesnt exist?
                with open(f"temp/readme.txt", 'w', newline='') as file:
                    file.write(readme)
                with open(f"temp/{prefix}_{fileName}.csv", 'w', newline='') as file:
                    writer = csv.writer(file)
                    writer.writerows(csvdata)
        except Exception as e:
            PopupWindow(f"ERROR Creating {prefix} Temp File for {fileName}: {e}")
            print(f"ERROR Creating {prefix} Temp File for {fileName}: {e}")
            
    def cleanup_temp_dir(self):
        """Remove the temporary directory when the program terminates."""
        try:
            if (os.path.exists("temp")):
                shutil.rmtree("temp")
        except Exception as e:
            PopupWindow(f"ERROR Cleaning Up Temp Directory: {e}")
            print(f"ERROR Cleaning Up Temp Directory: {e}")

    def compute_file(self, filepath, param):
        """Access, process, and compute time estimations of a .rcp file."""
        
        #Access the file and parse the project's network 
        filename = self.get_file_name(filepath)
        fileString = self.open_file(filepath)
        network = self.process_file(fileString, filename)
        
        #Store a tuple of activity durations
        durations = self.get_durations(network)
    
        #Determine all possible paths in the network
        paths = list()
        self.generate_path(network, paths, list(), 1)

        #Xalculate cpm, optimistic, pessimistic
        cpm = self.calc_duration(durations, paths)
        a = self.calc_optimist(durations, paths, param)
        m = cpm
        b = self.calc_pessimist(durations, paths, param)
        
        #Calculate BB/2 alpha, beta, mean, SD, 99th percentile
        mean = (a + 4 * m + b) / 6
        sd = ((b - a) / 6) / 2
        bigBetaResults = self.calc_big_beta_2(a, m, b, mean, sd)
        lognormResults = self.calc_lognormal(a, cpm, b)

        #calculate total path count and average nodes/path
        numPaths = len(paths)
        sumNodes = 0
        for path in paths:
            sumNodes += len(path)
       
        #create and save a list of every completion time
        completionTimes = [ #TODO IMMEDIATELY: add alpha, beta, mu, sigma, percentile
            self.outputData,
            [filename, a, cpm, 
            m, self.stdev_PERT(durations, paths, param), self.calc_PERT99(mean, sd), 
            bigBetaResults[0], bigBetaResults[1], mean, sd, bigBetaResults[2], 
            lognormResults[0], lognormResults[1], lognormResults[2], lognormResults[3], lognormResults[4],
            b, numPaths, sumNodes/numPaths, 
            -1, -1, -1, -1, -1, -1, -1, -1, -1, 
            param['a'], param['b'], -1, -1, param['percentile']]
        ]
        
        #round the results
        completionTimes[1][1:] = [round(i, 3) for i in completionTimes[1][1:]]
        
        #save the results to all_times.csv
        self.save_all_times(completionTimes)
        
        #clear memory cache
        del filename, fileString, network, durations, paths, cpm, a, m, b, mean, sd, lognormResults, completionTimes
        gc.collect()
        
    def save_all_times(self, completionTimes):
        """Save the estimated completion times to the all_times.csv file."""
        #process: program loads networks and creates file with all completion times
            #program overwrites appends times file with new row of data each time
        #during simulation: program overwrites times file with completed columns for each sim
        #check for file
        if os.path.isfile("temp/all_times.csv"):
            with open("temp/all_times.csv", 'a', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(completionTimes[1])
        else:
            self.create_temp_file(completionTimes, "times", "all")

    def get_file_name(self, filepath):
        """Returns the name of a file and the directory it resides within."""
        if filepath.rfind("/") != -1:
            s = filepath[0:filepath.rfind("/")].rfind("/")
            if s != -1:
                s += 1
                s = filepath[s:-4].replace('/', '_')
                return s
        if filepath.rfind(".rcp") != -1:
            return filepath[:-4]
        else:
            return filepath

    def get_durations(self, network):
        """Return a tuple of activity durations from the network."""
        durations = []
        for node in network:
            durations.append(node[0])
        return tuple(durations)

    def change_durations(self, durations, formula): #TODO: delete?
        """Return the durations list after applying a specified calculation to each activity."""
        durCopy = copy.deepcopy(durations)
        for i in range(durCopy): 
            durCopy[i] = formula(durations[i])
        return durCopy

    def open_file(self, filepath):
        """Attempt to open the file and return file contents as a string."""
        try:
            with open(filepath, "r") as fileString:
                return fileString.read()
            pass
        except Exception as e:
            PopupWindow(f"ERROR opening file {filepath}: {e}")
            print(f"ERROR opening file {filepath}: {e}")

    def process_file(self, fileString, filename):
        """Returns a list of lists for representing line in the file. Removes resources."""
        fileString = [line for line in fileString.splitlines() if line != '']
    
        if not self.is_patterson(fileString):
            print(f"ERROR: File {filename} is not in the patterson format!")
            sys.exit()

        processedNetwork = []

        for i in range(2, len(fileString)):

            line = fileString[i].split()
            processedLine = []

            for j in range(0, len(line)):
                if j not in range(1,5):
                    processedLine.append(int(line[j]))

            successors = list(processedLine[2:len(processedLine)])
            processedLine = processedLine[0:2]
            processedLine.append(successors)

            processedNetwork.append(processedLine)

        return processedNetwork

    def generate_path(self, network, paths, currentPath, currentNode): 
        """Create the list of all possible network paths based on successors."""
        while network[currentNode - 1][1] > 0:
            currentPath.append(currentNode)
            if network[currentNode - 1][1] > 1:
                savedNode = currentNode
                for i in range(0, network[currentNode - 1][1]):
                    currentNode = savedNode #used to go back to branch node
                    currentNode = network[currentNode - 1][2][i]
                    self.generate_path(network, paths, copy.deepcopy(currentPath), currentNode)
            else:
                currentNode = network[currentNode - 1][2][0]
        currentPath.append(currentNode)
        if currentPath not in paths: #prevent storing duplicates
            paths.append(copy.deepcopy(currentPath))
        currentPath.clear()
    
    def calc_duration(self, durations, paths):
        """Return the maximum completion time of all paths. The csim function is much faster."""
        maxTime = 0
        for path in paths:
            currentTime = 0
            for i in path:
                currentTime += durations[i - 1]
            if currentTime > maxTime:
                maxTime = currentTime
        return maxTime
    
    def get_cp(self, durations, paths):
        """Return a list of the critical path of the network."""
        times = []
        for path in paths:
            currentTime = 0
            for i in path:
                currentTime += durations[i - 1]
            times.append(currentTime)
        return paths[times.index(max(times))]
    
    def calc_PERT(self, durations, paths, param):
        """Return the PERT estimated completion time."""
        pert = list(copy.deepcopy(durations))
        for i in range(len(pert)):
            m = pert[i]
            a = m / param['a']
            b = m * param['b']
            pert[i] = (a + 4 * m + b) / 6
        return self.calc_duration(pert, paths)
    
    def stdev_PERT(self, durations, paths, param):
        """Return the standard deviation for the PERT completion time."""
        variances = 0
        for i in self.get_cp(durations, paths):
            a = durations[i - 1] / param['a']
            b = durations[i - 1] * param['b']
            variances += pow((b - a) / 6, 2)
        return round(sqrt(variances), 2)
    
    def calc_optimist(self, durations, paths, param):
        """Return the fastest possible completion time."""
        opt = list(copy.deepcopy(durations))
        for i in range(len(opt)):
            opt[i] /= param['a']
        return self.calc_duration(opt, paths)
    
    def calc_pessimist(self, durations, paths, param):
        """Return the longest possible completion time."""
        pess = list(copy.deepcopy(durations))
        for i in range(len(pess)):
            pess[i] *= param['b']
        return self.calc_duration(pess, paths)   
        
    def calc_PERT99(self, mean, sd):
        """Computes the 99th Percentile of the PERT method."""
        return round(scistats.norm.ppf(0.99, loc=mean, scale=(sd)), 2)
        
    def calc_big_beta_2(self, a, m, b, mean, sd):
        """Compute the 99th percentile of the Big Beta over 2 method."""
        alpha = ((mean - a) / (b - a)) * ((((mean - a) * (b - mean)) / pow(sd, 2)) - 1)
        beta = ((b - mean) / (b - a)) * ((((mean - a) * (b - mean)) / pow(sd, 2)) - 1)
        return [alpha, beta, round(scistats.beta.ppf(0.99, alpha, beta, loc=a, scale=(b - a)), 2)]
    
    def calc_lognormal(self, a, m, b, percentile = 0.99):
        """Computes the log normal mean, sd, and 99th percentile."""
        zc = scistats.norm.ppf(percentile)
        sigma = (-zc + sqrt(pow(zc, 2) + 4 * (log(b - a) - log(m - a))))/2
        mu = log(b - a) - zc * sigma
        sigmaSquared = pow(sigma, 2)
        mean = exp(mu + sigmaSquared/2) + a
        sd = sqrt((exp(sigmaSquared) - 1) * (exp(2 * mu + sigmaSquared)))
        dist = scistats.lognorm(s=sigma, loc=0, scale=np.exp(mu, dtype=np.longdouble))
        return [mu, sigma, mean, sd, dist.ppf(percentile - 0.0001)] #0.0001 prevents floating point round-off error
        
    def run_simulation(self, filepath, param, fileNum):
        """Runs the simulation n times given the specified durations and distributions."""        
        filename = self.get_file_name(filepath)
        fileString = self.open_file(filepath)
        network = self.process_file(fileString, filename)

        durations = self.get_durations(network)
    
        paths = list()
        self.generate_path(network, paths, list(), 1)
        
        #create len(nodes) x param['n'] 2d array of random durations for every node
        randomDurs = []
        import time
        for m in durations:
            if m == 0:
                randomDurs.append([0] * param['n'])
                continue
            a = m / param['a']
            b = m * param['b']
            try:
            #NOTE: The program hangs in this block if a variable is undefined
                if param['distribution'] == "triangular":
                    #distribution = scistats.triang(c=(m-a)/(b-a), loc=a, scale=(b-a)
                    randomDurs.append(list(np.random.triangular(a, m, b, param['n'])))
                elif param['distribution'] == "beta":
                    mean = (a + 4 * m + b) / 6
                    sd = ((b - a) / 6)
                    alpha = ((mean - a) / (b - a)) * ((((mean - a) * (b - mean)) / pow(sd, 2)) - 1)
                    beta = ((b - mean) / (b - a)) * ((((mean - a) * (b - mean)) / pow(sd, 2)) - 1)
                    distribution = scistats.beta(alpha, beta, loc=a, scale=(b - a))
                    randomDurs.append(list(distribution.rvs(size=param['n'])))
                elif param['distribution'] == "lognormal":
                    percentile = 0.99 #TODO: make option
                    zc = scistats.norm.ppf(percentile) #find the z score of 99th percentile
                    sigma = (-zc + sqrt(pow(zc, 2) + 4 * (log(b - a) - log(m - a))))/2 #apply Dr. Huggins' formulas to estimate sigma
                    mu = log(b - a) - zc * sigma #apply Dr. Huggins' formulas to estimate mu
                    distribution = scistats.lognorm(s=sigma, loc=a, scale=np.exp(mu, dtype=np.longdouble)) #create the distribution
                    randomDurs.append(list(distribution.rvs(size=param['n']))) #generate n random numbers using the distribution
                #elif param.distribution == "uniform":
                    
                else:
                    PopupWindow(f"Distribution not found!")
                #randomDurs.append(list(distribution.rvs(size=param.n)))
            except Exception as e:
                PopupWindow(f"SIMULATION ERROR. DURATIONS: {a} {m} {b}. {e}")
                print(f"SIMULATION ERROR. DURATIONS: {a} {m} {b}. {e}")
                return
  
        #calculate the completion time for every simulation
        t1 = time.perf_counter()        
        times = csim.calcSim2(param['n'], len(randomDurs), randomDurs, paths)
        
        #save the simulated results
        if param['advancedMode']:
            self.create_temp_file(self.format_sim_to_csv(times), filename, "sim")
        simTimes = [min(times), np.mean(times), np.std(times, ddof=0), scistats.mode(times).mode, np.median(times), scistats.skew(times), np.percentile(times, 99), max(times), time.perf_counter() - t1, param['a'], param['b'], param['distribution'], param['n']]
        for i, v in enumerate(simTimes):
            if type(v) is not str:
                simTimes[i] = round(v, 3)
        self.save_sim_times(simTimes, fileNum)
        
        print(f"{filename} sim time:", time.perf_counter() - t1)  
        
        #Clear memory for next file
        del filename, fileString, network, durations, paths, randomDurs, times
        gc.collect()
        
    def save_sim_times(self, simTimes, i):
        """Open the all_times file and append sim data to existing rows."""
        try:
            with open("temp/all_times.csv", 'r') as file:
                reader = csv.reader(file)
                lines = list(reader)
            for j in range(len(simTimes)):
                lines[i + 1][self.outputData.index("Sim Mean") - 1 + j] = simTimes[j]
            with open("temp/all_times.csv", 'w', newline = '') as file:
                writer = csv.writer(file)
                writer.writerows(lines)
        except Exception as e:
            PopupWindow(f"ERROR Saving Sim Data: {e}")
            print("ERROR Saving Sim Data:", e)

    def format_sim_to_csv(self, data):
        """Format individual simulation files for CSV export."""
        lines = [['n', "Completion Time"]]
        for i in range(len(data)):
            lines.append([i + 1, data[i]])
        return lines
    
    def is_patterson(self, fileString):
        """Verifies that the input file is in the patterson format."""
        #first line must be 2 digits
        line1 = fileString[0].split()
        if len(line1) != 2:
            print("Line 1 is not of length 2.")
            PopupWindow("ERROR Reading .rcp file: Line 1 is not of length 2.")
            return False
        #the number of activity lines must equal line1[0] (usually 32)
        if int(line1[0]) != len(range(2, len(fileString))):
            print("Inconsistent number of activities.")
            PopupWindow("ERROR Reading .rcp file: Inconsistent number of activities.")
            return False
        #second line must be line1[1] digits (usually 4)
        if len(fileString[1].split()) != int(line1[1]):
            print("Inconsistent number of renewable resources.")
            PopupWindow("ERROR Reading .rcp file: Inconsistent number of renewable resources.")
            return False
        #subsequent lines must be n + 6 digits, where n = currentline[5]
        for i in range(2, len(fileString)):
            line = fileString[i].split()
            if len(line) != int(line[5]) + 6:
                print(f"Inconsistent Number of Successors for Line {i}")
                PopupWindow(f"ERROR Reading .rcp file: Inconsistent Number of Successors for Line {i}")
                return False
        return True

#BIG TODO LIST:
#validate patterson format DONE
#determine input variables DONE
#ensure network values are ints 
#remove duplicates from path lists DONE
#optimize calc_duration
#output errors to gui DONE
#help tab 
#threading simulation CANT
#select all (export) DONE
#benchmarking 
#progress bar DONE
#time simulation DONE
#export try catch DONE
#ui scaling?
#make advanced option (make all files), and normal (make only 1 main data file) DONE
#test file to ensure algorithm accuracy
#add option for lognormal percentile
#import option
    #imports the all_times file
    #opens a new window with 3 options:
    #1) Create a graph based on data
    #2) Resimulate file - Requires original .rcp file 
    #3) Recalculate estimated times - Requires original .rcp file 
    #is this necessary? why not just merge new and old data in separates data sets?

#threading: good for I/O
#Processes: good for computation
