import argparse
from pathlib import Path

from analyzer import analyze_url
from reports import export_csv, export_txt, export_html


def main():
    parser = argparse.ArgumentParser(
        description="Analisa elementos básicos de SEO On-Page de uma página."
    )
    parser.add_argument("url", help="URL completa da página, incluindo https://")
    parser.add_argument("--output", default="seo-report",
                        help="Nome-base dos relatórios (padrão: seo-report)")
    args = parser.parse_args()

    print(f"Analisando: {args.url}")

    try:
        result = analyze_url(args.url)
    except Exception as error:
        print(f"Não foi possível analisar a página: {error}")
        raise SystemExit(1)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    csv_path = output.with_suffix(".csv")
    txt_path = output.with_suffix(".txt")
    html_path = output.with_suffix(".html")

    export_csv(result, csv_path)
    export_txt(result, txt_path)
    export_html(result, html_path)

    print("\nAnálise concluída.")
    print(f"Title: {result['title'] or 'Não encontrado'}")
    print(f"Meta description: {result['meta_description'] or 'Não encontrada'}")
    print(f"H1 encontrados: {result['h1_count']}")
    print(f"Imagens sem ALT: {result['images_without_alt']}/{result['images_total']}")
    print(f"CSV salvo em: {csv_path.resolve()}")
    print(f"TXT salvo em: {txt_path.resolve()}")
    print(f"HTML salvo em: {html_path.resolve()}")


if __name__ == "__main__":
    main()
