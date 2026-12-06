# 고정 버전

이 저장소의 예제는 아래 버전으로 실행해 확인했습니다(마지막 확인 2026-12-06). 장마다 `chNN/requirements.txt`에 `==`로 고정되어 있으니, 그 장 폴더의 파일로 설치하면 같은 버전이 깔립니다.

| 대상 | 버전 | 처음 쓰는 장 · 고정 파일 |
|---|---|---|
| Python | 3.13 계열 | 0장(설치 파일이 있는 3.13 최신판) |
| requests | 2.34.2 | 0장 · `ch00/requirements.txt` |
| beautifulsoup4 | 4.15.0 | 0장 · `ch00/requirements.txt` |
| lxml | 6.2.1 | 0장 · `ch00/requirements.txt` |
| pandas | 3.1.2 | 0장 · `ch00/requirements.txt` |
| playwright (Python) | 1.65.3 | 0장 · `ch00/requirements.txt` (+ `playwright install chromium`) |
| crawl4ai | 0.9.6 | 6장 · `ch06/requirements.txt` |
| pydantic | 2.14.4 | 6장 · `ch06/requirements.txt` |
| python-dotenv | 1.2.4 | 6장 · `ch06/requirements.txt` |
| matplotlib | 3.11.2 | 7장 · `ch07/requirements.txt` |
| httpx | 0.29.0 | 8장 · `ch08/requirements.txt` |
| Scrapy | 2.20.0 | 부록 · `appendix/requirements.txt` |
| Claude Code | 2.1.337 | 11장(설치하는 프로그램, 고정 파일 없음) |
| pytest | 9.2.0 | 저자 검증용 · `chNN/requirements-test.txt` |

- AI 추출 예제(6~10장)는 Google Gemini API의 `gemini-3.5-flash-lite` 모델로 실행했습니다. 모델 이름과 무료 등급 한도는 바뀔 수 있습니다.
- 확인 환경은 리눅스(Ubuntu 24.04)입니다. Windows·macOS 명령은 책 본문을 따릅니다.
