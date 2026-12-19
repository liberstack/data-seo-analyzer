import argparse
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import requests

from analyzer import analyze_url, load_config
from reports import build_observations, export_csv, export_txt, export_html

PROJECT_DIR = Path(__file__).resolve().parent
EXTENSIONS = (".csv", ".txt", ".html")


def default_name(final_url: str) -> str:
    """Nome-base automático: host + caminho + data (ex.: site.com-pandoc-2026-12-19)."""
    parsed = urlparse(final_url)
    host = (parsed.hostname or "site").removeprefix("www.")
    raw = f"{host} {parsed.path.strip('/')}"
    slug = re.sub(r"[^a-z0-9.]+", "-", raw.lower()).strip("-")[:80].strip("-")
    return f"{slug or 'site'}-{date.today():%Y-%m-%d}"


def base_name(value: str) -> str:
    """Remove extensão de relatório, preservando pontos no meio (ex.: relatorio.v2)."""
    name = Path(value).name
    if Path(name).suffix.lower() in EXTENSIONS:
        name = Path(name).stem
    return name


def resolve_output_dir(value: str) -> Path:
    """Pasta relativa fica sempre dentro da raiz do projeto, não do diretório atual."""
    path = Path(value)
    return path if path.is_absolute() else PROJECT_DIR / path


def main():
    parser = argparse.ArgumentParser(
        description="Analisa elementos básicos de SEO On-Page de uma página."
    )
    parser.add_argument("url", help="URL completa da página, incluindo https://")
    parser.add_argument("--output", default=None,
                        help="Nome-base dos relatórios (padrão: host-caminho-data)")
    parser.add_argument("--output-dir", default=None,
                        help="Pasta de saída (padrão: output_dir do config.json, ou 'reports')")
    parser.add_argument("--config", default=None,
                        help="Caminho do config.json (padrão: o config.json ao lado do script)")
    args = parser.parse_args()

    config = load_config(args.config)

    print(f"Analisando: {args.url}")

    try:
        result = analyze_url(args.url, config)
    except (requests.RequestException, ValueError) as error:
        print(f"Não foi possível analisar a página: {error}")
        raise SystemExit(1)

    out_dir = resolve_output_dir(args.output_dir or config["output_dir"])
    name = base_name(args.output) if args.output else default_name(result["final_url"])
    csv_path = out_dir / f"{name}.csv"
    txt_path = out_dir / f"{name}.txt"
    html_path = out_dir / f"{name}.html"

    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        export_csv(result, csv_path)
        export_txt(result, txt_path, config)
        export_html(result, html_path, config)
    except OSError as error:
        print(f"Não foi possível gravar os relatórios: {error}")
        print("Se o CSV estiver aberto no Excel, feche o arquivo e rode de novo.")
        raise SystemExit(1)

    notes = build_observations(result, config)
    alerts = sum(1 for level, _ in notes if level == "alerta")
    warnings = sum(1 for level, _ in notes if level == "aviso")

    print("\nAnálise concluída.")
    print(f"Title: {result['title'] or 'Não encontrado'}")
    print(f"Meta description: {result['meta_description'] or 'Não encontrada'}")
    print(f"H1 encontrados: {result['h1_count']}")
    print(f"Imagens sem ALT: {result['images_missing_alt']}/{result['images_total']}")
    print(f"Alertas: {alerts} | Avisos: {warnings}")
    print(f"CSV salvo em: {csv_path}")
    print(f"TXT salvo em: {txt_path}")
    print(f"HTML salvo em: {html_path}")


if __name__ == "__main__":
    main()