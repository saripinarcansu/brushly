"""Yedek (fallback) plan: yapay zekâ çökerse, cevabı doğrulamadan geçemezse ya da limit dolarsa devreye girer.

Kural tabanlıdır, AI çağırmaz; Stage 1 analizinden yalnızca nesne kimliklerini, ışık yönünü ve konu türünü kullanır.
Amaç harika bir ders değil, "kullanıcı asla boş ekranla kalmasın" güvencesidir. Metinler kasıtlı olarak genel tutulmuştur
(Stage 1 etiketleri İngilizce olduğu için Türkçe cümlelerde nesne adı geçmez; hangi parçanın kastedildiği overlay ile gösterilir).

Seviye ayarı:
  beginner (12 adım) ve intermediate (8 adım): 14 adımlık havuzdan, öncelik sırasına göre seçilir.
  advanced (5 adım) ve professional (4 adım): ayrı, kısa şablonlar.

5c düzeltmesi (karne): her adımın "sık yapılan hata" metni var (advanced/professional dahil);
aynı cümleyle başlayan talimatlar ayrıştırıldı (ışık cümlesi + sahne adları).
"""
from app.ai.planning import ids_by_role, plan_mode
from app.ai.schemas.analysis import Analysis
from app.ai.schemas.plan import COLOR_TECHNIQUES, DEFAULT_LAYER, TECHNIQUES, Plan, Step

FALLBACK_STEPS = {"beginner": 12, "intermediate": 8}

TYPE_WORD = {
    "tr": {"portrait": "Portre", "animal": "Hayvan", "landscape": "Manzara", "architecture": "Mimari", "plant": "Bitki",
           "object": "Nesne", "vehicle": "Araç", "food": "Yiyecek", "abstract": "Soyut", "other": "Genel"},
    "en": {"portrait": "portrait", "animal": "animal", "landscape": "landscape", "architecture": "architecture", "plant": "plant",
           "object": "object", "vehicle": "vehicle", "food": "food", "abstract": "abstract piece", "other": "picture"},
}

LIGHT_SENTENCE = {
    "tr": {
        "front": "Işık önden geliyor.", "left": "Işık soldan geliyor.", "right": "Işık sağdan geliyor.",
        "top": "Işık yukarıdan geliyor.", "upper_left": "Işık sol üstten geliyor.", "upper_right": "Işık sağ üstten geliyor.",
        "back": "Işık arkadan geliyor.", "low": "Işık aşağıdan geliyor.", "diffuse": "Işık her yönden yumuşakça yayılıyor.",
        "unclear": "Işığın yönü belli değil; bir yön seç (örneğin sol üst) ve ona bağlı kal.",
    },
    "en": {
        "front": "The light comes from the front.", "left": "The light comes from the left.",
        "right": "The light comes from the right.", "top": "The light comes from above.",
        "upper_left": "The light comes from the upper left.", "upper_right": "The light comes from the upper right.",
        "back": "The light comes from behind.", "low": "The light comes from below.",
        "diffuse": "The light is soft and spreads from all around.",
        "unclear": "The light direction is unclear; pick one (for example upper left) and stick to it.",
    },
}

TOOLS = {
    "tr": {"pencil": "kurşun kalemini", "charcoal": "kömür kalemini", "ink": "kalemini ve mürekkebini",
           "watercolor": "fırçalarını ve boyalarını", "colored_pencil": "renkli kalemlerini"},
    "en": {"pencil": "your pencil", "charcoal": "your charcoal", "ink": "your pen and ink",
           "watercolor": "your brushes and paints", "colored_pencil": "your colored pencils"},
}

NAMES = {
    ("tr", "subject"): {"main": "ana konu", "second": "diğer parçalar"},
    ("tr", "scene"): {"main": "görselin büyük alanları", "second": "öne çıkan öğeler"},
    ("en", "subject"): {"main": "the main subject", "second": "the smaller parts"},
    ("en", "scene"): {"main": "the large areas of the image", "second": "the main items"},
}

# ---------------------------------------------------------------------------------------------
# Havuz: (anahtar, adım türü, odak, öncelik sırası, {dil: (başlık, açıklama, ipucu, sık yapılan hata)})
#   odak: main | second | bg | none     öncelik: küçük = daha önemli; None = her zaman dahil
#   adım türü "TONE" ise teknik renkliyse "color", değilse "value" olur.
# ---------------------------------------------------------------------------------------------
POOL = [
    ("setup", "setup", "none", 7, {
        "tr": ("Hazırlan", "Referans görseli çizeceğin yerin yanına koy. Kağıdını ve {tools} hazırla; ilk çizgileri çok hafif çizeceğiz.",
               "Referansı gözünün hizasına yakın tut, sık sık bakacaksın.",
               "Referansı çok uzağa koymak; her bakışta nerede kaldığını kaybedersin."),
        "en": ("Get ready", "Put the reference image next to your drawing area. Get your paper and {tools} ready; the first lines will be very light.",
               "Keep the reference near eye level because you will look at it often.",
               "Placing the reference too far away; you lose your place every time you look."),
    }),
    ("proportion", "proportion", "none", None, {
        "tr": ("Çerçeveyi çiz", "Kağıdına, referansla aynı oranda bir dikdörtgen çerçeve çiz. Sonra çerçevenin ortasından bir dikey ve bir yatay hafif çizgi geçir. Bu çizgiler her şeyi doğru yere koymana yardım eder.",
               "Çizgileri o kadar hafif çiz ki gerekirse kolayca silinsin.", "Çerçeveyi kağıda çok küçük çizmek; kağıdın çoğunu kullan."),
        "en": ("Draw the frame", "On your paper, draw a rectangle with the same proportions as the reference. Then draw one light vertical and one light horizontal line through the center. These lines help you place everything correctly.",
               "Draw the lines so lightly that you can erase them easily.", "Drawing the frame too small; use most of the paper."),
    }),
    ("block_main", "block_in", "main", 1, {
        "tr": ("Ana şekilleri yerleştir", "Çerçeve içinde {main} için çok hafif ve basit şekiller çiz (daire, oval, dikdörtgen gibi). Henüz ayrıntı yok, sadece büyüklük ve yer.",
               "Gözlerini kısıp bakınca gördüğün büyük şekli çiz.", "Daha ilk adımda ayrıntıya girmek."),
        "en": ("Place the main shapes", "Inside the frame, draw very light, simple shapes for {main} (circles, ovals, boxes). No details yet, only size and position.",
               "Squint your eyes to see the big shape.", "Starting with details too early."),
    }),
    ("block_second", "block_in", "second", 5, {
        "tr": ("Diğer parçaları yerleştir", "{second} için de basit şekiller ekle. Ana şekle göre nerede durduklarına ve ne kadar büyük olduklarına dikkat et.",
               "Parçaları birbirine göre karşılaştır: hangisi daha büyük, hangisi daha yukarıda?", "Parçaları ana şekilden bağımsız, rastgele yerlere koymak."),
        "en": ("Place the other parts", "Add simple shapes for {second} too. Watch where they sit compared with the main shapes and how big they are.",
               "Compare the parts with each other: which is bigger, which is higher?", "Placing parts at random, without relating them to the main shape."),
    }),
    ("structure", "structure", "main", 4, {
        "tr": ("İç çizgileri ekle", "{main} içindeki ana çizgileri ve bölümleri hafifçe ekle: orta hatlar, eğimler, birleşme yerleri. Şekilleri birbirine bağla.",
               "Önce düz ve uzun çizgiler, sonra eğriler.", "Çizgileri çok koyu basmak; hâlâ ince taslak aşamasındasın."),
        "en": ("Add the inner lines", "Lightly add the main lines and divisions inside {main}: center lines, slopes, joints. Connect the shapes to each other.",
               "Long straight lines first, curves after.", "Pressing too hard; you are still in the light sketch stage."),
    }),
    ("contour_main", "contour", "main", 2, {
        "tr": ("Dış çizgiyi netleştir", "Hafif şekillerin üstünden giderek {main} için gerçek dış çizgiyi çiz. Çizgiyi tek hamlede değil, kısa parçalar hâlinde ilerlet ve sık sık referansa bak.",
               "Çizgiyi çizerken kağıda değil referansa bak; elin onu takip eder.", "Aynı çizgiyi defalarca kalın kalın tekrarlamak."),
        "en": ("Firm up the outline", "Go over the light shapes and draw the real outline for {main}. Move in short pieces instead of one stroke and look at the reference often.",
               "Look at the reference while drawing the line; your hand follows.", "Going over the same line again and again until it is thick."),
    }),
    ("contour_second", "contour", "second", 10, {
        "tr": ("Küçük parçaların çizgisini çiz", "Şimdi {second} için dış çizgileri çiz. Ana çizgiyle nasıl birleştiklerine dikkat et.",
               "Önce ana çizgiye bağlandıkları yeri bul.", "Küçük parçaları ana çizgiden kopuk, havada kalmış gibi çizmek."),
        "en": ("Outline the small parts", "Draw the outlines for {second}. Notice how they join the main outline.",
               "First find where they connect to the main outline.", "Drawing the small parts floating, not joined to the main outline."),
    }),
    ("detail_large", "detail", "main", 6, {
        "tr": ("Büyük ayrıntıları ekle", "Gözüne ilk çarpan ayrıntıları ekle: belirgin çizgiler, desenler, büyük işaretler. Küçük ayrıntıları sonraya bırakıyoruz.",
               "Önce büyük ayrıntılar, çünkü küçükler onlara göre yerleşir.", "Ayrıntıları bütüne bakmadan, tek tek eklemek."),
        "en": ("Add the large details", "Add the details you notice first: strong lines, patterns, big marks. We leave the small details for later.",
               "Big details first, because the small ones are placed relative to them.", "Adding details one by one without looking at the whole."),
    }),
    ("detail_small", "detail", "main", 11, {
        "tr": ("Küçük ayrıntıları ekle", "Şimdi küçük ayrıntıları ekle. Hepsini çizmeye çalışma; önemli olanları seç.",
               "Az ama doğru yerde ayrıntı, çok ama dağınık ayrıntıdan iyidir.", "Gördüğün her küçük ayrıntıyı çizmeye çalışmak."),
        "en": ("Add the small details", "Now add the small details. Do not try to draw all of them; choose the important ones.",
               "A few details in the right places beat many scattered ones.", "Trying to draw every small detail you see."),
    }),
    ("background", "detail", "bg", 8, {
        "tr": ("Arka planı ekle", "Arka planı basit tut: büyük alanları hafifçe çiz ya da gölgele. Dikkatin ana konuda kalsın.",
               "Arka planı ana konudan daha az net yap.", "Arka planı ana konudan daha detaylı çizmek."),
        "en": ("Add the background", "Keep the background simple: lightly draw or shade the large areas. Keep the attention on the main subject.",
               "Make the background less sharp than the main subject.", "Drawing the background in more detail than the main subject."),
    }),
    ("value_plan", "value", "none", 9, {
        "tr": ("Işığı planla", "{light_sentence} En açık ve en koyu bölgeleri bul ve çok hafifçe işaretle (ya da aklında not al).",
               "Gözlerini kısarak bak: açık ve koyu alanlar daha kolay ayrılır.", "Işığın yönünü çizimin ortasında değiştirmek."),
        "en": ("Plan the light", "{light_sentence} Find the lightest and darkest areas and mark them very lightly (or just note them in your mind).",
               "Squint your eyes: light and dark areas separate more easily.", "Changing the light direction halfway through."),
    }),
    ("tone", "TONE", "main", 3, {
        "tr": ("Koyu tonları ekle", "Gölge zamanı: {light_sentence} En koyu bölgelerden başla, gölgeleri ışığa göre ekle. Sonra orta tonlara geç; en açık yerleri kağıdın rengi bırak.",
               "Tonları yavaş yavaş koyulaştır; açmak zor, koyulaştırmak kolaydır.", "Her yeri aynı koyulukta boyamak."),
        "en": ("Add the dark tones", "Time for shadows: {light_sentence} Start with the darkest areas and add shadows to match the light. Then add the middle tones; leave the lightest spots as bare paper.",
               "Darken slowly; it is easy to make things darker but hard to make them lighter.", "Making everything the same darkness."),
    }),
    ("texture", "texture", "main", 12, {
        "tr": ("Dokuyu ekle", "Yüzeyin dokusunu (tüy, kumaş, taş gibi) kısa çizgi ve lekelerle ima et. Hepsini çizme; birkaç yerde bırak.",
               "Dokuyu en çok ışıkla gölgenin buluştuğu yerlerde göster.", "Dokuyu her yere aynı sıklıkta çizip yüzeyi düzleştirmek."),
        "en": ("Hint at the texture", "Suggest the surface texture (fur, fabric, stone...) with short lines and marks. Do not draw all of it; stop in some places.",
               "Show texture mostly where light and shadow meet.", "Drawing texture evenly everywhere, which flattens the surface."),
    }),
    ("finish", "finish", "none", None, {
        "tr": ("Son rötuşlar", "Çizimi biraz uzaktan referansla karşılaştır. En önemli yerlerde kontrastı artır, istemediğin çizgileri sil. Bitirmek için acele etme.",
               "Birkaç dakika ara verip taze gözle bak.", "Sürekli düzeltip çizimi yormak; ne zaman bırakacağını bil."),
        "en": ("Final touches", "Compare your drawing with the reference from a little distance. Increase the contrast in the most important places and erase lines you do not want. Do not rush the finish.",
               "Take a few minutes' break and look again with fresh eyes.", "Fixing and fixing until the drawing looks tired; know when to stop."),
    }),
]

# Kısa şablonlar: (anahtar, adım türü, odak, {dil: (başlık, açıklama, ipucu, hata)})
ADVANCED = [
    ("a_comp", "proportion", "main", {
        "tr": ("Kompozisyonu kur", "Çerçeveyi ve ana eksenleri kur. {main} ile diğer büyük kütleleri tek seferde doğru oran ve konumda işaretle.",
               "Önce en büyük kütleleri, sonra aralarındaki boşlukları kontrol et.",
               "Bir kütleyi bitirip ötekine geçmek; hepsini birlikte kur."),
        "en": ("Set the composition", "Set the frame and the main axes. Mark {main} and the other big masses in the right proportion and position in one pass.",
               "Check the biggest masses first, then the spaces between them.",
               "Finishing one mass before starting the next; build them all together."),
    }),
    ("a_struct", "structure", "main+second", {
        "tr": ("Yapıyı ve çizgiyi oturt", "Ana kütlelerin iç yapısını ve dış çizgilerini kur; {second} için de aynısını yap. Çizgi kalitesine (kalın-ince, sert-yumuşak kenar) dikkat et.",
               "Her çizgiye bir amaç ver: yapı mı, kenar mı, vurgu mu?",
               "Bütün çizgileri aynı kalınlıkta çizmek."),
        "en": ("Settle structure and line", "Build the inner structure and the outlines of the main masses; do the same for {second}. Watch line quality (thick-thin, hard-soft edges).",
               "Give every line a purpose: structure, edge or accent?",
               "Drawing every line with the same weight."),
    }),
    ("a_detail", "detail", "main", {
        "tr": ("Ayrıntıları seç", "Her şeyi çizmeden, anlatımı güçlendiren ayrıntıları seç ve ekle. Odak noktasını diğer alanlardan daha net tut.",
               "Gözün dinlenmesi için bazı yerleri bilerek sade bırak.",
               "Ayrıntıyı resmin her yerine eşit dağıtmak."),
        "en": ("Choose the details", "Instead of drawing everything, choose and add the details that strengthen the idea. Keep the focal point sharper than other areas.",
               "Leave some areas simple on purpose to rest the eye.",
               "Spreading detail evenly across the whole picture."),
    }),
    ("a_tone", "TONE", "main", {
        "tr": ("Tonu ya da rengi kur", "{light_sentence} Tonları ya da renkleri 3-4 grupta düşün (açık, orta, koyu, en koyu) ve büyük bloklar hâlinde uygula.",
               "Büyük blokları bitirmeden küçük geçişlere girme.",
               "Çok fazla ara ton kullanıp büyük ışık-gölge düzenini kaybetmek."),
        "en": ("Set tone or color", "{light_sentence} Think of tones or colors in 3-4 groups (light, mid, dark, darkest) and apply them as big blocks.",
               "Do not start on small transitions before the big blocks are done.",
               "Using too many in-between tones and losing the big light-shadow pattern."),
    }),
    ("a_finish", "finish", "none", {
        "tr": ("Rötuş ve karar", "Çizimi uzaktan değerlendir. Odak noktasındaki kontrastı güçlendir, dikkat dağıtan yerleri sakinleştir.",
               "Bitirmeden önce bir kez baş aşağı çevirip bak: oranlar bozuk mu?",
               "Bitmiş alanları yeniden işleyip tazeliğini bozmak."),
        "en": ("Refine and decide", "Judge the drawing from a distance. Strengthen the contrast at the focal point and calm down distracting areas.",
               "Turn it upside down once before you finish: are the proportions off?",
               "Reworking finished areas until they lose their freshness."),
    }),
]
PROFESSIONAL = [
    ("p_comp", "proportion", "main", {
        "tr": ("Kompozisyon ve kütleler", "Kompozisyonu, oranları ve ana kütleleri tek hamlede kur; en önemli yer {main} olsun.",
               "Kütleleri küçük bir ön taslakta dene, sonra büyüt.",
               "Kompozisyonu denemeden doğrudan büyük çizime başlamak."),
        "en": ("Composition and masses", "Set the composition, proportions and main masses in one pass; let {main} be the most important place.",
               "Try the masses in a small thumbnail first, then scale up.",
               "Jumping into the large drawing without testing the composition."),
    }),
    ("p_struct", "structure", "main+second", {
        "tr": ("Yapı ve çizim", "Yapıyı, perspektifi ve dış çizgileri kur. Çizgi kalitesini ve kenar yumuşaklığını baştan planla.",
               "Kenarları üçe ayır: sert, yumuşak, kaybolan.",
               "Bütün kenarları aynı sertlikte bırakmak."),
        "en": ("Structure and drawing", "Set the structure, the perspective and the outlines. Plan line quality and edge softness from the start.",
               "Sort edges into three kinds: hard, soft, lost.",
               "Leaving every edge equally hard."),
    }),
    ("p_tone", "TONE", "main", {
        "tr": ("Ton ya da renk planı", "{light_sentence} Ton ya da renk ilişkilerini büyük bloklarla kur; odak noktasında kontrastı en yüksek tut.",
               "En koyu ve en açık noktayı baştan seç; geri kalan her şey ikisinin arasında kalsın.",
               "Kontrastı her yerde aynı güçte kullanmak; odak noktası kaybolur."),
        "en": ("Tone or color plan", "{light_sentence} Set tone or color relationships with big blocks; keep the highest contrast at the focal point.",
               "Pick the darkest and the lightest point at the start; everything else sits between them.",
               "Using the same contrast everywhere; the focal point gets lost."),
    }),
    ("p_finish", "finish", "none", {
        "tr": ("Rötuş ve karar", "Odak noktasını güçlendir, dikkat dağıtan yerleri sakinleştir ve nerede duracağına karar ver.",
               "Duracağın yeri önceden belirle; fazla düzeltme çizimi yorar.",
               "Ne zaman duracağına karar vermeden düzeltmeye devam etmek."),
        "en": ("Refine and decide", "Strengthen the focal point, calm down distracting areas and decide where to stop.",
               "Decide where to stop in advance; overworking tires a drawing.",
               "Keeping on fixing without deciding when to stop."),
    }),
]


def _cap(text: str) -> str:
    """Cümlenin ilk harfini büyük yapar ({main} gibi yer tutucular cümle başına gelebilir)."""
    return text[:1].upper() + text[1:]


def _focus_ids(analysis: Analysis, mode: str) -> dict[str, list[str]]:
    primary = ids_by_role(analysis, "primary")
    second = ids_by_role(analysis, "secondary")
    bg = ids_by_role(analysis, "background")
    main = primary if mode == "subject" else (bg or second)
    return {"main": main[:3], "second": second[:3], "bg": bg[:3], "none": [],
            "main+second": (main[:2] + [i for i in second if i not in main[:2]])[:3]}


def _pick_pool(level: str) -> list[tuple]:
    """Havuzdan seviyeye uygun sayıda adımı, özgün sırayı bozmadan seçer."""
    wanted = FALLBACK_STEPS[level]
    optional = sorted((p for p in POOL if p[3] is not None), key=lambda p: p[3])
    keep = {p[0] for p in optional[: wanted - sum(1 for p in POOL if p[3] is None)]}
    return [p for p in POOL if p[3] is None or p[0] in keep]


def build_fallback_plan(
    analysis: Analysis,
    *,
    level: str,
    technique: str,
    language: str,
    analysis_ref: dict[str, str] | None = None,
) -> Plan:
    mode, _coverage = plan_mode(analysis)
    focus = _focus_ids(analysis, mode)
    names = NAMES[(language, mode)]
    color_tech = technique in COLOR_TECHNIQUES
    fmt = {
        **names,
        "tools": TOOLS[language][technique],
        "light_sentence": LIGHT_SENTENCE[language][analysis.lighting.direction],
    }

    if level in FALLBACK_STEPS:
        raw_steps = [(p[1], p[2], p[4][language]) for p in _pick_pool(level)]
    else:
        template = ADVANCED if level == "advanced" else PROFESSIONAL
        raw_steps = [(t[1], t[2], t[3][language]) for t in template]

    steps = []
    for i, (step_type, focus_key, (title, instruction, tip, mistake)) in enumerate(raw_steps, start=1):
        if step_type == "TONE":
            step_type = "color" if color_tech else "value"
        steps.append(
            Step(
                index=i,
                title=title,
                instruction=_cap(instruction.format(**fmt)),
                step_type=step_type,
                guide_layer=DEFAULT_LAYER[step_type],
                focus_object_ids=list(focus[focus_key]),
                tip=tip,
                common_mistake=mistake,
            )
        )

    type_word = TYPE_WORD[language][analysis.image_type.value]
    if language == "tr":
        summary = f"{type_word} çizimi: referans görseli, basit şekillerden başlayarak adım adım çizmeyi öğreneceksin."
    else:
        summary = f"Drawing a {type_word}: you will learn to draw the reference step by step, starting from simple shapes."
    return Plan(
        level=level,
        technique=technique,
        language=language,
        mode=mode,
        source="fallback",
        summary=summary,
        materials=list(TECHNIQUES[technique][language]),
        steps=steps,
        analysis_ref=analysis_ref or {},
    )
