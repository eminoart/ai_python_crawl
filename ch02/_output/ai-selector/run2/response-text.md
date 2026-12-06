제공해주신 HTML 구조를 바탕으로 **강좌명, 일정, 수강료**를 추출하기 위한 가장 정확하고 깔끔한 CSS 셀렉터 목록입니다.

---

### 1. 기본 CSS 셀렉터

| 항목 | CSS 셀렉터 | 설명 |
| :--- | :--- | :--- |
| **강좌 단위 (카드)** | `.course` | 각 강좌 1개를 둘러싼 상위 요소 |
| **강좌명** | `.name` (또는 `.course .name`) | `<h3 class="name">` 태그 |
| **일정** | `.schedule` (또는 `.course .schedule`) | `<p class="schedule">` 태그 |
| **수강료** | `.fee` (또는 `.course .fee`) | `<p class="fee">` 태그 |

---

### 2. 크롤링 시 추천하는 접근 방식

웹 크롤링(BeautifulSoup, Playwright 등)을 수행할 때는 **"전체 강좌 카드 목록을 먼저 가져온 후, 각 카드 내부에서 정보를 추출하는 방식"**이 안전합니다.

#### 범위 구분별 셀렉터:

* **메인 '강좌 목록' 8개만 추출할 경우:**
  * 상위 목록 범위: `.course-list .course`
  * 강좌명: `.name`
  * 일정: `.schedule`
  * 수강료: `.fee`

* **하단 '추천 강좌' 3개까지 포함해서 전체 추출할 경우:**
  * 상위 목록 범위: `.course`
  * 강좌명: `.name`
  * 일정: `.schedule`
  * 수강료: `.fee`

---

### 3. 파이썬(BeautifulSoup) 사용예시 코드

```python
from bs4 import BeautifulSoup

soup = BeautifulSoup(html_content, "html.parser")

# '강좌 목록' 구역의 강좌들만 추출
courses = soup.select(".course-list .course")

for course in courses:
    name = course.select_one(".name").get_text(strip=True)
    schedule = course.select_one(".schedule").get_text(strip=True)
    fee = course.select_one(".fee").get_text(strip=True)

    print(f"강좌명: {name} | 일정: {schedule} | 수강료: {fee}")
```