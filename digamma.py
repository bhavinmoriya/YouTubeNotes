import numpy as np
from scipy.integrate import quad
from scipy.special import digamma

# Numerical integration
I, error = quad(
    lambda x: np.exp(-x) * np.log(x),
    0,
    np.inf
)

# Digamma at 1
psi_1 = digamma(1)

print("Numerical integral:", I)
print("Digamma(1):", psi_1)
print("Euler constant:", np.euler_gamma)
print("Integration error estimate:", error)
