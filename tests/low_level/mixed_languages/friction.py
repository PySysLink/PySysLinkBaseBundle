class Friction:
    def __init__(self, parameters):
        self.linear = parameters["linear"]
        self.quadratic = parameters["quadratic"]

    def compute_outputs(self, sample_time, current_time, is_minor_step, speed):
        return -self.linear * speed - self.quadratic * speed * abs(speed)
