"""5 tonlu değer haritası (koyu indigo -> krem). Uygulamadaki "Değer" katmanı.

Not: evals/overlay_preview.py içindeki `_value_preview` ile aynı hesap (önizleme kendi kopyasını kullanıyor).
İleride `value_map.py` bağlanınca ikisi de onu kullanacak (STATE 4.7).
"""
import numpy as np

from app.vision.preprocess import to_gray

PALETTE = np.array([[14, 23, 56], [68, 80, 122], [140, 138, 146], [201, 183, 154], [255, 241, 214]], dtype="uint8")


def five_tone(rgb: np.ndarray) -> np.ndarray:
    g = to_gray(rgb).astype("float32")
    lo, hi = np.percentile(g, 2), np.percentile(g, 98)
    q = np.clip(((g - lo) / max(1.0, hi - lo) * 5).astype(int), 0, 4)
    return PALETTE[q]
