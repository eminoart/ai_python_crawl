# 3장. 한 페이지에서 수백 건으로: 링크 따라가기, 정제, 저장

`collect_all.py`는 연습 사이트 /03/의 목록 3쪽을 넘기며 상세 HTML을 `raw/`에 저장하고, `clean_save.py`는 `raw/`만 읽어 정제한 뒤 `listings.csv`로 저장합니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `collect_all.py` | robots.txt를 읽고, '다음' 링크를 따라 목록을 끝 쪽까지 넘기며 상세 HTML을 받는 즉시 `raw/`에 저장. 막힌 주소는 건너뜀, 같은 주소는 한 번만 |
| `regex_mini.py` | 정규식 여섯 가지를 분양가·세대수·입주 글자에 대어 보기 |
| `clean_save.py` | 완성본. 억·만을 원으로, '문의'는 빈칸으로, 입주 표기 통일. 정해 둔 모양 밖의 표기는 `ValueError`로 멈춤 → `listings.csv`, 행 수·빈칸 수·중복 수 |
| `practice_books.py` | 실전 상자: books.toscrape.com 목록 2쪽의 제목·가격 → `books.csv` |
| `requirements.txt` | 0장과 같은 목록(새로 설치할 것 없음. pandas를 이 장에서 처음 씀) |
| `.gitignore` | 실행하면 생기는 파일을 저장소에서 뺌 |
| `_steps/` | 본문 단계별 중간 상태. `04-first-clean/clean_save.py`는 숫자만 남기는 일부러 만든 첫 시도(오류 없이 틀린 값이 저장됨) |
| `_output/` | 저자가 실제로 실행한 결과. 내 출력과 견줘 봅니다. 그 안의 `route_to_local.py`는 저자 검증 도구로, 따라 할 때는 쓰지 않습니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

0장에서 만든 `crawling-lab/`에서 가상환경을 켠 뒤 실행합니다. 파일은 본문대로 `crawling-lab/ch03/`에 만들거나 이 폴더에서 복사합니다(Windows·macOS 공통).

```bash
mkdir ch03
python ch03/collect_all.py
python ch03/regex_mini.py
python ch03/clean_save.py
python ch03/practice_books.py
```

- `collect_all.py`는 요청 28번, 사이마다 1초라 30초쯤 걸립니다. 멈춘 것이 아닙니다.
- `clean_save.py`는 사이트에 요청하지 않고 `raw/`만 읽습니다. `collect_all.py`를 먼저 돌리지 않으면 `FileNotFoundError: … raw/links.txt`가 납니다.
- 확인: `clean_save.py`의 `행 수: 24 (링크 25 - 중복 1)`과 목록 첫머리의 "총 24개 단지"가 같으면 됩니다. `잔여세대: 24`(모든 행 빈칸)는 정상이며 4장에서 채웁니다.
- `listings.csv`는 `utf-8-sig`로 저장해 엑셀에서 열어도 한글이 깨지지 않습니다.

## 준비물

- 키: 없음. 모의 서버: 필요 없음
- 인터넷: 연습 사이트 `https://ai-python-crawl.vercel.app/03/`과 `/robots.txt`, books.toscrape.com(실전 상자). `regex_mini.py`·`clean_save.py`는 인터넷이 필요 없습니다.

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `ch03/raw/a01.html`~`a24.html`, `ch03/raw/links.txt`: `collect_all.py`가 실행할 때마다 지우고 새로 받습니다. `raw/`에는 다른 파일을 넣지 않습니다.
- `ch03/listings.csv`(4장에서 읽음), `ch03/books.csv`

## 엑셀로 열 때

`listings.csv`를 엑셀에서 더블클릭해 열면 `입주` 열의 `2027-03` 같은 값이 `Mar.27`처럼 날짜로 바뀌어 보일 수 있습니다. 엑셀이 화면에 보여 줄 때만 날짜로 읽는 것이고, CSV 파일 안의 글자는 그대로입니다. 글자 그대로 보려면 엑셀의 **데이터 > 텍스트/CSV에서** 가져오기로 열고 `입주` 열을 텍스트로 고릅니다. 저장하지 않고 닫으면 파일은 바뀌지 않습니다.
