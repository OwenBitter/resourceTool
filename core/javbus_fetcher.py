#!/usr/bin/env python3
"""JavBus data fetcher — search by code, extract actress/date/tags/cover.

适配 resourceTool 版本。数据来源：https://www.javbus.com
需要翻墙代理（Clash Verge Allow LAN）。Cookies 从浏览器导出到 javbus_cookies.json。

用法:
    cd /mnt/e/tools/_dev/resourceTool
    python3 scripts/enrich_from_javbus.py SSIS-280              # 搜索 + 详细信息
    python3 scripts/enrich_from_javbus.py SSIS-280 --cover       # 同时下载封面
"""

import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# ── Constants ────────────────────────────────────────────────────────────

BASE_URL = "https://www.javbus.com"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
COOKIE_FILE = str(PROJECT_ROOT / "javbus_cookies.json")
REQUEST_TIMEOUT = 15

# ── Data Models ──────────────────────────────────────────────────────────

@dataclass
class MovieInfo:
    code: str = ""
    title: str = ""
    cover_url: str = ""          # big cover from detail page
    thumb_url: str = ""          # small thumb from search results
    release_date: str = ""       # YYYY-MM-DD
    length: str = ""             # e.g. "170分鐘"
    director: str = ""
    studio: str = ""             # 製作商
    label: str = ""              # 發行商
    actresses: list[str] = field(default_factory=list)
    genres: list[str] = field(default_factory=list)
    detail_url: str = ""


# ── Japanese → Chinese tag translation ─────────────────────────────────

TAG_TRANSLATIONS = {
    "巨乳": "巨乳", "美乳": "美乳", "貧乳": "贫乳", "爆乳": "爆乳",
    "美脚": "美腿", "美少女": "美少女", "美女": "美女",
    "人妻": "人妻", "熟女": "熟女", "お姉さん": "姐姐",
    "単体作品": "单体作品", "單體作品": "单体作品",
    "ドラマ": "剧情", "戲劇": "剧情",
    "ハイビジョン": "高清", "ハイクオリティ": "高画质",
    "独占配信": "独家", "DMM獨家": "DMM独家", "配信専用": "网络配信",
    "デジタル": "数字版",
    "中出し": "中出", "中出": "中出",
    "顔射": "颜射", "ぶっかけ": "颜射",
    "潮吹き": "潮吹", "潮吹": "潮吹",
    "アクメ・オーガズム": "高潮", "絶頂": "绝顶",
    "フェラ": "口交", "パイズリ": "乳交",
    "手コキ": "手淫", "打手槍": "打手枪",
    "キス・接吻": "接吻", "接吻": "接吻",
    "アナル": "肛交",
    "制服": "制服", "水着": "泳装", "ナース": "护士",
    "女教師": "女教师", "家庭教師": "家教", "家教": "家教",
    "女子大生": "女大学生", "女大學生": "女大学生",
    "女子校生": "女高中生", "高中女生": "女高中生",
    "OL": "OL", "スチュワーデス": "空姐",
    "スレンダー": "苗条", "苗條": "苗条",
    "パイパン": "白虎", "剛毛": "多毛",
    "日焼け": "日烧", "ギャル": "辣妹",
    "着エロ": "着衣诱惑", "コスプレ": "角色扮演",
    "ドキュメンタリー": "纪录片", "纪录片": "纪录片",
    "ハーレム": "后宫",
    "企画": "企划", "企劃": "企划",
    "多P": "多P", "乱交": "乱交",
    "レズ": "女同", "女同性恋": "女同",
    "寝取り": "NTR", "寝取": "NTR",
    "拘束": "拘束", "SM": "SM", "緊縛": "捆绑",
    "痴女": "痴女", "ドS": "抖S", "ドM": "抖M",
    "アスリート": "运动员",
    "アイドル・芸能人": "偶像艺人", "偶像藝人": "偶像艺人",
    "ハメ撮り": "自拍",
    "花癡": "花痴",
    "乳液": "润滑液", "汗だく": "汗流浃背",
    "イラマチオ": "深喉",
    "淫語": "淫语",
    "おもちゃ": "玩具",
    "ごっくん": "吞精",
    "放尿": "放尿",
    "薄马赛克": "薄码",
    "薄馬賽克": "薄码",
    "高画質": "高画质",
    "高畫質": "高画质",
    "4K": "4K",
    "独占": "独家",
}


def translate_tag(tag: str) -> str:
    """Translate a javbus tag to Chinese. Keeps original if no translation."""
    return TAG_TRANSLATIONS.get(tag, tag)


def is_actress_tag(tag: str, actresses: list[str]) -> bool:
    """Check if a tag is actually an actress name."""
    tag_clean = tag.strip()
    for actress in actresses:
        if tag_clean == actress or tag_clean in actress or actress in tag_clean:
            return True
    return False


def extract_code(movie_name: str) -> str | None:
    """Extract JAV code from movie name."""
    if not movie_name:
        return None
    m = re.search(r'([A-Z]+-\d+)', movie_name, re.IGNORECASE)
    if m:
        return m.group(1).upper()
    m = re.search(r'([A-Z]{2,6}\d{2,5})', movie_name, re.IGNORECASE)
    if m:
        return m.group(1).upper()
    return None


# ── Session Factory ──────────────────────────────────────────────────────

def _create_session() -> requests.Session:
    """Create a requests.Session with proxy and cookies."""
    session = requests.Session()
    session.proxies = {"https": "http://172.24.144.1:7890"}
    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/148.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    })

    # Load cookies from file
    if os.path.exists(COOKIE_FILE):
        with open(COOKIE_FILE, "r", encoding="utf-8") as f:
            cookies = json.load(f)
        for name, value in cookies.items():
            session.cookies.set(name, value, domain="www.javbus.com")

    return session


# ── Core API ─────────────────────────────────────────────────────────────

def search(code: str) -> list[MovieInfo]:
    """Search javbus by JAV code. Returns list of matching movies."""
    session = _create_session()
    url = f"{BASE_URL}/search/{code}"
    resp = session.get(url, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    results = []

    for box in soup.select(".movie-box"):
        info = MovieInfo()
        info.code = code

        detail_href = box.get("href", "")
        if detail_href:
            info.detail_url = urljoin(BASE_URL, detail_href)

        img = box.select_one("img")
        if img:
            info.thumb_url = urljoin(BASE_URL, img.get("src", ""))
            info.title = img.get("title", "")

        dates = box.select("date")
        if len(dates) >= 2:
            info.release_date = dates[1].get_text(strip=True)

        results.append(info)

    return results


def get_detail(url: str, code: str = "") -> MovieInfo:
    """Fetch detail page and extract full metadata."""
    session = _create_session()
    resp = session.get(url, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    info = MovieInfo(code=code, detail_url=url)

    # Title
    title_tag = soup.find("title")
    if title_tag:
        raw = title_tag.text.strip()
        info.title = re.sub(r"\s*[-–]\s*JavBus\s*$", "", raw).strip()

    # Big cover
    big_img = soup.select_one(".bigImage img")
    if big_img:
        info.cover_url = urljoin(BASE_URL, big_img.get("src", ""))

    # Info panel — parse key:value pairs
    info_panel = soup.select_one(".info") or soup.select_one(".col-md-3")
    if info_panel:
        text = info_panel.get_text()
        patterns = {
            "code": r"識別碼:\s*(.+)",
            "release_date": r"發行日期:\s*(\d{4}-\d{2}-\d{2})",
            "length": r"長度:\s*(\d+分鐘)",
            "director": r"導演:\s*(.+)",
            "studio": r"製作商:\s*(.+)",
            "label": r"發行商:\s*(.+)",
        }
        for key, pat in patterns.items():
            m = re.search(pat, text)
            if m:
                setattr(info, key, m.group(1).strip())

    # Genres (类别)
    for a in soup.select('.genre a, a[href*="/genre/"]'):
        genre = a.get_text(strip=True)
        if genre and genre not in ("多選提交", "類別:"):
            info.genres.append(genre)

    # Actresses (演员)
    seen = set()
    for a in soup.select('#star-div a, .star-div a, a[href*="/star/"]'):
        name = a.get_text(strip=True)
        if name and name not in seen:
            info.actresses.append(name)
            seen.add(name)

    return info


def download_cover(url: str, save_dir: str, filename: str = "", referer: str = "") -> str | None:
    """Download cover image to local directory. Returns saved path."""
    session = _create_session()
    headers = {}
    if referer:
        headers["Referer"] = referer
    resp = session.get(url, timeout=REQUEST_TIMEOUT, headers=headers)
    resp.raise_for_status()

    if not filename:
        filename = os.path.basename(url.split("?")[0])
        if not filename or "." not in filename:
            filename = "cover.jpg"

    os.makedirs(save_dir, exist_ok=True)
    path = os.path.join(save_dir, filename)
    with open(path, "wb") as f:
        f.write(resp.content)
    return path


# ── CLI ──────────────────────────────────────────────────────────────────

def main():
    import argparse

    parser = argparse.ArgumentParser(description="JavBus data fetcher")
    parser.add_argument("code", nargs="?", help="JAV code to search (e.g. SSIS-280)")
    parser.add_argument("--cover", action="store_true", help="Download cover image")
    parser.add_argument("--cover-dir", default=str(PROJECT_ROOT / "covers"),
                        help="Cover download directory")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    if not args.code:
        parser.print_help()
        return

    # Search
    results = search(args.code)
    if not results:
        print(f"❌ 未找到番号 {args.code}")
        return

    # Get detail for first result
    movie = results[0]
    if movie.detail_url:
        movie = get_detail(movie.detail_url, args.code)
        time.sleep(0.5)

    if args.json:
        print(json.dumps({
            "code": movie.code,
            "title": movie.title,
            "actresses": movie.actresses,
            "release_date": movie.release_date,
            "length": movie.length,
            "director": movie.director,
            "studio": movie.studio,
            "label": movie.label,
            "genres": movie.genres,
            "cover_url": movie.cover_url,
            "thumb_url": movie.thumb_url,
        }, ensure_ascii=False, indent=2))
    else:
        print(f"番号:     {movie.code}")
        print(f"标题:     {movie.title}")
        print(f"演员:     {', '.join(movie.actresses) if movie.actresses else 'N/A'}")
        print(f"发行日期: {movie.release_date}")
        print(f"时长:     {movie.length}")
        print(f"导演:     {movie.director}")
        print(f"制作商:   {movie.studio}")
        print(f"发行商:   {movie.label}")
        print(f"标签:     {', '.join(movie.genres) if movie.genres else 'N/A'}")
        print(f"封面:     {movie.cover_url}")

    # Download cover
    if args.cover and movie.cover_url:
        path = download_cover(movie.cover_url, args.cover_dir, f"{args.code}.jpg",
                              referer=movie.detail_url)
        if path:
            print(f"\n✅ 封面已保存: {path}")


if __name__ == "__main__":
    main()
