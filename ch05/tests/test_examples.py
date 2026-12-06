"""5장 예제를 로컬 서빙한 /06/에 돌려 출력·CSV를 확인한다."""
import difflib
import importlib.util
import json

import pytest

import browser_collect
import catch_json
import first_try
import open_browser
import practice_quotes
from conftest import CH05

STEP05 = CH05 / "_steps" / "05-no-wait" / "browser_collect.py"


def point_collect(module, monkeypatch, site, auth_file, tmp_path):
    monkeypatch.setattr(module, "LIST_URL", site + "/06/")
    monkeypatch.setattr(module, "AUTH_FILE", auth_file)
    monkeypatch.setattr(module, "CSV_PATH", tmp_path / "deals.csv")


def test_first_try_sees_empty_list(site, monkeypatch, capsys):
    monkeypatch.setattr(first_try, "URL", site + "/06/")
    first_try.main()
    assert capsys.readouterr().out.splitlines() == [
        "상태 코드: 200",
        "특가 항목: 0건",
        "'총 N건' 칸: ''",
        "login.html이 들어 있나: True",
    ]


def test_open_browser_lands_on_login(site, monkeypatch, capsys):
    monkeypatch.setattr(open_browser, "URL", site + "/06/")
    open_browser.main()
    assert capsys.readouterr().out.splitlines() == [
        f"연 주소: {site}/06/",
        f"도착한 주소: {site}/06/login.html",
        "창 제목: 파트너 로그인 | 늘쉼 파트너 포털",
    ]


def test_save_login_writes_auth(auth_file):
    state = json.loads(auth_file.read_text(encoding="utf-8"))
    names = [item["name"] for item in state["origins"][0]["localStorage"]]
    assert names == ["partner_login"]


def test_browser_collect_37(site, auth_file, tmp_path, monkeypatch,
                            capsys):
    point_collect(browser_collect, monkeypatch, site, auth_file, tmp_path)
    browser_collect.main()
    assert capsys.readouterr().out.splitlines() == [
        "1번 누름: 20건",
        "2번 누름: 30건",
        "3번 누름: 37건",
        "멈춘 이유: '더 보기' 버튼 없음 / 37건 (화면 총 37건)",
    ]
    raw = (tmp_path / "deals.csv").read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")  # utf-8-sig
    lines = raw.decode("utf-8-sig").splitlines()
    assert lines[0] == "특가번호,숙소,지역,객실,특가,투숙기간"
    assert lines[1] == ("d01,여울 한옥 늘봄재,가람시 여울동,온돌방(2인),"
                        '"89,000원",12월 8일~12월 11일 투숙')
    assert len(lines) == 38
    assert lines[-1].startswith("d37,하늬 산골 황토방,")


def test_headless_true_same_count(site, auth_file, tmp_path, monkeypatch,
                                  capsys):
    point_collect(browser_collect, monkeypatch, site, auth_file, tmp_path)
    monkeypatch.setattr(browser_collect, "HEADLESS", True)
    browser_collect.main()
    last = capsys.readouterr().out.splitlines()[-1]
    assert last == "멈춘 이유: '더 보기' 버튼 없음 / 37건 (화면 총 37건)"


def test_max_clicks_stops(site, auth_file, tmp_path, monkeypatch, capsys):
    point_collect(browser_collect, monkeypatch, site, auth_file, tmp_path)
    monkeypatch.setattr(browser_collect, "MAX_CLICKS", 2)
    browser_collect.main()
    assert capsys.readouterr().out.splitlines() == [
        "1번 누름: 20건",
        "2번 누름: 30건",
        "멈춘 이유: MAX_CLICKS(2)에 닿음 / 30건 (화면 총 37건)",
    ]


def test_expired_login_stops(site, auth_file, tmp_path, monkeypatch):
    state = json.loads(auth_file.read_text(encoding="utf-8"))
    item = state["origins"][0]["localStorage"][0]
    value = json.loads(item["value"])
    value["expires"] = 0
    item["value"] = json.dumps(value)
    expired = tmp_path / "expired.json"
    expired.write_text(json.dumps(state), encoding="utf-8")
    point_collect(browser_collect, monkeypatch, site, expired, tmp_path)
    with pytest.raises(SystemExit) as stopped:
        browser_collect.main()
    assert str(stopped.value) == \
        "로그인이 풀렸습니다. save_login.py부터 다시"
    assert not (tmp_path / "deals.csv").exists()


def test_missing_auth_file_errors(site, tmp_path, monkeypatch):
    point_collect(browser_collect, monkeypatch, site,
                  tmp_path / "none.json", tmp_path)
    with pytest.raises(Exception, match="Error reading storage state"):
        browser_collect.main()


def load_step05():
    spec = importlib.util.spec_from_file_location("step05", STEP05)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_step05_reads_before_drawn(site, auth_file, tmp_path,
                                   monkeypatch, capsys):
    step05 = load_step05()
    point_collect(step05, monkeypatch, site, auth_file, tmp_path)
    step05.main()
    # 그려지기 전에 읽어 37건에 못 미친다(보통 0건)
    assert capsys.readouterr().out.splitlines() in (
        ["0건 (화면 )"], ["10건 (화면 총 37건)"])


def test_step05_differs_only_in_click_block():
    step = STEP05.read_text(encoding="utf-8").splitlines()
    final = (CH05 / "browser_collect.py").read_text(
        encoding="utf-8").splitlines()
    matcher = difflib.SequenceMatcher(a=step, b=final, autojunk=False)
    changes = [op for op in matcher.get_opcodes() if op[0] != "equal"]
    # 1행 설명 글, 완성본 12~27행(MAX_CLICKS, click_until_done) 더함,
    # 63행 reason 한 줄 더함, 마지막 print 한 줄 바꿈. 나머지는 같다
    assert changes == [
        ("replace", 0, 1, 0, 1),
        ("insert", 11, 11, 11, 27),
        ("insert", 46, 46, 62, 63),
        ("replace", 51, 52, 68, 69),
    ]
    assert final[11].startswith("MAX_CLICKS = 20")
    assert final[62] == "        reason = click_until_done(page)"


def test_read_deals_from_html():
    html = """<p id="deal-total">총 2건</p><ul>
    <li class="deal" data-deal-id="d01"><h3 class="name">가 숙소</h3>
    <p class="region">가람시</p><p class="room">더블</p>
    <p class="price">89,000원</p><p class="stay">12월 8일 투숙</p></li>
    <li class="deal" data-deal-id="d02"><h3 class="name">나 숙소</h3></li>
    </ul>"""
    rows, total = browser_collect.read_deals(html)
    assert total == "총 2건"
    assert rows[0] == {"특가번호": "d01", "숙소": "가 숙소", "지역": "가람시",
                       "객실": "더블", "특가": "89,000원",
                       "투숙기간": "12월 8일 투숙"}
    assert rows[1]["지역"] == ""  # 없는 칸은 빈 값


def test_catch_json_two_roads_same(site, auth_file, monkeypatch, capsys):
    monkeypatch.setattr(catch_json, "LIST_URL", site + "/06/")
    monkeypatch.setattr(catch_json, "AUTH_FILE", auth_file)
    catch_json.main()
    assert capsys.readouterr().out.splitlines() == [
        f"잡은 응답: {site}/06/data/deals-2.json",
        "브라우저 안: 10건, 총 37건, 첫 항목 d11 여울역 비즈니스호텔",
        "직접 요청: 10건, 총 37건, 첫 항목 d11 여울역 비즈니스호텔",
        "두 길의 데이터가 같은가: True",
    ]


def test_book_code_lines_within_72_chars():
    files = [path for path in CH05.rglob("*.py")
             if "tests" not in path.parts and "_output" not in path.parts]
    assert len(files) == 7
    for path in files:
        for number, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), start=1):
            assert len(line) <= 72, f"{path.name}:{number}"


def test_no_sleep_in_book_code():
    for name in ["browser_collect.py", "catch_json.py", "save_login.py"]:
        text = (CH05 / name).read_text(encoding="utf-8")
        assert "sleep" not in text and "wait_for_timeout" not in text


@pytest.mark.network
def test_practice_quotes_real(capsys):
    practice_quotes.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "requests로 받은 인용문: 0개"
    assert lines[1] == "Playwright로 그린 뒤 인용문: 10개"
    assert lines[2].startswith("첫 인용문: “The world as we have created")
