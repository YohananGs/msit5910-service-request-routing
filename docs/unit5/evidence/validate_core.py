"""Deterministic output checks for the report; run with PYTHONPATH=src."""
from routing_demo.router import choose

def tech(key, count, on=True):
    return dict(id=key, categories=['access'], on_duty=on, open_count=count)

cases = [
    ('Rotation ignores duty', 'rotation', [tech('T01', 3, False), tech('T02', 1)], 'T01'),
    ('Workload excludes off-duty', 'workload', [tech('T01', 3, False), tech('T02', 1)], 'T02'),
    ('Fewest open tickets', 'workload', [tech('T01', 3), tech('T02', 1)], 'T02'),
    ('Fixed-ID tie', 'workload', [tech('T02', 1), tech('T01', 1)], 'T01'),
    ('No eligible staff', 'workload', [tech('T01', 0, False)], None),
]
for label, rule, staff, expected in cases:
    result=choose('access', staff, rule)
    assert result['assignee']==expected
    print(f'{label}: expected={expected}, actual={result["assignee"]} PASS')
try:
    choose('access', [tech('T01', -1)])
except ValueError:
    print('Negative count: ValueError PASS')
else:
    raise AssertionError('Negative count accepted')
