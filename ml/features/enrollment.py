"""Phase 4 five-attempt aggregation shared with live enrollment."""
import warnings

import numpy as np

from .timing import NAMES


def aggregate(samples):
    """Return centers followed by MADs for batches shaped (people, 5, 58)."""
    samples = np.asarray(samples, dtype=float)
    if samples.ndim != 3 or samples.shape[1:] != (5, len(NAMES)) or np.isinf(samples).any():
        raise ValueError("Invalid enrollment dimensions or values")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message="All-NaN slice encountered")
        center = np.nanmedian(samples,1)
        mad = np.nanmedian(abs(samples-center[:,None,:]),1)
    mad[np.isfinite(samples).sum(1)<2] = np.nan
    return np.c_[center,mad]
