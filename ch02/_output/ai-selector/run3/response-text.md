제시해주신 HTML 구조를 바탕으로 **강좌명, 일정, 수강료**를 추출할 수 있는 CSS 셀렉터입니다.

---

### 1. 기본 CSS 셀렉터

각 요소에 직관적인 클래스(Class)명이 붙어 있어 아래와 같이 간단하게 접근할 수 있습니다.

* **강좌명:** `.name` (또는 `h3.name`, `.course .name`)
* **일정:** `.schedule` (또는 `p.schedule`, `.course .schedule`)
* **수강료:** `.fee` (또는 `p.fee`, `.course .fee`)

---

### 2. 수집 범위에 따른 셀렉터 구분

웹 크롤링 시 **'메인 강좌 목록'만 추출할지**, 아니면 하단의 **'추천 강좌'까지 포함할지**에 따라 부모 셀렉터를 다르게 지정하는 것이 좋습니다.

#### ① 메인 '강좌 목록'의 8개 강좌만 가져오고 싶을 때 (추천)
* **카드 개별 단위 (반복 요소):** `.course-list .course`
  * **강좌명:** `.course-list .name`
  * **일정:** `.course-list .schedule`
  * **수강료:** `.course-list .fee`

#### ② 하단 '추천 강좌'까지 포함하여 전체 11개 강좌를 가져오고 싶을 때
* **카드 개별 단위 (반복 요소):** `.course`
  * **강좌명:** `.course .name`
  * **일정:** `.course .schedule`
  * **수강료:** `.course .fee`

---

### 💡 파이썬(BeautifulSoup) 사용 예시

```python
from bs4 import BeautifulSoup

soup = BeautifulSoup(html_content, 'html.parser')

# 메인 강좌 목록의 카드들을 가져옴
courses = soup.select('.course-list .course')

for course in courses:
    name = course.select_one('.name').text.strip()
    schedule = course.select_one('.schedule').text.strip()
    fee = course.select_one('.fee').text.strip()
    
    print(f"강좌명: {name} | 일정: {schedule} | 수강료: {fee}")
```