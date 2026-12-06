# 11장. 내 크롤러를 Claude Code Skill로: 에이전트에게 맡기고 검수하기

10장 뉴스 수집을 Skill 폴더 `.claude/skills/news-collector/` 하나로 묶습니다. 평소에는 수집·검사 보고를, 사이트가 바뀐 날에는 깨짐 보고와 고친 안을 냅니다.

## 파일

이 폴더(`ch11/`)가 이 장의 프로젝트 폴더입니다. 명령과 Claude Code는 모두 여기서 실행합니다.

| 파일 | 하는 일 |
|---|---|
| `.claude/skills/news-collector/SKILL.md` | 에이전트가 읽는 작업 설명서(완성본): 머리 부분(`name`·`description`·`allowed-tools`), 수집 절차, 통과 보고, 깨졌을 때, 보고 형식, 하지 말 것, 확인 지점 |
| `.claude/skills/news-collector/checklist.md` | 승인 전 체크리스트(사람용): 해부표·건수·표본 5건 원문 대조 |
| `.claude/skills/news-collector/scripts/collect.py` | 10장 `collect_news.py`. 셀렉터는 `selectors.json`에서 읽고, 결과는 실행한 폴더의 `data/`에. 표본 5건 `sample.csv`. `--selectors`·`--out`은 고친 안 시험용이고 `proposals/` 아래만 받습니다 |
| `.claude/skills/news-collector/scripts/check.py` | 10장 `check.py`. 종료 코드 0 통과·기준 저장, 1 깨짐 의심, 2 검사 못 함 |
| `.claude/skills/news-collector/scripts/set_baseline.py` | 기준 새로 정하기(사람용). 통과할 때만 저장하고, 깨진 날이면 거부하고 종료 코드 1 |
| `.claude/skills/news-collector/scripts/selectors.json` | 승인된 셀렉터. 10장의 깨진 날을 다시 겪으려고 어제(v1) 셀렉터로 시작합니다 |
| `requirements.txt` | 10장과 같음(새로 설치할 것 없음) |
| `.gitignore` | `.env`, `data/`, `proposals/`, `.claude/settings.local.json`을 저장소에서 뺌 |
| `_steps/03-skill-basic/` | 본문 단계별 중간 상태. 2단계 시점의 `SKILL.md`(머리 부분·수집 절차·통과 보고만) |
| `_output/` | 저자가 실제로 실행한 결과. 구독이 없을 때 이것으로 에이전트 장면을 봅니다. `agent/run0/`은 평소 날, `agent/run1/`은 깨진 날 에이전트 기록(`transcript.txt`, `proposals/`의 `report.md` 등). `trap-*-not-ai.txt`는 사람이 일부러 쓴 함정 흉내로 AI 결과가 아닙니다. `agent/` 안의 `.py` 파일은 저자 검증 도구로, 따라 할 때는 쓰지 않습니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용. `tests/data/selectors-v2-human.json`은 사람이 10장 방식으로 고친 안 |

## 실행

`ch11/` 폴더째 `crawling-lab/`에 복사합니다. 2단계에서는 받은 완성본 `SKILL.md`를 `SKILL.done.md`로 이름을 바꿔 두고, 본문대로 `SKILL.md`를 직접 씁니다.

한 창에서 `crawling-lab/`의 가상환경을 켜고 `python mock_server/run.py`로 서버를 켜 둡니다. 다른 창에서 `crawling-lab/`으로 옮겨 가상환경을 켜고 `cd ch11`로 들어간 뒤 실행합니다(Windows·macOS 공통).

```bash
cd ch11
# 평소 날(서버 v1)
python .claude/skills/news-collector/scripts/collect.py --help
python .claude/skills/news-collector/scripts/check.py --help
python .claude/skills/news-collector/scripts/collect.py
python .claude/skills/news-collector/scripts/check.py
# 깨진 날: 서버 창에서 Ctrl+C → python mock_server/run.py --layout v2
python .claude/skills/news-collector/scripts/collect.py
python .claude/skills/news-collector/scripts/check.py
```

- 확인: 평소 날 첫 검사는 `결과: 기준 저장(data/news.csv → data/baseline.json)`. 깨진 날 수집은 조용히 8행, 검사는 `결과: 깨짐 의심(3가지)`와 종료 코드 1(macOS `echo $?`, PowerShell `$LASTEXITCODE`).
- 걸리는 시간: 수집 약 37초(깨진 날 약 12초), 검사 약 1초.
- `ch11/` 밖(`crawling-lab/`)에서 실행하면 `can't open file`이 납니다. Claude Code도 `ch11/`에서 켜야 Skill이 보입니다.
- 승인: `checklist.md`로 대조해 모두 '예'이면 고친 안을 사람이 `scripts/`로 복사합니다. `2026-12-06`은 돌린 날짜로 바꿉니다.

```powershell
# Windows(PowerShell)
copy proposals\2026-12-06\selectors.json .claude\skills\news-collector\scripts\
```

```bash
# macOS(터미널)
cp proposals/2026-12-06/selectors.json .claude/skills/news-collector/scripts/
```

복사한 뒤 같은 두 명령으로 다시 수집·검사하면 `결과: 통과`. 새 레이아웃을 새 기준으로 삼으려면 사람이 `python .claude/skills/news-collector/scripts/set_baseline.py`를 실행합니다.

## 준비물

- 먼저 할 장: 10장
- 키: 없음(`.env` 없음)
- 모의 서버: 필요(`http://localhost:8800/news/`). v1·v2 전환은 [`mock_server/README.md`](../mock_server/README.md)
- 구독(없어도 됨): Claude Code는 Pro 이상 구독으로 씁니다. 공식 문서대로 설치하고 처음 켤 때 로그인합니다. 저자는 2.1.337로 확인했습니다. 구독이 있으면 `ch11/`에서 묻는 모드로 켜고 Skill을 부릅니다.

```bash
claude --permission-mode manual
```

```text
/news-collector 오늘 기사 모아 줘
```

## 키·구독 없이 따라 하기

복사할 결과 파일은 없습니다. 에이전트가 하던 일을 같은 두 스크립트로 직접 합니다.

1. 서버를 v2로 켜고 수집·검사를 돌립니다(위 「실행」의 깨진 날).
2. 10장 5·6단계처럼 바뀐 칸을 찾아 고친 안을 씁니다. `proposals/2026-12-06/` 폴더를 만들고(Windows `mkdir proposals\2026-12-06`, macOS `mkdir -p proposals/2026-12-06`) 그 안에 `selectors.json`을 저장합니다. 내용은 `tests/data/selectors-v2-human.json`과 같습니다.
3. 시험 수집과 검사를 합니다. 결과는 `proposals/2026-12-06/`에만 생기고 `data/`·`scripts/`는 그대로입니다.

   ```bash
   python .claude/skills/news-collector/scripts/collect.py --selectors proposals/2026-12-06/selectors.json --out proposals/2026-12-06
   python .claude/skills/news-collector/scripts/check.py --news proposals/2026-12-06/news.csv
   ```

4. `결과: 통과`를 확인하고 위 「승인」으로 갑니다.

에이전트가 같은 날 낸 보고와 고친 안은 `_output/agent/run1/`에서 볼 수 있습니다.

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `data/`: 매일 결과(`news.csv`, `comments.csv`, `sample.csv`, `raw/`, `check_log.csv`)와 기준 `baseline.json`
- `proposals/<날짜>/`: 깨진 날 고친 `selectors.json`, `report.md`, 시험 수집 결과
- `.claude/settings.local.json`: 대화형 Claude Code에서 "다시 묻지 않음"을 고르면 생길 수 있습니다
