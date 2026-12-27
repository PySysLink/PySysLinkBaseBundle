# The differential Riccati equation P' = A' P + P A - P S P + Q, whose solution goes to the one of the LQR controller
import numpy as np

A = np.array([[0.0, 1.0], [2.0, -0.5]])
B = np.array([[0.0], [1.0]])
Q = np.array([[2.0, 0.0], [0.0, 1.0]])
R = 0.5
S = B @ B.T / R
