import argparse
from pathlib import Path

import requests

from analyzer import analyze_url, load_config
from reports import build_observations, export_csv, export_txt, export_html

EXTENSIONS = (".csv", ".txt", ".html")


def base_path(value: str) -> Path:
    """Nome-base sem extensão; preserva pontos no meio do nome (ex.: relatorio.v2)."""
    path = Path(value)
    if path.suffix.lower() in EXTENSIONS:
        path = path.with_suffix("")
    return path


def with_ext(base: Path, extension: str) -> Path:
    return base.parent / f"{base.name}{extension}"


def main():
    parser = argparse.ArgumentParser(
        description="Analisa elementos básicos de SEO On-Page de uma página."
    )
    parser.add_argument("url", help="URL completa da página, incluindo https://")
    parser.add_argument("--output", default="seo-report",
                        help="Nome-base dos relatórios (padrão: seo-report)")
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

    base = base_path(args.output)
    csv_path = with_ext(base, ".csv")
    txt_path = with_ext(base, ".txt")
    html_path = with_ext(base, ".html")

    try:
        base.parent.mkdir(parents=True, exist_ok=True)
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
    print(f"CSV salvo em: {csv_path.resolve()}")
    print(f"TXT salvo em: {txt_path.resolve()}")
    print(f"HTML salvo em: {html_path.resolve()}")


if __name__ == "__main__":
    main()
