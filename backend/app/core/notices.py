"""Adım 6.4 — Görsel yükleme uyarısı (kullanıcıya ilk yüklemeden ÖNCE gösterilir).

Hangi metnin gösterileceğini yapay zekâ katmanı belirler:
  "free_lab" : ücretsiz katman. Google içeriği ürün geliştirmede kullanabilir, insanlar inceleyebilir.
               YALNIZ 18 yaş üstü deneme kullanıcıları içindir (Gemini API koşulları). Onay ("Anladım") ZORUNLU.
  "paid"     : ücretli katman (Phase 6). İçerik ürün geliştirmede kullanılmaz. Bilgilendirme yeterli.
Flutter yükleme ekranı (Phase 2/3) metni buradan alır; sunucu da onaysız yüklemeyi reddeder (upload_allowed).

DİKKAT: Bu metinler hukuki metin değildir. Uygulama yayına girmeden önce (özellikle çocuk kullanıcılar
hedeflendiği için: KVKK/GDPR/COPPA, veli onayı) bir hukukçuya gözden geçirtilmelidir.
"""
from __future__ import annotations

TIERS = ("free_lab", "paid")

UPLOAD_NOTICE: dict[str, dict[str, dict]] = {
    "free_lab": {
        "tr": {
            "title": "Yüklemeden önce bir bilgi",
            "body": ("Bu deneme sürümü yalnızca 18 yaş üstü test kullanıcıları içindir. Görselin, Google'ın yapay zekâ "
                     "hizmetiyle analiz edilir. Google bu hizmette gönderilen görselleri ürünlerini geliştirmek için "
                     "kullanabilir ve görseller insanlarca incelenebilir."),
            "bullets": [
                "Kendi ya da başkalarının yüzünü içeren, kişisel veya hassas fotoğraf yükleme.",
                "Belge, ekran görüntüsü, kimlik ya da adres içeren görsel yükleme.",
                "Çizmek istediğin manzara, nesne, hayvan ya da telifsiz referans görselleri kullan.",
            ],
            "confirm": "Anladım, devam et",
        },
        "en": {
            "title": "Before you upload",
            "body": ("This test version is only for testers aged 18 or over. Your image is analyzed by Google's AI "
                     "service. Google may use images sent to this service to improve its products, and people may "
                     "review them."),
            "bullets": [
                "Do not upload personal or sensitive photos, including your own or other people's faces.",
                "Do not upload documents, screenshots, IDs or anything showing an address.",
                "Use landscapes, objects, animals or royalty-free reference images you want to draw.",
            ],
            "confirm": "I understand, continue",
        },
    },
    "paid": {
        "tr": {
            "title": "Görselin nasıl kullanılır?",
            "body": ("Görselin yalnızca sana özel çizim dersini hazırlamak için işlenir ve yapay zekâ hizmetini "
                     "geliştirmek için kullanılmaz. Dersler yapay zekâ yardımıyla hazırlanır."),
            "bullets": [],
            "confirm": "Devam et",
        },
        "en": {
            "title": "How is your image used?",
            "body": ("Your image is processed only to prepare your personal drawing lesson and is not used to improve "
                     "the AI service. Lessons are prepared with the help of AI."),
            "bullets": [],
            "confirm": "Continue",
        },
    },
}

# Onay ("Anladım") zorunlu mu?
ACK_REQUIRED = {"free_lab": True, "paid": False}


def upload_notice(tier: str, language: str) -> dict:
    """Yükleme ekranında gösterilecek metin. Bilinmeyen katman -> en sıkı olan (free_lab)."""
    tier = tier if tier in UPLOAD_NOTICE else "free_lab"
    texts = UPLOAD_NOTICE[tier]
    return {"tier": tier, "ack_required": ACK_REQUIRED[tier], **texts.get(language, texts["en"])}


def upload_allowed(tier: str, acknowledged: bool) -> bool:
    """Sunucu tarafı kural: onay gereken katmanda, onaysız yükleme kabul edilmez."""
    tier = tier if tier in ACK_REQUIRED else "free_lab"
    return acknowledged or not ACK_REQUIRED[tier]
