# Two tanks in series. A pump with hysteresis fills the first one, and it has a leak from the instant leak_time.
area_1 = 1.0
area_2 = 0.5
valve_1 = 0.6
pump_flow = 1.5
minimum_level = 0.8
maximum_level = 1.2
leak_time = 10.0
leak_flow = 0.2

# The opening of the second valve depends on the level of its tank
valve_2_levels = [0, 0.5, 1]
valve_2_openings = [0.2, 0.5, 0.8]
