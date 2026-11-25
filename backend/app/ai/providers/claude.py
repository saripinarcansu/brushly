"""Claude adaptörü (Anthropic Python SDK, `anthropic` paketi).

Resmi doküman (2026-11-25'te kontrol edildi):
  - Yapılandırılmış çıktı: messages.create(..., output_config={"format": {"type": "json_schema", "schema": ...}})
    Beta başlığı gerekmez. Desteklenmeyen kısıtlar (maxItems, minimum ...) `anthropic.transform_schema` ile
    açıklamaya taşınır; asıl kontrolü zaten bizim doğrulayıcılarımız yapar.
  - Claude Haiku 5.5: kimlik `claude-haiku-5-5`, görsel girişi var, düşünme (adaptive) varsayılan olarak açık,
    `effort` varsayılanı medium. temperature/top_p/top_k gönderilmez.
  - stop_reason "refusal" -> model işlemeyi reddetti; "max_tokens" -> cevap yarım kaldı.
Düşünme tokenları Anthropic'te çıkış tokenlarının içinde sayılır (ayrı alan yok).
"""
from __future__ import annotations

import base64
import io
import json
import time
from typing import Sequence

import anthropic
from PIL import Image
from pydantic import BaseModel

from .base import AIError, AIProvider, AIResult, ImagePart, Usage

MAX_TOKENS = 16000  # düşünme de bu sınıra dahil

# Kutu biçimi. Komutlarımız kutuyu Gemini'nin alıştığı "0-1000 ölçeği" ile ister. Claude kutuyu görselin
# PİKSEL koordinatlarıyla daha isabetli verebilir. box_mode="pixel": tek görselli isteklerde (analiz) Claude'a
# görselin boyutu söylenir, kutu pikselle istenir ve cevap burada yine 0-1000'e çevrilir.
# Uygulamanın geri kalanı hiçbir fark görmez.
_NORM_RULE = "with integers from 0 to 1000, relative to the whole image (0,0 = top-left, 1000,1000 = bottom-right)"
_PIXEL_DESC = "[ymin, xmin, ymax, xmax] in PIXEL coordinates of the image (0,0 = top-left corner)."


def _limit_arrays(text: str, schema: type[BaseModel]) -> str:
    """Claude'un dil bilgisi (grammar) dizi uzunluğu sınırını (maxItems) zorlayamıyor; sınır yalnız açıklamaya
    yazılıyor. Gemini bu sınırı kendisi uygular. Aynı davranış için fazla öğeler burada kırpılır
    (ör. bir adımda en fazla 3 odak nesnesi, en fazla 10 nesne). Böylece gereksiz "yeniden sor" olmaz."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return text
    js = schema.model_json_schema()
    defs = js.get("$defs", {})

    def resolve(sc):
        while isinstance(sc, dict) and "$ref" in sc:
            sc = defs.get(sc["$ref"].split("/")[-1], {})
        return sc or {}

    def walk(node, sc):
        sc = resolve(sc)
        if isinstance(node, dict):
            props = sc.get("properties", {})
            return {k: walk(v, props.get(k, {})) for k, v in node.items()}
        if isinstance(node, list):
            limit = sc.get("maxItems")
            items = node[:limit] if isinstance(limit, int) else node
            return [walk(x, sc.get("items", {})) for x in items]
        return node
    return json.dumps(walk(data, js), ensure_ascii=False)


def _image_size(data: bytes) -> tuple[int, int] | None:
    try:
        with Image.open(io.BytesIO(data)) as im:
            return im.size
    except Exception:
        return None


def _pixel_schema(schema: dict) -> dict:
    """Şemadaki box_2d açıklamalarını "piksel" olarak değiştirir (kopya üzerinde)."""
    def walk(n):
        if isinstance(n, dict):
            out = {}
            for k, v in n.items():
                if k == "box_2d" and isinstance(v, dict):
                    v = {**v, "description": _PIXEL_DESC}
                out[k] = walk(v)
            return out
        if isinstance(n, list):
            return [walk(x) for x in n]
        return n
    return walk(schema)


def _boxes_to_norm(text: str, w: int, h: int) -> str:
    """Cevaptaki piksel kutularını [ymin,xmin,ymax,xmax] 0-1000 ölçeğine çevirir."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return text  # bozuk JSON: doğrulayıcı yakalar, yeniden sorar

    def conv(b):
        if not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)):
            return b
        y0, x0, y1, x1 = b
        f = lambda v, size: int(round(min(1000, max(0, v * 1000 / size))))
        return [f(y0, h), f(x0, w), f(y1, h), f(x1, w)]

    def walk(n):
        if isinstance(n, dict):
            return {k: (conv(v) if k == "box_2d" else walk(v)) for k, v in n.items()}
        if isinstance(n, list):
            return [walk(x) for x in n]
        return n
    return json.dumps(walk(data), ensure_ascii=False)


def _map_error(exc: Exception) -> AIError:
    msg = str(getattr(exc, "message", "") or exc)[:400]
    if isinstance(exc, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)):
        return AIError("auth", msg)
    if isinstance(exc, anthropic.RateLimitError):
        retry = None
        resp = getattr(exc, "response", None)
        if resp is not None:
            try:
                retry = float(resp.headers.get("retry-after", ""))
            except ValueError:
                retry = None
        return AIError("rate_limit", msg, retry)
    if isinstance(exc, anthropic.BadRequestError) and "credit balance" in msg.lower():
        # Kredi bitti: işi durdurmak için kota hatası gibi davranılır
        return AIError("daily_quota", "Anthropic kredisi yetersiz (Console > Plans & Billing). " + msg)
    if isinstance(exc, (anthropic.InternalServerError, anthropic.APIConnectionError, anthropic.APITimeoutError)):
        return AIError("server", msg)
    status = getattr(exc, "status_code", None)
    if status is not None and status >= 500:  # 529 overloaded dahil
        return AIError("server", msg)
    return AIError("other", msg)


class ClaudeProvider(AIProvider):
    def __init__(self, api_key: str, model: str = "claude-haiku-5-5", thinking_level: str | None = None,
                 box_mode: str = "pixel"):
        # max_retries=0: yeniden deneme kararını bizim servislerimiz veriyor (Gemini ile aynı davranış)
        self._client = anthropic.Anthropic(api_key=api_key, max_retries=0, timeout=120.0)
        self.model = model
        self._thinking_level = thinking_level
        self._schemas: dict[tuple, dict] = {}
        self._box_mode = box_mode  # "pixel" (varsayılan; lab ölçümü 2026-11-25: kutular çok daha isabetli) | "norm"

    def _schema(self, schema: type[BaseModel], pixel: bool = False) -> dict:
        key = (schema, pixel)
        if key not in self._schemas:
            js = anthropic.transform_schema(schema)
            self._schemas[key] = _pixel_schema(js) if pixel else js
        return self._schemas[key]

    def _options(self) -> dict:
        """--thinking: minimal = düşünme kapalı (en hızlı/ucuz); low/medium/high = effort seviyesi."""
        lvl = self._thinking_level
        if lvl is None:
            return {}
        if lvl == "minimal":
            return {"thinking": {"type": "disabled"}, "effort": "low"}
        return {"effort": lvl}

    def generate_structured(
        self, *, system: str, prompt: str, images: Sequence[ImagePart], schema: type[BaseModel]
    ) -> AIResult:
        # Resmi öneri: görseller metinden ÖNCE; birden çok görselde "IMAGE 1:" gibi etiketlenir
        # (komutlarımız görsellere IMAGE 1 / IMAGE 2 diye atıf yapıyor).
        size = None
        if self._box_mode == "pixel" and len(images) == 1 and "box_2d" in json.dumps(self._schema(schema)):
            size = _image_size(images[0].data)
        if size:
            w, h = size
            system = system.replace(_NORM_RULE, f"in PIXEL coordinates of the image ({w} x {h} pixels; 0,0 = top-left)")
            prompt = (f"{prompt}\n\nCOORDINATES: the image is {w} pixels wide and {h} pixels high. Write every box_2d as "
                      f"[ymin, xmin, ymax, xmax] in pixels of this image (x from 0 to {w}, y from 0 to {h}), "
                      "tight around the object. This overrides any 0-1000 instruction.")

        content: list[dict] = []
        for n, img in enumerate(images, start=1):
            if len(images) > 1:
                content.append({"type": "text", "text": f"IMAGE {n}:"})
            content.append({"type": "image", "source": {
                "type": "base64", "media_type": img.mime_type, "data": base64.b64encode(img.data).decode()}})
        content.append({"type": "text", "text": prompt})

        opts = self._options()
        output_config: dict = {"format": {"type": "json_schema", "schema": self._schema(schema, pixel=bool(size))}}
        if "effort" in opts:
            output_config["effort"] = opts["effort"]
        kwargs: dict = {}
        if "thinking" in opts:
            kwargs["thinking"] = opts["thinking"]
        if system:
            kwargs["system"] = system

        start = time.perf_counter()
        try:
            resp = self._client.messages.create(
                model=self.model, max_tokens=MAX_TOKENS,
                messages=[{"role": "user", "content": content}],
                output_config=output_config, **kwargs,
            )
        except anthropic.APIError as exc:
            raise _map_error(exc) from exc
        latency = time.perf_counter() - start

        if resp.stop_reason == "refusal":
            raise AIError("blocked", "Model bu isteği işlemedi (refusal).")
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        if not text:
            raise AIError("blocked", f"Boş yanıt (stop_reason={resp.stop_reason}).")
        # max_tokens ile yarım kalan JSON'u doğrulayıcı yakalar ve bir kez daha sorar
        if size:
            text = _boxes_to_norm(text, *size)
        text = _limit_arrays(text, schema)

        u = resp.usage
        cache_in = (getattr(u, "cache_read_input_tokens", 0) or 0) + (getattr(u, "cache_creation_input_tokens", 0) or 0)
        usage = Usage(input_tokens=(u.input_tokens or 0) + cache_in, output_tokens=u.output_tokens or 0)
        return AIResult(text=text, usage=usage, model=self.model, latency_s=latency)
