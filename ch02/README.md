# 2장. 원하는 값만 집어 오기: HTML 구조와 CSS 셀렉터

완성물 `courses.py`는 연습 페이지 /02/의 강좌 8개를 id·강좌명·일정·수강료로 한 줄씩 찍습니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `select_lab.py` | 셀렉터 12개를 차례로 돌려 개수·첫 값을 찍음. 후손과 자식, 두 class 표기(`.course.sale`과 틀린 `.course sale`), 같은 값을 뽑는 세 셀렉터 비교 |
| `table_to_dicts.py` | 표의 `th`를 열 이름, `td`를 값으로 짝지어 딕셔너리 5개로 |
| `courses.py` | 이 장의 완성물. `.course-list > .course` 8개에서 강좌 id·강좌명·일정·수강료 |
| `practice_books.py` | 실전 상자: books.toscrape.com 첫 화면의 책 제목 20개, 화면 글자와 `title` 속성 비교 |
| `requirements.txt` | 0장과 같은 목록(새로 설치할 것 없음) |
| `_output/` | 저자가 실제로 실행한 결과. 내 출력과 견줘 봅니다. `ai-selector/`는 같은 페이지 HTML로 AI에게 셀렉터를 물은 기록(4번) |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

파일 하나가 단계 하나라 `_steps/`는 없습니다.

## 실행

0장에서 만든 `crawling-lab/`에서 가상환경을 켠 뒤 실행합니다. 파일은 본문대로 `crawling-lab/ch02/`에 만들거나 이 폴더에서 복사합니다(Windows·macOS 공통).

```bash
mkdir ch02
python ch02/select_lab.py
python ch02/table_to_dicts.py
python ch02/courses.py
python ch02/practice_books.py
```

- 코드보다 먼저 크롬에서 `https://crawlingstudy-dd3c9.web.app/02/`를 열고 개발자도구 **요소** 탭에서 Ctrl+F(macOS Cmd+F)로 `.course-list > .course`를 검색해 개수를 셉니다.
- 확인: `courses.py` 첫 줄 `강좌 수: 8`, 개발자도구 검색 개수 8, 화면에서 센 강좌 카드 8. 세 숫자가 같으면 됩니다.
- `select_lab.py`에서 `.course`·`[data-course-id]`가 11개로 나오는 것은 '함께 본 강좌' 추천 영역까지 잡기 때문입니다.

## 준비물

- 키: 없음. 모의 서버: 필요 없음
- 인터넷: 연습 사이트 /02/, books.toscrape.com(실전 상자). 요청은 파일마다 한 번입니다.

## 실행하면 생기는 파일

없습니다. 이 장의 스크립트는 화면에만 찍습니다.
