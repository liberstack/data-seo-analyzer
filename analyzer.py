import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

DEFAULT_CONFIG = {
    "user_agent": "SEODataAnalyzer/1.0 (personal learning project)",
    "timeout": 20,
    "title_min": 30,
    "title_max": 60,
    "description_min": 70,
    "description_max": 160,
    "min_words": 300,
    "output_dir": "reports",
}


def load_config(path: str | None = None) -> dict:
    """Carrega config.json (ao lado deste arquivo, por padrão). Valores ausentes usam o padrão."""
    config_path = Path(path) if path else Path(__file__).parent / "config.json"
    config = dict(DEFAULT_CONFIG)
    try:
        with config_path.open("r", encoding="utf-8") as file:
            config.update(json.load(file))
    except FileNotFoundError:
        pass
    except (OSError, json.JSONDecodeError) as error:
        print(f"Aviso: não foi possível ler {config_path} ({error}). Usando valores padrão.")
    return config


def normalize_url(url: str) -> str:
    url = url.strip()
    # "://" evita confundir "host:porta" com um esquema (ex.: localhost:8000).
    if "://" not in url:
        url = "https://" + url

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Informe uma URL HTTP/HTTPS válida.")

    return url


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def site_host(url: str) -> str:
    """Host em minúsculas, sem porta e sem 'www.', para comparar domínios."""
    host = (urlparse(url).hostname or "").lower()
    return host.removeprefix("www.")


def get_meta(soup: BeautifulSoup, attr: str, name: str) -> str:
    tag = soup.find("meta", attrs={attr: re.compile(rf"^{re.escape(name)}$", re.I)})
    return clean_text(tag.get("content", "")) if tag else ""


def find_canonical(soup: BeautifulSoup, base_url: str) -> str:
    for link in soup.find_all("link", href=True):
        rel = link.get("rel") or []
        if isinstance(rel, str):
            rel = rel.split()
        if "canonical" in [value.lower() for value in rel]:
            return urljoin(base_url, link["href"].strip())
    return ""


def analyze_url(url: str, config: dict | None = None) -> dict:
    config = config or load_config()
    url = normalize_url(url)

    response = requests.get(
        url,
        headers={"User-Agent": config["user_agent"]},
        timeout=config["timeout"],
        allow_redirects=True,
    )
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "")
    if "html" not in content_type.lower():
        raise ValueError(
            f"A URL não retornou HTML. Content-Type recebido: {content_type or 'desconhecido'}"
        )

    # Um noindex também pode vir pelo header HTTP, não só pela meta tag.
    x_robots_tag = clean_text(response.headers.get("X-Robots-Tag", ""))

    # Usa os bytes: o BeautifulSoup detecta o charset pelo <meta>, evitando
    # acentos quebrados quando o servidor não declara charset no header.
    soup = BeautifulSoup(response.content, "html.parser")
    final_url = response.url
    page_host = site_host(final_url)

    html_tag = soup.find("html")
    lang = clean_text(html_tag.get("lang", "")) if html_tag else ""

    title_tag = soup.head.find("title") if soup.head else soup.find("title")
    title = clean_text(title_tag.get_text(" ", strip=True)) if title_tag else ""

    meta_description = get_meta(soup, "name", "description")
    robots = get_meta(soup, "name", "robots")
    viewport = get_meta(soup, "name", "viewport")
    canonical = find_canonical(soup, final_url)

    og_title = get_meta(soup, "property", "og:title")
    og_description = get_meta(soup, "property", "og:description")
    og_image = get_meta(soup, "property", "og:image")

    headings = {
        level: [clean_text(tag.get_text(" ", strip=True)) for tag in soup.find_all(level)]
        for level in ("h1", "h2", "h3")
    }
    h1_filled = [text for text in headings["h1"] if text]
    h1_empty = len(headings["h1"]) - len(h1_filled)

    images = soup.find_all("img")
    images_missing_alt = sum(1 for image in images if image.get("alt") is None)
    images_empty_alt = sum(
        1 for image in images
        if image.get("alt") is not None and not image.get("alt", "").strip()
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

        if site_host(absolute_url) == page_host:
            internal_links += 1
        else:
            external_links += 1

    # Remove elementos que normalmente não fazem parte do texto principal.
    for element in soup(["script", "style", "noscript", "svg", "template"]):
        element.decompose()

    body = soup.body or soup
    page_text = clean_text(body.get_text(" ", strip=True))
    word_count = len(re.findall(r"\b[\w'-]+\b", page_text, flags=re.UNICODE))

    return {
        "url": url,
        "final_url": final_url,
        "http_status": response.status_code,
        "redirects": len(response.history),
        "content_type": content_type,
        "lang": lang,
        "title": title,
        "title_length": len(title),
        "meta_description": meta_description,
        "meta_description_length": len(meta_description),
        "canonical": canonical,
        "robots": robots,
        "x_robots_tag": x_robots_tag,
        "viewport": viewport,
        "og_title": og_title,
        "og_description": og_description,
        "og_image": og_image,
        "h1_count": len(h1_filled),
        "h1_empty": h1_empty,
        "h1_text": " | ".join(h1_filled),
        "h2_count": len([t for t in headings["h2"] if t]),
        "h3_count": len([t for t in headings["h3"] if t]),
        "images_total": len(images),
        "images_missing_alt": images_missing_alt,
        "images_empty_alt": images_empty_alt,
        "internal_links": internal_links,
        "external_links": external_links,
        "word_count": word_count,
    }