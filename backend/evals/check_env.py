"""Python ortamı doğru kurulmuş mu, basit kontrol."""
import sys

import cv2
import numpy as np
import PIL
import pydantic

print("Python  :", sys.version.split()[0])
print("OpenCV  :", cv2.__version__)
print("NumPy   :", np.__version__)
print("Pillow  :", PIL.__version__)
print("Pydantic:", pydantic.VERSION)

# Küçük bir deneme: 100x100 siyah resim yapıp kenar bulma çalıştır
img = np.zeros((100, 100), dtype=np.uint8)
cv2.rectangle(img, (30, 30), (70, 70), 255, -1)
edges = cv2.Canny(img, 50, 150)
print("Kenar pikseli sayısı (0'dan büyük olmalı):", int((edges > 0).sum()))
print("TAMAM: ortam hazır.")
