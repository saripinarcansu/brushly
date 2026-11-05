"""Çizgi/değer katmanını ÖZNEYE odaklar: öznenin dışındaki çizgiler soluklaşır (yaprak, kaldırım taşı gürültüsü).

    from app.vision.contour import subject_mask
    from app.vision.focus import focus_layer
    mask = subject_mask(rgb, ana_nesne_kutusu)          # None ise odaklama yapılmaz
    temiz = focus_layer(line_art(rgb, "main"), mask)     # beyaz zeminli katman
"""
from __future__ import annotations

import cv2
import numpy as np

OUTSIDE = 0.22  # öznenin dışındaki çizgilerin kalan gücü (0 = tamamen sil, 1 = dokunma)


def focus_layer(layer: np.ndarray, mask: np.ndarray | None, outside: float = OUTSIDE) -> np.ndarray:
    """Beyaz zeminli (açık) bir katmanda, maskenin dışını beyaza doğru soldurur. Maske yoksa katman aynen döner."""
    if mask is None:
        return layer
    h, w = layer.shape[:2]
    m = mask if mask.shape[:2] == (h, w) else cv2.resize(mask, (w, h), interpolation=cv2.INTER_LINEAR)
    keep = outside + (1.0 - outside) * m  # özne içinde 1, dışında `outside`
    if layer.ndim == 3:
        keep = keep[..., None]
    out = 255.0 - (255.0 - layer.astype(np.float32)) * keep
    return np.clip(out, 0, 255).astype(np.uint8)
