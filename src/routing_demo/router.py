"""M4: pure routing decisions. No database or web dependencies."""
CATEGORIES = {'access': 'Account access', 'endpoint': 'Endpoint support', 'network': 'Network support'}
ESTIMATES = {'access': 15, 'endpoint': 30, 'network': 45}

def choose(category, technicians, rule='workload', pointer=0):
    if category not in CATEGORIES or rule not in ('workload', 'rotation'):
        raise ValueError('Invalid category or routing rule.')
    qualified = sorted((t for t in technicians if category in t['categories']), key=lambda t: t['id'])
    if rule == 'rotation':
        if not qualified:
            return {'assignee': None, 'reason': 'NO_QUALIFICATION: no qualified technician.', 'pointer': pointer}
        t = qualified[pointer % len(qualified)]
        return {'assignee': t['id'], 'pointer': pointer + 1,
                'reason': f"ROTATION: {t['id']} is next in category order; duty and workload ignored (baseline)."}
    eligible = [t for t in qualified if t['on_duty']]
    if not eligible:
        return {'assignee': None, 'pointer': pointer,
                'reason': 'REVIEW: no qualified, on-duty technician. Coordinator action required.'}
    # Workload is a count, so booleans, fractions and negative values are invalid.
    if any(type(t['open_count']) is not int or t['open_count'] < 0 for t in eligible):
        raise ValueError('Open-ticket counts must be nonnegative integers.')
    t = min(eligible, key=lambda t: (t['open_count'], t['id']))
    detail = ', '.join(f"{x['id']}={x['open_count']}" for x in eligible)
    return {'assignee': t['id'], 'pointer': pointer,
            'reason': f"WORKLOAD: {t['id']} selected from qualified, on-duty staff; open tickets before assignment: {detail}. Fixed ID order resolves ties."}
