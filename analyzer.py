import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": "SEODataAnalyzer/1.0 (personal learning project)"
}
TIMEOUT = 20


def normalize_url(url: str) -> str:
    url = url.strip()
    if not urlparse(url).scheme:
        url = "https://" + url

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Informe uma URL HTTP/HTTPS válida.")

    return url


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def analyze_url(url: str) -> dict:
    url = normalize_url(url)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=TIMEOUT,
        allow_redirects=True
    )
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "")
    if "html" not in content_type.lower():
        raise ValueError(
            f"A URL não retornou HTML. Content-Type recebido: {content_type or 'desconhecido'}"
        )

    soup = BeautifulSoup(response.text, "html.parser")
    final_url = response.url
    page_host = urlparse(final_url).netloc.lower()

    title_tag = soup.find("title")
    title = clean_text(title_tag.get_text(" ", strip=True)) if title_tag else ""

    description_tag = soup.find(
        "meta",
        attrs={"name": re.compile(r"^description$", re.I)}
    )
    meta_description = clean_text(
        description_tag.get("content", "")
    ) if description_tag else ""

    robots_tag = soup.find(
        "meta",
        attrs={"name": re.compile(r"^robots$", re.I)}
    )
    robots = clean_text(robots_tag.get("content", "")) if robots_tag else ""

    canonical_tag = soup.find("link", rel=lambda value: value and "canonical" in value)
    canonical = canonical_tag.get("href", "").strip() if canonical_tag else ""
    if canonical:
        canonical = urljoin(final_url, canonical)

    headings = {}
    for level in ("h1", "h2", "h3"):
        headings[level] = [
            clean_text(tag.get_text(" ", strip=True))
            for tag in soup.find_all(level)
            if clean_text(tag.get_text(" ", strip=True))
        ]

    images = soup.find_all("img")
    images_without_alt = sum(
        1 for image in images
        if image.get("alt") is None or not image.get("alt", "").strip()
    )

    internal_links = 0
    external_links = 0
    for link in soup.find_all("a", href=True):
        href = link["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue

        absolute_url = urljoin(final_url, href)
        parsed_link = urlparse(absolute_url)

        if parsed_link.scheme not in ("http", "https"):
            continue

        if parsed_link.netloc.lower() == page_host:
            internal_links += 1
        else:
            external_links += 1

    # Remove elementos que normalmente não fazem parte do texto principal.
    for element in soup(["script", "style", "noscript", "svg", "template"]):
        element.decompose()

    body = soup.body or soup
    page_text = clean_text(body.get_text(" ", strip=True))
    word_count = len(re.findall(r"\b[\wÀ-ÿ'-]+\b", page_text, flags=re.UNICODE))

    return {
        "url": url,
        "final_url": final_url,
        "http_status": response.status_code,
        "content_type": content_type,
        "title": title,
        "title_length": len(title),
        "meta_description": meta_description,
        "meta_description_length": len(meta_description),
        "canonical": canonical,
        "robots": robots,
        "h1_count": len(headings["h1"]),
        "h1_text": " | ".join(headings["h1"]),
        "h2_count": len(headings["h2"]),
        "h3_count": len(headings["h3"]),
        "images_total": len(images),
        "images_without_alt": images_without_alt,
        "internal_links": internal_links,
        "external_links": external_links,
        "word_count": word_count,
    }
