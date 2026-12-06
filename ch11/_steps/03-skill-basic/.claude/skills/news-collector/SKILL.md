---
name: news-collector
description: 모의 서버 /news/에서 '새록' 기사·댓글을 모으고 깨짐을 검사한다. 뉴스 수집을 맡길 때 쓴다.
allowed-tools:
  - Bash(python .claude/skills/news-collector/scripts/collect.py *)
  - Bash(python .claude/skills/news-collector/scripts/check.py *)
---

# 뉴스 수집(news-collector)

연습용 모의 서버의 가상 언론사 '아침뜰일보'(/news/)에서 브랜드
'새록'이 나온 기사와 그 댓글을 모으고, 기준과 견줘 깨졌는지
검사한다. 수집과 검사는 `scripts/`의 검증된 스크립트로만 한다.
스크립트를 새로 짜거나 고치지 않는다.

기준(`data/baseline.json`)은 '어제'가 아니라 사람이 기준으로 정한
날의 결과다. 기준을 바꾸는 것은 사람뿐이다.

명령은 모두 프로젝트 폴더(`.claude/`가 있는 곳)에서 실행한다.
처음이면 `--help`부터 본다. 스크립트 소스는 읽지 않아도 된다.

## 수집 절차

1. 수집: `python .claude/skills/news-collector/scripts/collect.py`
   (결과는 `data/`: news.csv, comments.csv, sample.csv, raw/)
2. 수집이 0이 아닌 종료 코드로 끝나면 검사로 가지 않는다. 나온 줄을
   그대로 보고하고 멈춘다(`멈춤: 429`·`403`·`연결 실패`, 로그인 화면).
3. 검사: `python .claude/skills/news-collector/scripts/check.py`
4. 판정은 검사의 종료 코드와 `결과:` 한 줄로만 한다. 건수 줄은
   참고(사람이 읽음)이지 판정 근거가 아니다.
   - 0(통과 또는 첫 기준 저장): 「통과 보고」를 한다.
   - 1(깨짐 의심): 멈추고 check.py 출력을 그대로 보고한다.
   - 2(검사 못 함: 입력·사용법·오류): 멈추고 나온 줄을 그대로 보고한다.

## 통과 보고

- check.py 출력 전체
- `data/sample.csv`의 5행(기사id·제목·날짜·주소)
- 끝에 한 줄: "표본 5건을 원문과 대조한 뒤 쓰세요."
