import pytest
import ir_measures
from ir_measures import AP, RBP


@pytest.mark.parametrize('reverse', [False, True])
@pytest.mark.parametrize('measures, expected', [
    ([RBP(p=0.5), RBP(p=0.8)], {RBP(p=0.5): 0.625, RBP(p=0.8): 0.328}),
    ([RBP(p=0.5)@1, RBP(p=0.5)@3], {RBP(p=0.5)@1: 0.5, RBP(p=0.5)@3: 0.625}),
    ([RBP(p=0.5), AP], {RBP(p=0.5): 0.625, AP: 5 / 6}),
])
def test_rbp_parameters_are_independent(measures, expected, reverse):
    qrels = {'q1': {'d1': 1, 'd2': 0, 'd3': 1}}
    run = {'q1': {'d1': 3.0, 'd2': 2.0, 'd3': 1.0}}
    if reverse:
        measures = list(reversed(measures))
    results = ir_measures.trectools.calc_aggregate(measures, qrels, run)
    assert results == pytest.approx(expected)
