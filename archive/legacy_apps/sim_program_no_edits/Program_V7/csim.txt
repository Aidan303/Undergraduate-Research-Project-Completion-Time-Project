#cython: language_level=3

cpdef calcDuration(list durations, list[list] paths):
    cdef int i, j
    cdef double maxTime = 0.0
    cdef double currentTime

    for path in paths:
        currentTime = 0.0
        for i in path:
            currentTime += durations[i - 1]
        if currentTime > maxTime:
            maxTime = currentTime
    return maxTime
    

    