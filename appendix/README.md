# 부록. 레시피를 매일, 더 크게: 작업 스케줄러·cron으로 돌리기와 Scrapy로 옮기기

7장 /shop/ 상품 수집을 하루 한 번 예약해 돌리는 틀(`run_daily.py`)과, 같은 수집을 Scrapy 스파이더 하나로 옮긴 예(`shop_spider.py`)입니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `run_daily.py` | 1절. 7장 `collect_products.py`로 오늘 날짜 폴더에 수집 → 검사 → 통과한 날만 `products.csv` 저장. 실행마다 `logs/run_log.csv`에 한 줄. 종료 코드 0 통과, 1 깨짐 의심, 2 수집 못 함 |
| `shop_spider.py` | 2절. 7장과 같은 셀렉터로 같은 칸을 읽는 Scrapy 스파이더. 정중한 설정(`ROBOTSTXT_OBEY`, 한 사이트에 한 번에 하나, 1초 간격, 안전장치 30쪽)을 스파이더 안에 적음 → `products.csv` |
| `collect_products.py` | 7장 파일과 같은 사본. `run_daily.py`가 같은 폴더에서 불러 씁니다 |
| `requirements.txt` | 10장 10줄 + `scrapy==2.20.0` |
| `.gitignore` | 실행하면 생기는 `data/`·`logs/`·`products.csv`를 저장소에서 뺌 |
| `_output/` | 저자가 실제로 실행한 결과. 예약 명령 모음(`schedule-commands.txt`), 깨진 날·404·서버 꺼짐·robots.txt에 막힌 날의 출력 등 |
| `tests/`, `requirements-test.txt`, `pytest.ini` | 저자 검증용 |

`_steps/`는 없습니다. 두 파일 모두 완성본 하나를 나눠 읽습니다.

## 실행

0장에서 만든 `crawling-lab/`에서 가상환경을 켠 뒤 실행합니다. 이 폴더의 `run_daily.py`·`shop_spider.py`·`requirements.txt`를 `crawling-lab/appendix/`에 복사하고, 7장 `collect_products.py`도 복사합니다. 7장을 건너뛰었다면 `ch07/`도 예제에서 받아 둡니다.

```powershell
# Windows(PowerShell)
mkdir appendix
copy ch07\collect_products.py appendix\
```

```bash
# macOS(터미널)
mkdir appendix
cp ch07/collect_products.py appendix/
```

```bash
# 1절: 등록 전에 손으로 한 번(logs/도 이때 생김)
python appendix/run_daily.py
# 2절
pip install -r appendix/requirements.txt
scrapy version
scrapy runspider appendix/shop_spider.py
```

- 확인(1절): 끝 네 줄 `저장: data/<오늘 날짜>/products.csv`, `결과: 통과 / 상품 115, 페이지 총 115, 상품명 빈 값 0%, 평점 빈 값 14%`, `상태 코드: 200 11번`, `기록: logs/run_log.csv / 종료 코드 0`. 약 10초.
- 확인(2절): `scrapy version`은 `Scrapy 2.20.0`. 실행은 16~18초쯤이고 로그 끝에 `끝난 이유: finished / 상품 115개 (페이지 총 115개)`. 결과는 7장 `products.csv`와 값까지 같습니다.
- Scrapy는 robots.txt에 막히거나 중간 쪽이 404인 날에도 종료 코드 0으로 끝나고, 일부만 받은 날은 받은 만큼으로 `products.csv`를 덮어씁니다. 로그 끝 줄의 상품 수가 페이지 총 개수와 같은지 봅니다.

## 예약 등록(1절)

예약 실행은 가상환경을 켜지 않으므로 가상환경의 `python`과 `run_daily.py`를 전체 경로로 적습니다. 경로는 가상환경을 켠 터미널에서 `python -c "import sys; print(sys.executable)"`로 찍습니다. `<사용자>`는 내 계정 폴더 이름으로 바꿉니다.

```powershell
# Windows(PowerShell): 매일 8시 등록, 바로 한 번 시험
schtasks /Create /TN shop-daily /SC DAILY /ST 08:00 /TR "C:\Users\<사용자>\crawling-lab\.venv\Scripts\python.exe C:\Users\<사용자>\crawling-lab\appendix\run_daily.py"
schtasks /Run /TN shop-daily
```

macOS는 `EDITOR=nano crontab -e`로 편집기를 열고 아래 줄을 붙여 넣어 저장합니다(nano는 Ctrl+O, Enter, Ctrl+X). 리눅스는 `/Users`를 `/home`으로 바꿉니다. 등록은 `crontab -l`로 확인합니다.

```text
0 8 * * * /Users/<사용자>/crawling-lab/.venv/bin/python /Users/<사용자>/crawling-lab/appendix/run_daily.py >> /Users/<사용자>/crawling-lab/appendix/logs/cron.txt 2>&1
```

- `logs/`가 없으면 파이썬이 아예 돌지 않습니다. 등록 전에 손으로 한 번 돌립니다.
- 아침에는 `run_log.csv` 마지막 줄의 결과 칸부터 봅니다. '깨짐 의심'이면 그날 `raw/`를 엽니다. 그날 줄이 아예 없으면 파이썬 오류로 멈춘 날입니다.
- PC가 꺼졌거나 배터리로 돌던 시각, Mac이 잠자던 시각의 예약은 건너뜁니다.
- 다 쓴 예약은 Windows `schtasks /Delete /TN shop-daily /F`, macOS는 `crontab -e`에서 그 줄만 지웁니다(`crontab -r`은 모두 지웁니다).

## 준비물

- 먼저 할 장: 7장(2부 레시피 하나)
- 키·구독: 없음(`.env` 없음). LLM 단계는 비용과 한도 때문에 예약하지 않습니다.
- 모의 서버: 필요 없음. 8~11장 레시피를 예약하려면 그 시각에 모의 서버가 켜져 있어야 합니다.
- 인터넷: 연습 사이트 `https://crawlingstudy-dd3c9.web.app/shop/`

## 실행하면 생기는 파일

저장소에 올리지 않습니다(`.gitignore`).

- `appendix/data/<날짜>/`: 목록 원본 `raw/`(늘 남김)와 통과한 날의 `products.csv`. 같은 날 다시 돌리면 지난 원본은 `raw-1`, `raw-2`…로 옮겨 둡니다.
- `appendix/logs/run_log.csv`(실행마다 한 줄), macOS 예약이면 `appendix/logs/cron.txt`
- `appendix/products.csv`(Scrapy 결과)
