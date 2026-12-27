from math import pi, sqrt, tan

sample_time = 0.05

# Butterworth filter of second order, designed with the bilinear transform
cutoff_frequency = 2.0
_k = tan(pi * cutoff_frequency * sample_time)
_a0 = 1 + sqrt(2) * _k + _k**2
numerator = [_k**2 / _a0, 2 * _k**2 / _a0, _k**2 / _a0]
denominator = [1, 2 * (_k**2 - 1) / _a0, (1 - sqrt(2) * _k + _k**2) / _a0]
