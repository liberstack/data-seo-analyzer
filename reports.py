import csv
import re
from html import escape
from pathlib import Path

from analyzer import DEFAULT_CONFIG

LEVEL_LABELS = {"alerta": "ALERTA", "aviso": "AVISO", "info": "INFO"}

TECH_LABELS = {
    "response_ms": "Tempo de resposta (ms)", "html_kb": "Tamanho do HTML (KB)",
    "redirect_chain": "Cadeia de redirecionamento", "https": "HTTPS", "ip": "IP",
    "tls_version": "Versão TLS", "cert_issuer": "Emissor do certificado",
    "cert_days_left": "Dias até o certificado expirar", "server": "Servidor",
    "compression": "Compressão", "cache_control": "Cache-Control", "hsts": "HSTS",
    "csp": "Content-Security-Policy", "x_content_type": "X-Content-Type-Options",
    "x_frame": "X-Frame-Options", "referrer_policy": "Referrer-Policy",
    "robots_txt": "robots.txt", "robots_allowed": "Googlebot permitido", "sitemap": "Sitemap",
    "schema_types": "Dados estruturados (JSON-LD)", "twitter_card": "Twitter Card",
    "favicon": "Favicon", "hreflang_count": "Tags hreflang", "scripts_total": "Scripts externos",
    "scripts_blocking": "Scripts bloqueantes no head", "stylesheets": "Folhas de estilo",
    "mixed_content": "Recursos HTTP em página HTTPS", "images_no_size": "Imagens sem width/height",
}


def show(value) -> str:
    return "Ausente" if value == "" else str(value)


def export_csv(result: dict, path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(result))
        writer.writeheader()
        writer.writerow(result)


def build_observations(result: dict, config: dict | None = None) -> list[tuple[str, str]]:
    """Retorna lista de (nível, texto). Níveis: alerta, aviso, info."""
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    notes: list[tuple[str, str]] = []

    robots_tokens = set(
        re.split(r"[,\s]+", f"{result['robots']} {result['x_robots_tag']}".lower())
    )
    if "noindex" in robots_tokens or "none" in robots_tokens:
        notes.append(("alerta", "Robots (meta ou header X-Robots-Tag) bloqueia a indexação: a página não será indexada."))
    if "nofollow" in robots_tokens or "none" in robots_tokens:
        notes.append(("info", "Robots (meta ou header X-Robots-Tag) contém nofollow."))

    if result["http_status"] != 200:
        notes.append(("info", f"Status HTTP final: {result['http_status']}."))
    if result["redirects"] and result["url"].rstrip("/") != result["final_url"].rstrip("/"):
        notes.append(("info", f"A URL redireciona ({result['redirects']} salto(s)) para {result['final_url']}."))

    if not result["title"]:
        notes.append(("alerta", "Title ausente."))
    elif result["title_length"] < cfg["title_min"]:
        notes.append(("aviso", f"Title curto (menos de {cfg['title_min']} caracteres)."))
    elif result["title_length"] > cfg["title_max"]:
        notes.append(("aviso", f"Title longo (mais de {cfg['title_max']} caracteres)."))

    if not result["meta_description"]:
        notes.append(("alerta", "Meta description ausente."))
    elif result["meta_description_length"] < cfg["description_min"]:
        notes.append(("aviso", f"Meta description curta (menos de {cfg['description_min']} caracteres)."))
    elif result["meta_description_length"] > cfg["description_max"]:
        notes.append(("aviso", f"Meta description longa (mais de {cfg['description_max']} caracteres)."))

    if result["h1_count"] == 0 and result["h1_empty"]:
        notes.append(("alerta", "H1 presente, mas vazio."))
    elif result["h1_count"] == 0:
        notes.append(("alerta", "Nenhum H1 encontrado."))
    elif result["h1_count"] > 1:
        notes.append(("aviso", "Mais de um H1 encontrado; revise a estrutura semântica."))

    if result["images_missing_alt"]:
        notes.append(("alerta", f"{result['images_missing_alt']} imagem(ns) sem o atributo alt."))
    if result["images_empty_alt"]:
        notes.append(("info", f"{result['images_empty_alt']} imagem(ns) com alt vazio (correto apenas se forem decorativas)."))

    if not result["canonical"]:
        notes.append(("aviso", "Canonical não encontrada."))
    elif result["canonical"].rstrip("/") != result["final_url"].rstrip("/"):
        notes.append(("info", f"Canonical aponta para outra URL: {result['canonical']}"))
    if not result["lang"]:
        notes.append(("aviso", "Atributo lang ausente na tag <html>."))
    if not result["viewport"]:
        notes.append(("aviso", "Meta viewport ausente (afeta a exibição em celulares)."))

    missing_og = [name for name in ("og_title", "og_description", "og_image") if not result[name]]
    if missing_og:
        names = ", ".join(name.replace("_", ":", 1) for name in missing_og)
        notes.append(("info", f"Open Graph incompleto: faltam {names}."))

    if result["word_count"] < cfg["min_words"]:
        notes.append(("aviso", f"Conteúdo curto: {result['word_count']} palavra(s) (referência: {cfg['min_words']})."))

    if result["https"] == "Não":
        notes.append(("alerta", "Página sem HTTPS."))
    if result["robots_allowed"] == "Não":
        notes.append(("alerta", "O robots.txt bloqueia o Googlebot nesta URL."))
    days = result["cert_days_left"]
    if days != "" and days < 30:
        notes.append(("aviso", f"Certificado expira em {days} dia(s)."))
    if result["mixed_content"]:
        notes.append(("aviso", f"{result['mixed_content']} recurso(s) HTTP em página HTTPS."))
    if result["response_ms"] > 1500:
        notes.append(("aviso", f"Resposta lenta: {result['response_ms']} ms."))
    if not result["compression"]:
        notes.append(("aviso", "Resposta sem compressão (gzip/br)."))
    if not result["sitemap"]:
        notes.append(("info", "Sitemap não encontrado."))
    if result["https"] == "Sim" and not result["hsts"]:
        notes.append(("info", "Header HSTS ausente."))

    if not any(level in ("alerta", "aviso") for level, _ in notes):
        notes.append(("info", "Nenhum dos alertas básicos configurados foi identificado."))

    return notes


def export_txt(result: dict, path: Path, config: dict | None = None) -> None:
    notes = build_observations(result, config)

    lines = [
        "SEO DATA ANALYZER",
        "=" * 64,
        f"URL informada: {result['url']}",
        f"URL final: {result['final_url']}",
        f"Status HTTP: {result['http_status']} (redirecionamentos: {result['redirects']})",
        "",
        "ELEMENTOS ON-PAGE",
        "-" * 64,
        f"Idioma (lang): {result['lang'] or 'Ausente'}",
        f"Title: {result['title'] or 'Ausente'}",
        f"Comprimento do title: {result['title_length']}",
        f"Meta description: {result['meta_description'] or 'Ausente'}",
        f"Comprimento da meta description: {result['meta_description_length']}",
        f"Canonical: {result['canonical'] or 'Ausente'}",
        f"Robots: {result['robots'] or 'Não declarado'}",
        f"X-Robots-Tag (header): {result['x_robots_tag'] or 'Não declarado'}",
        f"Viewport: {result['viewport'] or 'Ausente'}",
        f"og:title: {result['og_title'] or 'Ausente'}",
        f"og:description: {result['og_description'] or 'Ausente'}",
        f"og:image: {result['og_image'] or 'Ausente'}",
        f"H1: {result['h1_count']} — {result['h1_text'] or 'Nenhum'}",
        f"H2: {result['h2_count']}",
        f"H3: {result['h3_count']}",
        f"Palavras aproximadas: {result['word_count']}",
        "",
        "DADOS TÉCNICOS",
        "-" * 64,
        *[f"{label}: {show(result[key])}" for key, label in TECH_LABELS.items()],
        "",
        "IMAGENS E LINKS",
        "-" * 64,
        f"Imagens: {result['images_total']}",
        f"Imagens sem atributo alt: {result['images_missing_alt']}",
        f"Imagens com alt vazio: {result['images_empty_alt']}",
        f"Links internos: {result['internal_links']}",
        f"Links externos: {result['external_links']}",
        "",
        "OBSERVAÇÕES AUTOMÁTICAS",
        "-" * 64,
    ]
    lines.extend(f"- [{LEVEL_LABELS[level]}] {text}" for level, text in notes)
    lines += [
        "",
        "Nota: os alertas são heurísticas básicas, não uma auditoria SEO completa.",
        "Comprimento ideal de title/description varia conforme pixel width e contexto.",
    ]

    path.write_text("\n".join(lines), encoding="utf-8")


def export_html(result: dict, path: Path, config: dict | None = None) -> None:
    notes = build_observations(result, config)

    rows = [
        ("URL final", result["final_url"]),
        ("Status HTTP", f"{result['http_status']} (redirecionamentos: {result['redirects']})"),
        ("Idioma (lang)", result["lang"] or "Ausente"),
        ("Title", result["title"] or "Ausente"),
        ("Comprimento do title", result["title_length"]),
        ("Meta description", result["meta_description"] or "Ausente"),
        ("Comprimento da meta description", result["meta_description_length"]),
        ("Canonical", result["canonical"] or "Ausente"),
        ("Robots", result["robots"] or "Não declarado"),
        ("X-Robots-Tag (header)", result["x_robots_tag"] or "Não declarado"),
        ("Viewport", result["viewport"] or "Ausente"),
        ("og:title", result["og_title"] or "Ausente"),
        ("og:description", result["og_description"] or "Ausente"),
        ("og:image", result["og_image"] or "Ausente"),
        ("H1", f"{result['h1_count']} — {result['h1_text'] or 'Nenhum'}"),
        ("H2", result["h2_count"]),
        ("H3", result["h3_count"]),
        ("Palavras aproximadas", result["word_count"]),
        ("Imagens", result["images_total"]),
        ("Imagens sem atributo alt", result["images_missing_alt"]),
        ("Imagens com alt vazio", result["images_empty_alt"]),
        ("Links internos", result["internal_links"]),
        ("Links externos", result["external_links"]),
    ]

    rows += [(label, show(result[key])) for key, label in TECH_LABELS.items()]

    table_rows = "\n".join(
        f"<tr><th>{escape(str(label))}</th><td>{escape(str(value))}</td></tr>"
        for label, value in rows
    )
    note_items = "\n".join(
        f'<li><span class="tag {level}">{LEVEL_LABELS[level]}</span>{escape(text)}</li>'
        for level, text in notes
    )

    html = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SEO Report — {escape(result['final_url'])}</title>
<style>
:root {{ color-scheme: light; font-family: Arial, sans-serif; }}
body {{ margin: 0; padding: 32px 18px; background: #f3f4f6; color: #20242b; }}
main {{ max-width: 900px; margin: auto; background: white; padding: 28px;
        border-radius: 12px; box-shadow: 0 4px 24px #0000000d; }}
h1 {{ margin-top: 0; }} .muted {{ color: #626b78; overflow-wrap: anywhere; }}
table {{ width: 100%; border-collapse: collapse; margin: 24px 0; }}
th, td {{ text-align: left; padding: 12px; border-bottom: 1px solid #e5e7eb;
          vertical-align: top; overflow-wrap: anywhere; }}
th {{ width: 32%; background: #f8fafc; }}
ul {{ padding-left: 20px; }}
li {{ margin: 9px 0; }} .note {{ background: #f8fafc; padding: 18px; border-radius: 8px; }}
.tag {{ display: inline-block; padding: 2px 8px; margin-right: 8px; border-radius: 6px;
        font-size: 12px; font-weight: bold; }}
.alerta {{ background: #fee2e2; color: #991b1b; }}
.aviso {{ background: #fef3c7; color: #92400e; }}
.info {{ background: #e0f2fe; color: #075985; }}
small {{ color: #626b78; }}
</style>
</head>
<body>
<main>
<h1>SEO Data Analyzer</h1>
<p class="muted">Relatório para {escape(result['final_url'])}</p>
<table><tbody>{table_rows}</tbody></table>
<section class="note">
<h2>Observações automáticas</h2>
<ul>{note_items}</ul>
</section>
<p><small>Relatório básico de SEO On-Page. Não substitui auditoria técnica,
análise de indexação, Core Web Vitals ou avaliação de conteúdo.</small></p>
</main>
</body>
</html>"""

    path.write_text(html, encoding="utf-8")