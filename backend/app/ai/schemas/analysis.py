"""Stage 1 (görsel analizi) şemaları.

İki katman vardır:
  RawAnalysis : Modelden istediğimiz biçim (Gemini'nin kendi kutu düzeni, 3 seviyeli güven).
  Analysis    : Veritabanına yazacağımız son biçim (0-1 arası x0,y0,x1,y1 kutu, sayısal güven).
to_analysis() birinden diğerine çevirir. Metin alanları dilden bağımsız olsun diye İngilizcedir;
Türkçe metni Stage 2 (plan) üretir.
"""
from typing import Literal

from pydantic import BaseModel, Field

SCHEMA_VERSION = "1.1"

Level = Literal["high", "medium", "low"]
LEVEL_TO_NUMBER = {"high": 0.9, "medium": 0.6, "low": 0.3}

# Tür yalnızca "görsel NE gösteriyor" sorusunu yanıtlar. "Nasıl yapılmış" bilgisi Medium'dadır.
ImageType = Literal[
    "portrait", "animal", "landscape", "architecture", "plant", "object",
    "vehicle", "food", "abstract", "other",
]
Medium = Literal["photo", "painting", "drawing", "digital_art", "render_3d", "other"]
Role = Literal["primary", "secondary", "background"]
CompositionType = Literal[
    "centered", "rule_of_thirds", "diagonal", "symmetrical",
    "framed", "layered_depth", "scattered", "other",
]
PerspectiveType = Literal[
    "frontal", "three_quarter", "profile", "top_down", "low_angle", "high_angle",
    "one_point", "two_point", "three_point", "flat", "other",
]
LightDirection = Literal[
    "front", "left", "right", "top", "upper_left", "upper_right", "back", "low", "diffuse", "unclear",
]
LightQuality = Literal["soft", "hard", "mixed", "flat", "unclear"]


# ---------- Modelden istenen biçim ----------
class RawObject(BaseModel):
    label: str = Field(description="Short English noun phrase, e.g. 'cat head', 'left eye'.")
    role: Role
    box_2d: list[int] = Field(
        min_length=4,
        max_length=4,
        description="[ymin, xmin, ymax, xmax], integers 0-1000 relative to the whole image.",
    )
    confidence: Level


class RawComposition(BaseModel):
    type: CompositionType
    focal_x: int = Field(ge=0, le=1000, description="Main focal point, x from left, 0-1000.")
    focal_y: int = Field(ge=0, le=1000, description="Main focal point, y from top, 0-1000.")
    confidence: Level


class RawPerspective(BaseModel):
    type: PerspectiveType
    confidence: Level


class RawLighting(BaseModel):
    direction: LightDirection = Field(description="Where the light comes from, as seen by the viewer.")
    quality: LightQuality
    confidence: Level


class RawAnalysis(BaseModel):
    image_type: ImageType = Field(description="What the image SHOWS (its main subject), never how it was made.")
    image_type_confidence: Level
    medium: Medium = Field(description="How the image was made.")
    is_fictional: bool = Field(
        description="True only if the subject is imaginary (fantasy, cartoon, invented character or world)."
    )
    subject_summary: str = Field(description="One short sentence: what the image shows.")
    objects: list[RawObject] = Field(min_length=1, max_length=10)
    composition: RawComposition
    perspective: RawPerspective
    lighting: RawLighting
    drawing_challenges: list[str] = Field(max_length=5)
    uncertainties: list[str] = Field(max_length=5)
    visible_text: list[str] = Field(max_length=10)


# ---------- Saklanan son biçim ----------
class ImageTypeInfo(BaseModel):
    value: ImageType
    confidence: float


class StoredObject(BaseModel):
    id: str
    label: str
    role: Role
    bbox: list[float]  # [x0, y0, x1, y1], 0-1 arası
    confidence: float


class Composition(BaseModel):
    type: CompositionType
    focal_point: list[float]  # [x, y], 0-1 arası
    confidence: float


class Perspective(BaseModel):
    type: PerspectiveType
    confidence: float


class Lighting(BaseModel):
    direction: LightDirection
    quality: LightQuality
    confidence: float


class Analysis(BaseModel):
    schema_version: str = SCHEMA_VERSION
    image_type: ImageTypeInfo
    medium: Medium
    is_fictional: bool
    subject_summary: str
    objects: list[StoredObject]
    composition: Composition
    perspective: Perspective
    lighting: Lighting
    drawing_challenges: list[str]
    uncertainties: list[str]
    visible_text: list[str]


ROLE_ORDER = {"primary": 0, "secondary": 1, "background": 2}


def _convert_box(box: list[int]) -> tuple[list[float], list[str]]:
    """[ymin, xmin, ymax, xmax] (0-1000) -> [x0, y0, x1, y1] (0-1). Küçük hataları düzeltir ve not düşer."""
    notes: list[str] = []
    ymin, xmin, ymax, xmax = box
    if ymin > ymax:
        ymin, ymax = ymax, ymin
        notes.append("kutu dikey sırası ters, düzeltildi")
    if xmin > xmax:
        xmin, xmax = xmax, xmin
        notes.append("kutu yatay sırası ters, düzeltildi")
    clamped = [min(1000, max(0, v)) for v in (ymin, xmin, ymax, xmax)]
    if clamped != [ymin, xmin, ymax, xmax]:
        notes.append("kutu görsel dışına taşıyordu, kırpıldı")
    ymin, xmin, ymax, xmax = clamped
    return [round(xmin / 1000, 3), round(ymin / 1000, 3), round(xmax / 1000, 3), round(ymax / 1000, 3)], notes


def to_analysis(raw: RawAnalysis) -> tuple[Analysis, list[str]]:
    """Model çıktısını saklanacak biçime çevirir. İkinci değer: yapılan düzeltmelerin notları."""
    notes: list[str] = []
    ordered = sorted(raw.objects, key=lambda o: ROLE_ORDER[o.role])  # sıralama kararlı: önce primary
    objects = []
    for i, obj in enumerate(ordered, start=1):
        bbox, box_notes = _convert_box(obj.box_2d)
        notes += [f"obj_{i} ({obj.label}): {n}" for n in box_notes]
        objects.append(
            StoredObject(
                id=f"obj_{i}", label=obj.label.strip(), role=obj.role,
                bbox=bbox, confidence=LEVEL_TO_NUMBER[obj.confidence],
            )
        )
    analysis = Analysis(
        image_type=ImageTypeInfo(value=raw.image_type, confidence=LEVEL_TO_NUMBER[raw.image_type_confidence]),
        medium=raw.medium,
        is_fictional=raw.is_fictional,
        subject_summary=raw.subject_summary.strip(),
        objects=objects,
        composition=Composition(
            type=raw.composition.type,
            focal_point=[raw.composition.focal_x / 1000, raw.composition.focal_y / 1000],
            confidence=LEVEL_TO_NUMBER[raw.composition.confidence],
        ),
        perspective=Perspective(type=raw.perspective.type, confidence=LEVEL_TO_NUMBER[raw.perspective.confidence]),
        lighting=Lighting(
            direction=raw.lighting.direction, quality=raw.lighting.quality,
            confidence=LEVEL_TO_NUMBER[raw.lighting.confidence],
        ),
        drawing_challenges=[s.strip() for s in raw.drawing_challenges],
        uncertainties=[s.strip() for s in raw.uncertainties],
        visible_text=[s.strip() for s in raw.visible_text],
    )
    return analysis, notes
