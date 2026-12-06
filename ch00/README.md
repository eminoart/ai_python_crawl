# 0장. 실습 환경: 내 PC에 크롤링 작업대 차리기, 그리고 긁기 전에 지킬 것

`crawling-lab/` 폴더에서 `check_env.py`를 실행하면 파이썬·라이브러리 버전과 연습 사이트의 상태 코드가 찍히고, 그사이 Chromium 창이 2초 동안 떴다 닫힙니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `requirements.txt` | 0~5장에서 쓰는 라이브러리 5개(requests, beautifulsoup4, lxml, pandas, playwright)를 `==`로 고정한 목록. Crawl4AI는 6장에서 설치 |
| `check_env.py` | 작업대 점검: 파이썬 버전·위치, 라이브러리 버전, 연습 사이트 /01/ 상태 코드, Chromium 창 띄우기 |
| `_output/` | 저자가 실제로 실행한 결과(`check_env.txt`). 내 출력과 견줘 봅니다 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

## 실행

작업 폴더와 가상환경을 만들고 켭니다. 버전을 적어 3.13으로 못 박습니다(적지 않으면 3.14 같은 다른 버전이 잡힐 수 있습니다).

**Windows(PowerShell)**

```powershell
mkdir crawling-lab
cd crawling-lab
mkdir ch00
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS(터미널)**

```bash
mkdir crawling-lab
cd crawling-lab
mkdir ch00
python3.13 -m venv .venv
source .venv/bin/activate
```

`requirements.txt`와 `check_env.py`를 `crawling-lab/ch00/`에 본문대로 만들거나 이 폴더에서 복사한 뒤 실행합니다(Windows·macOS 공통).

```bash
python --version
pip install -r ch00/requirements.txt
playwright install chromium
python ch00/check_env.py
```

- `python --version`이 `Python 3.13`으로 시작하지 않으면 `.venv` 폴더를 지우고 위 명령으로 다시 만듭니다.
- 확인: 마지막 줄에 `작업대 준비 끝`이 찍히고, Chromium 창이 2초 동안 떴다 닫히면 됩니다. `파이썬 위치` 줄은 `crawling-lab` 아래 `.venv` 경로여야 합니다(Windows는 `…\.venv\Scripts\python.exe`).
- VS Code에서는 명령 팔레트의 **Python: Select Interpreter**로 경로에 `.venv`가 들어간 파이썬을 고릅니다.

## 준비물

- Windows 11 이상 또는 macOS 14 이상
- 파이썬 3.13(설치 파일이 있는 최신판, 집필 시점 3.13.17). Windows는 설치 첫 화면에서 **Add Python to PATH**를 체크하고, macOS는 설치 뒤 `/Applications/Python 3.13/`의 `Install Certificates.command`를 실행합니다
- VS Code + Microsoft의 Python 확장, 크롬
- 디스크 여유 2GB 이상(Playwright용 Chromium 관련 파일 약 700MB)
- 키: 없음. 모의 서버: 필요 없음
- 인터넷: 연습 사이트 `https://crawlingstudy-dd3c9.web.app/01/`, 라이브러리·브라우저 내려받기

## 막히면

- `Activate.ps1`이 막힘(Windows): `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process`로 지금 창에서만 허용한 뒤 다시 켭니다. 회사 PC라 바꿀 수 없으면 IT 담당자에게 묻습니다.
- `ModuleNotFoundError: No module named …`: 가상환경을 켜지 않은 창에서 설치했거나 실행했습니다. `(.venv)`가 붙은 창에서 `pip install -r ch00/requirements.txt`를 다시 실행합니다.
- `BrowserType.launch: Executable doesn't exist at …`: 가상환경을 켠 채 `playwright install chromium`을 실행합니다.

## 실행하면 생기는 파일

- `crawling-lab/.venv/`: 가상환경입니다. 저장소에 올리지 않고, 망가지면 지우고 다시 만듭니다.
- Playwright용 Chromium은 가상환경 밖 사용자 폴더에 받아집니다.
