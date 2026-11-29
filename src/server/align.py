"""Put two years of the network on the same country list so they can be compared cell by cell."""
import numpy as np


def align(codes_to, codes_from, W_from):
    """Re-index W_from (rows/cols = codes_from) onto codes_to.
    Countries missing from codes_from become empty rows/columns; countries only in codes_from are dropped."""
    idx = {int(c): k for k, c in enumerate(codes_from)}
    pos = np.array([idx.get(int(c), -1) for c in codes_to])
    keep = pos >= 0
    out = np.zeros((len(codes_to), len(codes_to)))
    out[np.ix_(keep, keep)] = W_from[np.ix_(pos[keep], pos[keep])]
    return out
