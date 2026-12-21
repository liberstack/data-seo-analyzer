# SEO Data Analyzer

Analisa elementos básicos de SEO On-Page de uma URL e gera um relatório. Funciona como aplicativo desktop (Windows) ou pela linha de comando.

## O que analisa

- Status HTTP, redirecionamentos e URL final
- Title e meta description, com comprimento em caracteres
- Canonical, meta robots, header `X-Robots-Tag` e meta viewport
- Atributo `lang` da tag `<html>`
- Open Graph (`og:title`, `og:description`, `og:image`)
- H1, H2 e H3
- Imagens sem `alt` ou com `alt` vazio
- Links internos e externos
- Quantidade aproximada de palavras
- HTTP: tempo de resposta, tamanho do HTML, cadeia de redirecionamento, compressão, cache e servidor
- Segurança: HTTPS, IP, TLS, certificado e headers (HSTS, CSP e outros)
- SEO técnico: robots.txt, sitemap, JSON-LD, Twitter Card, hreflang, favicon, scripts e conteúdo misto

As observações têm três níveis: **ALERTA** (provável problema), **AVISO** (heurística) e **INFO**.

## Requisitos

- Python 3.10 ou superior
- Microsoft Edge WebView2 (para o app desktop; normalmente já vem no Windows 10 e 11)

## Instalação

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Aplicativo desktop

```powershell
python app.py
```

Cole a URL e clique em **Analisar**. A tela mostra uma prévia aproximada no Google, as observações e os detalhes da página. O relatório pode ser exportado em TXT, HTML ou CSV. Para PDF, use **Imprimir / salvar PDF** e escolha "Salvar como PDF".

## Gerar o executável

Dê dois cliques em `build_exe.bat`. O programa será criado em `dist\SEOAnalyzer.exe` e pode ser copiado para qualquer pasta.

## Linha de comando

```powershell
python main.py https://example.com
python main.py https://example.com --output relatorio-site
python main.py https://example.com --output-dir minha-pasta
python main.py https://example.com --config outro-config.json
```

Gera `.csv`, `.txt` e `.html`, por padrão na pasta `reports/`, criada automaticamente. O nome automático segue o formato `host-caminho-AAAA-MM-DD`. Rodar a mesma URL no mesmo dia sobrescreve os arquivos.

## Configuração (`config.json`)

| Chave | Padrão | Uso |
|---|---|---|
| `user_agent` | `SEODataAnalyzer/1.0 (...)` | Identificação nas requisições |
| `timeout` | `20` | Tempo limite em segundos |
| `title_min` / `title_max` | `30` / `60` | Faixa de caracteres do title |
| `description_min` / `description_max` | `70` / `160` | Faixa de caracteres da meta description |
| `min_words` | `300` | Abaixo disso, avisa conteúdo curto |
| `output_dir` | `reports` | Pasta dos relatórios (só na linha de comando) |

No executável, um `config.json` colocado ao lado do `.exe` tem prioridade sobre o embutido.

## Estrutura

```text
seo-data-analyzer/
├── app.py             # aplicativo desktop (pywebview)
├── index.html         # interface (HTML, CSS e JS)
├── main.py            # linha de comando
├── analyzer.py        # coleta e análise da página
├── reports.py         # observações e exportação
├── config.json
├── requirements.txt
├── build_exe.bat      # gera o .exe
└── README.md
```

## Limitações

- Analisa uma URL por execução; não rastreia o site inteiro.
- Lê o HTML enviado pelo servidor. Conteúdo inserido por JavaScript pode não aparecer.
- Não consulta Search Console, Analytics ou backlinks.
- Os alertas são heurísticas simples, não uma auditoria completa.
- Use apenas em páginas que você tenha autorização para analisar e respeite as políticas dos sites.