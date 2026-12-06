"""모의 서버 /stock/(8장 무대)의 가상 데이터를 만든다.

가상 종목 150개의 하루 시세(2026-12-04 장 마감 기준)와 가상 공시
40건을 stock/data/에 JSON으로 쓴다. 난수 씨앗을 고정해 다시 돌려도
글자 하나까지 같은 파일이 나온다.

    python mock_server/stock/make_data.py

회사·종목코드·시세·공시는 모두 지어낸 값이다. 종목코드는 실제
코드(숫자 6자리)와 겹치지 않게 VS + 숫자 3자리로 쓴다. 상한가·하한가
계산과 호가 단위는 실제 규칙을 단순하게 흉내 낸 것이다.
"""
import json
import random
from pathlib import Path

SEED = 8
TRADE_DATE = "2026-12-04"
OUT_DIR = Path(__file__).parent / "data"

# 회사 이름 = 앞말 + 업종 뒷말. 앞말 하나에 뒷말 둘(같은 그룹처럼)
PREFIXES = """물너울 별숲 다솜 시나브로 도담 늘솜 벼리 단미 볕뉘 산들
은가비 소담 함초롬 희나리 도래솔 별하 달보드레 물마루 바람꽃 너나들이
해찬 아띠 차오름 그린나래 온새미로 꽃잠 초롱 미쁨 새벽별 나린
꽃뫼 솔찬 구름결 잔별 해밀 아름드리 물비늘 예그리나 그루터기 볕살
꽃샘 늘품 모래톱 아리솔 우듬지 조약돌 햇귀 새암 물꽃 달빛길
별찌 고운결 마루나 윤빛 꽃내음 하제 비나리 미리솔 해윰 도란
다미 찬솔 꽃님 별다래 이내 시울 가비 물안 소나기 아람
노루목 볕들 돌샘 별바라기 잎새""".split()

SUFFIXES = {  # 뒷말: 업종
    "반도체": "반도체", "바이오": "바이오", "에너지": "에너지",
    "식품": "식품", "로보틱스": "기계", "게임즈": "게임",
    "모터스": "자동차부품", "제약": "제약", "화학": "화학",
    "섬유": "섬유", "소프트": "소프트웨어", "코스메틱": "화장품",
    "솔라": "에너지", "건설": "건설", "텔레콤": "통신",
    "전자": "전자부품", "푸드": "식품", "스틸": "철강",
    "상사": "유통", "엔터": "엔터테인먼트", "제과": "식품",
    "해운": "해운", "유통": "유통", "배터리": "2차전지",
    "페이": "핀테크", "에어": "항공", "조선": "조선",
    "개발": "건설", "리빙": "가구", "광학": "전자부품",
    "메디칼": "의료기기", "스페이스": "우주항공",
    "디스플레이": "디스플레이", "에듀": "교육", "정밀": "기계",
    "소재": "화학", "클라우드": "소프트웨어", "물류": "운송",
    "헬스케어": "의료기기", "네트웍스": "통신", "케미칼": "화학",
    "미디어": "미디어", "금속": "철강", "엔지니어링": "건설",
}

UPPER = {"VS048", "VS114"}           # 상한가로 끝난 종목
LOWER = {"VS076", "VS130"}           # 하한가로 끝난 종목
FLAT = {"VS009", "VS046", "VS120"}   # 보합(전일 종가와 같음)
BUSY = {"VS024", "VS033", "VS057", "VS070", "VS087", "VS099"}

# (이 값 미만이면, 호가 단위)
TICKS = [(2_000, 1), (5_000, 5), (20_000, 10), (50_000, 50),
         (200_000, 100), (500_000, 500)]


def tick_size(price):
    for limit, size in TICKS:
        if price < limit:
            return size
    return 1_000


def round_tick(price):
    size = tick_size(price)
    return round(price / size) * size


def floor_tick(price):
    return price // tick_size(price) * tick_size(price)


def ceil_tick(price):
    size = tick_size(price)
    return -(-price // size) * size


def make_companies(rnd):
    companies = []
    for prefix in PREFIXES:
        for suffix in rnd.sample(sorted(SUFFIXES), 2):
            companies.append((prefix + suffix, SUFFIXES[suffix]))
    rnd.shuffle(companies)
    return companies


def make_quote(rnd, code, name, sector):
    prev = round_tick(int(1_500 * (280 ** rnd.random())))
    upper = floor_tick(prev * 13 // 10)
    lower = ceil_tick(-(-prev * 7 // 10))
    clamp = lambda p: max(lower, min(upper, p))  # noqa: E731
    open_ = clamp(round_tick(prev * (1 + rnd.uniform(-0.02, 0.02))))
    if code in UPPER:
        close = upper
    elif code in LOWER:
        close = lower
    elif code in FLAT:
        close = prev
    else:
        close = clamp(round_tick(prev * (1 + rnd.uniform(-0.07, 0.07))))
        if close == prev:
            close = prev + tick_size(prev)
    top = max(open_, close)
    bottom = min(open_, close)
    high = clamp(round_tick(top * (1 + rnd.uniform(0, 0.025))))
    low = clamp(round_tick(bottom * (1 - rnd.uniform(0, 0.025))))
    if code in UPPER:
        high = upper
    if code in LOWER:
        low = lower
    volume = int(20_000 * (150 ** rnd.random()))
    if code in UPPER | LOWER:
        volume *= 15
    elif code in BUSY:
        volume *= 5
    shares = rnd.randrange(4_000_000, 150_000_000, 100_000)
    trade_value = volume * (open_ + high + low + close) // 4
    return {
        "code": code, "name": name, "sector": sector,
        "shares": shares, "prev_close": prev, "open": open_,
        "high": high, "low": low, "close": close,
        "change": close - prev,
        "change_rate": round((close - prev) / prev * 100, 2),
        "volume": volume, "trade_value": trade_value,
        "upper_limit": upper, "lower_limit": lower,
    }


def make_quotes():
    rnd = random.Random(SEED)
    quotes = []
    for number, (name, sector) in enumerate(make_companies(rnd), 1):
        code = f"VS{number:03d}"
        quotes.append(make_quote(rnd, code, name, sector))
    return quotes


# ---- 공시 ---------------------------------------------------------

def korean_won(amount):
    """184200000000 → '1,842억 원' (만 원 아래는 없어야 한다)."""
    assert amount % 10_000 == 0, amount
    jo, rest = divmod(amount, 10**12)
    eok, rest = divmod(rest, 10**8)
    man = rest // 10**4
    parts = []
    if jo:
        parts.append(f"{jo:,}조")
    if eok:
        parts.append(f"{eok:,}억")
    if man:
        parts.append(f"{man:,}만")
    return " ".join(parts) + " 원"


UNITS = {"won": ("원", 1), "million": ("백만 원", 1_000_000)}


def in_unit(amount, style):
    """금액을 표의 단위로 바꾼 글자. 나누어떨어져야 한다."""
    _, size = UNITS[style]
    assert amount % size == 0, (amount, style)
    return f"{amount // size:,}"


def amount_table(rows, style, head=None):
    """행 목록 → 표 블록. 행 안의 정수는 원 단위 금액으로 본다."""
    unit, _ = UNITS[style]
    cells = [[in_unit(v, style) if isinstance(v, int) else v
              for v in row] for row in rows]
    block = {"type": "table", "unit": f"(단위: {unit})", "rows": cells}
    if head:
        block["head"] = head
    return block


def ratio(part, whole):
    return f"{part / whole * 100:.2f}"


def para(text):
    return {"type": "p", "text": text}


def decided_line(spec):
    day = spec.get("decided", spec["at"][:10])
    return para(f"이사회 결의일(결정일): {day}")


def contract(spec, quote):
    amount, sales = spec["amount"], spec["sales"]
    blocks = [para(f"1. 계약 내용: {spec['what']}")]
    if spec["style"] == "text":
        blocks.append(para(
            f"2. 회사는 {spec['partner']}와 위 계약을 맺었습니다. "
            f"계약금액은 {korean_won(amount)}으로 최근 매출액 "
            f"{korean_won(sales)}의 {ratio(amount, sales)}%에 "
            "해당합니다(부가가치세 제외)."))
    else:
        blocks.append(amount_table([
            ["계약금액", amount], ["최근 매출액", sales],
            ["매출액 대비(%)", ratio(amount, sales)],
        ], spec["style"]))
        blocks.append(para(f"2. 계약상대방: {spec['partner']}"))
    blocks.append(para(f"3. 계약기간: {spec['period']}"))
    blocks.append(decided_line(spec))
    return "계약금액", blocks


def correction(spec, quote, original):
    blocks = [para(f"정정 대상 공시: {original['submitted_at'][:10]} "
                   f"제출 「{original['title']}」"),
              para(f"정정 사유: {spec['reason']}")]
    if spec["style"] == "text":
        blocks.append(para(spec["text"]))
    else:
        blocks.append(amount_table(spec["rows"], spec["style"],
                                   head=["항목", "정정 전", "정정 후"]))
    blocks.append(para("정정 사항 외의 내용은 처음 공시와 같습니다."))
    return "계약금액", blocks


def cancellation(spec, quote, original):
    first = original["submitted_at"][:10] if original else spec["first"]
    blocks = [para(f"1. 해지 계약: {spec['what']}"),
              amount_table([["해지금액", spec["amount"]],
                            ["최근 매출액", spec["sales"]]],
                           spec["style"]),
              para(f"2. 해지 사유: {spec['reason']}"),
              para(f"3. 최초 공시일: {first}"),
              decided_line(spec)]
    return "해지금액", blocks


def rights_issue(spec, quote):
    price = floor_tick(quote["prev_close"] * 3 // 4)
    count = spec["new_shares"]
    amount = price * count
    spec["amount"] = amount
    blocks = [para("1. 신주의 종류: 보통주식"),
              para(f"2. 신주의 수: {count:,}주")]
    if spec["style"] == "text":
        blocks.append(para(
            f"3. 1주당 예정 발행가는 {price:,}원이며, 이에 따른 "
            f"발행 총액은 {korean_won(amount)}입니다. "
            f"자금은 {spec['use']}에 씁니다."))
    else:
        blocks.append(amount_table([
            ["1주당 예정 발행가", f"{price:,}"], ["발행 총액", amount],
        ], spec["style"]))
        blocks.append(para(f"3. 자금 사용 목적: {spec['use']}"))
    blocks.append(para("4. 증자 방식: 주주배정 후 실권주 일반공모"))
    blocks.append(decided_line(spec))
    return "발행 총액", blocks


def dividend(spec, quote):
    per_share = spec["per_share"]
    amount = per_share * quote["shares"]
    spec["amount"] = amount
    rate = per_share / quote["close"] * 100
    blocks = [para("1. 배당 구분: 분기배당(현금배당)")]
    if spec["style"] == "text":
        blocks.append(para(
            f"2. 1주당 배당금은 {per_share:,}원, 배당금 총액은 "
            f"{korean_won(amount)}입니다. 시가배당률은 "
            f"{rate:.2f}%입니다."))
    else:
        blocks.append(amount_table([
            ["1주당 배당금", f"{per_share:,}"],
            ["배당금 총액", amount],
            ["시가배당률(%)", f"{rate:.2f}"],
        ], spec["style"]))
    blocks.append(para("3. 배당 기준일: 2026-12-31"))
    blocks.append(decided_line(spec))
    return "배당금 총액", blocks


def buyback(spec, quote):
    amount = spec["amount"]
    count = amount // quote["close"]
    blocks = [para(f"1. 취득 예정 주식 수: 보통주 {count:,}주")]
    if spec["style"] == "text":
        blocks.append(para(
            f"2. 취득 예정 금액은 {korean_won(amount)}이며, "
            "주가 안정과 주주가치 제고를 위해 장내에서 사들입니다."))
    else:
        blocks.append(amount_table(
            [["취득 예정 금액", amount]], spec["style"]))
        blocks.append(para("2. 취득 목적: 주가 안정과 주주가치 제고"))
    blocks.append(para("3. 취득 예상 기간: 2026-12-07 ~ 2027-03-06"))
    blocks.append(decided_line(spec))
    return "취득 예정 금액", blocks


def facility(spec, quote):
    amount, equity = spec["amount"], spec["equity"]
    blocks = [para(f"1. 투자 내용: {spec['what']}")]
    if spec["style"] == "text":
        blocks.append(para(
            f"2. 투자금액은 {korean_won(amount)}으로 자기자본 "
            f"{korean_won(equity)}의 {ratio(amount, equity)}%입니다."))
    else:
        blocks.append(amount_table([
            ["투자금액", amount], ["자기자본", equity],
            ["자기자본 대비(%)", ratio(amount, equity)],
        ], spec["style"]))
    blocks.append(para(f"3. 투자 기간: {spec['period']}"))
    blocks.append(decided_line(spec))
    return "투자금액", blocks


def stake(spec, quote):
    amount = spec["amount"]
    blocks = [para(f"1. 취득 대상: {spec['what']}")]
    if spec["style"] == "text":
        blocks.append(para(
            f"2. 취득금액은 {korean_won(amount)}이며, 취득 후 "
            f"지분율은 {spec['share']}%입니다."))
    else:
        blocks.append(amount_table([
            ["취득금액", amount], ["취득 후 지분율(%)", spec["share"]],
        ], spec["style"]))
    blocks.append(para(f"3. 취득 목적: {spec['use']}"))
    blocks.append(decided_line(spec))
    return "취득금액", blocks


def ir_event(spec, quote):
    blocks = [
        para(f"1. 일시: {spec['when']}"),
        para(f"2. 대상: {spec['who']}"),
        para(f"3. 내용: {spec['what']}"),
        para("4. 설명회 자료는 회사 누리집에 올릴 예정입니다."),
    ]
    return None, blocks


def inquiry_answer(spec, quote):
    blocks = [
        para("1. 조회공시 요구 내용: 최근 현저한 시황 변동"),
        para(f"2. 답변: {spec['answer']}"),
    ]
    return None, blocks


CONTRACT = "단일판매·공급계약체결"
KINDS = {
    "contract": (CONTRACT, contract),
    "correction": (f"[기재정정]{CONTRACT}", correction),
    "cancel": ("단일판매·공급계약해지", cancellation),
    "rights": ("유상증자결정", rights_issue),
    "dividend": ("현금·현물배당결정", dividend),
    "buyback": ("자기주식취득결정", buyback),
    "facility": ("신규시설투자등", facility),
    "stake": ("타법인주식및출자증권취득결정", stake),
    "ir": ("기업설명회(IR)개최(안내공시)", ir_event),
    "inquiry": ("조회공시요구(현저한시황변동)에대한답변", inquiry_answer),
}
NEEDS_ORIGINAL = {"correction", "cancel"}

HIDDEN = "(영업비밀 보호를 위해 비공개)"

# key: 정정·해지 공시가 처음 공시를 가리킬 때 쓰는 이름
SPECS = [
    # 단일판매·공급계약체결 10건
    {"key": "C1", "code": "VS048", "at": "2026-12-04 07:42",
     "kind": "contract", "style": "million",
     "amount": 184_200_000_000, "sales": 412_300_000_000,
     "what": "전기차용 배터리 모듈 공급",
     "partner": f"해외 소재 완성차 제조사{HIDDEN}",
     "period": "2027-01-01 ~ 2029-12-31", "decided": "2026-12-03"},
    {"key": "C2", "code": "VS114", "at": "2026-12-04 08:05",
     "kind": "contract", "style": "text",
     "amount": 31_500_000_000, "sales": 98_700_000_000,
     "what": "소형 위성 구조 부품 공급",
     "partner": f"국내 소재 위성 제작사{HIDDEN}",
     "period": "2026-12-04 ~ 2027-12-31"},
    {"key": "C3", "code": "VS057", "at": "2026-12-03 16:20",
     "kind": "contract", "style": "won",
     "amount": 18_420_000_000, "sales": 152_300_000_000,
     "what": "반도체 검사 장비 공급",
     "partner": f"해외 소재 반도체 제조사{HIDDEN}",
     "period": "2026-12-03 ~ 2027-11-30"},
    {"key": "C4", "code": "VS033", "at": "2026-12-04 13:05",
     "kind": "contract", "style": "million",
     "amount": 312_000_000_000, "sales": 1_850_000_000_000,
     "what": "LNG 운반선 1척 건조",
     "partner": f"유럽 소재 선주사{HIDDEN}",
     "period": "2026-12-04 ~ 2029-08-31", "decided": "2026-12-02"},
    {"key": "C5", "code": "VS085", "at": "2026-12-02 15:30",
     "kind": "contract", "style": "won",
     "amount": 7_350_000_000, "sales": 210_400_000_000,
     "what": "카메라 모듈 부품 공급",
     "partner": f"해외 소재 휴대전화 제조사{HIDDEN}",
     "period": "2026-12-02 ~ 2027-06-30"},
    {"key": "C6", "code": "VS070", "at": "2026-12-04 16:48",
     "kind": "contract", "style": "text",
     "amount": 52_940_000_000, "sales": 640_000_000_000,
     "what": "공공 임대주택 신축 공사",
     "partner": f"공공기관{HIDDEN}",
     "period": "2026-12-15 ~ 2029-02-28"},
    {"key": "C7", "code": "VS061", "at": "2026-12-03 09:30",
     "kind": "contract", "style": "won",
     "amount": 4_280_000_000, "sales": 21_500_000_000,
     "what": "물류 자동화 로봇 시스템 공급",
     "partner": f"국내 소재 유통 기업{HIDDEN}",
     "period": "2026-12-03 ~ 2027-09-30"},
    {"key": "C8", "code": "VS130", "at": "2026-12-02 10:20",
     "kind": "contract", "style": "million",
     "amount": 96_000_000_000, "sales": 380_000_000_000,
     "what": "중소형 패널 공급",
     "partner": f"해외 소재 전자기기 제조사{HIDDEN}",
     "period": "2027-01-01 ~ 2028-12-31", "decided": "2026-12-01"},
    {"key": "C9", "code": "VS087", "at": "2026-12-04 11:30",
     "kind": "contract", "style": "won",
     "amount": 63_700_000_000, "sales": 455_000_000_000,
     "what": "전기차 구동 부품 공급",
     "partner": f"국내 소재 완성차 제조사{HIDDEN}",
     "period": "2027-03-01 ~ 2030-02-28"},
    {"key": "C10", "code": "VS119", "at": "2026-12-03 14:10",
     "kind": "contract", "style": "text",
     "amount": 12_600_000_000, "sales": 88_000_000_000,
     "what": "산업단지 플랜트 설계",
     "partner": f"국내 소재 화학 기업{HIDDEN}",
     "period": "2026-12-03 ~ 2027-06-30"},
    # 기재정정 2건, 계약해지 2건
    {"key": "R1", "code": "VS061", "at": "2026-12-04 09:00",
     "kind": "correction", "of": "C7", "style": "won",
     "amount": 4_820_000_000, "reason": "계약금액 단순 오기",
     "rows": [["계약금액", 4_280_000_000, 4_820_000_000],
              ["매출액 대비(%)", ratio(4_280_000_000, 21_500_000_000),
               ratio(4_820_000_000, 21_500_000_000)]]},
    {"key": "R2", "code": "VS119", "at": "2026-12-04 10:40",
     "kind": "correction", "of": "C10", "style": "text",
     "amount": 12_600_000_000, "reason": "계약기간 변경",
     "text": "계약기간 종료일을 2027-06-30에서 2027-09-30으로 "
             "고칩니다. 계약금액은 126억 원으로 바뀌지 않았습니다."},
    {"key": "T1", "code": "VS130", "at": "2026-12-04 07:30",
     "kind": "cancel", "of": "C8", "style": "million",
     "amount": 96_000_000_000, "sales": 380_000_000_000,
     "what": "중소형 패널 공급",
     "reason": "계약상대방의 사업 계획 변경에 따른 계약 해지 통보"},
    {"key": "T2", "code": "VS049", "at": "2026-12-03 17:30",
     "kind": "cancel", "style": "won", "first": "2026-08-14",
     "amount": 5_500_000_000, "sales": 64_200_000_000,
     "what": "메모리 반도체 패키징 부품 공급",
     "reason": "계약상대방의 발주 취소", "decided": "2026-12-02"},
    # 유상증자 3건
    {"key": "U1", "code": "VS076", "at": "2026-12-04 07:55",
     "kind": "rights", "style": "won", "new_shares": 8_000_000,
     "use": "임상시험 비용과 운영자금"},
    {"key": "U2", "code": "VS078", "at": "2026-12-03 17:10",
     "kind": "rights", "style": "text", "new_shares": 1_500_000,
     "use": "결제 시스템 개발과 운영자금"},
    {"key": "U3", "code": "VS026", "at": "2026-12-02 16:40",
     "kind": "rights", "style": "million", "new_shares": 3_000_000,
     "use": "연구 설비 구입", "decided": "2026-12-01"},
    # 현금·현물배당 5건
    {"key": "B1", "code": "VS022", "at": "2026-12-02 16:05",
     "kind": "dividend", "style": "won", "per_share": 350},
    {"key": "B2", "code": "VS044", "at": "2026-12-03 15:40",
     "kind": "dividend", "style": "million", "per_share": 800},
    {"key": "B3", "code": "VS103", "at": "2026-12-04 15:10",
     "kind": "dividend", "style": "text", "per_share": 150},
    {"key": "B4", "code": "VS100", "at": "2026-12-04 16:00",
     "kind": "dividend", "style": "won", "per_share": 500},
    {"key": "B5", "code": "VS134", "at": "2026-12-03 16:10",
     "kind": "dividend", "style": "million", "per_share": 600},
    # 자기주식취득 4건
    {"key": "S1", "code": "VS042", "at": "2026-12-04 16:30",
     "kind": "buyback", "style": "text", "amount": 5_000_000_000},
    {"key": "S2", "code": "VS055", "at": "2026-12-03 16:00",
     "kind": "buyback", "style": "won", "amount": 3_000_000_000},
    {"key": "S3", "code": "VS065", "at": "2026-12-04 17:20",
     "kind": "buyback", "style": "million", "amount": 2_500_000_000},
    {"key": "S4", "code": "VS015", "at": "2026-12-02 17:00",
     "kind": "buyback", "style": "text", "amount": 10_000_000_000},
    # 신규시설투자 3건
    {"key": "F1", "code": "VS024", "at": "2026-12-04 09:10",
     "kind": "facility", "style": "million",
     "amount": 125_000_000_000, "equity": 534_000_000_000,
     "what": "중소형 패널 생산 라인 신설",
     "period": "2026-12-04 ~ 2028-06-30"},
    {"key": "F2", "code": "VS034", "at": "2026-12-02 17:45",
     "kind": "facility", "style": "text",
     "amount": 38_600_000_000, "equity": 291_000_000_000,
     "what": "태양광 모듈 생산 설비 증설",
     "period": "2026-12-03 ~ 2027-12-31"},
    {"key": "F3", "code": "VS099", "at": "2026-12-04 14:50",
     "kind": "facility", "style": "won",
     "amount": 210_000_000_000, "equity": 880_000_000_000,
     "what": "배터리 셀 생산 공장 신설",
     "period": "2027-01-02 ~ 2028-12-29", "decided": "2026-12-03"},
    # 타법인주식 취득 3건
    {"key": "O1", "code": "VS096", "at": "2026-12-04 14:20",
     "kind": "stake", "style": "million", "amount": 21_000_000_000,
     "share": "30.00", "what": "가상의 비상장 해상풍력 발전 법인 보통주",
     "use": "해상풍력 사업 진출"},
    {"key": "O2", "code": "VS123", "at": "2026-12-03 11:00",
     "kind": "stake", "style": "won", "amount": 9_800_000_000,
     "share": "40.00", "what": "가상의 비상장 소재 기업 보통주",
     "use": "음극재 원료 공급망 확보"},
    {"key": "O3", "code": "VS082", "at": "2026-12-02 13:20",
     "kind": "stake", "style": "text", "amount": 6_500_000_000,
     "share": "100.00", "what": "가상의 비상장 보안 소프트웨어 기업 보통주",
     "use": "클라우드 보안 서비스 확대"},
    # 기업설명회 4건
    {"key": "I1", "code": "VS029", "at": "2026-12-02 14:00",
     "kind": "ir", "when": "2026-12-10 15:00", "who": "기관투자자",
     "what": "3분기 경영 실적과 신약 개발 현황"},
    {"key": "I2", "code": "VS005", "at": "2026-12-04 10:00",
     "kind": "ir", "when": "2026-12-11 10:00",
     "who": "국내외 기관투자자", "what": "신작 게임 출시 일정과 내년 사업 계획"},
    {"key": "I3", "code": "VS048", "at": "2026-12-04 17:50",
     "kind": "ir", "when": "2026-12-09 16:00", "who": "국내 기관투자자",
     "what": "배터리 모듈 공급 계약 설명과 생산 계획"},
    {"key": "I4", "code": "VS112", "at": "2026-12-03 13:00",
     "kind": "ir", "when": "2026-12-16 14:00", "who": "개인투자자",
     "what": "온라인 교육 사업 현황"},
    # 조회공시 답변 4건
    {"key": "Q1", "code": "VS094", "at": "2026-12-03 12:30",
     "kind": "inquiry",
     "answer": "해외 유통사와 수출 계약을 협의하고 있으나 아직 확정된 "
               "사항은 없습니다. 1개월 안에 다시 공시하겠습니다."},
    {"key": "Q2", "code": "VS076", "at": "2026-12-04 18:00",
     "kind": "inquiry",
     "answer": "주가 급락과 관련해 유상증자 결정(2026-12-04 공시) "
               "외에 공시할 중요한 정보는 없습니다."},
    {"key": "Q3", "code": "VS114", "at": "2026-12-04 17:40",
     "kind": "inquiry",
     "answer": "주가 급등과 관련해 단일판매·공급계약체결(2026-12-04 "
               "공시) 외에 공시할 중요한 정보는 없습니다."},
    {"key": "Q4", "code": "VS138", "at": "2026-12-02 11:10",
     "kind": "inquiry",
     "answer": "최근 주가 변동과 관련해 공시할 중요한 정보는 없습니다."},
]


def make_disclosures(quotes):
    by_code = {quote["code"]: quote for quote in quotes}
    specs = sorted(SPECS, key=lambda spec: spec["at"])
    ids = {spec["key"]: f"d{n:03d}" for n, spec in enumerate(specs, 1)}
    made = {}
    for spec in sorted(specs, key=lambda s: s["kind"] in NEEDS_ORIGINAL):
        spec = dict(spec)  # 원본 SPECS는 그대로 둔다
        quote = by_code[spec["code"]]
        title, build = KINDS[spec["kind"]]
        original = made.get(ids.get(spec.get("of")))
        if spec["kind"] in NEEDS_ORIGINAL:
            label, blocks = build(spec, quote, original)
        else:
            label, blocks = build(spec, quote)
        amount = None
        if label:
            amount = {"label": label, "won": spec["amount"],
                      "style": spec["style"]}
        made[ids[spec["key"]]] = {
            "id": ids[spec["key"]], "code": quote["code"],
            "name": quote["name"], "title": title,
            "submitted_at": spec["at"], "submitter": quote["name"],
            "related_id": ids.get(spec.get("of")),
            "blocks": blocks, "amount": amount,
        }
    return [made[key] for key in sorted(made)]


def write_json(path, data):
    text = json.dumps(data, ensure_ascii=False, indent=1)
    path.write_text(text + "\n", encoding="utf-8")


def main():
    quotes = make_quotes()
    disclosures = make_disclosures(quotes)
    OUT_DIR.mkdir(exist_ok=True)
    write_json(OUT_DIR / "stocks.json",
               {"date": TRADE_DATE, "stocks": quotes})
    write_json(OUT_DIR / "disclosures.json",
               {"disclosures": disclosures})
    print(f"종목 {len(quotes)}개, 공시 {len(disclosures)}건 → {OUT_DIR}")


if __name__ == "__main__":
    main()
