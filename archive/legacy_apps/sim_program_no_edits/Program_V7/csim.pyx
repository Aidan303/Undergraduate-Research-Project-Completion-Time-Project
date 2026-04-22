#cython: language_level=3

# Import the necessary Cython modules
import numpy as np
from array import array
cimport cython

cpdef double calc_duration(list durations, list[list] paths):
    cdef double maxTime = 0
    cdef double currentTime
    cdef int i
    for path in paths:
        currentTime = 0
        for i in path:
            currentTime += durations[i - 1]
        if currentTime > maxTime:
            maxTime = currentTime
    return maxTime
    
cpdef double[:] calcSim(int n, int activityCount, list randomDurs, list[list] paths):
    cdef double[:] simDurs = np.zeros((activityCount))
    cdef double[:] times = np.zeros((n))
    cdef int i
    cdef int j
    cdef list dur
    for i in range(n):
        j = 0
        for dur in randomDurs:
            simDurs[j] = dur[i]
            j += 1
        times[i] = calc_duration(list(simDurs), paths)
    return times
    
cpdef double[:] calcSim2(int n, int activityCount, list randomDurs, list[list] paths):
    cdef double[:] simDurs = np.zeros((activityCount))
    cdef double[:] times = np.zeros((n))
    cdef int i
    cdef int j
    for i in range(n):
        j = 0
        for j in range(activityCount):
            simDurs[j] = randomDurs[j][i]
            j += 1
        times[i] = calc_duration2(simDurs, paths)
    return times

cpdef double calc_duration2(double[:] durations, list[list] paths):
    cdef double maxTime = 0
    cdef double currentTime
    cdef int i
    for path in paths:
        currentTime = 0
        for i in path:
            currentTime += durations[i - 1]
        if currentTime > maxTime:
            maxTime = currentTime
    return maxTime
    
###
    
cpdef double[:] calcSim3(int n, int activityCount, list randomDurs, list[list] paths):

    from cython.parallel import prange
        
    cdef double[:] simDurs = np.zeros((activityCount))
    cdef double[:] times = np.zeros((n))
    cdef int i
    cdef int j
    for i in range(n):
        j = 0
        for j in prange(activityCount):
            simDurs[j] = randomDurs[j][i]
            j += 1
        times[i] = calc_duration2(simDurs, paths)
    return times
    
#IDEAS
#turn lists into c arrays
#make entire sim function
#reuse paths
#currently 7022.2 seconds per 900 sims, 7.802/sim