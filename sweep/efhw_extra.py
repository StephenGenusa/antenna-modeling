#!/usr/bin/env python3
"""Geometries efhw_models cannot lay as it stands, without editing it (its bytes are the matrix rows' provenance):
the 17 m vertical with its bottom (the feed) at 0.5 ft (spec Q-B0), where the shield's drop and the counterpoise's
'ground' drop have zero length. This module drops zero-length wires after efhw_models.geometry and re-tags (the source
stays tag 1). Rows it produces carry its own code_hash (efhw_provenance)."""
import hashlib
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import efhw_models as E   # noqa: E402
import efhw_run as R      # noqa: E402

_orig = E.geometry


def geometry(e):
    W, info = _orig(e)
    W = [w for w in W if float(np.linalg.norm(np.subtract(w["p2"], w["p1"]))) > 1e-9]
    for k, w in enumerate(W, 1):
        w["tag"] = k
    return W, info


def code_hash():
    h = hashlib.sha256()
    h.update(R.code_hash().encode())
    with open(os.path.abspath(__file__), "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()[:16]


def install():
    """Route efhw_models.geometry (and so build, run_row, flux_model) through the zero-length filter."""
    E.geometry = geometry
