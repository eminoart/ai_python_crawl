# 10장. 뉴스·커뮤니티 레시피: 기사·댓글, 어제 되던 코드가 깨질 때

로컬 모의 서버의 가상 언론사 '아침뜰일보'(기사 20건)가 하룻밤 사이 레이아웃을 바꾼 날을 겪으며, 깨짐을 알아차리는 검사 `check.py`와 날짜별 기사 수·댓글 반응 비율 차트를 만듭니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `collect_news.py` | 완성본. 목록을 '다음'으로 끝까지 → 기사마다 '새록' 언급 표시 → '새록' 기사의 댓글을 API로(닉네임은 받지 않음) → `news.csv`·`comments.csv`·`news_log.json`. 셀렉터는 파일 위 딕셔너리 한 곳 |
| `check.py` | 깨짐 감지 검사: 구조 신호(목록이 밝힌 건수, 필수 칸 빈 값, 날짜 모양, 중복 주소, 정상 아닌 응답, 0건)로 판정. 첫 검사가 통과하면 기준(`baseline.json`) 저장. 종료 코드 0 통과·1 깨짐 의심·2 검사 못 함 |
| `three_selectors.py` | 같은 기사 제목을 복사한 경로·순번·뜻 있는 이름으로 가리키는 세 셀렉터와 이름 없는 날짜 칸 |
| `schema.json` | 사람이 고친 새 레이아웃용 CSS 스키마 |
| `ai_news.py` | Crawl4AI CSS 스키마로 목록을 끝까지 → `news_css.csv`(같은 `check.py`로 검사) |
| `regen_schema.py` | 오늘 저장한 목록 HTML을 LLM에 보여 스키마를 다시 만들게 함 → `schema_ai.json` |
| `ai_reactions.py` | 댓글을 20개씩 묶어 LLM으로 반응(긍정·부정·질문) → `reactions.csv` |
| `check_reactions.py` | 반응 검수: 오류·목록 밖 값·물음표 대조(틀림 후보)·표본 5건 → `reactions_review.csv` |
| `chart.py` | 날짜별 기사 수와 '새록' 기사 댓글 반응 비율 → `chart.png` |
| `rss_titles.py` | 실전 상자: 고용노동부 「정책자료」 RSS에서 제목·링크·날짜만 |
| `requirements.txt` | 8장과 같은 10줄 |
| `.env.example` | 키 이름만(`GEMINI_API_KEY=`) |
| `.gitignore` | `.env`와 실행하면 생기는 파일을 저장소에서 뺌 |
| `_steps/` | 본문 단계별 중간 상태. `01-v1/collect_news.py`는 어제(v1) 셀렉터로 짠 1단계 코드, `05-selectors-only/`는 셀렉터 4줄만 고친 판(선택) |
| `_output/` | 저자가 실제로 실행한 결과. 키나 구독이 없을 때 이것으로 검수를 이어 갑니다. `llm/`은 Gemini 실행 기록. 그 안의 `route_gemini.py` 같은 `.py` 파일은 저자 검증 도구로, 따라 할 때는 쓰지 않습니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

이 저장소의 `mock_server/`를 `crawling-lab/`에 복사합니다. `ch10/`의 파일은 서로 불러 쓰므로 `collect_news.py`만 빼고 모두 `crawling-lab/ch10/`으로 복사합니다(숨김 파일 `.env.example`·`.gitignore` 포함, 폴더는 뺌). 1단계 `collect_news.py`는 본문대로 직접 만듭니다(내용은 `_steps/01-v1/collect_news.py`).

한 창에서 `python mock_server/run.py`로 서버를 켜 두고, 다른 창에서 `crawling-lab/`의 가상환경을 켜고 실행합니다(Windows·macOS 공통).

```bash
mkdir ch10
pip install -r ch10/requirements.txt
# 어제(서버 v1)
python ch10/collect_news.py
python ch10/check.py
python ch10/three_selectors.py
# 오늘: 서버 창에서 Ctrl+C → python mock_server/run.py --layout v2
python ch10/collect_news.py
python ch10/check.py
python ch10/three_selectors.py
# 고친 뒤(5·6단계에서 collect_news.py의 줄을 고침)
python ch10/collect_news.py
python ch10/check.py
python ch10/ai_news.py
python ch10/check.py --news news_css.csv
python ch10/regen_schema.py
python ch10/ai_news.py schema_ai.json
python ch10/check.py --news news_css.csv
python ch10/ai_reactions.py
python ch10/check_reactions.py
python ch10/chart.py
python ch10/rss_titles.py
```

- 확인: 첫 검사 `결과: 기준 저장(news.csv → baseline.json)`, 깨진 날 `결과: 깨짐 의심(3가지)`와 종료 코드 1, 고친 뒤 `결과: 통과`. 종료 코드는 macOS `echo $?`, PowerShell `$LASTEXITCODE`.
- 파일 이름 인자는 `ch10` 폴더 기준입니다: `check.py --news news_css.csv`, `ai_news.py schema_ai.json`(앞에 `ch10/`를 붙이지 않음).
- 서버를 다른 포트로 켰다면(`--port 8801`) 수집 명령마다 `--base-url http://localhost:8801`을 붙입니다.
- 기준은 저절로 바뀌지 않습니다. 바꾸려면 사람이 그날 결과를 보고 `python ch10/check.py --set-baseline`을 실행합니다(통과할 때만 저장).

## 준비물

- 모의 서버: 필요(`http://localhost:8800/news/`). v1·v2 전환은 [`mock_server/README.md`](../mock_server/README.md)
- 키(8·9단계만, 없어도 됨): `ch10/.env.example`을 `ch10/.env`로 복사하고 `GEMINI_API_KEY=` 뒤에 6장에서 만든 키를 붙입니다.
- 인터넷: Gemini API(8·9단계), 고용노동부 RSS(실전 상자. 연결이 끊기면 잠시 뒤 다시)

## 키·구독 없이 따라 하기

1~7단계는 키 없이 끝까지 됩니다. 8단계 `regen_schema.py`는 키가 없으면 `GEMINI_API_KEY가 없습니다. .env를 확인하세요.`로 멈추고(종료 코드 1), 9단계 `ai_reactions.py`는 건너뜁니다. 그때 저자 실행 결과 둘을 복사한 뒤 `ai_news.py schema_ai.json`부터 이어 갑니다.

```powershell
# Windows(PowerShell)
copy <예제 폴더>\ch10\_output\llm\run1\schema_ai.json ch10\schema_ai.json
copy <예제 폴더>\ch10\_output\llm\run1\reactions.csv ch10\reactions.csv
```

```bash
# macOS(터미널)
cp <예제 폴더>/ch10/_output/llm/run1/schema_ai.json ch10/schema_ai.json
cp <예제 폴더>/ch10/_output/llm/run1/reactions.csv ch10/reactions.csv
```

복사한 뒤 `check_reactions.py`·`chart.py`의 출력은 `_output/llm/run1/check_reactions.txt`·`chart.txt`와 같습니다. 복사하지 않으면 `chart.py`는 날짜별 기사 수만 그립니다.

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `ch10/.env`(API 키)
- `ch10/raw/`(목록·기사 원본, 수집할 때마다 지우고 새로), `ch10/news.csv`, `ch10/comments.csv`, `ch10/news_log.json`
- `ch10/baseline.json`(기준), `ch10/check_log.csv`(검사마다 한 줄)
- `ch10/news_css.csv`, `ch10/news_css_log.json`, `ch10/schema_ai.json`, `ch10/reactions.csv`, `ch10/reactions_review.csv`, `ch10/chart.png`
