# SEO Data Analyzer

Ferramenta de linha de comando para analisar elementos básicos de SEO On-Page de uma URL e gerar relatórios CSV, TXT e HTML.

## O que analisa

- Status HTTP, redirecionamentos e URL final
- Title e meta description, com comprimento em caracteres
- Canonical (e aviso quando aponta para outra URL), meta robots e header `X-Robots-Tag` (incluindo `noindex`/`nofollow`/`none`) e meta viewport
- Atributo `lang` da tag `<html>`
- Open Graph (`og:title`, `og:description`, `og:image`)
- H1 (quantidade, conteúdo e H1 vazio), contagem de H2 e H3
- Imagens sem atributo `alt` (problema) e com `alt` vazio (informativo, válido para imagens decorativas)
- Links internos e externos (`www.site.com` e `site.com` contam como o mesmo domínio)
- Quantidade aproximada de palavras

As observações automáticas têm três níveis: **ALERTA** (provável problema), **AVISO** (heurística) e **INFO**.

## Estrutura

```text
seo-data-analyzer/
├── main.py
├── analyzer.py
├── reports.py
├── config.json
├── requirements.txt
├── README.md
└── reports/        # criada automaticamente; guarda os relatórios gerados
```

## Instalação

Requer Python 3.10 ou superior.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Executar

```powershell
python main.py https://example.com
```

Gera `.csv`, `.txt` e `.html` dentro de `reports/`, com nome automático no formato
`host-caminho-AAAA-MM-DD` (ex.: `example.com-2026-12-19.html`). Cada dia gera arquivos novos,
sem sobrescrever relatórios de outras datas.

```powershell
python main.py https://example.com --output relatorio-site
python main.py https://example.com --output-dir minha-pasta
python main.py https://example.com --config outro-config.json
```

Abra o HTML no navegador para visualizar o relatório.

## Configuração (`config.json`)

| Chave | Padrão | Uso |
|---|---|---|
| `user_agent` | `SEODataAnalyzer/1.0 (...)` | Identificação nas requisições |
| `timeout` | `20` | Tempo limite em segundos |
| `title_min` / `title_max` | `30` / `60` | Faixa de caracteres do title |
| `description_min` / `description_max` | `70` / `160` | Faixa de caracteres da meta description |
| `min_words` | `300` | Abaixo disso, avisa conteúdo curto |
| `output_dir` | `reports` | Pasta dos relatórios (relativa à raiz do projeto) |

Chaves ausentes usam o valor padrão.

## Limitações

- Analisa uma URL por execução; não rastreia o site inteiro.
- Extrai o HTML recebido pelo servidor. Conteúdo inserido depois por JavaScript pode não aparecer.
- Não consulta Google Search Console, Google Analytics ou dados de backlinks.
- Contagens e alertas são heurísticas simples. Comprimento em caracteres não equivale à largura exibida no Google.
- Use apenas em páginas públicas que você tenha autorização para analisar. Respeite termos de uso, limites de acesso e políticas dos sites.