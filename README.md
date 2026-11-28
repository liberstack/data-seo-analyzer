# SEO Data Analyzer

Ferramenta de linha de comando para analisar elementos básicos de SEO On-Page de uma URL e gerar relatórios CSV, TXT e HTML.

## O que analisa

- Title e quantidade de caracteres
- Meta description e quantidade de caracteres
- Canonical URL
- Meta robots
- Quantidade e conteúdo dos H1, além da contagem de H2 e H3
- Quantidade aproximada de palavras
- Imagens sem atributo ALT ou com ALT vazio
- Quantidade de links internos e externos
- Status HTTP e URL final após redirecionamentos

## Estrutura

```text
seo-data-analyzer/
├── main.py
├── analyzer.py
├── reports.py
├── config.json
├── requirements.txt
└── README.md
```

## Instalação

Requer Python 3.10 ou superior.

```powershell
pip install -r requirements.txt
```

## Executar

```powershell
python main.py https://example.com
```

O programa gera:

- `seo-report.csv`
- `seo-report.txt`
- `seo-report.html`

Para mudar o nome-base:

```powershell
python main.py https://example.com --output relatorio-site
```

Depois, abra o arquivo HTML no navegador para visualizar o relatório.

## Limitações

- Analisa uma URL por execução; não rastreia o site inteiro.
- Extrai o HTML recebido pelo servidor. Conteúdo inserido posteriormente por JavaScript pode não aparecer.
- Não consulta Google Search Console, Google Analytics ou dados de backlinks.
- As contagens e alertas são heurísticas simples. Comprimentos de title e description em caracteres não equivalem à largura exibida no Google.
- Use apenas em páginas públicas que você tenha autorização para analisar. Respeite termos de uso, limites de acesso e políticas dos sites.
