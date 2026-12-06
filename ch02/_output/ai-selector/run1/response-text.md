제공해주신 HTML 구조를 바탕으로 **강좌명, 일정, 수강료**를 추출하기 위한 CSS 셀렉터입니다.

상황에 맞게 아래 선택자 중 적절한 것을 선택하여 사용하시면 됩니다.

---

### 1. 기본 CSS 셀렉터 (각 요소 직접 지정)

* **강좌명:** `.name` (또는 `h3.name`)
* **일정:** `.schedule` (또는 `p.schedule`)
* **수강료:** `.fee` (또는 `p.fee`)

---

### 2. 범위(Scope)별 상세 셀렉터

크롤링 목적에 따라 영역을 제한할 수 있습니다.

#### ① 메인 '강좌 목록'만 추출할 경우 (추천 강좌 제외)
* **강좌 카드 전체:** `.course-list .course`
* **강좌명:** `.course-list .name`
* **일정:** `.course-list .schedule`
* **수강료:** `.course-list .fee`

#### ② 추천 강좌를 포함한 페이지 전체 강좌를 추출할 경우
* **강좌 카드 전체:** `.course`
* **강좌명:** `.course .name`
* **일정:** `.course .schedule`
* **수강료:** `.course .fee`

---

### 💡 파이썬(BeautifulSoup 등) 크롤링 팁

데이터가 엉키지 않도록 먼저 **강좌 카드(`.course`) 단위로 반복문**을 돌린 후, 내부에서 상대 셀렉터로 값을 가져오는 것이 좋습니다.

```python
# BeautifulSoup 사용 예시
courses = soup.select('.course-list .course')

for course in courses:
    name = course.select_one('.name').text
    schedule = course.select_one('.schedule').text
    fee = course.select_one('.fee').text
    
    print(f"강좌명: {name} | 일정: {schedule} | 수강료: {fee}")
```