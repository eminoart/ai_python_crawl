"""연습 사이트 /shop/(7장·부록 무대)을 만든다.

가상 옷가게 '포근결 옷가게'의 겨울 상의 목록 10쪽, 상품 상세,
리뷰 API(20개씩)를 code/practice-site/shop/에 쓴다. 난수 씨앗을
고정해 다시 돌려도 글자 하나까지 같은 파일이 나온다.

    python code/practice-site-src/make_shop.py

상점·상품·가격·리뷰는 모두 지어낸 값이다. 리뷰에는 작성자
정보(이름·닉네임·연락처)를 넣지 않는다.
"""
import json
import random
import shutil
from datetime import date, timedelta
from pathlib import Path
from string import Template
from urllib.parse import quote

SEED = 7
PRODUCT_TOTAL = 115
PER_PAGE = 12          # 목록 한 쪽 상품 수
REVIEWS_PER_PAGE = 20  # 리뷰 API 한 번에 주는 수
PAGER_SIZE = 5         # 목록 아래 번호 창에 보이는 번호 수
OUT_DIR = Path(__file__).parent.parent / "practice-site" / "shop"
SHOP_NAME = "포근결 옷가게"
FIRST_DAY = date(2026, 9, 1)
LAST_DAY = date(2026, 12, 4)

PREFIXES = ["포근", "도톰", "데일리", "소프트", "베이직",
            "루즈핏", "세미오버", "크롭", "투톤", "오버핏"]

# (기본 이름, 분류, 리뷰 묶음, 가격 후보, 사이즈 후보)
BASES = [
    ("라운드넥 니트", "니트", "knit",
     [39900, 45900, 49900, 55000], ["S·M·L·XL", "FREE"]),
    ("브이넥 니트", "니트", "knit",
     [39900, 44900, 52000], ["S·M·L·XL", "FREE"]),
    ("터틀넥 니트", "니트", "knit",
     [45900, 49900, 59000, 69000], ["S·M·L", "FREE"]),
    ("케이블 니트", "니트", "knit",
     [49900, 55900, 64000], ["M·L·XL", "FREE"]),
    ("하프 터틀넥 니트", "니트", "knit",
     [42900, 47900, 53000], ["S·M·L", "FREE"]),
    ("골지 니트", "니트", "knit",
     [35900, 39900, 44900], ["S·M·L", "FREE"]),
    ("기모 맨투맨", "맨투맨", "sweat",
     [29900, 34900, 39900], ["M·L·XL", "S·M·L·XL"]),
    ("라운드 맨투맨", "맨투맨", "sweat",
     [25900, 29900, 32900], ["S·M·L·XL"]),
    ("스트라이프 맨투맨", "맨투맨", "sweat",
     [32900, 36900, 42000], ["M·L·XL"]),
    ("피그먼트 맨투맨", "맨투맨", "sweat",
     [35900, 39900, 45900], ["S·M·L·XL"]),
    ("기모 후드티", "후드", "sweat",
     [35900, 42900, 49900], ["M·L·XL", "S·M·L·XL"]),
    ("헤비 후드티", "후드", "sweat",
     [45900, 52900, 55900], ["M·L·XL"]),
    ("후드 집업", "후드", "zip",
     [42900, 49900, 59900], ["S·M·L·XL"]),
    ("라운드 카디건", "카디건", "knit",
     [45900, 52900, 62000], ["S·M·L", "FREE"]),
    ("브이넥 카디건", "카디건", "knit",
     [42900, 49900, 79000], ["S·M·L", "FREE"]),
    ("울 블렌드 카디건", "카디건", "knit",
     [59000, 69000, 79000], ["S·M·L"]),
    ("니트 조끼", "조끼", "knit",
     [29900, 34900, 39900], ["FREE", "S·M·L"]),
    ("케이블 니트 조끼", "조끼", "knit",
     [35900, 39900, 45900], ["FREE"]),
    ("하프집업 플리스", "플리스", "zip",
     [35900, 42900, 49900], ["M·L·XL", "S·M·L·XL"]),
    ("플리스 집업", "플리스", "zip",
     [39900, 47900, 59900], ["S·M·L·XL"]),
]

COLORS = ["아이보리", "오트밀", "베이지", "크림", "차콜", "블랙",
          "네이비", "그레이", "멜란지 그레이", "카키", "브라운",
          "버건디", "소라", "연핑크"]

MATERIALS = {
    "knit": ["울 30% · 아크릴 70%", "울 50% · 나일론 50%",
             "아크릴 60% · 폴리에스터 40%",
             "울 20% · 아크릴 50% · 나일론 30%"],
    "sweat": ["면 100%", "면 80% · 폴리에스터 20%",
              "면 60% · 폴리에스터 40%"],
    "zip": ["폴리에스터 100%", "면 70% · 폴리에스터 30%"],
}

SHIPPING = ["오늘 출발 (오후 2시 전 주문)", "2~3일 안에 출고",
            "주문 뒤 5~7일 안에 출고"]

INTROS = {
    "knit": ["부드러운 혼방 실로 촘촘하게 짰습니다.",
             "한겨울에 한 장으로 입어도 되는 도톰한 두께입니다.",
             "목둘레를 넉넉하게 잡아 셔츠를 받쳐 입기 좋습니다.",
             "어깨선을 살짝 내려 품이 편안합니다.",
             "밑단과 소매 끝을 골지로 마감해 바람이 덜 들어옵니다."],
    "sweat": ["안쪽을 기모로 마감해 한겨울에도 따뜻합니다.",
              "탄탄한 면 원단이라 여러 번 빨아도 모양이 잘 유지됩니다.",
              "어깨선을 살짝 내려 편하게 입을 수 있습니다.",
              "목과 소매 끝의 시보리를 두 겹으로 달았습니다.",
              "바지와 맞춰 입기 좋은 기본 기장입니다."],
    "zip": ["가벼운 원단이라 외투 안에 겹쳐 입기 좋습니다.",
            "목까지 올라오는 지퍼로 바람을 막아 줍니다.",
            "양옆에 깊은 주머니를 달았습니다.",
            "지퍼 끝에 덮개를 달아 턱에 닿아도 차갑지 않습니다.",
            "가을부터 봄까지 손이 가는 두께입니다."],
}

CARE = ["손세탁 또는 세탁기 울 코스를 권합니다.",
        "뒤집어서 찬물에 세탁해 주세요.",
        "건조기를 쓰면 줄어들 수 있어 권하지 않습니다.",
        "첫 세탁은 비슷한 색끼리 따로 해 주세요."]

# ---- 리뷰 문장 묶음 -------------------------------------------------

OVERALL_POS = [
    "따뜻하고 좋아요.", "생각보다 훨씬 예뻐요.",
    "올겨울 내내 입을 것 같아요.", "가격 대비 만족합니다.",
    "두 번째 구매예요. 역시 좋네요.",
    "출근할 때 셔츠 위에 입기 좋아요.",
    "선물로 드렸는데 받는 분이 좋아하셨어요.",
    "매일 손이 가는 옷이에요.", "사진 그대로예요.",
    "핏이 예쁘게 떨어져요.", "고민하다 샀는데 사길 잘했어요.",
    "색 하나 더 주문하려고요.", "가볍고 따뜻해서 자주 입어요.",
]

OVERALL_NEG = [
    "반품할까 고민 중이에요.", "사진이랑 너무 달라요.",
    "이 가격에 이 품질은 실망이에요.",
    "한 철도 못 입을 것 같아요.", "다시는 안 살 것 같아요.",
    "교환 신청했어요.", "기대가 커서 그런지 아쉬움이 커요.",
]

CONDITIONAL = [
    "가격 생각하면 나쁘지 않은데 또 사지는 않을 것 같아요.",
    "예쁘긴 한데 이 가격이면 좀 더 두꺼웠으면 해요.",
    "할인할 때 사면 괜찮아요. 정가 주고는 글쎄요.",
    "입을 만은 해요. 딱 그 정도예요.",
    "처음엔 마음에 들었는데 빨고 나니 애매해졌어요.",
    "디자인은 좋은데 그거 말고는 잘 모르겠어요.",
    "나쁘진 않아요. 기대를 너무 했나 봐요.",
    "집에서 입기엔 괜찮은데 밖에 입고 나가긴 좀 그래요.",
    "싼 맛에 입기 좋아요. 오래 입을 옷은 아니에요.",
]

QUALITY_POS = {
    "common": ["원단이 생각보다 두툼해요.",
               "바느질이 꼼꼼하게 되어 있어요.",
               "세탁기에 돌렸는데 모양이 그대로예요."],
    "knit": ["까슬거리지 않고 부드러워요.",
             "한 번 빨았는데 보풀이 거의 없어요.",
             "목에 닿아도 따갑지 않아요.",
             "짜임이 촘촘해서 바람이 덜 들어와요."],
    "sweat": ["안쪽 기모가 도톰해서 따뜻해요.",
              "목 시보리가 탄탄해서 늘어나지 않아요.",
              "빨아도 기모가 잘 안 빠져요.",
              "원단이 힘이 있어서 모양이 잘 잡혀요."],
    "zip": ["지퍼가 부드럽게 잘 올라가요.",
            "가벼운데 따뜻해서 외투 안에 입기 좋아요.",
            "주머니가 깊어서 휴대폰 넣기 좋아요."],
}

QUALITY_NEG = {
    "knit": ["두 번 입었는데 팔 안쪽에 보풀이 올라와요.",
             "목 부분이 까슬해서 안에 티를 받쳐 입어야 해요.",
             "털 빠짐이 심해서 검은 바지에 다 묻어요.",
             "짜임이 성글어서 안이 살짝 비쳐요.",
             "한 번 빨았더니 소매가 늘어났어요."],
    "sweat": ["한 번 빨았더니 목이 늘어났어요.",
              "기모가 생각보다 얇아요.",
              "세탁 후에 기장이 조금 줄었어요.",
              "보풀 제거기를 벌써 두 번 썼어요.",
              "옆선 박음질이 비뚤어져 있었어요."],
    "zip": ["지퍼가 자꾸 원단에 걸려요.",
            "정전기가 많이 나요.",
            "주머니 박음질이 한쪽만 풀려 있었어요.",
            "생각보다 얇아서 바람이 숭숭 들어와요."],
}

SIZE_FIT = ["평소 {size} 입는데 {size} 시켰더니 딱 맞아요.",
            "{size} 샀는데 정사이즈예요.",
            "사이즈표 보고 {size}{ro} 골랐는데 잘 맞아요.",
            "키 {height}인데 {size} 입으니 엉덩이를 살짝 덮어요."]
HEIGHTS = [158, 162, 165, 168, 171, 174, 177, 181]
SIZE_BIG = ["한 치수 크게 나온 것 같아요. 다음엔 {smaller}{smaller_ro} 살게요.",
            "{size} 시켰는데 품이 넉넉해요. 딱 맞게 입으려면 "
            "한 치수 작게 사세요.",
            "평소 {size}인데 이건 소매가 손등을 덮어요."]
SIZE_SMALL = ["생각보다 작게 나와요. {bigger}{bigger_ro} 교환했어요.",
              "평소 {size} 입는데 어깨가 좀 끼어요. "
              "한 치수 크게 사세요.",
              "{size} 샀는데 기장이 짧아서 배가 보일락 말락 해요."]
FREE_FIT = ["프리 사이즈인데 품이 넉넉해서 편해요.",
            "프리 사이즈라 걱정했는데 잘 맞아요."]
FREE_BIG = ["프리 사이즈라 그런지 소매가 손등을 덮어요.",
            "프리 사이즈인데 꽤 커요. 체구가 작으면 헐렁할 거예요."]
FREE_SMALL = ["프리 사이즈인데 저한테는 어깨가 좀 끼어요.",
              "프리 사이즈라고 해서 샀는데 생각보다 작아요."]

COLOR_POS = ["{color} 색이 정말 예뻐요.",
             "{color}{eun} 사진이랑 거의 같아요.",
             "{color}{ro} 샀는데 어디에나 잘 어울려요."]
COLOR_NEG = ["{color}{eun} 사진보다 훨씬 어두워요.",
             "{color}인데 받아 보니 누런 빛이 돌아요.",
             "첫 세탁 때 {color} 물이 빠졌어요."]

SHIP_POS = {
    SHIPPING[0]: ["주문 다음 날 받았어요.",
                  "배송 빠르고 포장도 깔끔해요.",
                  "오늘 출발이라더니 정말 다음 날 왔어요."],
    SHIPPING[1]: ["배송 빠르고 포장도 깔끔해요.",
                  "생각보다 빨리 왔어요."],
    SHIPPING[2]: ["안내받은 날짜에 맞춰 왔어요.",
                  "포장이 꼼꼼해서 선물하기 좋았어요."],
}
OCCASION = ["회사에 입고 가려고 샀어요.", "주말 산책할 때 입어요.",
            "집 앞 마트 갈 때 걸치기 좋아요.",
            "캠핑 가서 입었는데 따뜻했어요.",
            "식구들 것까지 같이 샀어요."]
SHIP_NEG = ["배송이 일주일 넘게 걸렸어요.",
            "포장이 뜯겨서 왔어요. 옷은 괜찮았어요.",
            "출고가 늦어진다는 문자를 두 번 받았어요."]
SHIP_MIXED_HIGH = ["배송은 느렸지만 옷이 예뻐서 다 용서돼요."]


LETTER_FINAL = {"M": 16, "L": 8}  # 엠(ㅁ), 엘(ㄹ)


def has_final(word):
    """마지막 글자에 받침이 있으면 받침 번호(1~27), 없으면 0."""
    if word[-1] in LETTER_FINAL:
        return LETTER_FINAL[word[-1]]
    code = ord(word[-1]) - 0xAC00
    if not 0 <= code <= 11171:
        return 0
    return code % 28


def josa(word):
    final = has_final(word)
    eun = "은" if final else "는"
    ro = "로" if final in (0, 8) else "으로"  # 8 = ㄹ 받침
    return {"eun": eun, "ro": ro}


def won(price):
    return f"{price:,}원"


# ---- 상품 만들기 ----------------------------------------------------

def review_count(rng):
    roll = rng.random()
    if roll < 0.12:
        return 0
    if roll < 0.74:
        return rng.randint(1, 5)
    if roll < 0.91:
        return rng.randint(6, 14)
    if roll < 0.98:
        return rng.randint(21, 30)
    return rng.randint(41, 48)


def make_products(rng):
    pairs = [(p, b) for b in BASES for p in PREFIXES]
    rng.shuffle(pairs)
    sold_out = set(rng.sample(range(PRODUCT_TOTAL), 6))
    products = []
    for index, (prefix, base) in enumerate(pairs[:PRODUCT_TOTAL]):
        name, category, group, prices, sizes = base
        price = rng.choice(prices)
        sale = price
        if rng.random() < 0.35:
            rate = rng.choice([10, 15, 20, 25, 30, 40])
            sale = price * (100 - rate) // 100 // 100 * 100
        size_list = rng.choice(sizes).split("·")
        products.append({
            "id": f"p{index + 1:03d}",
            "name": f"{prefix} {name}",
            "category": category,
            "group": group,
            "price": price,
            "sale": sale,
            "colors": rng.sample(COLORS, rng.randint(2, 5)),
            "sizes": size_list,
            "material": rng.choice(MATERIALS[group]),
            "shipping": rng.choice(SHIPPING),
            "intro": rng.sample(INTROS[group], 2) + [rng.choice(CARE)],
            "sold_out": index in sold_out,
            "review_count": review_count(rng),
        })
    return products


# ---- 리뷰 만들기 ----------------------------------------------------

def size_sentence(rng, sizes, size, fit):
    if sizes == ["FREE"]:
        pool = {"fit": FREE_FIT, "big": FREE_BIG, "small": FREE_SMALL}
        return rng.choice(pool[fit])
    at = sizes.index(size)
    smaller = sizes[at - 1] if at > 0 else None
    bigger = sizes[at + 1] if at + 1 < len(sizes) else None
    pool = {"fit": SIZE_FIT, "big": SIZE_BIG, "small": SIZE_SMALL}[fit]
    pool = [s for s in pool
            if not ("{smaller}" in s and smaller is None)
            and not ("{bigger}" in s and bigger is None)]
    return rng.choice(pool).format(size=size, smaller=smaller,
                                   bigger=bigger, ro=josa(size)["ro"],
                                   smaller_ro=josa(smaller or "S")["ro"],
                                   bigger_ro=josa(bigger or "S")["ro"],
                                   height=rng.choice(HEIGHTS))


def color_sentence(rng, color, good):
    pool = COLOR_POS if good else COLOR_NEG
    return rng.choice(pool).format(color=color, **josa(color))


def quality(rng, group, good):
    if good:
        return rng.choice(QUALITY_POS[group] + QUALITY_POS["common"])
    return rng.choice(QUALITY_NEG[group])


def positive_review(rng, product, size, color):
    first = [rng.choice(OVERALL_POS)]
    middle = []
    if rng.random() < 0.6:
        middle.append(quality(rng, product["group"], True))
    if rng.random() < 0.6:
        fit = "fit" if rng.random() < 0.75 else "big"
        middle.append(size_sentence(rng, product["sizes"], size, fit))
    if rng.random() < 0.3:
        middle.append(color_sentence(rng, color, True))
    if rng.random() < 0.25:
        middle.append(rng.choice(SHIP_POS[product["shipping"]]))
    if rng.random() < 0.25:
        middle.append(rng.choice(OCCASION))
    rng.shuffle(middle)
    rating = 5 if rng.random() < 0.7 else 4
    return rating, first + middle


def mixed_review(rng, product, size, color):
    group = product["group"]
    parts = []
    if rng.random() < 0.5:
        parts.append(rng.choice(CONDITIONAL))
    else:
        parts.append(rng.choice([rng.choice(OVERALL_POS),
                                 quality(rng, group, True)]))
    bad = rng.choice(["quality", "size", "ship", "color"])
    if bad == "quality":
        parts.append(quality(rng, group, False))
    elif bad == "size":
        fit = rng.choice(["small", "big"])
        parts.append(size_sentence(rng, product["sizes"], size, fit))
    elif bad == "ship":
        parts.append(rng.choice(SHIP_NEG))
    else:
        parts.append(color_sentence(rng, color, False))
    if bad != "size" and rng.random() < 0.4:
        parts.append(size_sentence(rng, product["sizes"], size, "fit"))
    roll = rng.random()
    rating = 3 if roll < 0.5 else 4 if roll < 0.9 else 5
    if rating == 5 and rng.random() < 0.5:
        parts = [rng.choice(SHIP_MIXED_HIGH)] + parts[1:]
    return rating, parts


def negative_review(rng, product, size, color):
    group = product["group"]
    middle = []
    if rng.random() < 0.7:
        middle.append(quality(rng, group, False))
    if not middle or rng.random() < 0.5:
        fit = rng.choice(["small", "big"])
        middle.append(size_sentence(rng, product["sizes"], size, fit))
    if rng.random() < 0.25:
        middle.append(color_sentence(rng, color, False))
    if rng.random() < 0.25:
        middle.append(rng.choice(SHIP_NEG))
    rng.shuffle(middle)
    roll = rng.random()
    rating = 1 if roll < 0.4 else 2 if roll < 0.9 else 3
    return rating, middle + [rng.choice(OVERALL_NEG)]


def make_reviews(rng, product, first_id):
    days = (LAST_DAY - FIRST_DAY).days
    reviews = []
    for number in range(product["review_count"]):
        size = rng.choice(product["sizes"])
        color = rng.choice(product["colors"])
        roll = rng.random()
        if roll < 0.68:
            maker = positive_review
        elif roll < 0.9:
            maker = mixed_review
        else:
            maker = negative_review
        rating, parts = maker(rng, product, size, color)
        if rng.random() < 0.15 and maker is positive_review:
            parts = parts[:1]  # 한 줄 리뷰
        posted = FIRST_DAY + timedelta(days=rng.randint(0, days))
        reviews.append({
            "id": f"r{first_id + number:04d}",
            "rating": rating,
            "date": posted.isoformat(),
            "option": f"{color} / {size}",
            "body": " ".join(dict.fromkeys(parts)),
        })
    reviews.sort(key=lambda r: (r["date"], r["id"]), reverse=True)
    return reviews


def average(reviews):
    if not reviews:
        return None
    total = sum(review["rating"] for review in reviews)
    return round(total / len(reviews) + 1e-9, 1)


# ---- HTML -----------------------------------------------------------

def svg_url(viewbox, shapes):
    """SVG 그림을 CSS url(…) 값으로(그림 파일·외부 주소 없이)."""
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' "
           f"viewBox='{viewbox}'>{shapes}</svg>")
    return ('url("data:image/svg+xml,'
            + quote(svg, safe=" /='(),.-;") + '")')


# 상품 사진: assets/img/shop/<상품>.webp(make_images.py가 만든 가상 사진)
# 사진이 오기 전에는 상품 번호 끝자리마다 다른 바탕색을 깐다
SWEATER = ("M32 14 43 10Q50 18 57 10L68 14Q80 18 84 34L92 80 82 83 74 "
           "44V90H26V44L18 83 8 80 16 34Q20 18 32 14Z")
PHOTO_BG = ["#efe6dc", "#e8eef2", "#f6e3dc", "#eef0e6", "#f3ece2",
            "#e9e6f0", "#f7efe0", "#e6efec", "#f2e8e8", "#ececec"]
IMG_DIR = "/assets/img"


def photo_css(products):
    """이 쪽에 나오는 상품의 사진 자리(목록 카드와 상세가 같은 사진)."""
    return "".join(
        f'  [data-product-id="{p["id"]}"] {{ --pic: '
        f'url("{IMG_DIR}/shop/{p["id"]}.webp"); '
        f'--bg: {PHOTO_BG[int(p["id"][-1])]}; }}\n' for p in products)


ICONS = svg_url("0 0 96 24", (
    "<g fill='none' stroke='#2b2622' stroke-width='1.8' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<circle cx='10' cy='10' r='6'/><path d='m15 15 5 5'/>"
    "<path d='M48 20s-8-5-8-10a4.2 4.2 0 0 1 8-2 4.2 4.2 0 0 1 8 2c0 "
    "5-8 10-8 10z'/><path d='M76 8h14l-1.5 13h-11zM79 8a4 4 0 0 1 8 0'/>"
    "</g>"))
LOGO = svg_url("0 0 40 40", (
    "<rect width='40' height='40' rx='12' fill='#ff6f61'/>"
    f"<path transform='translate(6 7) scale(.28)' d='{SWEATER}' "
    "fill='#fff5ec'/><path d='M14 28h12' stroke='#ff6f61' "
    "stroke-width='1.6' stroke-dasharray='2 2'/>"))
STYLE = Template("""\
  :root { --coral: #ff6f61; --coral-dark: #e4574a; --ink: #2b2622; \
--muted: #8a7f76; --line: #eee6dc; --beige: #f6efe6; \
--pad: max(1rem, calc(50% - 35rem)); --bg: #f3ece2; --pic: none; }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: Pretendard, "Apple SD Gothic Neo", \
"Malgun Gothic", "Noto Sans KR", NanumBarunGothic, system-ui, sans-serif; \
line-height: 1.6; color: var(--ink); background: #fff; \
border-top: 5px solid var(--coral); -webkit-font-smoothing: antialiased; }
  header { position: sticky; top: 0; z-index: 10; display: flex; \
flex-wrap: wrap; align-items: center; gap: .4rem 1rem; min-height: 66px; \
padding: .4rem var(--pad); background: rgba(255, 255, 255, .96); \
border-bottom: 1px solid var(--line); \
box-shadow: 0 4px 18px rgba(43, 38, 34, .06); }
  body:has(.product-detail) > header { position: relative; }
  header::after { content: ""; width: 96px; height: 24px; \
margin-left: auto; background: $icons center / contain no-repeat; }
  header p { margin: 0; }
  .logo { display: flex; align-items: center; gap: .55rem; \
color: var(--muted); font-size: .8rem; }
  .logo::before { content: ""; width: 38px; height: 38px; flex: none; \
background: $logo center / contain no-repeat; }
  .logo a { color: var(--ink); text-decoration: none; font-weight: 800; \
font-size: 1.3rem; letter-spacing: -.03em; }
  header > p:not(.logo) a { display: inline-block; \
padding: .3rem .85rem; border: 1px solid var(--line); \
border-radius: 999px; color: var(--ink); font-size: .85rem; \
text-decoration: none; background: var(--beige); }
  main { max-width: 72rem; margin: 0 auto; padding: 1.75rem 1rem 3rem; }
  main > h1 { margin: .3rem 0 .4rem; font-size: clamp(1.5rem, 4vw, 2rem); \
letter-spacing: -.03em; }
  main > h1:first-child:not(#page-title) { min-height: 13rem; \
margin: 0 0 1.5rem; padding: 2.5rem 2rem; border-radius: 24px; \
color: #3a2a20; font-size: clamp(1.8rem, 6vw, 2.8rem); \
background: linear-gradient(90deg, rgba(255, 248, 242, .92), \
rgba(255, 248, 242, .55) 45%, rgba(255, 248, 242, 0) 70%), \
url("/assets/img/hero/shop.webp") center / cover no-repeat, #f6efe6; }
  main > p { color: #5d544c; }
  .category-link { display: inline-block; margin-right: .4rem; \
padding: .8rem 1.6rem; border-radius: 999px; background: var(--coral); \
color: #fff; font-weight: 800; text-decoration: none; \
box-shadow: 0 10px 22px rgba(255, 111, 97, .32); }
  .category-link:hover { background: var(--coral-dark); }
  .total { margin: 0 0 1.4rem; padding-bottom: .9rem; \
border-bottom: 2px solid var(--ink); color: var(--muted); \
font-size: .9rem; }
  .product-list { list-style: none; margin: 0; padding: 0; display: grid; \
grid-template-columns: repeat(auto-fill, minmax(min(12.5rem, 44%), 1fr)); \
gap: 2rem 1rem; }
  .product { position: relative; padding: 0; border: 0; }
  .product::before, .product-detail::before { content: ""; display: block; \
aspect-ratio: 4 / 5; border-radius: 14px; \
background: var(--pic) center / cover no-repeat, var(--bg); \
transition: filter .2s ease; }
  .product:hover::before { filter: brightness(.95) saturate(1.05); }
  .product:has(.soldout)::before, .product-detail:has(.soldout)::before { \
filter: grayscale(.8) opacity(.6); }
  .product .name { display: block; margin-top: .8rem; color: var(--ink); \
font-size: .93rem; line-height: 1.45; text-decoration: none; }
  .product .name:hover { text-decoration: underline; }
  .product p { margin: .25rem 0; font-size: .9rem; }
  .price { display: flex; flex-wrap: wrap; align-items: baseline; \
gap: 0 .35rem; font-variant-numeric: tabular-nums; }
  .price del { flex-basis: 100%; order: 0; color: #b3a99f; \
font-size: .8rem; }
  .price .rate { order: 1; color: var(--coral); font-size: 1.05rem; \
font-weight: 800; }
  .price .now { order: 2; color: var(--ink); font-size: 1.05rem; \
font-weight: 800; }
  .rating { color: var(--muted); font-size: .8rem !important; }
  .rating .score { color: #f59e0b; font-weight: 700; margin-right: .2rem; }
  .badge { display: inline-block; padding: .15rem .55rem; \
border-radius: 6px; background: var(--ink); color: #fff; \
font-size: .75rem; font-weight: 700; }
  .product .badge { position: absolute; top: .7rem; left: .7rem; \
z-index: 2; }
  .pager { display: flex; flex-wrap: wrap; justify-content: center; \
gap: .4rem; margin: 3rem 0 .6rem; }
  .pager a, .pager strong { display: inline-flex; align-items: center; \
justify-content: center; min-width: 2.5rem; height: 2.5rem; \
padding: 0 .8rem; border: 1px solid var(--line); border-radius: 999px; \
background: #fff; color: var(--ink); font-size: .92rem; \
text-decoration: none; font-variant-numeric: tabular-nums; }
  .pager a:hover { border-color: var(--coral); color: var(--coral); }
  .pager .current { background: var(--ink); border-color: var(--ink); \
color: #fff; }
  .pager .prev, .pager .next { background: var(--beige); font-weight: 700; }
  .page-info { margin: 0; text-align: center; color: var(--muted); \
font-size: .85rem; }
  .product-detail { position: relative; display: flow-root; }
  .product-detail::before { float: left; width: min(100%, 26rem); \
margin: 0 2.5rem 1.5rem 0; }
  .product-detail .category { display: inline-block; margin: .2rem 0 0; \
padding: .1rem .65rem; border-radius: 999px; background: #ffe9e4; \
color: var(--coral-dark); font-size: .8rem; font-weight: 700; }
  .product-detail h1 { margin: .5rem 0 .6rem; \
font-size: clamp(1.4rem, 4vw, 1.9rem); letter-spacing: -.03em; }
  .product-detail .badge { margin-bottom: .6rem; }
  .product-detail > .price { margin: 0 0 1.2rem; padding-bottom: 1.2rem; \
border-bottom: 1px solid var(--line); }
  .product-detail > .price .rate, .product-detail > .price .now { \
font-size: 1.6rem; }
  dl.info { display: grid; grid-template-columns: 5rem 1fr; \
gap: .55rem .75rem; margin: 0 0 1.5rem; font-size: .92rem; }
  dl.info dt { color: var(--muted); font-weight: 600; }
  dl.info dd { margin: 0; }
  .description, .reviews { clear: both; margin-top: 1rem; \
padding-top: 1.5rem; border-top: 8px solid var(--beige); }
  .description h2, .reviews h2 { margin: 0 0 .8rem; font-size: 1.2rem; }
  .description p { color: #4a423b; line-height: 1.8; }
  .review-summary { display: inline-block; margin: 0 0 1rem; \
padding: .6rem 1.1rem; border-radius: 14px; background: var(--beige); }
  .review-summary .avg { color: var(--coral); font-size: 1.5rem; \
font-weight: 800; vertical-align: -2px; }
  .review-summary .count { font-weight: 700; }
  .review-list { list-style: none; padding: 0; margin: 0; }
  .review { padding: 1rem 0; border-top: 1px solid var(--line); }
  .review .stars { margin-right: .5rem; color: #f5a524; \
letter-spacing: .05em; }
  .review .date, .review .option { margin-right: .5rem; \
color: var(--muted); font-size: .82rem; }
  .review .option { padding: .05rem .5rem; border-radius: 6px; \
background: var(--beige); }
  .review .body { margin: .45rem 0 0; color: #3b342e; }
  .review-list .empty { padding: 2rem 0; color: var(--muted); \
text-align: center; }
  #more-reviews { display: block; width: 100%; margin: 1rem 0; \
padding: .85rem; border: 1px solid var(--ink); border-radius: 12px; \
background: #fff; color: var(--ink); font: inherit; font-weight: 700; \
cursor: pointer; }
  #more-reviews:hover { background: var(--ink); color: #fff; }
  footer { margin-top: 2rem; padding: 2rem var(--pad) 2.4rem; \
color: #bdb2a7; font-size: .82rem; background: #2b2622; \
border-top: 0; }
  footer::before { content: ""; display: block; width: 30px; \
height: 30px; margin-bottom: .6rem; \
background: $logo center / contain no-repeat; }
  footer p { margin: 0; }
""").substitute(icons=ICONS, logo=LOGO)

FOOTER = f"""<footer>
  <p>이 책의 7장·부록 실습 페이지입니다.
  상점·상품·가격·리뷰는 모두 실습용으로 지어낸 값이며,
  리뷰 작성자 정보는 싣지 않았습니다.</p>
</footer>"""


def page(title, body, script="", products=()):
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | {SHOP_NAME}</title>
<style>
{STYLE}
{photo_css(products)}</style>
</head>
<body>
{body}
{FOOTER}
{script}<script src="/assets/home-link.js" defer></script>
</body>
</html>
"""


def header(home, extra=""):
    return f"""<header>
  <p class="logo"><a href="{home}">{SHOP_NAME}</a> · 실습용</p>{extra}
</header>"""


def price_html(product, indent):
    pad = " " * indent
    lines = [f'{pad}<p class="price">']
    if product["sale"] < product["price"]:
        rate = round((1 - product["sale"] / product["price"]) * 100)
        lines.append(f'{pad}  <del class="original">'
                     f'{won(product["price"])}</del>')
        lines.append(f'{pad}  <strong class="now">'
                     f'{won(product["sale"])}</strong>')
        lines.append(f'{pad}  <span class="rate">{rate}%</span>')
    else:
        lines.append(f'{pad}  <strong class="now">'
                     f'{won(product["price"])}</strong>')
    lines.append(f"{pad}</p>")
    return "\n".join(lines)


def soldout_html(product):
    if product["sold_out"]:
        return '\n      <span class="badge soldout">품절</span>'
    return ""


def card_html(product):
    count = product["review_count"]
    score = ""
    if count:
        score = f'<span class="score">★ {product["avg"]}</span> '
    return f"""    <li class="product" data-product-id="{product["id"]}">
      <a class="name" href="../item/{product["id"]}.html">\
{product["name"]}</a>{soldout_html(product)}
{price_html(product, 6)}
      <p class="rating">{score}\
<span class="review-count">리뷰 {count}</span></p>
    </li>"""


def pager_window(number, last):
    """번호 창: 1~5쪽이면 1~5, 6~10쪽이면 6~10(흔한 쇼핑몰 모양)."""
    first = (number - 1) // PAGER_SIZE * PAGER_SIZE + 1
    return range(first, min(first + PAGER_SIZE - 1, last) + 1)


def pager_html(number, last):
    # 이전·다음은 한 쪽씩. 번호는 지금 쪽이 든 창(5개)만 보인다
    lines = ['  <nav class="pager">']
    if number > 1:
        lines.append(f'    <a class="prev" href="{number - 1}.html">이전</a>')
    for n in pager_window(number, last):
        if n == number:
            lines.append(f'    <strong class="current">{n}</strong>')
        else:
            lines.append(f'    <a class="page" href="{n}.html">{n}</a>')
    if number < last:
        lines.append(f'    <a class="next" href="{number + 1}.html">다음</a>')
    lines.append("  </nav>")
    lines.append(f'  <p class="page-info">{number} / {last}쪽</p>')
    return "\n".join(lines)


def list_page(number, last, products):
    cards = "\n".join(card_html(p) for p in products)
    body = f"""{header("../index.html")}
<main>
  <h1 id="page-title">겨울 상의</h1>
  <p class="total">총 {PRODUCT_TOTAL}개 상품 · 등록순</p>
  <ul class="product-list">
{cards}
  </ul>
{pager_html(number, last)}
</main>"""
    return page(f"겨울 상의 {number}쪽", body, products=products)


DETAIL_SCRIPT = """<script>
  // 리뷰: 페이지를 연 뒤 20개씩 따로 받아 그림(받은 HTML에는 없음)
  const productId =
    document.querySelector(".product-detail").dataset.productId;
  const list = document.querySelector("#review-list");
  const more = document.querySelector("#more-reviews");
  let lastPage = 0;

  function addText(parent, tag, className, text) {
    const element = document.createElement(tag);
    element.className = className;
    element.textContent = text;
    parent.appendChild(element);
    return element;
  }

  function makeReview(review) {
    const item = document.createElement("li");
    item.className = "review";
    item.dataset.reviewId = review.id;
    const stars = "★".repeat(review.rating) +
      "☆".repeat(5 - review.rating);
    const mark = addText(item, "span", "stars", stars);
    mark.dataset.rating = review.rating;
    addText(item, "span", "date", review.date);
    addText(item, "span", "option", review.option);
    addText(item, "p", "body", review.body);
    return item;
  }

  async function loadReviews() {
    more.disabled = true;
    const url = "../api/reviews/" + productId + "/" +
      (lastPage + 1) + ".json";
    const response = await fetch(url);
    const data = await response.json();
    if (data.total === 0) {
      addText(list, "li", "empty", "아직 리뷰가 없습니다.");
    }
    for (const review of data.reviews) {
      list.appendChild(makeReview(review));
    }
    lastPage = data.page;
    if (data.has_more) {
      more.hidden = false;
      more.disabled = false;
    } else {
      more.remove();  // 마지막 리뷰까지 받으면 버튼이 사라진다
    }
  }

  more.addEventListener("click", loadReviews);
  loadReviews();
</script>
"""


def detail_page(product, list_number):
    count = product["review_count"]
    avg = product["avg"] if count else "-"
    back = f'\n  <p><a href="../list/{list_number}.html">목록으로</a></p>'
    intro = " ".join(product["intro"])
    badge = ""
    if product["sold_out"]:
        badge = '\n    <span class="badge soldout">품절</span>'
    body = f"""{header("../index.html", back)}
<main>
  <article class="product-detail" data-product-id="{product["id"]}">
    <p class="category">{product["category"]}</p>
    <h1 class="name">{product["name"]}</h1>{badge}
{price_html(product, 4)}
    <dl class="info">
      <dt>색상</dt><dd class="colors">{", ".join(product["colors"])}</dd>
      <dt>사이즈</dt><dd class="sizes">{", ".join(product["sizes"])}</dd>
      <dt>소재</dt><dd class="material">{product["material"]}</dd>
      <dt>배송</dt><dd class="shipping">{product["shipping"]}</dd>
    </dl>
    <section class="description">
      <h2>상품 설명</h2>
      <p>{intro}</p>
    </section>
    <section class="reviews">
      <h2>리뷰</h2>
      <p class="review-summary">평점 <span class="avg">{avg}</span>
        · 리뷰 <span class="count">{count}</span>개</p>
      <ul class="review-list" id="review-list"></ul>
      <button type="button" id="more-reviews" hidden>리뷰 더 보기</button>
    </section>
  </article>
</main>"""
    return page(product["name"], body, DETAIL_SCRIPT, [product])


def index_page(last):
    body = f"""{header("index.html")}
<main>
  <h1>{SHOP_NAME}</h1>
  <p>니트·맨투맨·후드·카디건·조끼·플리스, 겨울 상의 \
{PRODUCT_TOTAL}개를 모았습니다.</p>
  <p><a class="category-link" href="list/1.html">겨울 상의 전체 보기</a>
    ({last}쪽)</p>
</main>"""
    return page("겨울 상의 모음", body)


# ---- 쓰기 -----------------------------------------------------------

def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_reviews(product, reviews):
    total = len(reviews)
    pages = max(1, -(-total // REVIEWS_PER_PAGE))
    for number in range(1, pages + 1):
        start = (number - 1) * REVIEWS_PER_PAGE
        chunk = reviews[start:start + REVIEWS_PER_PAGE]
        data = {
            "product_id": product["id"],
            "page": number,
            "per_page": REVIEWS_PER_PAGE,
            "total": total,
            "has_more": number < pages,
            "reviews": chunk,
        }
        text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        name = f"api/reviews/{product['id']}/{number}.json"
        write(OUT_DIR / name, text)


def main():
    rng = random.Random(SEED)
    products = make_products(rng)
    next_id = 1
    for product in products:
        reviews = make_reviews(rng, product, next_id)
        next_id += len(reviews)
        product["avg"] = average(reviews)
        product["reviews"] = reviews

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    last = -(-PRODUCT_TOTAL // PER_PAGE)
    write(OUT_DIR / "index.html", index_page(last))
    for number in range(1, last + 1):
        start = (number - 1) * PER_PAGE
        chunk = products[start:start + PER_PAGE]
        write(OUT_DIR / f"list/{number}.html",
              list_page(number, last, chunk))
        for product in chunk:
            write(OUT_DIR / f"item/{product['id']}.html",
                  detail_page(product, number))
            write_reviews(product, product["reviews"])
    print(f"상품 {len(products)}개, 목록 {last}쪽, "
          f"리뷰 {next_id - 1}개 → {OUT_DIR}")


if __name__ == "__main__":
    main()
