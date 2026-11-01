"""Nesne adlarını çip etiketleri için Türkçeleştirir.

Stage 1 nesne adlarını İngilizce verir ("left eye", "hanging lantern").
Burada küçük bir sözlük var: TÜM sözcükler biliniyorsa Türkçe ad döner, biri bile bilinmiyorsa
özgün ad aynen kalır (yarım çeviri, yanlış çeviriden kötüdür).

KALICI ÇÖZÜM (Phase 6): Stage 1 çıktısına `label_tr` eklemek. Şimdilik mimariye dokunmuyoruz.
"""
PHRASES = {
    "cobblestone street": "arnavut kaldırımlı sokak",
    "hanging lantern": "asılı fener",
    "tabby cat": "tekir kedi",
}

WORDS = {
    # canlılar
    "cat": "kedi", "dog": "köpek", "bird": "kuş", "horse": "at", "fish": "balık", "rabbit": "tavşan",
    "deer": "geyik", "lion": "aslan", "elephant": "fil", "cow": "inek", "sheep": "koyun", "duck": "ördek",
    "owl": "baykuş", "butterfly": "kelebek", "person": "kişi", "tabby": "tekir",
    # vücut
    "face": "yüz", "head": "baş", "eye": "göz", "eyes": "gözler", "nose": "burun", "mouth": "ağız",
    "ear": "kulak", "ears": "kulaklar", "hand": "el", "hands": "eller", "arm": "kol", "leg": "bacak",
    "legs": "bacaklar", "body": "gövde", "tail": "kuyruk", "wing": "kanat", "beak": "gaga", "paw": "pati",
    "fur": "tüy", "whiskers": "bıyıklar", "hair": "saç", "beard": "sakal",
    # bitkiler / doğa
    "flower": "çiçek", "rose": "gül", "tree": "ağaç", "trees": "ağaçlar", "leaf": "yaprak", "leaves": "yapraklar",
    "branch": "dal", "petal": "taç yaprağı", "petals": "taç yaprakları", "stem": "sap", "plant": "bitki",
    "bush": "çalı", "grass": "çimen", "rock": "kaya", "rocks": "kayalar", "stone": "taş", "mountain": "dağ",
    "mountains": "dağlar", "hill": "tepe", "lake": "göl", "river": "nehir", "sea": "deniz", "sky": "gökyüzü",
    "cloud": "bulut", "clouds": "bulutlar", "sun": "güneş", "moon": "ay", "star": "yıldız", "field": "tarla",
    "forest": "orman", "path": "patika", "shell": "kabuk",
    # yapılar
    "house": "ev", "building": "bina", "buildings": "binalar", "facade": "cephe", "window": "pencere",
    "door": "kapı", "gate": "kapı", "roof": "çatı", "street": "sokak", "road": "yol", "bridge": "köprü",
    "wall": "duvar", "tower": "kule", "church": "kilise", "mosque": "cami", "minaret": "minare",
    "dome": "kubbe", "chimney": "baca", "balcony": "balkon", "fence": "çit", "stairs": "merdiven",
    "steps": "basamaklar", "statue": "heykel", "bench": "bank",
    # nesneler
    "pear": "armut", "apple": "elma", "cup": "fincan", "mug": "kupa", "bottle": "şişe", "glass": "bardak",
    "vase": "vazo", "table": "masa", "chair": "sandalye", "book": "kitap", "lantern": "fener", "lamp": "lamba",
    "candle": "mum", "basket": "sepet", "bowl": "kase", "plate": "tabak", "fruit": "meyve", "fruits": "meyveler",
    "bread": "ekmek", "umbrella": "şemsiye", "hat": "şapka", "shirt": "gömlek", "dress": "elbise",
    "shoe": "ayakkabı", "bag": "çanta", "pot": "saksı", "boat": "tekne", "ship": "gemi", "car": "araba",
    "bicycle": "bisiklet", "sphere": "küre", "ball": "top",
    # sıfat / konum
    "left": "sol", "right": "sağ", "top": "üst", "bottom": "alt", "upper": "üst", "lower": "alt",
    "small": "küçük", "large": "büyük", "big": "büyük", "tall": "uzun", "old": "eski", "hanging": "asılı",
    "white": "beyaz", "black": "siyah", "round": "yuvarlak", "main": "ana", "center": "orta", "central": "orta",
    "front": "ön", "back": "arka", "side": "yan", "background": "arka plan", "foreground": "ön plan",
    "shadow": "gölge", "reflection": "yansıma",
}


def localize_label(label: str, language: str) -> str:
    text = (label or "").strip()
    if language != "tr" or not text:
        return text
    low = text.lower()
    if low in PHRASES:
        return PHRASES[low]
    parts = low.replace("-", " ").split()
    out = []
    for p in parts:
        if p in ("the", "a", "an"):
            continue
        if p not in WORDS:
            return text  # bilinmeyen sözcük: özgün adı koru
        out.append(WORDS[p])
    return " ".join(out) if out else text
