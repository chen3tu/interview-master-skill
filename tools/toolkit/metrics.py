"""Check declared arithmetic; never infer missing metrics or causality."""

from decimal import Decimal, InvalidOperation


def validate_metric(metric):
    if not isinstance(metric, dict):
        return ['metric must be an object']
    ratio = {'numerator', 'denominator', 'displayed_percent'}
    change = {'baseline', 'result', 'change_type', 'displayed_change'}
    errors = []

    def number(key):
        value = metric[key]
        if isinstance(value, bool):
            raise ValueError('boolean is not a metric')
        result = Decimal(str(value))
        if not result.is_finite():
            raise ValueError('metric must be finite')
        return result

    for keys in (ratio, change):
        if not keys.intersection(metric):
            continue
        if not keys.issubset(metric):
            errors.append('incomplete metric fields: ' + ', '.join(sorted(keys - metric.keys())))
            continue
        try:
            if keys == ratio:
                denominator = number('denominator')
                if not denominator:
                    raise ValueError('denominator cannot be zero')
                expected = number('numerator') / denominator * 100
                displayed = number('displayed_percent')
            else:
                baseline, result = number('baseline'), number('result')
                if metric['change_type'] == 'relative_percent':
                    if not baseline:
                        raise ValueError('relative change baseline cannot be zero')
                    expected = (result - baseline) / baseline * 100
                elif metric['change_type'] == 'percentage_points':
                    expected = result - baseline
                else:
                    raise ValueError('unknown change_type')
                displayed = number('displayed_change')
            if abs(expected - displayed) > Decimal('0.05'):
                errors.append('declared value disagrees with supplied numbers')
        except (InvalidOperation, ValueError, TypeError, OverflowError) as exc:
            errors.append(str(exc) or 'invalid metric number')
    if not ratio.intersection(metric) and not change.intersection(metric):
        errors.append('incomplete metric: no supported calculation supplied')
    return errors
