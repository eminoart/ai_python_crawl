"""/jobs/ 화면(HTML)을 만든다. 데이터 글자는 모두 이스케이프한다."""
from datetime import datetime
from html import escape
from string import Template

from mock_server.jobs.data import COMPANIES
from mock_server.stock.pages import pager
from mock_server.web import html_response, page, svg_url

SITE_NAME = "일터숲(가상)"
FOOTER = ("이 사이트의 회사·공고·연봉은 모두 지어낸 것입니다. "
          "실제 채용 정보가 아닙니다. · "
          '<a href="/jobs/terms">회원 약관</a>')
DEMO_USER = "demo"
DEMO_PASSWORD = "demo1234"  # 화면에 공개한 실습용 비밀번호

# ---- 화면 꾸밈(CSS): 채용 플랫폼 느낌. 그림은 글자 없는 SVG ----
LOGO = svg_url("0 0 40 40",
               "<rect width='40' height='40' rx='12' fill='#0f9488'/>"
               "<path d='M13 30V22M27 30V19M20 32V14' stroke='#fff' "
               "stroke-width='2.6' stroke-linecap='round'/><circle "
               "cx='13' cy='17' r='6' fill='#5eead4'/><circle cx='27' "
               "cy='14' r='6' fill='#a78bfa'/><circle cx='20' cy='10' "
               "r='6.5' fill='#fff'/>")
BUILDING = svg_url("0 0 40 40",
                   "<path d='M11 33V9h13v24M24 16h6v17M8 33h25' "
                   "fill='none' stroke='#fff' stroke-width='2.4' "
                   "stroke-linejoin='round'/><path d='M15 14h5M15 19h5M15 "
                   "24h5' stroke='#fff' stroke-width='2.4'/>")
BOOKMARK = svg_url("0 0 24 24",
                   "<path d='M7 4h10v16l-5-4-5 4z' fill='none' "
                   "stroke='#9aa3b5' stroke-width='1.8' "
                   "stroke-linejoin='round'/>")
CLOCK = svg_url("0 0 20 20",
                "<circle cx='10' cy='10' r='7.5' fill='none' "
                "stroke='#0f9488' stroke-width='1.8'/><path d='M10 6v4l3 "
                "2' fill='none' stroke='#0f9488' stroke-width='1.8' "
                "stroke-linecap='round'/>")
LOGO_COLORS = ["#0f9488", "#7c3aed", "#2563eb", "#ea580c", "#db2777",
               "#0891b2"]
JOBS_STYLE = Template("""
:root { --teal: #0f9488; --teal-dark: #0b6f66; --violet: #7c3aed;
  --ink: #1c2333; --muted: #6b7385; --line: #e5e8ef; --soft: #f4f7f9; }
* { box-sizing: border-box; }
body { margin: 0; color: var(--ink); background: #f3f5f8;
  line-height: 1.6; -webkit-font-smoothing: antialiased;
  font-family: Pretendard, "Apple SD Gothic Neo", "Malgun Gothic",
  "Noto Sans KR", NanumBarunGothic, system-ui, sans-serif; }
header { position: sticky; top: 0; z-index: 10;
  padding: 0 max(16px, calc(50% - 500px)); background: #fff;
  border-bottom: 1px solid var(--line);
  box-shadow: 0 2px 12px rgba(28, 35, 51, .06); }
header a { color: inherit; text-decoration: none; }
.site-name { display: flex; align-items: center; gap: 10px; margin: 0;
  min-height: 64px; font-size: 1.25em; font-weight: 900;
  letter-spacing: -.04em; color: var(--teal-dark); }
.site-name::before { content: ""; width: 36px; height: 36px;
  background: $logo center / contain no-repeat; }
header::after { content: ""; position: absolute; left: 0; right: 0;
  bottom: -1px; height: 3px;
  background: linear-gradient(90deg, var(--teal), var(--violet)); }
main { max-width: 1000px; margin: 0 auto; padding: 26px 16px 40px; }
main a { color: inherit; }
h1 { margin: 6px 0 6px; font-size: 1.6em; letter-spacing: -.03em; }
.total { margin: 0 0 12px; color: var(--muted); font-size: .9em; }
.notice, .message { padding: 10px 14px; border-radius: 10px;
  background: #ecfdf9; border: 1px solid #b6efe5; color: #0b5d55;
  font-size: .9em; }
.error { padding: 10px 14px; border-radius: 10px; background: #fff1f2;
  border: 1px solid #fecdd3; color: #be123c; font-weight: 600; }
.login-state { display: flex; justify-content: flex-end;
  align-items: center; gap: 8px; margin: 0 0 8px; font-size: .88em;
  color: var(--muted); }
.login-state .login, .login-state button { padding: 6px 16px;
  border-radius: 999px; border: 0; background: var(--teal); color: #fff;
  font: inherit; font-weight: 700; text-decoration: none;
  cursor: pointer; }
.login-state button { background: #fff; color: var(--ink);
  border: 1px solid var(--line); }
.login-state .user { color: var(--ink); font-weight: 700; }
.job-list { display: grid; grid-template-columns: repeat(auto-fill,
  minmax(300px, 1fr)); gap: 14px; padding: 0; list-style: none; }
.job { position: relative; display: flex; flex-wrap: wrap;
  align-items: center; gap: 6px; padding: 18px 44px 16px 80px;
  background: #fff; border: 1px solid var(--line); border-radius: 16px;
  box-shadow: 0 1px 3px rgba(28, 35, 51, .04);
  transition: transform .15s ease, box-shadow .15s ease; }
.job:hover { transform: translateY(-3px); border-color: #b6efe5;
  box-shadow: 0 14px 28px rgba(15, 148, 136, .14); }
.job::before { content: ""; position: absolute; left: 18px; top: 18px;
  width: 46px; height: 46px; border-radius: 12px;
  background: $building center / 62% no-repeat, var(--logo, #0f9488); }
.job::after { content: ""; position: absolute; right: 14px; top: 16px;
  width: 22px; height: 22px; pointer-events: none;
  background: $bookmark center / contain no-repeat; }
$logo_rules
.job .company { order: 1; flex-basis: 100%; color: var(--muted);
  font-size: .85em; font-weight: 600; }
.job .title { order: 2; flex-basis: 100%; margin-bottom: 6px;
  font-size: 1.08em; font-weight: 800; letter-spacing: -.02em;
  text-decoration: none; }
.job .title:hover { color: var(--teal-dark); text-decoration: underline; }
.job .location, .job .career, .job .employment { order: 3;
  padding: 2px 10px; border-radius: 999px; background: var(--soft);
  color: #4a5368; font-size: .78em; }
.job .deadline { order: 4; padding: 2px 10px; border-radius: 999px;
  background: #f3e8ff; color: var(--violet); font-size: .78em;
  font-weight: 700; }
.job .posted { order: 5; margin-left: auto; color: #9aa3b5;
  font-size: .78em; font-variant-numeric: tabular-nums; }
nav.pager { display: flex; flex-wrap: wrap; justify-content: center;
  gap: 6px; margin: 26px 0 6px; }
nav.pager a, nav.pager strong { min-width: 38px; padding: 6px 12px;
  border-radius: 999px; border: 1px solid var(--line); background: #fff;
  text-align: center; text-decoration: none; font-size: .9em; }
nav.pager strong { background: var(--teal); border-color: var(--teal);
  color: #fff; }
.page-info { margin: 0; text-align: center; color: var(--muted);
  font-size: .85em; }
.job-detail { position: relative; padding: 28px 32px 30px 32px;
  background: #fff; border: 1px solid var(--line); border-radius: 20px;
  box-shadow: 0 4px 18px rgba(28, 35, 51, .05); }
.job-detail::before { content: ""; float: left; width: 64px;
  height: 64px; margin: 0 16px 8px 0; border-radius: 16px;
  background: $building center / 62% no-repeat, var(--logo, #0f9488); }
.job-detail > .company { margin: 6px 0 0; font-weight: 800;
  font-size: 1.05em; }
.job-detail .industry { display: inline-block; margin: 2px 0 0;
  padding: 1px 10px; border-radius: 999px; background: #ecfdf9;
  color: var(--teal-dark); font-size: .8em; font-weight: 700; }
.job-detail h1 { clear: both; margin: 16px 0 14px; font-size: 1.75em; }
dl.conditions { display: grid; grid-template-rows: auto auto;
  grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr);
  column-gap: 10px; margin: 0 0 24px; }
dl.conditions dt, dl.conditions dd { margin: 0; padding: 0 14px;
  background: var(--soft); }
dl.conditions dt { padding-top: 10px; border-radius: 12px 12px 0 0;
  color: var(--muted); font-size: .8em; }
dl.conditions dd { padding-bottom: 10px; border-radius: 0 0 12px 12px;
  font-weight: 700; }
.description h2, .description h3 { margin: 22px 0 8px; font-size: 1.08em;
  padding-left: 10px; border-left: 4px solid var(--teal); }
.description ul { padding-left: 20px; }
.description li::marker { color: var(--teal); }
.description p { line-height: 1.8; }
.description strong { color: var(--teal-dark); }
table.form { width: 100%; border-collapse: collapse; margin: 8px 0; }
table.form th, table.form td { padding: 10px 14px; text-align: left;
  border-bottom: 1px solid var(--line); vertical-align: top; }
table.form th { width: 24%; background: var(--soft); color: #4a5368;
  font-weight: 600; }
.session-info { display: inline-block; margin: 16px 0 6px;
  padding: 6px 14px 6px 34px; border-radius: 999px; background: #fff
  $clock 12px center / 16px no-repeat; border: 1px solid var(--line);
  color: var(--muted); font-size: .85em; }
.session-info .expires { color: var(--teal-dark); font-weight: 700; }
.session-info + p a { display: inline-block; padding: 9px 20px;
  border-radius: 999px; background: var(--teal); color: #fff;
  font-weight: 700; text-decoration: none; }
.session-info + p a:hover { background: var(--teal-dark); }
#login-form { display: grid; grid-template-columns: 90px 1fr;
  gap: 10px 12px; align-items: center; margin: 18px 0;
  padding: 22px; background: #fff; border: 1px solid var(--line);
  border-radius: 16px; }
#login-form label { color: #4a5368; font-weight: 600; font-size: .92em; }
#login-form input { width: 100%; padding: 10px 12px; font: inherit;
  border: 1px solid #d5dae3; border-radius: 10px; background: #fbfcfd; }
#login-form input:focus { outline: 3px solid rgba(15, 148, 136, .2);
  border-color: var(--teal); }
#login-form button { grid-column: 2; padding: 11px; border: 0;
  border-radius: 10px; background: linear-gradient(90deg, #0f9488,
  #14b8a6); color: #fff; font: inherit; font-weight: 800;
  cursor: pointer; box-shadow: 0 8px 18px rgba(15, 148, 136, .25); }
.demo-account { padding: 10px 14px; border-radius: 10px;
  background: #f5f0ff; border: 1px solid #ddd0ff; color: #4c2a85;
  font-size: .9em; }
code { padding: 1px 6px; border-radius: 5px; background: #fff;
  border: 1px solid #ddd0ff; color: var(--violet); font-weight: 700; }
.ttl, .terms-link, .note, .effective { color: var(--muted);
  font-size: .88em; }
.note { padding-top: 10px; border-top: 1px dashed var(--line); }
.clause { margin: 14px 0; padding: 16px 20px; background: #fff;
  border: 1px solid var(--line); border-radius: 14px; }
.clause h2 { margin: 0 0 6px; font-size: 1.02em; color: var(--teal-dark); }
.clause p { margin: 6px 0; line-height: 1.75; }
#clause-5 { border-color: #b6efe5; box-shadow: inset 4px 0 0 var(--teal); }
footer { padding: 20px max(16px, calc(50% - 500px)) 28px;
  color: #9aa3b5; font-size: .82em; background: #1c2333; }
footer a { color: #5eead4; }
@media (max-width: 640px) {
  .job-detail { padding: 20px 18px; }
  #login-form { grid-template-columns: 1fr; }
  #login-form button { grid-column: 1; }
  dl.conditions { grid-template-rows: none; grid-auto-flow: row;
    grid-template-columns: max-content 1fr; row-gap: 4px; }
  dl.conditions dt, dl.conditions dd { padding: 8px 12px;
    border-radius: 0; }
}
""").substitute(
    logo=LOGO, building=BUILDING, bookmark=BOOKMARK, clock=CLOCK,
    logo_rules="\n".join(
        f".job:nth-child({len(LOGO_COLORS)}n+{n}) {{ --logo: {color}; }}"
        for n, color in enumerate(LOGO_COLORS, start=1)))


def jobs_page(status, title, body, headers=None):
    html = page(title, body, SITE_NAME, FOOTER, JOBS_STYLE)
    return html_response(status, html, headers)


def duration_text(seconds):
    """1800 → '30분', 90 → '1분 30초', 45 → '45초'."""
    minutes, rest = divmod(int(seconds), 60)
    parts = []
    if minutes:
        parts.append(f"{minutes}분")
    if rest or not minutes:
        parts.append(f"{rest}초")
    return " ".join(parts)


def login_state(user):
    if user is None:
        return ('<p class="login-state">'
                '<a class="login" href="/jobs/login">로그인</a></p>')
    return ('<form class="login-state" method="post" '
            'action="/jobs/logout">'
            f'<span class="user">{escape(user)}</span> 님 로그인 중 '
            '<button type="submit">로그아웃</button></form>')


def job_row(job):
    company = COMPANIES[job["company"]][0]
    deadline = job["deadline"]
    if deadline[0].isdigit():
        deadline = f"마감 {deadline}"
    return (f'<li class="job" data-job-id="{job["id"]}">'
            f'<a class="title" href="/jobs/posting/{job["id"]}">'
            f'{escape(job["title"])}</a>\n'
            f'<span class="company">{escape(company)}</span>\n'
            f'<span class="location">{escape(job["location"])}</span>\n'
            f'<span class="career">{escape(job["career"])}</span>\n'
            f'<span class="employment">{escape(job["employment"])}</span>\n'
            f'<span class="posted">{job["posted"]}</span>\n'
            f'<span class="deadline">{escape(deadline)}</span></li>')


def job_list(site, rows, number, user):
    items = "\n".join(job_row(job) for job in rows)
    body = f"""{login_state(user)}
<h1>데이터 직무 채용 공고</h1>
<p class="total">총 {len(site.postings)}건 · 최근 등록순</p>
<p class="notice">연봉·자격 요건·우대 사항은 로그인한 회원에게만
보입니다.</p>
<ul class="job-list">
{items}
</ul>
{pager("/jobs/", number, site.list_pages)}"""
    return jobs_page(200, f"채용 공고 {number}쪽", body)


def items(texts):
    return "".join(f"<li>{escape(text)}</li>" for text in texts)


def lines(texts):
    """'· 글'을 줄바꿈(<br>)으로 잇는다(목록 태그 없이 쓴 공고)."""
    return "<br>".join(f"· {escape(text)}" for text in texts)


def headed_lists(job, heads, tag):
    """제목(h2·h3) 넷 아래 목록: 업무 / 필수 / 우대 / 처우."""
    skills = ", ".join(job["skills"])
    sections = [
        job["duties"],
        [job["career"], f"{skills} 사용 경험"],
        [f"{name} 실무 경험" for name in job["preferred"]],
        [f"급여: {job['salary']}", f"근무지: {job['location']}"],
    ]
    return "\n".join(f"<{tag}>{head}</{tag}>\n<ul>{items(texts)}</ul>"
                     for head, texts in zip(heads, sections))


def list_a(job):
    heads = ["주요 업무", "자격 요건", "우대 사항", "근무 조건"]
    return headed_lists(job, heads, "h2")


def list_b(job):
    heads = ["이런 일을 해요", "이런 분을 찾아요", "이런 분이면 더 좋아요",
             "처우"]
    return headed_lists(job, heads, "h3")


def list_c(job):
    """[대괄호 제목]과 '· 줄'만 쓴 공고(h·ul 태그 없음)."""
    blocks = [
        ("담당 업무", job["duties"]),
        ("필수 역량", [job["career"]] + job["skills"]),
        ("우대 역량", job["preferred"]),
        ("급여", [job["salary"]]),
    ]
    return "\n".join(f"<p><strong>[{head}]</strong><br>{lines(texts)}</p>"
                     for head, texts in blocks)


def prose(job):
    """문단형: 필수와 우대를 한 문단에 이어 쓴 공고."""
    company = COMPANIES[job["company"]][0]
    duties = ", ".join(job["duties"])
    paragraphs = [
        f"{company}에서 {job['title']} 동료를 찾습니다. "
        f"맡을 일은 {duties}입니다.",
        f"지원 자격은 {job['career']}입니다. 필요한 기술은 "
        f"{', '.join(job['skills'])}입니다. "
        f"{', '.join(job['preferred'])} 경험이 있으면 우대합니다.",
        f"급여 조건: {job['salary']}. 근무지는 {job['location']}입니다.",
    ]
    return "\n".join(f"<p>{escape(text)}</p>" for text in paragraphs)


def bracket(job):
    """기술 한 줄에 '(필수)'·'(우대)'를 괄호로 붙인 공고."""
    marked = ([f"{name}(필수)" for name in job["skills"]]
              + [f"{name}(우대)" for name in job["preferred"]])
    rows = [f"업무: {', '.join(job['duties'])}",
            f"지원 자격: {job['career']}",
            f"기술: {', '.join(marked)}",
            f"급여: {job['salary']}"]
    return f"<h2>모집 요강</h2>\n<ul>{items(rows)}</ul>"


def tagged(job):
    """한 목록 안에 필수와 '(우대)' 항목이 섞인 공고."""
    must = [f"{name} 사용 경험" for name in job["skills"]]
    nice = [f"(우대) {name} 경험" for name in job["preferred"]]
    mixed = [job["career"], must[0], nice[0]]
    mixed += must[1:] + nice[1:]
    return f"""<h2>지원 자격</h2>
<ul>{items(mixed)}</ul>
<h2>하는 일</h2>
<ul>{items(job["duties"])}</ul>
<h2>급여</h2>
<p>{escape(job["salary"])}</p>"""


def table(job):
    """표형 본문: 항목(th)과 값(td) 두 칸."""
    rows = [("담당 업무", " / ".join(job["duties"])),
            ("필수 기술", " · ".join(job["skills"])),
            ("우대 기술", " · ".join(job["preferred"])),
            ("경력", job["career"]),
            ("급여", job["salary"])]
    body = "\n".join(f"<tr><th>{escape(name)}</th>"
                     f"<td>{escape(value)}</td></tr>"
                     for name, value in rows)
    return f'<table class="form">\n{body}\n</table>'


STYLES = {"list_a": list_a, "list_b": list_b, "list_c": list_c,
          "prose": prose, "bracket": bracket, "tagged": tagged,
          "table": table}


def session_info(session):
    until = datetime.fromtimestamp(session.expires_at)
    return (f'<p class="session-info">{escape(session.user)} 님으로 '
            f"로그인 중 · 로그인 유지: "
            f'<span class="expires">{until:%H:%M:%S}</span>까지</p>')


def posting(job, session):
    company, industry = COMPANIES[job["company"]]
    body = f"""{login_state(session.user)}
<article class="job-detail" data-job-id="{job['id']}">
<p class="company">{escape(company)}</p>
<p class="industry">{escape(industry)}</p>
<h1 class="title">{escape(job['title'])}</h1>
<dl class="conditions">
<dt>고용 형태</dt><dd class="employment">{escape(job['employment'])}</dd>
<dt>근무지</dt><dd class="location">{escape(job['location'])}</dd>
<dt>등록일</dt><dd class="posted">{job['posted']}</dd>
<dt>마감</dt><dd class="deadline">{escape(job['deadline'])}</dd>
</dl>
<section class="description">
{STYLES[job['style']](job)}
</section>
</article>
{session_info(session)}
<p><a href="/jobs/">공고 목록으로</a></p>"""
    return jobs_page(200, f"{company} {job['title']}", body)


LOGIN_MESSAGES = {
    "expired": "로그인 시간이 지나 다시 로그인해야 합니다.",
    "required": "공고 상세는 로그인한 회원만 볼 수 있습니다.",
    "failed": "아이디 또는 비밀번호가 맞지 않습니다.",
    "": "",
}


def login(next_path, reason, ttl):
    message = LOGIN_MESSAGES[reason]
    css = "error" if reason == "failed" else "message"
    shown = f'<p class="{css}" role="alert">{message}</p>' if message else ""
    body = f"""<h1>기업 회원 로그인</h1>
{shown}
<p class="demo-account">실습용 기업 회원 계정입니다. 아이디
<code>{DEMO_USER}</code> · 비밀번호 <code>{DEMO_PASSWORD}</code></p>
<form id="login-form" method="post" action="/jobs/login">
<input type="hidden" name="next" value="{escape(next_path)}">
<label for="user-id">아이디</label>
<input id="user-id" name="user-id" autocomplete="username">
<label for="password">비밀번호</label>
<input id="password" name="password" type="password"
       autocomplete="current-password">
<button type="submit">로그인</button>
</form>
<p class="ttl">로그인은 {duration_text(ttl)} 동안 유지됩니다.
시간이 지나면 다시 로그인해야 합니다.</p>
<p class="terms-link">로그인하면 <a href="/jobs/terms">회원 약관</a>에
동의한 것으로 봅니다. 자동 수집 조건은 약관 제5조에 있습니다.</p>
<p class="note">책 실습을 위해 공개한 가상 계정입니다. 실제 서비스의
계정 정보는 코드나 화면에 적어 두지 않습니다.</p>"""
    return jobs_page(200, "로그인", body)


def too_many(retry_after):
    body = f"""<h1>요청이 너무 많습니다</h1>
<p>짧은 시간에 요청이 많아 잠시 응답을 멈췄습니다.
{retry_after}초 뒤에 다시 시도해 주세요.</p>
<p>자동 수집 조건은 <a href="/jobs/terms">회원 약관</a> 제5조에
있습니다.</p>"""
    return jobs_page(429, "429", body, {"Retry-After": str(retry_after)})


def forbidden():
    body = """<h1>접근이 막혔습니다</h1>
<p>짧은 시간에 자동 요청이 계속되어 접근을 막았습니다.</p>
<p>자동 수집 조건은 <a href="/jobs/terms">회원 약관</a> 제5조에
있습니다.</p>"""
    return jobs_page(403, "403", body)


def missing():
    body = "<h1>페이지를 찾을 수 없습니다</h1><p>주소를 확인하세요.</p>"
    return jobs_page(404, "404", body)


def method_not_allowed(allow):
    body = f"<h1>405</h1><p>{allow}로만 부를 수 있습니다.</p>"
    return jobs_page(405, "405", body, {"Allow": allow})


TERMS = [
    ("목적", ["이 약관은 일터숲(가상, 이하 '사이트')의 회원이 채용 공고를 "
             "이용하는 조건을 정합니다."]),
    ("회원과 계정", ["회원은 채용을 진행하는 기업의 담당자입니다.",
                    "회원은 계정을 다른 사람과 나누어 쓰지 않습니다."]),
    ("공고 상세의 이용", [
        "공고 상세(급여·자격 요건·우대 사항)는 로그인한 회원만 볼 수 "
        "있습니다.",
        "회원은 공고 상세를 자기 회사의 채용 업무 참고용으로만 쓰고, "
        "다시 게시하거나 팔지 않습니다."]),
    ("로그인 유지", [
        "로그인은 정해진 시간이 지나면 끝납니다. 시간이 지나면 다시 "
        "로그인해야 합니다."]),
    ("자동 수집", [
        "회원은 사이트의 사전 허락 없이 프로그램(크롤러·봇 등)으로 공고를 "
        "자동으로 모을 수 없습니다.",
        "다만 이 사이트는 이 책의 9장 "
        "실습용 연습 사이트이므로, 실습 목적에 한해 다음을 모두 지키는 "
        "자동 수집을 허용합니다.",
        "① 로그인한 본인 계정으로만 모읍니다. ② 요청 사이에 1초 이상 "
        "쉽니다. ③ 모은 데이터를 공개하거나 팔지 않습니다. ④ 공고 밖의 "
        "개인정보(지원자·담당자 연락처 등)는 모으지 않습니다."]),
]


def terms():
    sections = []
    for number, (title, paragraphs) in enumerate(TERMS, start=1):
        texts = "\n".join(f"<p>{escape(text)}</p>" for text in paragraphs)
        sections.append(f'<section class="clause" id="clause-{number}">\n'
                        f"<h2>제{number}조 ({escape(title)})</h2>\n"
                        f"{texts}\n</section>")
    joined = "\n".join(sections)
    body = f"""<h1>회원 약관</h1>
<p class="effective">시행일: 2026년 11월 1일</p>
{joined}
<p class="note">책 실습을 위해 지어낸 연습 사이트의 약관입니다. 실제
서비스의 약관은 서비스마다 다르므로 그 서비스의 약관을 직접 읽어야
합니다.</p>"""
    return jobs_page(200, "회원 약관", body)
