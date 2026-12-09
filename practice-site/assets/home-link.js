// 연습 사이트 홈(랜딩)으로 가는 버튼.
// 사람이 여는 브라우저에서만 그린다. 자동화 브라우저(navigator.webdriver)에서는 그리지 않고,
// 그려도 닫힌 섀도 DOM 안에 두어 크롤러가 받는 HTML·글자·링크 수는 바뀌지 않는다.
(() => {
  if (navigator.webdriver) return;
  const host = document.createElement("practice-home");
  const root = host.attachShadow({ mode: "closed" });
  root.innerHTML = `
<style>
  a { position: fixed; left: 16px; bottom: 16px; z-index: 2147483000;
      display: inline-flex; align-items: center; gap: 6px;
      padding: 9px 14px; border-radius: 999px;
      background: #14213d; color: #fff; text-decoration: none;
      font: 600 13px/1.2 -apple-system, "Apple SD Gothic Neo", "Noto Sans KR", sans-serif;
      box-shadow: 0 6px 18px rgba(20, 33, 61, .28); opacity: .92; }
  a:hover, a:focus-visible { opacity: 1; background: #f28c28; color: #14213d; outline: none; }
  span { font-size: 15px; }
  @media print { a { display: none; } }
</style>
<a href="/" title="연습 사이트 첫 화면으로"><span>←</span>연습 사이트 홈</a>`;
  document.body.appendChild(host);
})();
