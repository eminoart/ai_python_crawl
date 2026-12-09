"""연습 사이트의 사진(CSS 배경으로만 쓰는 그림)을 만든다.

페이지 HTML은 그대로 두고, <style> 안의 background-image가 이 파일들을
부른다(새 <img> 요소 없음 → 셀렉터·글자 수·AI 입력이 바뀌지 않는다).
사진은 모두 OpenAI 이미지 모델(gpt-image-2)로 만든 가상 장면이다.
실제 회사 로고·상표·실존 인물·실제 단지는 흉내 내지 않고, 그림 안에
글자를 넣지 않게 했다.

    python code/practice-site-src/make_images.py --list   # 프롬프트만
    python code/practice-site-src/make_images.py --cache <원본 PNG 폴더>

이미 있는 WebP는 건너뛴다(--force로 다시). 원본 PNG는 --cache 폴더에
두고 저장소에는 줄인 WebP만 넣는다. 프롬프트 목록은 image_prompts.json.
필요: Pillow, OPENAI_API_KEY(또는 키를 넣어 주는 프록시).
"""
import argparse
import base64
import io
import json
import os
import random
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
SITE = HERE.parent / "practice-site"
OUT = SITE / "assets" / "img"
PROMPTS_FILE = HERE / "image_prompts.json"
API = "https://api.openai.com/v1/images/generations"
MAX_BYTES = 120 * 1024  # 사진 한 장의 상한
MODEL = "gpt-image-2"
NO_TEXT = ("Absolutely no text, letters, numbers, signage, watermark or "
           "logos anywhere in the image.")

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import make_shop  # noqa: E402
from mock_server.news.data import ARTICLES  # noqa: E402

# ---- 쇼핑: 상품 이름·첫째 색 → 영어 설명 ----------------------------
COLOR_EN = {
    "그레이": "medium gray", "네이비": "navy blue",
    "멜란지 그레이": "heather (melange) gray", "버건디": "burgundy",
    "베이지": "beige", "브라운": "chocolate brown", "블랙": "black",
    "소라": "soft sky blue", "아이보리": "ivory", "연핑크": "pale pink",
    "오트밀": "oatmeal", "차콜": "charcoal gray", "카키": "khaki olive",
    "크림": "cream",
}
FIT_EN = {
    "데일리": "everyday", "도톰": "thick, chunky", "루즈핏": "loose-fit",
    "베이직": "basic", "세미오버": "semi-oversized", "소프트": "soft",
    "오버핏": "oversized", "크롭": "cropped", "투톤": "two-tone",
    "포근": "cozy",
}
ITEM_EN = {
    "골지 니트": "ribbed knit sweater",
    "기모 맨투맨": "fleece-lined crewneck sweatshirt",
    "기모 후드티": "fleece-lined pullover hoodie",
    "니트 조끼": "knit sweater vest",
    "라운드 맨투맨": "crewneck sweatshirt",
    "라운드 카디건": "crewneck button cardigan",
    "라운드넥 니트": "crewneck knit sweater",
    "브이넥 니트": "V-neck knit sweater",
    "브이넥 카디건": "V-neck button cardigan",
    "스트라이프 맨투맨": "striped crewneck sweatshirt",
    "울 블렌드 카디건": "wool-blend button cardigan",
    "케이블 니트": "cable-knit sweater",
    "케이블 니트 조끼": "cable-knit sweater vest",
    "터틀넥 니트": "turtleneck knit sweater",
    "플리스 집업": "full-zip fleece jacket",
    "피그먼트 맨투맨": "pigment-dyed washed crewneck sweatshirt",
    "하프 터틀넥 니트": "mock-neck knit sweater",
    "하프집업 플리스": "half-zip fleece pullover",
    "헤비 후드티": "heavyweight pullover hoodie",
    "후드 집업": "zip-up hoodie",
}


def shop_jobs():
    products = make_shop.make_products(random.Random(make_shop.SEED))
    jobs = []
    for p in products:
        fit, item = p["name"].split(" ", 1)
        color = COLOR_EN[p["colors"][0]]
        jobs.append({
            "path": f"shop/{p['id']}.webp", "size": "1024x1536",
            "out": (480, 600),
            "prompt": (
                f"Clean e-commerce product photo for a Korean online "
                f"clothing store: a {FIT_EN[fit]} {ITEM_EN[item]} in "
                f"{color}, shown on an invisible ghost mannequin, front "
                "view, centered, whole garment visible with margin, soft "
                "even studio lighting, seamless warm light-beige "
                "background, realistic fabric texture, no person, no "
                f"hanger, no tags. {NO_TEXT}"),
        })
    return jobs


# ---- 분양: 상세 HTML에서 단지 소개를 읽어 외관 사진 ------------------
def text_of(html, pattern):
    found = re.search(pattern, html, re.S)
    return found.group(1).strip() if found else ""


LOOK = ["cream and warm-gray facades with dark green accents",
        "white and slate-blue facades", "beige brick lower floors and "
        "white upper floors", "light gray facades with wood-tone "
        "balconies", "ivory facades with bronze vertical stripes",
        "white facades with sage-green accents"]
TIME = ["on a clear spring morning", "in warm late-afternoon light",
        "under a bright blue summer sky", "at golden hour",
        "on a crisp autumn day with colored trees", "at dusk with "
        "lights coming on in some windows"]


def apt_jobs():
    jobs = []
    for n in range(1, 25):
        html = (SITE / "03" / "apt" / f"a{n:02d}.html").read_text("utf-8")
        intro = text_of(html, r'<section class="intro">.*?<p>(.*?)</p>')
        homes = text_of(html, r'class="households">([\d,]+)세대')
        jobs.append({
            "path": f"apt/a{n:02d}.webp", "size": "1536x1024",
            "out": (960, 640),
            "prompt": (
                "Realistic architectural photograph of a newly built "
                f"South Korean apartment complex with about {homes} "
                f"households, {LOOK[n % len(LOOK)]}, landscaped "
                f"grounds and walking paths, {TIME[n % len(TIME)]}. The "
                "scene should reflect this description (translate "
                f"from Korean): \"{intro}\". Eye-level or slightly "
                "elevated view, photorealistic, fictional complex, no "
                f"brand names on buildings. {NO_TEXT}"),
        })
    jobs.append({
        "path": "hero/apt-aerial.webp", "size": "1536x1024",
        "out": (1280, 640),
        "prompt": ("Wide aerial drone photograph of a new South Korean "
                   "residential district with several modern high-rise "
                   "apartment complexes, parks, a river and low hills, "
                   "soft golden-hour light, calm and premium mood, "
                   f"photorealistic. {NO_TEXT}"),
    })
    return jobs


# ---- 뉴스: 기사 분류·제목·요약으로 보도사진 느낌 ---------------------
def news_jobs():
    jobs = []
    for a in ARTICLES:
        jobs.append({
            "path": f"news/{a['id']}.webp", "size": "1536x1024",
            "out": (800, 533),
            "prompt": (
                "Editorial news photograph for a Korean daily newspaper "
                f"website, section: {a['category']}. Illustrate this "
                f"story (translate from Korean): \"{a['title']}\" — "
                f"\"{a['lead']}\". Realistic documentary style, natural "
                "light, set in South Korea. Any people are anonymous, "
                "seen from behind or out of focus; no identifiable "
                "faces, no real brands or packaging labels. "
                f"{NO_TEXT}"),
        })
    return jobs


# ---- 배움다리 강좌(02) -------------------------------------------------
def course_jobs():
    html = (SITE / "02" / "index.html").read_text("utf-8")
    jobs = []
    for cid, name in re.findall(
            r'data-course-id="(\w+)">.*?<h3 class="name">(.*?)</h3>',
            html, re.S):
        jobs.append({
            "path": f"learn/{cid}.webp", "size": "1536x1024",
            "out": (640, 400),
            "prompt": (
                "Bright, modern photo for an adult education course "
                f"listing in Korea. Course topic (translate from "
                f"Korean): \"{name}\". Show a tidy desk or small "
                "evening classroom scene that clearly suggests the "
                "topic (laptop, notebook, tablet, props). Screens show "
                "only abstract shapes or charts. Adults seen from "
                "behind or hands only. Clean, airy, blue and yellow "
                f"accents. {NO_TEXT}"),
        })
    jobs.append({
        "path": "hero/learn.webp", "size": "1536x1024", "out": (1200, 600),
        "prompt": ("Wide bright photo of a modern Korean adult "
                   "learning lounge in the evening: long desks, laptops "
                   "with abstract charts, warm pendant lights, people "
                   "seen from behind, blue and yellow interior accents, "
                   f"lots of empty space on the left side. {NO_TEXT}"),
    })
    return jobs


# ---- 늘쉼 특가 숙소(06) ------------------------------------------------
def deal_jobs():
    jobs = []
    for f in sorted((SITE / "06" / "data").glob("deals-*.json")):
        for d in json.loads(f.read_text("utf-8"))["deals"]:
            jobs.append({
                "path": f"rest/{d['id']}.webp", "size": "1024x1024",
                "out": (420, 420),
                "prompt": (
                    "Professional hotel booking website photo of a "
                    "South Korean accommodation. Place name and room "
                    f"type (translate from Korean): \"{d['name']}\", "
                    f"\"{d['room']}\". Show the most appealing view "
                    "of that room or the stay (interior or exterior), "
                    "warm inviting light, realistic, no people. "
                    f"{NO_TEXT}"),
            })
    return jobs


# ---- 그 밖의 배너 -------------------------------------------------------
def banner_jobs():
    return [{
        "path": "hero/shop.webp", "size": "1536x1024", "out": (1280, 640),
        "prompt": ("Lifestyle banner photo for a cozy Korean knitwear "
                   "shop: soft knit sweaters and cardigans in oatmeal, "
                   "cream, brown and coral neatly folded and stacked on "
                   "a light wooden table with a mug, warm winter "
                   "window light, lots of calm empty space on the left. "
                   f"{NO_TEXT}"),
    }, {
        "path": "hero/qna.webp", "size": "1536x1024", "out": (1200, 500),
        "prompt": ("Calm wide photo of a modern Korean apartment "
                   "complex community lounge and lobby with soft "
                   "daylight, plants and wooden benches, blue-gray "
                   f"tones, no people. {NO_TEXT}"),
    }]


def all_jobs():
    return (shop_jobs() + apt_jobs() + news_jobs() + course_jobs()
            + deal_jobs() + banner_jobs())


def generate(job, cache, force):
    target = OUT / job["path"]
    if target.exists() and not force:
        return "skip"
    raw = cache / job["path"].replace(".webp", ".png")
    if not raw.exists() or force:
        body = json.dumps({"model": MODEL, "prompt": job["prompt"],
                           "size": job["size"], "quality": "low",
                           "n": 1}).encode()
        key = os.environ.get("OPENAI_API_KEY", "proxy-injected")
        request = urllib.request.Request(API, body, {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=300) as response:
            data = json.load(response)
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(base64.b64decode(data["data"][0]["b64_json"]))
    image = Image.open(raw).convert("RGB")
    width, height = job["out"]
    scale = max(width / image.width, height / image.height)
    image = image.resize((round(image.width * scale),
                          round(image.height * scale)), Image.LANCZOS)
    left = (image.width - width) // 2
    top = (image.height - height) // 2
    image = image.crop((left, top, left + width, top + height))
    for quality in (72, 64, 56, 48):  # 120KB를 넘으면 화질을 낮춘다
        buffer = io.BytesIO()
        image.save(buffer, "WEBP", quality=quality, method=6)
        if buffer.tell() <= MAX_BYTES:
            break
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(buffer.getvalue())
    return "made"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--only", default="", help="경로 앞부분(예: shop/)")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    jobs = [j for j in all_jobs() if j["path"].startswith(args.only)]
    PROMPTS_FILE.write_text(json.dumps(
        [{"path": j["path"], "size": j["size"], "prompt": j["prompt"]}
         for j in all_jobs()], ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    if args.list:
        print(f"{len(jobs)}개 프롬프트 → {PROMPTS_FILE.name}")
        return
    if args.cache is None:
        parser.error("--cache <원본 PNG 폴더>가 필요합니다")

    def run(job):
        try:
            return job["path"], generate(job, args.cache, args.force)
        except Exception as error:  # 하나가 실패해도 나머지는 계속
            return job["path"], f"실패: {error}"[:200]

    with ThreadPoolExecutor(args.workers) as pool:
        for path, result in pool.map(run, jobs):
            if result != "skip":
                print(path, result, flush=True)


if __name__ == "__main__":
    main()
