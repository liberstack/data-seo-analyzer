from html import escape
from pathlib import Path

import pandas as pd


def build_dataframe(result: dict) -> pd.DataFrame:
    return pd.DataFrame([result])


def export_csv(result: dict, path: Path) -> None:
    dataframe = build_dataframe(result)
    dataframe.to_csv(path, index=False, encoding="utf-8-sig")


def build_observations(result: dict) -> list[str]:
    notes = []

    if not result["title"]:
        notes.append("Title ausente.")
    elif result["title_length"] < 30:
        notes.append("Title relativamente curto (menos de 30 caracteres).")
    elif result["title_length"] > 60:
        notes.append("Title relativamente longo (mais de 60 caracteres).")

    if not result["meta_description"]:
        notes.append("Meta description ausente.")
    elif result["meta_description_length"] < 70:
        notes.append("Meta description relativamente curta (menos de 70 caracteres).")
    elif result["meta_description_length"] > 160:
        notes.append("Meta description relativamente longa (mais de 160 caracteres).")

    if result["h1_count"] == 0:
        notes.append("Nenhum H1 encontrado.")
    elif result["h1_count"] > 1:
        notes.append("Mais de um H1 encontrado; revise a estrutura semântica.")

    if result["images_without_alt"]:
        notes.append(
            f"{result['images_without_alt']} imagem(ns) sem ALT ou com ALT vazio."
        )

    if not result["canonical"]:
        notes.append("Canonical não encontrada.")

    if not notes:
        notes.append("Nenhum dos alertas básicos configurados foi identificado.")

    return notes


def export_txt(result: dict, path: Path) -> None:
    notes = build_observations(result)

    lines = [
        "SEO DATA ANALYZER",
        "=" * 64,
        f"URL informada: {result['url']}",
        f"URL final: {result['final_url']}",
        f"Status HTTP: {result['http_status']}",
        "",
        "ELEMENTOS ON-PAGE",
        "-" * 64,
        f"Title: {result['title'] or 'Ausente'}",
        f"Comprimento do title: {result['title_length']}",
        f"Meta description: {result['meta_description'] or 'Ausente'}",
        f"Comprimento da meta description: {result['meta_description_length']}",
        f"Canonical: {result['canonical'] or 'Ausente'}",
        f"Robots: {result['robots'] or 'Não declarado'}",
        f"H1: {result['h1_count']} — {result['h1_text'] or 'Nenhum'}",
        f"H2: {result['h2_count']}",
        f"H3: {result['h3_count']}",
        f"Palavras aproximadas: {result['word_count']}",
        "",
        "IMAGENS E LINKS",
        "-" * 64,
        f"Imagens: {result['images_total']}",
        f"Imagens sem ALT: {result['images_without_alt']}",
        f"Links internos: {result['internal_links']}",
        f"Links externos: {result['external_links']}",
        "",
        "OBSERVAÇÕES AUTOMÁTICAS",
        "-" * 64,
    ]
    lines.extend(f"- {note}" for note in notes)
    lines += [
        "",
        "Nota: os alertas são heurísticas básicas, não uma auditoria SEO completa.",
        "Comprimento ideal de title/description varia conforme pixel width e contexto.",
    ]

    path.write_text("\n".join(lines), encoding="utf-8")


def export_html(result: dict, path: Path) -> None:
    notes = build_observations(result)

    rows = [
        ("URL final", result["final_url"]),
        ("Status HTTP", result["http_status"]),
        ("Title", result["title"] or "Ausente"),
        ("Comprimento do title", result["title_length"]),
        ("Meta description", result["meta_description"] or "Ausente"),
        ("Comprimento da meta description", result["meta_description_length"]),
        ("Canonical", result["canonical"] or "Ausente"),
        ("Robots", result["robots"] or "Não declarado"),
        ("H1", f"{result['h1_count']} — {result['h1_text'] or 'Nenhum'}"),
        ("H2", result["h2_count"]),
        ("H3", result["h3_count"]),
        ("Palavras aproximadas", result["word_count"]),
        ("Imagens", result["images_total"]),
        ("Imagens sem ALT", result["images_without_alt"]),
        ("Links internos", result["internal_links"]),
        ("Links externos", result["external_links"]),
    ]

    table_rows = "\n".join(
        f"<tr><th>{escape(str(label))}</th><td>{escape(str(value))}</td></tr>"
        for label, value in rows
    )
    note_items = "\n".join(f"<li>{escape(note)}</li>" for note in notes)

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
li {{ margin: 9px 0; }} .note {{ background: #f8fafc; padding: 18px; border-radius: 8px; }}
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
