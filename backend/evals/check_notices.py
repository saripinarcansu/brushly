"""Adım 6.4 — yükleme uyarısı kontrolü (AI çağırmaz).  Çalıştır: python -m evals.check_notices   (son satır: TAMAM)"""
import sys

from app.core.notices import TIERS, UPLOAD_NOTICE, upload_allowed, upload_notice


def main() -> int:
    fails = []
    for tier in TIERS:
        for lang in ("tr", "en"):
            n = upload_notice(tier, lang)
            if not (n["title"] and n["body"] and n["confirm"]):
                fails.append(f"{tier}/{lang}: boş alan")
        if set(UPLOAD_NOTICE[tier]["tr"]) != set(UPLOAD_NOTICE[tier]["en"]):
            fails.append(f"{tier}: TR ve EN alanları farklı")
    lab_tr = upload_notice("free_lab", "tr")
    if "18" not in lab_tr["body"] or "Google" not in lab_tr["body"]:
        fails.append("free_lab metni 18 yaş ve Google bilgisini içermeli")
    if len(lab_tr["bullets"]) < 3:
        fails.append("free_lab metninde 3 madde olmalı")
    checks = [
        (upload_allowed("free_lab", False), False, "free_lab + onaysız -> RED"),
        (upload_allowed("free_lab", True), True, "free_lab + onaylı -> kabul"),
        (upload_allowed("paid", False), True, "paid -> onay gerekmez"),
        (upload_allowed("bilinmeyen", False), False, "bilinmeyen katman -> en sıkı kural"),
        (upload_notice("bilinmeyen", "de")["tier"], "free_lab", "bilinmeyen katman/dil -> free_lab, İngilizce"),
    ]
    for got, want, name in checks:
        print(f"  {'✓' if got == want else '✗'} {name}")
        if got != want:
            fails.append(name)
    print("\n".join(f"  ✗ {f}" for f in fails if not f.endswith(("RED", "kabul", "gerekmez", "kural", "İngilizce"))))
    print("TAMAM" if not fails else f"BAŞARISIZ ({len(fails)})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
