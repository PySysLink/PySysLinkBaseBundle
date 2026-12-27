"""Expected results that do not use PySysLink."""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm


def solve(function, initial_state, times, breaks=(), events=(), change=None):
    """
    Solution of an ODE at the given times, with a tolerance much smaller than the ones of the models.

    The solver starts again at each one of the breaks, the times when the function is not continuous, and at the events,
    after calling to change(event number), that can modify the parameters of the function.
    Returns the states, with a row for each time, and the times of the events.
    """
    times = np.asarray(times, dtype=float)
    states = np.empty((len(times), len(initial_state)))
    state, start = np.array(initial_state, dtype=float), times[0]
    event_times = []
    for event in events:
        event.terminal = True
    ends = [*(time for time in sorted(breaks) if times[0] < time < times[-1]), times[-1]]
    while start < times[-1]:
        end = next(time for time in ends if time > start)
        before_end = np.nextafter(end, start)
        solution = solve_ivp(lambda t, y: function(min(t, before_end), y), (start, end), state,
                             method="DOP853", rtol=1e-12, atol=1e-13, events=list(events) or None, dense_output=True)
        assert solution.success, solution.message
        inside = (times >= start) & (times <= solution.t[-1])
        states[inside] = solution.sol(times[inside]).T.reshape(-1, len(state))
        start, state = solution.t[-1], solution.y[:, -1]
        if solution.status == 1:
            event_times.append(start)
            change(next(i for i, found in enumerate(solution.t_events) if len(found)))
    return states, event_times


def discretize(a, b, period):
    """The matrices of x[k + 1] = Ad x[k] + Bd u[k], when u is constant between the samples"""
    a, b = np.atleast_2d(a), np.atleast_2d(b)
    states, inputs = b.shape
    matrix = np.zeros((states + inputs, states + inputs))
    matrix[:states, :states], matrix[:states, states:] = a, b
    exponential = expm(matrix * period)
    return exponential[:states, :states], exponential[:states, states:]
