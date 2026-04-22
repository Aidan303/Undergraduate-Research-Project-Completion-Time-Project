import scipy.stats as scistats
import numpy as np
from math import sqrt, log, exp
#import plotly
import pandas
import matplotlib.pyplot as plt


#Example of a project activity with a time of 8
m = 10.0     #activity time
a = m / 2.0 #optimistic
b = m * 2.0 #pessimistic
n = 1000000 #number of simulations

#Code to determine the lognormal distribution:
# samples = [a, m, m, m, b, b]

# mu = sum(np.ln()

######################################################
percentile = 0.99 
zc = scistats.norm.ppf(percentile) #find the z score of 99th percentile
sigma = (-zc + sqrt(pow(zc, 2) + 4 * (log(b - a) - log(m - a))))/2 #apply Dr. Huggins' formulas to estimate sigma

mu = log(b - a) - zc * sigma #apply Dr. Huggins' formulas to estimate mu
distribution = scistats.lognorm(s=sigma, loc=a, scale=np.exp(mu, dtype=np.longdouble)) #create the distribution
results = list(distribution.rvs(size=n)) #generate n random numbers using the distribution
#results = [i + a for i in results]
######################################################

print("Mean:", np.mean(results))
data = pandas.DataFrame(results)
data.plot.hist(bins=1000)
plt.ylabel('Frequency')
plt.xlabel('Completion Time')
plt.title(f'Title')
plt.show()
plt.clf()

#Track the results less than the optimistic or 0
lessThanOpt = []
lessThanZero = []

for value in results:
    if value < a:
        lessThanOpt.append(value)
    if value < 0:
        lessThanZero.append(value)
        
print("# Less Than Optimistic: ", len(lessThanOpt))
print("# Less Than 0: ", len(lessThanZero))