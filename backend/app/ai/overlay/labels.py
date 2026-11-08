"""Nesne adlarını çip etiketleri için Türkçeleştirir.

Stage 1 nesne adlarını İngilizce verir ("left eye", "hanging lantern").
Burada bir sözlük var (2026-11-08'de gerçek sunucu derslerindeki eksiklerle genişletildi): TÜM sözcükler biliniyorsa Türkçe ad döner, biri bile bilinmiyorsa
özgün ad aynen kalır (yarım çeviri, yanlış çeviriden kötüdür).

KALICI ÇÖZÜM (Phase 6): Stage 1 çıktısına `label_tr` eklemek. Şimdilik mimariye dokunmuyoruz.
"""
PHRASES = {
    "cobblestone street": "arnavut kaldırımlı sokak",
    "hanging lantern": "asılı fener",
    "tabby cat": "tekir kedi",
    # 2026-11-08: Türkçede ad tamlaması kelime kelime çevrilemez ("shoe tree" -> "ayakkabı ağaç" olurdu)
    "shoe tree": "ayakkabı kalıbı", "shoe trees": "ayakkabı kalıpları", "shoe laces": "ayakkabı bağcıkları",
    "mountain range": "sıradağlar", "mountain peak": "dağ zirvesi", "snowy peak": "karlı zirve",
    "forested base": "ormanlık etekler", "alleyway scene": "ara sokak", "street lamp": "sokak lambası",
    "street light": "sokak lambası", "tree trunk": "ağaç gövdesi", "coffee cup": "kahve fincanı",
    "tea cup": "çay fincanı", "door handle": "kapı kolu", "window frame": "pencere çerçevesi",
    "picture frame": "resim çerçevesi", "table cloth": "masa örtüsü", "cutting board": "kesme tahtası",
    "glass vase": "cam vazo", "glass bottle": "cam şişe", "glass jar": "cam kavanoz", "glass bowl": "cam kase",
    "teddy bear": "oyuncak ayı", "fire hydrant": "yangın musluğu", "traffic light": "trafik lambası",
}

WORDS = {
    # canlılar
    "cat": "kedi", "dog": "köpek", "bird": "kuş", "horse": "at", "fish": "balık", "rabbit": "tavşan",
    "deer": "geyik", "lion": "aslan", "elephant": "fil", "cow": "inek", "sheep": "koyun", "duck": "ördek",
    "owl": "baykuş", "butterfly": "kelebek", "person": "kişi", "tabby": "tekir",
    "kitten": "yavru kedi", "puppy": "yavru köpek", "bear": "ayı", "fox": "tilki", "wolf": "kurt", "tiger": "kaplan",
    "giraffe": "zürafa", "zebra": "zebra", "monkey": "maymun", "squirrel": "sincap", "mouse": "fare",
    "frog": "kurbağa", "turtle": "kaplumbağa", "snake": "yılan", "chicken": "tavuk", "hen": "tavuk",
    "rooster": "horoz", "parrot": "papağan", "eagle": "kartal", "swan": "kuğu", "pigeon": "güvercin",
    "insect": "böcek", "bee": "arı", "dragon": "ejderha", "dinosaur": "dinozor",
    "child": "çocuk", "girl": "kız", "woman": "kadın", "man": "adam", "baby": "bebek", "people": "insanlar",
    "figure": "figür",
    # vücut
    "face": "yüz", "head": "baş", "eye": "göz", "eyes": "gözler", "nose": "burun", "mouth": "ağız",
    "ear": "kulak", "ears": "kulaklar", "hand": "el", "hands": "eller", "arm": "kol", "leg": "bacak",
    "legs": "bacaklar", "body": "gövde", "tail": "kuyruk", "wing": "kanat", "beak": "gaga", "paw": "pati",
    "fur": "tüy", "whiskers": "bıyıklar", "hair": "saç", "beard": "sakal",
    "lip": "dudak", "lips": "dudaklar", "eyebrow": "kaş", "eyebrows": "kaşlar", "cheek": "yanak", "chin": "çene",
    "neck": "boyun", "shoulder": "omuz", "shoulders": "omuzlar", "finger": "parmak", "fingers": "parmaklar",
    "foot": "ayak", "feet": "ayaklar", "torso": "gövde", "horn": "boynuz", "horns": "boynuzlar", "mane": "yele",
    "claw": "pençe", "claws": "pençeler", "teeth": "dişler", "pupil": "gözbebeği",
    # bitkiler / doğa
    "flower": "çiçek", "rose": "gül", "tree": "ağaç", "trees": "ağaçlar", "leaf": "yaprak", "leaves": "yapraklar",
    "branch": "dal", "petal": "taç yaprağı", "petals": "taç yaprakları", "stem": "sap", "plant": "bitki",
    "bush": "çalı", "grass": "çimen", "rock": "kaya", "rocks": "kayalar", "stone": "taş", "mountain": "dağ",
    "mountains": "dağlar", "hill": "tepe", "lake": "göl", "river": "nehir", "sea": "deniz", "sky": "gökyüzü",
    "cloud": "bulut", "clouds": "bulutlar", "sun": "güneş", "moon": "ay", "star": "yıldız", "field": "tarla",
    "forest": "orman", "path": "patika", "shell": "kabuk",
    "foliage": "yeşillik", "flowers": "çiçekler", "sunflower": "ayçiçeği", "tulip": "lale", "daisy": "papatya",
    "cactus": "kaktüs", "mushroom": "mantar", "wave": "dalga", "waves": "dalgalar", "beach": "plaj", "sand": "kum",
    "snow": "kar", "ice": "buz", "water": "su", "waterfall": "şelale", "island": "ada", "valley": "vadi",
    "horizon": "ufuk", "sunset": "gün batımı", "rainbow": "gökkuşağı", "ground": "zemin", "soil": "toprak",
    "branches": "dallar", "trunk": "gövde", "roots": "kökler", "pine": "çam", "moss": "yosun", "peak": "zirve",
    "peaks": "zirveler", "range": "sıra",
    # yapılar
    "house": "ev", "building": "bina", "buildings": "binalar", "facade": "cephe", "window": "pencere",
    "door": "kapı", "gate": "kapı", "roof": "çatı", "street": "sokak", "road": "yol", "bridge": "köprü",
    "wall": "duvar", "tower": "kule", "church": "kilise", "mosque": "cami", "minaret": "minare",
    "dome": "kubbe", "chimney": "baca", "balcony": "balkon", "fence": "çit", "stairs": "merdiven",
    "steps": "basamaklar", "statue": "heykel", "bench": "bank",
    "alley": "ara sokak", "alleyway": "ara sokak", "lighthouse": "deniz feneri", "castle": "kale",
    "temple": "tapınak", "arch": "kemer", "column": "sütun", "columns": "sütunlar", "pillar": "sütun",
    "sign": "tabela", "pole": "direk", "city": "şehir", "windows": "pencereler", "doors": "kapılar",
    "roofs": "çatılar", "houses": "evler", "scene": "manzara", "view": "manzara",
    # nesneler
    "pear": "armut", "apple": "elma", "cup": "fincan", "mug": "kupa", "bottle": "şişe", "glass": "bardak",
    "vase": "vazo", "table": "masa", "chair": "sandalye", "book": "kitap", "lantern": "fener", "lamp": "lamba",
    "candle": "mum", "basket": "sepet", "bowl": "kase", "plate": "tabak", "fruit": "meyve", "fruits": "meyveler",
    "bread": "ekmek", "umbrella": "şemsiye", "hat": "şapka", "shirt": "gömlek", "dress": "elbise",
    "shoe": "ayakkabı", "bag": "çanta", "pot": "saksı", "boat": "tekne", "ship": "gemi", "car": "araba",
    "bicycle": "bisiklet", "sphere": "küre", "ball": "top",
    "sneaker": "spor ayakkabı", "sneakers": "spor ayakkabılar", "shoes": "ayakkabılar", "boot": "bot",
    "boots": "botlar", "laces": "bağcıklar", "shoelace": "bağcık", "shoelaces": "bağcıklar", "sole": "taban",
    "heel": "topuk", "teapot": "çaydanlık", "kettle": "çaydanlık", "jug": "sürahi", "pitcher": "sürahi",
    "spoon": "kaşık", "fork": "çatal", "knife": "bıçak", "box": "kutu", "clock": "saat", "guitar": "gitar",
    "piano": "piyano", "pen": "kalem", "pencil": "kalem", "key": "anahtar", "toy": "oyuncak", "phone": "telefon",
    "glasses": "gözlük", "scarf": "atkı", "jacket": "ceket", "coat": "palto", "sweater": "kazak", "tunic": "tunik",
    "skirt": "etek", "pants": "pantolon", "trousers": "pantolon", "sock": "çorap", "socks": "çoraplar",
    "cushion": "yastık", "pillow": "yastık", "sofa": "kanepe", "bed": "yatak", "mirror": "ayna",
    "frame": "çerçeve", "painting": "tablo", "curtain": "perde", "rug": "halı", "carpet": "halı",
    "jar": "kavanoz", "tray": "tepsi", "teacup": "çay fincanı", "saucer": "fincan tabağı", "handle": "kulp",
    # yiyecek
    "plum": "erik", "plums": "erikler", "grape": "üzüm", "grapes": "üzümler", "lemon": "limon",
    "lemons": "limonlar", "banana": "muz", "bananas": "muzlar", "cherry": "kiraz", "cherries": "kirazlar",
    "strawberry": "çilek", "strawberries": "çilekler", "peach": "şeftali", "watermelon": "karpuz",
    "melon": "kavun", "tomato": "domates", "tomatoes": "domatesler", "pepper": "biber", "onion": "soğan",
    "garlic": "sarımsak", "carrot": "havuç", "potato": "patates", "egg": "yumurta", "eggs": "yumurtalar",
    "cheese": "peynir", "cake": "pasta", "slice": "dilim", "cookie": "kurabiye", "coffee": "kahve", "tea": "çay",
    "crumbs": "kırıntılar", "pastry": "hamur işi", "croissant": "kruvasan", "pie": "turta", "apples": "elmalar",
    "pears": "armutlar", "oranges": "portakallar",
    # taşıtlar
    "truck": "kamyon", "bus": "otobüs", "train": "tren", "plane": "uçak", "airplane": "uçak",
    "motorcycle": "motosiklet", "bike": "bisiklet", "wheel": "tekerlek", "wheels": "tekerlekler",
    "sailboat": "yelkenli", "sail": "yelken",
    # sıfat / konum
    "left": "sol", "right": "sağ", "top": "üst", "bottom": "alt", "upper": "üst", "lower": "alt",
    "small": "küçük", "large": "büyük", "big": "büyük", "tall": "uzun", "old": "eski", "hanging": "asılı",
    "white": "beyaz", "black": "siyah", "round": "yuvarlak", "main": "ana", "center": "orta", "central": "orta",
    "front": "ön", "back": "arka", "side": "yan", "background": "arka plan", "foreground": "ön plan",
    "shadow": "gölge", "reflection": "yansıma",
    "floral": "çiçekli", "red": "kırmızı", "blue": "mavi", "green": "yeşil", "yellow": "sarı",
    "brown": "kahverengi", "gray": "gri", "grey": "gri", "pink": "pembe", "purple": "mor", "wooden": "ahşap",
    "striped": "çizgili", "curly": "kıvırcık", "long": "uzun", "short": "kısa", "dark": "koyu",
    "distant": "uzak", "snowy": "karlı", "forested": "ormanlık", "rear": "arka", "middle": "orta",
    "inner": "iç", "outer": "dış", "little": "küçük", "young": "genç", "pair": "çift",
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
