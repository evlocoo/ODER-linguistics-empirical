"""Single-probe constructions for Appendix K. All probabilities are synthetic."""
from itertools import product
import numpy as np
from scipy.optimize import linprog


def advance(p, acquisition, loss, duration):
    k = acquisition+loss
    if k == 0:
        return p
    return p*np.exp(-k*duration) - acquisition*np.expm1(-k*duration)/k


def equivalence():
    x = np.linspace(0,1,21)
    schedules = [[pair]*4 for pair in product([0,.15,1],[0,.2,1.5])]
    schedules += [[(0,1),(.7,.1),(0,0),(.3,.9)],[(1,0),(0,.8),(.6,.3),(0,.4)]]
    count = 0
    for rates in schedules:
        a,b,initial,F = 0.,1.,x.copy(),0.
        for (acq,loss),dt in zip([(0,0)]+rates,[0,.05,.35,1.,2.]):
            a,b = advance(np.array([a,b]),acq,loss,dt)
            initial = advance(initial,acq,loss,dt)
            assert 0<=a<b<=1+1e-14 and a/b>=F-1e-14
            F = a/b
            access = x+(1-x)*F
            if dt==0:
                np.testing.assert_array_equal(access,x)
            for g,s in [(0,1),(.5,1),(.3,.8)]:
                reliability = g+(s-g)*b
                assert g<=reliability<=s+1e-14 and 0<=F<=1
                np.testing.assert_allclose(g+(reliability-g)*access,g+(s-g)*initial,atol=1e-14,rtol=0)
                count += len(x)
    return count


def feasible(waits, immediate=None, g=.5, s=1):
    low,high = np.asarray(waits).T
    if np.any((low<g)|(low>high)|(high>s)):
        return False
    if immediate is None:
        return bool(max(high-low)<=min(high)-g+1e-12)
    l,h = immediate
    return bool(g<=l<=h<=s and min(low)>=l and min(high)>=h and max(high-low)<=h-l+1e-12)


def finite(waits, immediate=None, g=.5, s=1):
    # Enumerate deterministic potential outcomes. Columns are trial types,
    # LP variables are their nonnegative masses. The two preparations share
    # the outcome on trials initially unresolved under both.
    types = []
    for l,h in [(0,0),(0,1),(1,1)]:
        for gains in product([0,1],repeat=len(waits)):
            outcomes = [max(v,a) for a in gains for v in [l,h]]
            types.append(([l,h] if immediate is not None else [])+outcomes)
    q = ([] if immediate is None else list(immediate))+list(np.ravel(waits))
    A = np.vstack([np.ones(len(types)),np.array(types).T])
    return linprog(np.zeros(len(types)),A_eq=A,b_eq=np.r_[1,(np.array(q)-g)/(s-g)],method='highs').success


LOSS_START = np.array([.2, .9])


def preparation_groups():
    """Rows: both, strong only, neither. Columns: size, weak A/B, strong A/B."""
    both, strong, neither = 5, 60, 35
    return np.array([[both]*5, [strong,53,4,strong,strong], [neither,4,17,4,17]])


def immediate_choices():
    groups = preparation_groups()
    starts = np.cumsum(groups[:2,0]) / groups[:,0].sum()
    return .5 + .5*np.stack([LOSS_START, starts])


def calculate():
    checks = equivalence()
    x = .445
    a,b = .4+(np.arange(2)-.4)*.4**2
    p = x+(1-x)*a/b
    reliability = .5+.5*b
    qi,qd = .5+.5*x,.5+.5*((1-x)*a+x*b)
    np.testing.assert_allclose(.5+(reliability-.5)*p,qd)
    threshold = (qd-.5)/(qi-.5)
    for delta in [-.01,0,.01]:
        change = (qd-.5)/(.5*(threshold+delta))-x
        assert abs(change)<1e-14 if not delta else change*delta<0
    waits = []
    for start,end in [(.60,.70),(.10,.90)]:
        k = -np.log(end-start)
        rate = k*start/(1-end+start)
        waits.append((.5+.5*advance(LOSS_START,rate,k-rate,1)).tolist())
    counts = preparation_groups().sum(0)[1:].reshape(2,2).T
    np.testing.assert_allclose(.5+counts/200,waits)
    loss_start, gain_start = immediate_choices()
    assert feasible(waits) and feasible(waits,gain_start) and not feasible(waits,loss_start)
    grid = list(product([.5,.75,1],repeat=2))
    trials = 0
    for pair in [*product(grid,repeat=2),waits]:
        for immediate in [None,*grid,(.6,.95),(.525,.825)]:
            assert feasible(pair,immediate)==finite(pair,immediate)
            trials += 1
    loss = (.95-waits[0][1])/.5
    return dict(accuracy=[qi,qd], rival_access=[x,p],reporting=[1.,reliability],
                threshold=threshold,deadline_change=[.94*qd-.915*qi,qd-.915*qi/.94],
                waits=waits,alternative_counts=counts.tolist(),
                max_initial_strong=(min(row[1] for row in waits)-.5)/.5,
                min_initial_gap=max(row[1]-row[0] for row in waits)/.5,
                loss_bounds=[loss,loss/((.95-.5)/.5)],accuracy_checks=checks,finite_checks=trials)
