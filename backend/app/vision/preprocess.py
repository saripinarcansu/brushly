from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps

MAX_SIDE = 1024

def load_image(path: str | Path) -> np.ndarray:
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        im = im.convert("RGB")
        return np.array(im)

def resize_max_side(rgb: np.ndarray, max_side: int = MAX_SIDE) -> np.ndarray:
    h, w = rgb.shape[:2]
    scale = max_side / max(h, w)
    if scale >= 1:
        return rgb
    new_size = (max(1, round(w * scale)), max(1, round(h * scale)))
    return cv2.resize(rgb, new_size, interpolation=cv2.INTER_AREA)

def to_gray(rgb: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

def faded_reference(rgb: np.ndarray, strength: float = 0.35) -> np.ndarray:
    white = np.full_like(rgb, 255)
    return cv2.addWeighted(rgb, strength, white, 1 - strength, 0)

def save_image(arr: np.ndarray, path: str | Path) -> None:
    Image.fromarray(arr).save(path)
