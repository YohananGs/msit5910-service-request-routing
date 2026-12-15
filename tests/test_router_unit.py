"""Isolated router tests: specification outputs and explicit branch cases."""
import pytest
from routing_demo.router import choose


def tech(key, count=0, duty=True, categories=('access',)):
    return {'id': key, 'open_count': count, 'on_duty': duty, 'categories': categories}


def test_workload_checks_qualification_before_minimum():
    result = choose('access', [tech('T01', 3), tech('T02', 0, categories=('network',))])
    assert result['assignee'] == 'T01'


def test_off_duty_low_count_is_excluded():
    assert choose('access', [tech('T01', 3), tech('T02', 0, False)])['assignee'] == 'T01'


def test_tie_is_independent_of_input_order():
    assert choose('access', [tech('T02', 2), tech('T01', 2)])['assignee'] == 'T01'


def test_no_eligible_preserves_pointer():
    result = choose('access', [tech('T01', duty=False)], pointer=7)
    assert result['assignee'] is None and result['pointer'] == 7
    assert result['reason'].startswith('REVIEW:')


def test_rotation_wraps_and_ignores_duty():
    result = choose('access', [tech('T02'), tech('T01', 99, False)], 'rotation', pointer=2)
    assert result['assignee'] == 'T01' and result['pointer'] == 3


def test_rotation_without_qualification_does_not_advance():
    assert choose('network', [tech('T01')], 'rotation', 4)['pointer'] == 4


@pytest.mark.parametrize('category,rule', [('unknown','workload'),('access','unknown')])
def test_invalid_category_or_rule_rejected(category, rule):
    with pytest.raises(ValueError):
        choose(category, [tech('T01')], rule)


@pytest.mark.parametrize('bad', [-1, 1.5, True])
def test_invalid_workload_counts_rejected(bad):
    with pytest.raises(ValueError):
        choose('access', [tech('T01', bad)])


def test_router_does_not_change_input():
    data = [tech('T02', 2), tech('T01', 1)]
    before = [dict(t) for t in data]
    choose('access', data)
    assert data == before
