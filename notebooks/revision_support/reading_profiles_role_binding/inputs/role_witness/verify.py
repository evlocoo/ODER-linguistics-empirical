"""Reproduce exact probability bounds and synthetic timing comparisons (Python 3.10+)."""
import itertools
import json
import math
from fractions import Fraction as F


def mask(p, equilibrium, multiplier):
    return equilibrium + (p - equilibrium) * multiplier


def accuracy(p):
    return (1 + p) / 2


def matched_models():
    # Four equal intervals; an integer position counts intervals preceding redisplay.
    starting = F(1, 10)
    equilibrium = F(2, 5)
    multiplier = F(2, 5)

    def advance(p):
        return mask(p, equilibrium, multiplier)

    def redisplay(p):
        return F(3, 8) + p / 4

    def terminal(position, stop):
        p = starting
        for slot in range(stop):
            p = redisplay(p) if slot == position else advance(p)
        return p

    base = terminal(None, 4)
    values = [terminal(slot, 4) for slot in range(4)]
    # In a zero-loss slot z is the proportion of initially unresolved trials
    # still unresolved afterward. The all-mask product is U. A redisplay
    # replaces one z by v. Solve the four ratios and the product jointly.
    U = (1 - base) / (1 - starting)
    fourth_power = U * math.prod(1 - p for p in values) / (1 - base) ** 4
    coefficients = [(1 - base) / (1 - p) for p in values]
    assert math.prod(coefficients) * fourth_power == U
    assert fourth_power > 0
    assert all(k >= 1 and k ** 4 * fourth_power < 1 for k in coefficients)
    v = float(fourth_power) ** 0.25
    z = [float(k) * v for k in coefficients]

    def no_loss(position, stop):
        p = float(starting)
        for slot in range(stop):
            unresolved = v if slot == position else z[slot]
            p += (1 - p) * (1 - unresolved)
        return p

    curves = []
    for slot in [None, 3, 2, 1, 0]:
        first = float(accuracy(terminal(slot, 4)))
        second = accuracy(no_loss(slot, 4))
        assert math.isclose(first, second, abs_tol=1e-14, rel_tol=0)
        curves.append(dict(slot=slot, stationary_accuracy=first, no_loss_accuracy=second))
    conditional = {}
    for name, fn in [('stationary', terminal), ('no_loss', no_loss)]:
        now = float(accuracy(fn(1, 2)))
        later = float(accuracy(fn(1, 4)))
        conditional[name] = dict(immediate=now, delayed=later, difference=now - later)
    assert conditional['stationary']['difference'] > 0 > conditional['no_loss']['difference']
    immediate_possession = terminal(1, 2)
    p10 = immediate_possession * (1-equilibrium) * (1-multiplier**2)
    p01 = (1-immediate_possession) * equilibrium * (1-multiplier**2)
    assert p10-p01 == immediate_possession - terminal(1, 4)
    rates = [-math.log(coefficient) for coefficient in z]
    return dict(terminal_accuracy=curves, fixed_return=conditional,
                stationary_endpoint_loss=float(p10), stationary_endpoint_gain=float(p01),
                no_loss_mask_acquisition_rates=rates, no_loss_visible_rate=-math.log(v),
                zero_loss_v_fourth=str(fourth_power),
                stationary_acquisition=float(equilibrium)*-math.log(float(multiplier)),
                stationary_loss=(1-float(equilibrium))*-math.log(float(multiplier)))


def contrast_checks():
    # Check the sharp stationary contrast-only upper bound using independent
    # sequential compositions, varying acquisition, initial state and pulse.
    checks = 0
    for a, b, p0, cue0, cue1, g, h, lag in itertools.product(
        (0, .1, .8), (0, .2, .9), (0, .25, 1), (0, .4, 1), (0, .6, 1),
        (0, .2), (.25, .8), (.3, 1, 2)
    ):
        def masked(p, time):
            if not a+b:
                return p
            return mask(p, a/(a+b), math.exp(-(a+b)*time))

        def pulse(p):
            return (1-p)*cue0+p*cue1

        late = g+h*pulse(masked(p0, 3))
        early = g+h*masked(pulse(masked(p0, 3-lag)), lag)
        assert late-early <= h*(-math.expm1(-b*lag))+1e-14
        assert early-late <= h*(-math.expm1(-a*lag))+1e-14
        if a == 0 and cue0 == cue1 == 1:
            assert abs((late-early) - h*(-math.expm1(-b*lag))) < 1e-14
        checks += 1
    return checks


def endpoint_checks():
    # Counts for all four joint states, and calibration at both probe times.
    # All arithmetic below is exact, reported in accuracy/probability units.
    fr = [F(i, 2) for i in range(3)]
    endpoints = [(lo, hi) for lo in fr for hi in fr if hi >= lo]
    checked = 0
    for n00 in range(5):
        for n01 in range(5-n00):
            for n10 in range(5-n00-n01):
                n11 = 4-n00-n01-n10
                p1, p2 = F(n10+n11, 4), F(n01+n11, 4)
                for (g1, s1), (g2, s2) in itertools.product(endpoints, repeat=2):
                    r1 = g1+(s1-g1)*p1
                    r2 = g2+(s2-g2)*p2
                    delta = max(abs(g1-g2), abs(s1-s2))
                    assert r1-r2 <= delta+(s1-g1)*F(n10, 4)
                    checked += 1
    return checked


def mixture_resolution():
    y = [F(55,100) + F(12,100)*(F(3,10)**j + F(8,10)**j) for j in range(4)]
    d0,d1,d2 = [x-z for x,z in zip(y,y[1:])]
    determinant = d0*d2-d1*d1
    radius = determinant/(2*(d0+2*d1+d2))
    fitted = [value+sign*radius for value,sign in zip(y,(-1,1,-1,1))]
    differences = [x-z for x,z in zip(fitted,fitted[1:])]
    q = differences[1]/differences[0]
    amplitude = differences[0]/(1-q)
    offset = fitted[0]-amplitude
    assert all(offset+amplitude*q**j == value for j,value in enumerate(fitted))
    assert 0 < offset < offset+amplitude < 1 and 0 < q < 1
    return dict(mixture=list(map(float,y)), minimax_radius=float(radius),
                offset=float(offset), amplitude=float(amplitude), q=float(q))


if __name__ == '__main__':
    print(json.dumps(dict(matched_models=matched_models(),
                          stationary_grid_cases=contrast_checks(),
                          exact_endpoint_grid_cases=endpoint_checks(),
                          four_cell_mixture=mixture_resolution()), indent=2))
