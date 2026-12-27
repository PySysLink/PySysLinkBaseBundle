# Parameters of a DC motor, and its PID controller with a limited voltage
resistance = 1.0
inductance = 0.05
motor_constant = 0.1
inertia = 0.01
friction = 0.02

reference_speed = 50.0
load_torque = 0.3
maximum_voltage = 12.0

Kp = 0.8
Ki = 2.5
Kd = 0.02
derivative_filter = 50.0
