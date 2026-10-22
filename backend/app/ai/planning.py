"""Plan hazırlığı: analizden "konu modu mu, sahne modu mu?" kararı ve küçük yardımcılar.

Stage 1 değerlendirmesinden çıkan kural:
  Ana nesne görselin %85'inden büyükse (bütün çerçeve: sokak, manzara, yakın çekim portre, yaprak dolu kare)
  ya da %3'ten küçükse (deniz manzarasındaki güneş gibi) ana nesne tek başına planın odağı olamaz.
  Bu durumda "sahne modu": adımlar görselin büyük alanlarından ve ikincil nesnelerden kurulur.
"""
from app.ai.schemas.analysis import Analysis

SCENE_IF_ABOVE = 0.85
SCENE_IF_BELOW = 0.03


def box_area(bbox: list[float]) -> float:
    x0, y0, x1, y1 = bbox
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


def primary_coverage(analysis: Analysis) -> float:
    """En büyük ana nesnenin görsele oranı (0-1). Ana nesne yoksa 0."""
    areas = [box_area(o.bbox) for o in analysis.objects if o.role == "primary"]
    return max(areas) if areas else 0.0


def plan_mode(analysis: Analysis) -> tuple[str, float]:
    coverage = primary_coverage(analysis)
    mode = "scene" if (coverage > SCENE_IF_ABOVE or coverage < SCENE_IF_BELOW) else "subject"
    return mode, coverage


def ids_by_role(analysis: Analysis, role: str) -> list[str]:
    return [o.id for o in analysis.objects if o.role == role]
