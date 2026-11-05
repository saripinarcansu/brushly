"""Rehber çizgilerini görselin üstünde HTML olarak gösterir (Canlı Tuval çizgi dili).

Hazır plan + analiz ile:
  python -m evals.overlay_preview --plan PLAN.json --analysis ANALIZ.json --image GORSEL.jpg
Hiçbir dosya olmadan (sahte örnek):
  python -m evals.overlay_preview --demo
Çıktı: outputs/overlay_preview/<ad>.html  ve  <ad>.overlay.json

5d-2: kontur adımı için görüntü işleme (app.vision.contour) nesnenin gerçek dış hattını bulur;
--no-contour ile kapatılabilir (karşılaştırma için).
Öğreticilik adımı: her kartın altında uygulamadaki CV katmanı görünür (soluk referans / çizgi hali /
5 ton değer haritası; üstteki düğmeyle fotoğrafa geçilir). Önceki adımların yapı çizgileri soluk kalır
(birikimli çizim). NOT: değer haritası burada önizleme için basit 5 tona ayırmadır; uygulamada
app/vision/value_map.py kullanılacak.
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

from app.ai.overlay import build_overlays
from app.ai.overlay.builder import contour_targets, focus_box, needs_perspective
from app.ai.schemas.plan import DEFAULT_LAYER, Plan, Step

INK, IVORY = "rgba(38,30,96,.62)", "#FFF6E6"

CSS = """
body{margin:0;background:#4B4A8C;font-family:Inter,system-ui,sans-serif;color:#2A2460}
h1{margin:0;padding:28px 24px 4px;color:#FFFCF2;font-weight:600;letter-spacing:-.02em}
.sub{padding:0 24px 18px;color:#E6E1FA;font-size:14px}
.grid{display:flex;flex-wrap:wrap;gap:20px;padding:0 24px 40px}
.card{width:380px;border-radius:24px;padding:12px;background:linear-gradient(180deg,rgba(255,252,246,.78),rgba(238,232,252,.66));border:1px solid rgba(255,255,255,.7);box-shadow:0 18px 36px -18px rgba(30,24,80,.6)}
.hd{display:flex;justify-content:space-between;align-items:center;margin:2px 4px 10px}
.tag{font:500 10.5px/1 'JetBrains Mono',monospace;letter-spacing:.1em;color:#4A3E9A;padding:5px 9px;border-radius:999px;border:1px solid rgba(90,78,170,.34);background:rgba(255,214,110,.42)}
.n{font:400 11px/1 'JetBrains Mono',monospace;color:#6E67A8}
.title{margin:10px 4px 2px;font-weight:600;font-size:16px;letter-spacing:-.01em}
.ins{margin:0 4px;font-size:13px;line-height:19px;color:#38326E}
.stage{position:relative;border-radius:18px;overflow:hidden;background:#5B5A9C;touch-action:none}
.stage img{display:block;width:100%}
.prev{opacity:.33}.prev .gl{stroke:#E9E2FF}
.light .gl{stroke:#E8AE3C}.light .prev .gl{stroke:#E8AE3C}
.bar{display:flex;gap:8px;padding:0 24px 18px}.bar button{font:500 12px Inter,sans-serif;border:1px solid rgba(255,255,255,.5);border-radius:999px;padding:6px 12px;background:rgba(255,252,246,.2);color:#FFFCF2;cursor:pointer}
.bar button.on{background:linear-gradient(#FFF4C8,#F9D470 55%,#EBB041);color:#33260A}
.stage svg{position:absolute;inset:0;width:100%;height:100%}
.ovs{filter:drop-shadow(0 0 2px rgba(255,230,150,.30))}
.glow{filter:drop-shadow(0 0 3px rgba(255,240,180,.95)) drop-shadow(0 0 10px rgba(255,205,90,.72));-webkit-mask-image:radial-gradient(circle 86px at var(--gx,-400px) var(--gy,-400px),#000 0%,rgba(0,0,0,.55) 45%,transparent 100%);mask-image:radial-gradient(circle 86px at var(--gx,-400px) var(--gy,-400px),#000 0%,rgba(0,0,0,.55) 45%,transparent 100%)}
.gu{fill:none;stroke:@INK@;stroke-width:3.4;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.gl{fill:none;stroke:@IVORY@;stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.dsh{stroke-dasharray:5 6}.soft{opacity:.6}
.fill{fill:@IVORY@;stroke:rgba(38,30,96,.8);stroke-width:1;vector-effect:non-scaling-stroke}
.sheen{fill:none;stroke:#fff;stroke-width:2.6;stroke-linecap:round;stroke-dasharray:70 930;vector-effect:non-scaling-stroke;animation:sh 3.6s linear infinite;filter:drop-shadow(0 0 4px rgba(255,240,190,.95))}
@keyframes sh{to{stroke-dashoffset:-1000}}
.pulse{transform-box:fill-box;transform-origin:center;animation:pl 2.6s ease-out infinite}
@keyframes pl{0%{transform:scale(1);opacity:.9}100%{transform:scale(2.6);opacity:0}}
.chip{position:absolute;display:flex;align-items:center;gap:6px;height:24px;padding:0 10px 0 7px;border-radius:999px;font:500 11.5px/1 Inter,sans-serif;color:#FFF9EC;white-space:nowrap;background:rgba(52,46,116,.62);border:1px solid rgba(255,255,255,.36);backdrop-filter:blur(10px) saturate(150%);box-shadow:inset 0 1px 0 rgba(255,255,255,.28),0 6px 14px -6px rgba(30,24,80,.7)}
.chip i{font:500 10px/1 'JetBrains Mono',monospace;color:#FFD98A;font-style:normal}
.p-above{transform:translate(-50%,calc(-100% - 8px))}.p-below{transform:translate(-50%,8px)}
.p-left{transform:translate(calc(-100% - 8px),-50%)}.p-right{transform:translate(8px,-50%)}.p-center{transform:translate(-50%,-50%)}
.tone{position:absolute;left:8px;top:50%;transform:translateY(-50%);width:28px;padding:8px 0;border-radius:14px;display:flex;flex-direction:column;align-items:center;gap:7px;background:rgba(52,46,116,.5);border:1px solid rgba(255,255,255,.34)}
.tone span{width:14px;height:14px;border-radius:50%;box-shadow:0 0 0 1px rgba(0,0,0,.35)}
details{margin:10px 4px 0;font-size:11px;color:#4F4986}pre{white-space:pre-wrap;max-height:160px;overflow:auto;font-size:10px}
@media (prefers-reduced-motion:reduce){.sheen,.pulse{animation:none}}
""".replace("@INK@", INK).replace("@IVORY@", IVORY)

JS = """
var LAYERS = window.LAYERS || {};
function setMode(m){document.querySelectorAll('.stage img').forEach(function(i){var k=i.dataset.layer;i.src=(m==='layer'&&LAYERS[k])?LAYERS[k]:LAYERS.photo;});
 document.querySelectorAll('.bar button').forEach(function(b){b.classList.toggle('on',b.dataset.m===m);});}
document.querySelectorAll('.bar button').forEach(function(b){b.addEventListener('click',function(){setMode(b.dataset.m);});});
setMode('layer');
document.querySelectorAll('.stage').forEach(function(t){
 function mv(e){var r=t.getBoundingClientRect();t.style.setProperty('--gx',(e.clientX-r.left)+'px');t.style.setProperty('--gy',(e.clientY-r.top)+'px');}
 t.addEventListener('pointermove',mv);t.addEventListener('pointerdown',mv);
 t.addEventListener('pointerleave',function(){t.style.setProperty('--gx','-400px');t.style.setProperty('--gy','-400px');});
});
"""

TONES = ["#FFF1D6", "#C9B79A", "#8C8A92", "#44507A", "#0E1738"]


def _both(shape: str, extra: str = "") -> str:
    return f'<g class="{extra}">{shape.replace("CLS", "gu")}{shape.replace("CLS", "gl")}</g>'


def _svg_for(step, W: float, H: float) -> tuple[str, str]:
    """(görünür katman, parlama katmanı için <g id>) SVG parçaları."""
    X = lambda x: round(x * W, 1)  # noqa: E731
    Y = lambda y: round(y * H, 1)  # noqa: E731
    out: list[str] = []
    hs = 14  # tutamaç boyutu (viewBox birimi)
    for it in step.items:
        cls = ("dsh " if it.style == "dashed" else "") + ("soft" if it.emphasis == "soft" else "")
        k = it.kind
        if k == "grid_thirds":
            d = f"M{X(1/3)} {Y(0.03)} V{Y(0.97)} M{X(2/3)} {Y(0.03)} V{Y(0.97)} M{X(0.03)} {Y(1/3)} H{X(0.97)} M{X(0.03)} {Y(2/3)} H{X(0.97)}"
            out.append(_both(f'<path class="CLS" d="{d}"/>', "soft"))
        elif k == "center_cross":
            cx, cy = it.center; rx, ry = it.radii
            d = f"M{X(cx-rx)} {Y(cy)} H{X(cx+rx)} M{X(cx)} {Y(cy-ry)} V{Y(cy+ry)}"
            out.append(_both(f'<path class="CLS" d="{d}"/>', cls))
        elif k == "contour_trace" and it.points:
            # 5d-2: gerçek dış hat; kesik+soft olan = kütle adımının basit şekli (ışıltısız)
            d = "M" + " L".join(f"{X(x)} {Y(y)}" for x, y in it.points)
            out.append(_both(f'<path class="CLS" d="{d}" pathLength="1000"/>', cls))
            if it.emphasis == "focus":
                out.append(f'<path class="sheen" d="{d}" pathLength="1000"/>')
        elif k in ("box_handles", "contour_trace", "measure_bracket", "shade_hatch", "corner_marks"):
            x0, y0, x1, y1 = it.bbox
            if k == "box_handles":
                out.append(_both(f'<rect class="CLS" x="{X(x0)}" y="{Y(y0)}" width="{X(x1-x0)}" height="{Y(y1-y0)}" rx="6"/>', cls))
                for hx, hy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                    out.append(f'<rect class="fill" x="{X(hx)-hs/2}" y="{Y(hy)-hs/2}" width="{hs}" height="{hs}"/>')
            elif k == "contour_trace":  # eski (noktasız) biçim: yalnız geriye uyumluluk için
                r = f'<rect class="CLS" x="{X(x0)}" y="{Y(y0)}" width="{X(x1-x0)}" height="{Y(y1-y0)}" rx="14" pathLength="1000"/>'
                out.append(_both(r, "dsh soft"))
                out.append(f'<rect class="sheen" x="{X(x0)}" y="{Y(y0)}" width="{X(x1-x0)}" height="{Y(y1-y0)}" rx="14" pathLength="1000"/>')
            elif k == "shade_hatch":
                pid = f"h{abs(hash((step.step_index, tuple(it.bbox))))}"
                out.append(f'<defs><pattern id="{pid}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><line x1="0" y1="0" x2="0" y2="6" stroke="rgba(255,246,230,.75)" stroke-width="1"/></pattern></defs>')
                out.append(f'<rect x="{X(x0)}" y="{Y(y0)}" width="{X(x1-x0)}" height="{Y(y1-y0)}" fill="url(#{pid})"/>')
                out.append(_both(f'<rect class="CLS" x="{X(x0)}" y="{Y(y0)}" width="{X(x1-x0)}" height="{Y(y1-y0)}" rx="6"/>', "dsh soft"))
            elif k == "corner_marks":
                L = 0.07
                d = (f"M{X(x0)} {Y(y0+L)} V{Y(y0)} H{X(x0+L*H/W)} M{X(x1-L*H/W)} {Y(y0)} H{X(x1)} V{Y(y0+L)} "
                     f"M{X(x1)} {Y(y1-L)} V{Y(y1)} H{X(x1-L*H/W)} M{X(x0+L*H/W)} {Y(y1)} H{X(x0)} V{Y(y1-L)}")
                out.append(_both(f'<path class="CLS" d="{d}"/>'))
            else:  # measure_bracket
                d = f"M{X(x0)} {Y(y0)-14} V{Y(y0)-22} H{X(x1)} V{Y(y0)-14} M{X(x0)} {Y(y1)+14} V{Y(y1)+22} H{X(x1)} V{Y(y1)+14}"
                out.append(_both(f'<path class="CLS" d="{d}"/>'))
        elif k == "fit_ellipse":
            cx, cy = it.center; rx, ry = it.radii
            out.append(_both(f'<ellipse class="CLS" cx="{X(cx)}" cy="{Y(cy)}" rx="{X(rx)}" ry="{Y(ry)}"/>', cls))
        elif k in ("axis_line", "horizon_line"):
            (a, b), (c, d_) = it.points
            out.append(_both(f'<path class="CLS" d="M{X(a)} {Y(b)} L{X(c)} {Y(d_)}"/>', cls))
        elif k == "light_arrow":
            (a, b), (c, d_) = it.points
            out.append(_both(f'<path class="CLS" d="M{X(a)} {Y(b)} L{X(c)} {Y(d_)}"/>'))
            import math
            ang = math.atan2(Y(d_) - Y(b), X(c) - X(a))
            px, py = X(c), Y(d_); s = 26
            pts = [(px, py), (px - s * math.cos(ang - .45), py - s * math.sin(ang - .45)), (px - s * math.cos(ang + .45), py - s * math.sin(ang + .45))]
            out.append('<polygon class="fill" points="' + " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts) + '"/>')
            out.append(_both(f'<circle class="CLS" cx="{X(a)}" cy="{Y(b)}" r="22" style="fill:rgba(255,226,140,.35)"/>'))
        elif k in ("focus_node", "check_nodes"):
            cx, cy = it.center
            if k == "check_nodes":
                out.append(_both(f'<circle class="CLS" cx="{X(cx)}" cy="{Y(cy)}" r="30" style="fill:rgba(52,46,116,.62)"/>'))
                out.append(_both(f'<path class="CLS" d="M{X(cx)-12} {Y(cy)} l9 9 l16 -18"/>'))
            else:
                out.append(f'<circle class="fill" cx="{X(cx)}" cy="{Y(cy)}" r="8"/>')
                out.append(f'<circle class="gl pulse" cx="{X(cx)}" cy="{Y(cy)}" r="14"/>')
    return "\n".join(out), ""


def _place_html(step) -> str:
    out = []
    for c in step.chips:
        idx = f"<i>{html.escape(c.index)}</i>" if c.index else ""
        out.append(f'<div class="chip p-{c.placement}" style="left:{c.anchor[0]*100:.2f}%;top:{c.anchor[1]*100:.2f}%">{idx}{html.escape(c.text)}</div>')
    for it in step.items:
        if it.kind == "measure_bracket" and it.text:
            x0, y0, x1, _ = it.bbox
            out.append(f'<div class="chip p-above" style="left:{(x0+x1)/2*100:.2f}%;top:{y0*100:.2f}%;margin-top:-22px">{html.escape(it.text)}</div>')
    if step.tone_strip:
        out.append('<div class="tone">' + "".join(f'<span style="background:{c}"></span>' for c in TONES) + "</div>")
    return "\n".join(out)


CARRY_TYPES = {"proportion", "block_in", "structure", "contour"}   # bu adımların yapı çizgileri sonraki adımlarda soluk kalır
CARRY_KINDS = {"contour_trace", "fit_ellipse", "axis_line", "horizon_line"}


def _carry(prev_steps) -> str:
    """Birikimli çizim: önceki adımların yapı çizgileri (etiketsiz, ışıltısız, soluk)."""
    from types import SimpleNamespace
    parts = []
    for ps in prev_steps:
        if ps.step_type not in CARRY_TYPES:
            continue
        keep = [it.model_copy(update={"emphasis": "normal"}) for it in ps.items if it.kind in CARRY_KINDS]
        if keep:
            parts.append(SimpleNamespace(items=keep, step_index=ps.step_index))
    return "".join(_svg_for(p, *_WH)[0] for p in parts)


_WH = (1000.0, 1000.0)


def _card(step, plan_step, img_uri: str, W: float, H: float, aspect: float, prev_steps=()) -> str:
    body, _ = _svg_for(step, W, H)
    prev = _carry(prev_steps) if step.step_type not in ("setup", "finish") else ""
    dim = ""
    if step.dim_outside:
        x0, y0, x1, y1 = step.dim_outside
        dim = (f'<defs><mask id="m{step.step_index}"><rect width="{W}" height="{H}" fill="#fff"/>'
               f'<rect x="{x0*W}" y="{y0*H}" width="{(x1-x0)*W}" height="{(y1-y0)*H}" rx="22" fill="#000"/></mask></defs>'
               f'<rect width="{W}" height="{H}" fill="rgba(46,38,110,.50)" mask="url(#m{step.step_index})"/>')
    gid = f"g{step.step_index}"
    svg = (f'<svg class="ovs" viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true">{dim}'
           f'<g class="prev">{prev}</g><g id="{gid}">{body}</g></svg>')
    glow = (f'<svg class="ovs glow" viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true"><use href="#{gid}"/></svg>'
            if step.proximity_glow else "")
    light = " light" if step.guide_layer.startswith("lineart") else ""  # beyaz çizgi katmanında fildişi görünmez -> kehribar
    return f"""<div class="card{light}"><div class="hd"><span class="tag">{html.escape(step.step_type.upper())}</span><span class="n">ADIM {step.step_index} · {html.escape(step.guide_layer)}</span></div>
<div class="stage" style="aspect-ratio:{aspect:.4f}"><img src="{img_uri}" data-layer="{html.escape(step.guide_layer)}" alt="">{svg}{glow}{_place_html(step)}</div>
<div class="title">{html.escape(plan_step.title)}</div><p class="ins">{html.escape(plan_step.instruction)}</p>
<details><summary>ham JSON</summary><pre>{html.escape(step.model_dump_json(indent=1))}</pre></details></div>"""


def _demo():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (900, 1100), (190, 180, 225))
    d = ImageDraw.Draw(im)
    for y in range(1100):
        t = y / 1100
        d.line([(0, y), (900, y)], fill=(int(150 + 90 * t), int(150 + 70 * t), int(215 - 60 * t)))
    d.ellipse((140, 160, 760, 1010), fill=(176, 150, 120)); d.ellipse((290, 330, 400, 430), fill=(40, 36, 80)); d.ellipse((500, 330, 610, 430), fill=(40, 36, 80))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=88)
    O = lambda i, r, l, b: NS(id=f"obj_{i}", role=r, label=l, bbox=b)  # noqa: E731
    an = NS(image_type="animal", composition=NS(focal_point=(0.38, 0.37)), lighting=NS(direction="soft from the left"), perspective=NS(),
            objects=[O(1, "primary", "tabby cat", [.14, .14, .84, .92]), O(2, "secondary", "left eye", [.32, .30, .45, .40]), O(3, "secondary", "right eye", [.55, .30, .68, .40])])
    types = ["setup", "proportion", "block_in", "structure", "contour", "detail", "value", "finish"]
    ids = [[], ["obj_1"], ["obj_1"], ["obj_1"], ["obj_1"], ["obj_2"], ["obj_1"], []]
    steps = [Step(index=i + 1, title=t.replace("_", " ").title(), instruction=f"Örnek talimat ({t}).", step_type=t,
                  guide_layer=DEFAULT_LAYER[t], focus_object_ids=ids[i], tip="", common_mistake="") for i, t in enumerate(types)]
    plan = Plan(level="intermediate", technique="pencil", language="tr", mode="subject", source="ai", summary="demo", materials=["x"], steps=steps)
    return plan, an, buf.getvalue(), "demo"


def _jpeg_uri(arr) -> str:
    from PIL import Image
    im = Image.fromarray(arr)
    im.thumbnail((900, 900))
    buf = io.BytesIO(); im.convert("RGB").save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def _value_preview(rgb):
    """Önizleme için 5 tonlu değer haritası (koyu indigo -> krem). Uygulamada value_map.py kullanılır."""
    import numpy as np
    from app.vision.preprocess import to_gray
    g = to_gray(rgb).astype("float32")
    lo, hi = np.percentile(g, 2), np.percentile(g, 98)
    q = np.clip(((g - lo) / max(1.0, hi - lo) * 5).astype(int), 0, 4)
    pal = np.array([[14, 23, 56], [68, 80, 122], [140, 138, 146], [201, 183, 154], [255, 241, 214]], dtype="uint8")
    return pal[q]


def _layer_uris(rgb, focus=None) -> dict:
    """Uygulamadaki katman adları -> görsel (data URI). focus: ana nesne kutusu -> çizgi katmanı özneye odaklanır."""
    from app.vision.contour import subject_mask
    from app.vision.focus import focus_layer
    from app.vision.lineart import line_art
    from app.vision.preprocess import faded_reference, resize_max_side
    small = resize_max_side(rgb, 1000)
    mask = subject_mask(small, focus) if focus else None
    _line = line_art
    line_art = lambda img, d: focus_layer(_line(img, d), mask)  # noqa: E731
    gray3 = lambda a: a if a.ndim == 3 else __import__("numpy").stack([a] * 3, axis=-1)  # noqa: E731
    return {
        "photo": _jpeg_uri(small),
        "faded_reference": _jpeg_uri(faded_reference(small)),
        "lineart_main": _jpeg_uri(gray3(line_art(small, "main"))),
        "lineart_detail": _jpeg_uri(gray3(line_art(small, "detail"))),
        "value_map": _jpeg_uri(_value_preview(small)),
        "none": _jpeg_uri(small),
    }


def _load_wrapped(path: str, key: str) -> dict:
    """Duz JSON ya da kayit zarfi ({"meta":..., key: {...}}) okur; icteki nesneyi dondurur."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "meta" in data and key in data:
        inner = data[key]
        if not isinstance(inner, dict):
            raise SystemExit(f"{path}: zarfta '{key}' bos (status={data.get('status')}). Baska bir dosya sec.")
        return inner
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan"); ap.add_argument("--analysis"); ap.add_argument("--image")
    ap.add_argument("--demo", action="store_true"); ap.add_argument("--out", default="outputs/overlay_preview")
    ap.add_argument("--no-contour", action="store_true", help="görüntü işleme konturunu kapat")
    a = ap.parse_args()
    if a.demo:
        plan, analysis, img_bytes, name = _demo()
    else:
        if not (a.plan and a.analysis and a.image):
            print("Gerekli: --plan, --analysis, --image  (ya da --demo)"); return 2
        from app.ai.schemas.analysis import Analysis
        plan = Plan.model_validate(_load_wrapped(a.plan, "plan"))
        analysis = Analysis.model_validate(_load_wrapped(a.analysis, "analysis"))
        img_bytes = Path(a.image).read_bytes(); name = Path(a.plan).stem
    from app.vision.preprocess import load_image
    rgb = load_image(io.BytesIO(img_bytes))  # EXIF yönü düzeltilmiş (tarayıcı da öyle gösterir)
    h, w = rgb.shape[:2]
    contours = {}
    if not a.no_contour:
        from app.vision.contour import trace_objects
        contours = trace_objects(rgb, contour_targets(plan, analysis))
        print(f"Kontur: {len(contours)} nesne izlendi " + (str(sorted(contours)) if contours else "(güvenilir kontur yok)"))
    persp = None
    if needs_perspective(analysis):
        from app.vision.perspective import vanishing_point
        persp = vanishing_point(rgb)
        print("Perspektif: " + (f"kaçış noktası {persp['vp']} (destek {persp['support']})" if persp else "bulunamadı"))
    pack = build_overlays(plan, analysis, contours, persp)
    W = 1000.0; H = round(W * h / w, 1)
    global _WH
    _WH = (W, H)
    layers = _layer_uris(rgb, focus_box(analysis))
    uri = layers["photo"]
    cards = "\n".join(_card(so, ps, uri, W, H, w / h, pack.steps[:i])
                      for i, (so, ps) in enumerate(zip(pack.steps, plan.steps)))
    page = (f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Rehber önizleme</title><style>{CSS}</style></head><body>'
            f'<h1>Rehber önizleme · {html.escape(name)}</h1><div class="sub">Parmağını/imleci çizgilere yaklaştır: yakındaki çizgiler ışır. '
            f'Soluk çizgiler önceki adımlardan kalanlardır.</div>'
            f'<div class="bar"><button data-m="layer">Uygulamadaki katman</button><button data-m="photo">Fotoğraf</button></div>'
            f'<div class="grid">{cards}</div><script>window.LAYERS={json.dumps(layers)};</script><script>{JS}</script></body></html>')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.html").write_text(page, encoding="utf-8")
    (out / f"{name}.overlay.json").write_text(pack.model_dump_json(indent=2), encoding="utf-8")
    print(f"Yazıldı: {out / (name + '.html')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
