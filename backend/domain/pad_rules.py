import numpy as np
from sklearn.linear_model import TheilSenRegressor

SEED = 1086
PASS_SHARE = 0.10


def as_arrays(records):
    return (np.array([[row['load_kg']] for row in records]),
            np.array([row['rms'] for row in records]))


def fit_group(records):
    X, y = as_arrays(records)
    return TheilSenRegressor(random_state=SEED, max_subpopulation=1000,
                             max_iter=500, tol=1e-5).fit(X, y)


def trial_reduction(before_rows, after_rows):
    before = sorted(before_rows, key=lambda row: (row['load_kg'], row['code']))
    after = sorted(after_rows, key=lambda row: (row['load_kg'], row['code']))
    xs, _ = as_arrays(before)
    xa, _ = as_arrays(after)
    if len(set(xs.ravel())) < 2:
        raise ValueError('装前读数至少需要两个不同载重')
    if len(set(xa.ravel())) < 2:
        raise ValueError('装后读数至少需要两个不同载重')
    before_model = fit_group(before)
    after_model = fit_group(after)
    low = max(float(xs.min()), float(xa.min()))
    high = min(float(xs.max()), float(xa.max()))
    # A shared range needs positive width; touching at one weight is not overlap.
    if not low < high:
        raise ValueError('装前装后两组载重没有重叠段')
    # Both fits are straight lines, so the share (before-after)/before is
    # monotone on the overlap segment: its smallest value is at an endpoint.
    ends = np.array([[low], [high]])
    predicted_before = before_model.predict(ends)
    predicted_after = after_model.predict(ends)
    if np.any(predicted_before <= 0):
        raise ValueError('装前拟合在重叠段内不是正振动量，无法比较降幅')
    shares = (predicted_before - predicted_after) / predicted_before
    min_share = float(np.min(shares))
    return {
        'min_reduction': round(min_share, 6),
        'overlap_span': f'{low:.1f}–{high:.1f}',
        'before_slope': round(float(before_model.coef_[0]), 7),
        'after_slope': round(float(after_model.coef_[0]), 7),
        'before_span': f'{float(xs.min()):.1f}–{float(xs.max()):.1f}',
        'after_span': f'{float(xa.min()):.1f}–{float(xa.max()):.1f}',
        'before_count': len(before),
        'after_count': len(after),
        'meets_ten_percent': bool(min_share >= PASS_SHARE - 1e-9),
    }
