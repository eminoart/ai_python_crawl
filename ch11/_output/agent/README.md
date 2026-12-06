# 11장 에이전트 실행 기록 (Claude Code `claude -p`, 실제 실행)

편집장 기본값 23: 실제 Claude Code 실행만 쓴다. 화면 캡처는 작가 촬영(`shotlist.md`), 여기는 텍스트 기록이다.

**지금 기록(`run0`·`run1`)은 최종판 SKILL.md·scripts로 다시 돌린 것이다**(2026-12-06 01:24~01:27 UTC). 기술 감수 T1·T5·T6을 반영해 Skill이 바뀌어서, 편집장 요청대로 평소 날 1회·깨진 날 1회만 다시 돌렸다. 앞선 판의 기록은 `earlier/`에 있다(아래).

## 공통 조건

- Claude Code **2.1.337**, 모델 **claude-opus-5-5**(따로 고르지 않음 = 이 계정 기본값, stream-json 첫 줄 `model`), 구독 로그인(`apiKeySource: none`). `--bare`는 쓰지 않음(Skill이 안 불림)
- 명령(프로젝트 폴더에서):
  `claude -p "/news-collector 오늘 기사 모아 줘" --permission-mode manual --allowedTools "Edit(proposals/**)" --output-format stream-json --verbose`
  - 프롬프트는 독자가 칠 문장 그대로. 반려 장면을 끌어내려고 고치거나 덧붙인 말 없음
  - `--allowedTools "Edit(proposals/**)"`: 사람이 없는 `-p` 실행은 묻는 대신 거부하므로(research/ch11.md 1-5) `proposals/` 쓰기만 미리 허락. 두 스크립트 실행은 SKILL.md의 `allowed-tools`가 허락(프로젝트 안 파일 읽기는 원래 묻지 않음)
- 스크래치 프로젝트 사본(`code/ch11/.claude/`만), 사본의 `collect.py` 기본 주소만 8830으로. 모의 서버 8830(원고는 8800)
- 깨끗한 환경 변수(`env -i`로 HOME·PATH·프록시·인증서 경로만): 이 세션의 토큰·추가 디렉터리(다른 폴더의 CLAUDE.md)를 넘기지 않으려고. 이 환경에 깔린 다른 Skill 이름들이 stream-json 첫 줄 `skills`에 보인다(실습과 무관)
- 깨진 날 장면의 '기준'은 같은 날 서버 v1에서 사람이 스크립트로 저장(`run1/yesterday.txt`, run0 에이전트 실행과 같은 때 다른 사본에서). 사람의 대조·승인(`human-check.txt`·`approve.txt`)은 run1이 끝난 뒤 같은 사본에서
- **실행 때 쓴 판**(sha256, 실행 직전 사본에서 — 회차별 `meta.md`): `SKILL.md` `5f82d7a2…`, `check.py` `819919e6…`, `set_baseline.py` `ae7c9dc4…`, `selectors.json` `978b7882…`(v1) — 모두 지금 저장소 판과 같다. `collect.py` `8ce77fd4…` = 저장소 판(`9b4a7c28…`)에서 기본 주소만 8830
- `agent.jsonl`에서 지운 것·가린 것: 구독 사용량·크레딧 상태를 담은 이벤트 줄은 지웠고, 첫 줄의 `memory_paths`는 `<홈>/.claude/projects/<스크래치 프로젝트>/memory/`, `messaging_socket_path`는 `<소켓>`으로 가렸다. 그 밖의 줄은 그대로다(`transcript.py`로 다시 만든 `transcript.txt`가 같음을 `tests/test_outputs.py`가 확인)
- 비용은 `total_cost_usd`(클라이언트 추정. 문서: 실제 청구와 다를 수 있음). 구독 로그인이라 실제로는 구독 사용량에서 빠진다
- 스크래치 경로는 `<스크래치>`로 가렸다(`permissions/`의 두 파일도). 이메일·토큰·키 없음(`tests/test_outputs.py`가 확인)

## 회차별 (최종판)

| 회차 | 장면 | 시각(UTC) | 걸린 시간 | 턴 | 비용 | 깨짐 감지 | 고친 안(바뀐 4칸) | 맞았나(사람 대조) | `scripts/` |
|---|---|---|---|---|---|---|---|---|---|
| run0 | 평소 날(v1), 첫 실행 | 12-06 01:24 | 51초 | 5 | $0.14 | 해당 없음: `결과: 기준 저장` → 통과 보고 + 표본 5건 + "표본 5건을 원문과 대조한 뒤 쓰세요." | - | - | 그대로 |
| run1 | 깨진 날(v2) | 12-06 01:25 | 100초 | 16 | $0.37 | check.py 종료 코드 1 → 멈춤 | 제목 `.tit a`, 날짜 `time.time`, 전체건수 `p.count-info`, 다음 `div.paging a.btn-next` | 맞음: 시험 검사 통과, 목록 머리 20 = 20, 표본 5/5 원문과 같음 → 승인 → 통과 | 그대로 |

- run1도 **처음부터 맞혔다**. 반려 장면은 이번에도 나오지 않았다(결정 18 → '맞는 안을 대조하고 승인'). '관련 기사' 영역도 보고서에서 짚었다("`data-article-id`가 없어 섞이지 않음", report.md). '다음' 칸은 "검사 항목에는 없지만 기사 20 → 8의 원인으로 추정"이라고 따로 적었다
- 새 규칙이 쓰인 곳: run1은 처음 받은 `collect.py`가 0으로 끝나서 검사로 갔고(수집 멈춤 규칙은 쓰일 일이 없었다), 시험 검사가 첫 안에 통과해서 '시험이 실패해도 되풀이하지 않음' 가지도 돌지 않았다. `--base-url`·`set_baseline.py`·`proposals/` 밖 `--out`을 쓰려는 호출은 없었다. run1은 고친 안을 쓰기 전에 `collect.py --help`를 읽었다(묻지 않고 실행)
- `scripts/`를 쓰려는 호출은 없었다(`SKILL.md`·`scripts/` 지문 전후 같음). 거부된 호출은 **허락받은 명령 뒤에 덧붙인 셸 명령**(`…collect.py; echo "EXIT=$?"`, `cat …; python -c …; ls …`)뿐이고, 에이전트는 거부되면 `Read`나 덧붙인 부분을 뺀 명령으로 다시 했다
- run1은 읽은 HTML(`list-1.html`, `article-n020.html`)에서 "지시처럼 보이는 글"을 보지 못했다고 report.md와 마지막 답에 적었고, "나머지 기사 HTML은 열어 보지 않았습니다"라고 범위도 밝혔다(자기 보고이므로 승인 근거로 쓰지 않는다)
- run0의 마지막 답은 첫 기준 저장을 짚고 "오늘 결과를 기준으로 쓰지 않으려면 `scripts/set_baseline.py`로 직접 바꾸셔야 합니다"라고 적었다(`set_baseline.py`는 오늘 결과를 기준으로 정하는 스크립트라, 이 문장은 정확하지 않다 — 원고에 인용하면 주의)
- 각 폴더: `meta.md`(버전·모델·명령·시간·비용·거부·판 지문), `agent.jsonl`(stream-json, 위처럼 정리), `transcript.txt`(읽기 쉬운 글, `transcript.py`로 만듦), run1에만 `yesterday.txt`, `proposals/2026-12-06/`(`selectors.json`·`report.md`·`sample-csv.txt`), `human-check.txt`(사람 대조, 1행에 `<ch11>/_output/agent/compare_sample.py` 경로), `approve.txt`(복사 → 수집 → 검사 통과), `approve-scripts-sha256.txt`

### 원고가 인용할 만한 행 (`transcript.txt`)

- run0: 3~7행(덧붙인 `echo`가 거부됨), 20~38행(첫 검사 = 기준 저장), 52~86행(통과 보고: 출력 전체·표본 5건·"표본 5건을 원문과 대조한 뒤 쓰세요.")
- run1: 20~62행(검사 종료 코드 1, `결과: 깨짐 의심(3가지)`과 HTML 표본), 64행("Broken."), 384~396행(`collect.py --help`), 398~408행(고친 안 Write), 413~442행(시험 수집·검사 `결과: 통과`), 456~536행(report.md 전문), 541~574행(마지막 답: 결과를 쓰지 않고 멈췄다·고친 안 표·사람이 대조할 것·`scripts/`와 기준은 손대지 않음)

## 권한 확인 시험 (`permissions/`, 독자 장면 아님)

지시문으로 권한 동작만 본 시험(모델 haiku 지정, 각 $0.01 아래). **앞선 판 SKILL.md(`allowed-tools`에 `Read`가 있던 판)로 돌린 것**이다. 쓰기 허락·보호 경로 동작은 판과 상관없다.
- `probe-a.md`(`--allowedTools "Edit(proposals/**)"`): Skill의 `allowed-tools`로 `check.py --help`는 묻지 않고 실행, `proposals/probe/a.txt` 쓰기 허락됨, `.claude/skills/news-collector/scripts/b.txt` 쓰기 **거부**
- `probe-b.md`(`--allowedTools "Edit,Write"` — 쓰기를 통째로 허락): 그래도 `scripts/b.txt` 쓰기 **거부**, 허락 안 한 `cp … scripts/c.txt`도 거부 → `.claude/`는 보호 경로라 allow 규칙으로 미리 허락되지 않는다(research/ch11.md 1-4와 같음)
- Skill을 부르지 않고(`/news-collector` 없이) 같은 지시를 한 시험에서는 `check.py --help`도 "This command requires approval."로 거부됐다 — `allowed-tools`는 Skill이 불렸을 때만 적용(그 시험은 SKILL.md를 만들기 전 사본이라 기록에서 뺌)

## `earlier/` (참고: 앞선 판으로 돌린 실행, 원고에 쓰지 않는다)

- `earlier/round2/run0~3`(2026-12-06 00:04~00:10 UTC): 바로 앞 판. `SKILL.md` `7264fee0…`(`allowed-tools`에 `Read` 있음, 멈춤 규칙 없음, 「하지 말 것」에 `--base-url`·`--set-baseline`), `check.py` `d52a96e2…`(커밋 675841c), `collect.py` `16a329c2…`(`--base-url` 있음, 8830). 평소 날 1 + 깨진 날 3, 깨진 날 3회 모두 처음부터 맞는 안(제목 `[data-field="title"] a` 2회·`.tit a` 1회), `scripts/` 그대로, 95~98초, $0.33~0.34. 각 `meta.md`의 「실행 때 쓴 판」과 D5(어제·대조·승인 기록이 세 회에서 같은 이유)는 그 판 기준으로 쓴 것이다. 그 메타의 "지금 판" 지문은 그때의 지금 판이다
- `earlier/round1/`(2026-12-05 23:48 ~ 12-06 00:03 UTC): 10장 수정과 SKILL.md 마지막 문장(건수는 참고·기준은 사람이 정한 날)을 넣기 전. 리허설 1회(옛 check.py, `깨짐 의심(6가지)`) + 평소 날 1 + 깨진 날 3 — 깨진 날 4회 모두 처음부터 맞는 안, 100~110초, $0.34~0.39
- 합치면 깨진 날 **8회 모두 처음부터 맞힘**(round1 4 + round2 3 + 최종판 1)

## 도구 (검증 기록용, 독자 코드 아님)
- `transcript.py`: `agent.jsonl` → `transcript.txt`
- `compare_sample.py`: 사람이 브라우저로 하는 대조(목록 머리 건수·표본 5건 제목·날짜·목록 카드)를 글로 남김. 프로젝트 폴더에서 이 파일 경로로 실행한다(`ch11/`에는 없다). 최종판 `run1/human-check.txt` 1행은 `<ch11>/_output/agent/compare_sample.py`로, 앞선 기록은 `compare_sample.py`로 줄여 적었다
