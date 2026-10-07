# -*- coding: utf-8 -*-
"""Column crop + line segmentation for GeoHTR-RF fragments.

Why this exists: every 'fragment' in the dataset is a 1655 px wide crop of a
journal page holding 4-17 handwritten lines, plus a depth column on the left
and margin notes on the right. TrOCR resizes its input to 384x384, so one
handwriting line (~50 px tall in the source) ends up ~13 px tall -- illegible.
This module (1) crops to the main text column using the vertical rule line,
(2) splits the column into single lines by horizontal ink-density valleys.
It is applied ONLY to full fragments (never to already-split lines).
"""
import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks

COL_WIDTH = 874          # px; measured on the 27 fragments (text column width)
RULE_SEARCH = (1100, 1400)
FIXED_RULE_X = {"crop12": 1285}   # rule line too faint/slanted for auto-detect


def find_rule_x(gray: np.ndarray) -> int:
    cf = uniform_filter1d((gray < 170).mean(axis=0), 7)
    lo, hi = RULE_SEARCH
    return int(np.arange(lo, hi)[np.argmax(cf[lo:hi])])


def crop_text_column(img: Image.Image, fid: str = None) -> Image.Image:
    g = img.convert("L")
    a = np.array(g)
    x = FIXED_RULE_X.get(fid) or find_rule_x(a)
    left = max(0, x - COL_WIDTH - 6)
    right = x - 6
    return g.crop((left, 0, right, g.height))


def segment_lines(col: Image.Image, min_dist=38, prominence=10, min_h=30, pad=6):
    a = np.array(col.convert("L"))
    h = a.shape[0]
    rs = uniform_filter1d((a < 150).astype(float).sum(axis=1), 9)
    valleys, _ = find_peaks(rs.max() - rs, distance=min_dist, prominence=prominence)
    b = [0] + list(valleys) + [h]
    out = []
    for i in range(len(b) - 1):
        y0, y1 = b[i], b[i + 1]
        if y1 - y0 < min_h:
            continue
        out.append(col.crop((0, max(0, y0 - pad), col.width, min(h, y1 + pad))))
    return out or [col]


def join_lines(texts):
    """Concatenate per-line outputs top->bottom; no space after a line-final hyphen."""
    res = ""
    for t in texts:
        t = t.strip()
        if not t:
            continue
        if res and not res.endswith("-"):
            res += " "
        res += t
    return res


OVERFLOW = 45    # px right of the rule: keeps ordinary overflow tails, stops before the margin-notes column (starts ~ +35..+60)


def crop_text_column_wide(img: Image.Image, fid: str = None, overflow: int = OVERFLOW):
    """Like crop_text_column, but keeps the strip right of the rule line where
    words that overflow the column end (verified on crop07/crop12: the narrow crop
    cut words such as 'размером до 10мм'). The rule itself (a ~7 px vertical band)
    is painted white so it is not read as a character."""
    g = img.convert("L")
    a = np.array(g)
    x = FIXED_RULE_X.get(fid) or find_rule_x(a)
    left = max(0, x - COL_WIDTH - 6)
    right = min(g.width, x + overflow)
    col = g.crop((left, 0, right, g.height))
    arr = np.array(col)
    rx = x - left
    arr[:, max(0, rx - 4): rx + 5] = 255
    return Image.fromarray(arr)


def segment_lines_wide(img: Image.Image, fid: str = None, overflow: int = OVERFLOW,
                       min_dist=38, prominence=10, min_h=30, pad=6):
    """Line boundaries are found on the NARROW column (visually verified on all 27
    fragments; margin notes cannot disturb the ink-density valleys), then each line is
    cut from the WIDE crop so that words overflowing the rule are kept."""
    narrow = crop_text_column(img, fid)
    wide = crop_text_column_wide(img, fid, overflow)
    a = np.array(narrow.convert("L"))
    h = a.shape[0]
    rs = uniform_filter1d((a < 150).astype(float).sum(axis=1), 9)
    valleys, _ = find_peaks(rs.max() - rs, distance=min_dist, prominence=prominence)
    b = [0] + list(valleys) + [h]
    out = []
    for i in range(len(b) - 1):
        y0, y1 = b[i], b[i + 1]
        if y1 - y0 < min_h:
            continue
        out.append(wide.crop((0, max(0, y0 - pad), wide.width, min(h, y1 + pad))))
    return out or [wide]
