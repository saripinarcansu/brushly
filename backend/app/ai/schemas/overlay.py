"""Rehber katmanı (overlay) şemaları.

Overlay = adım ekranında referans görselin üstüne çizilen ince rehber çizgileri.
Bunu MODEL değil KOD üretir (overlay_builder): adım türü + nesne kutuları + ışık yönü -> geometri.

Koordinatlar her zaman 0..1 aralığında ve GÖRSELE göredir:
  x = soldan sağa (görsel genişliği), y = yukarıdan aşağıya (görsel yüksekliği).
  Kutu = [x0, y0, x1, y1].  Nokta = [x, y].
Böylece Flutter (CustomPainter) ve web önizleme aynı veriyi herhangi bir ekran boyutuna ölçekleyerek çizebilir.
"""
from typing import Literal

from pydantic import BaseModel, Field

OVERLAY_VERSION = "1.0"

Kind = Literal[
    "grid_thirds",     # üçte bir ızgarası (bbox: bütün kare)
    "center_cross",    # merkez çaprazı (center, radii=[yarı genişlik, yarı yükseklik])
    "focus_node",      # küçük odak düğümü (center)
    "box_handles",     # kutu + köşe tutamaçları (bbox)
    "fit_ellipse",     # oturan elips (center, radii)
    "axis_line",       # eksen çizgisi (points: 2 nokta)
    "horizon_line",    # ufuk çizgisi (points: 2 nokta)
    "contour_trace",   # ışıldayan kontur: CV kontur katmanı bu kutuya kırpılarak parlatılır (bbox)
    "light_arrow",     # ışık oku (points: [kaynak, uç])
    "shade_hatch",     # gölge taraması (bbox)
    "check_nodes",     # kontrol noktası (center, text)
    "measure_bracket", # ölçü ayracı (bbox, text)
    "corner_marks",    # kare köşe işaretleri (bbox)
    "tone_region",     # ton bölgesi (points: çokgen; text: "mid" gölge tonu | "dark" en koyu; object_id: bölge kimliği)
    "tone_hole",       # ton bölgesinin iç boşluğu (points: çokgen; aynı object_id) -> orası taranmaz
]
Placement = Literal["above", "below", "left", "right", "center"]


class Item(BaseModel):
    kind: Kind
    object_id: str | None = None
    style: Literal["solid", "dashed"] = "solid"
    emphasis: Literal["soft", "normal", "focus"] = "normal"
    bbox: list[float] | None = None
    center: list[float] | None = None
    radii: list[float] | None = None
    points: list[list[float]] | None = None
    text: str | None = None


class Chip(BaseModel):
    """Cam hap etiketi. Metni uygulama dili belirler; geometri yalnızca konum verir."""
    text: str
    index: str | None = None  # "01", "02" ...
    anchor: list[float] = Field(description="[x, y], 0..1")
    placement: Placement = "above"


class StepOverlay(BaseModel):
    step_index: int
    step_type: str
    guide_layer: str
    items: list[Item] = Field(default_factory=list)
    chips: list[Chip] = Field(default_factory=list)
    dim_outside: list[float] | None = None  # bu kutunun dışı hafifçe karartılır (odak ışığı)
    tone_strip: bool = False                # 5 tonluk değer şeridi gösterilsin mi
    proximity_glow: bool = True             # parmak/kalem yaklaşınca yakın çizgiler ışısın


class OverlayPack(BaseModel):
    version: str = OVERLAY_VERSION
    language: str
    steps: list[StepOverlay]
