"""Interface desktop do SEO Data Analyzer (pywebview)."""
import sys
from pathlib import Path

import webview

from analyzer import analyze_url, load_config
from main import default_name
from reports import build_observations, export_csv, export_html, export_txt

FROZEN = getattr(sys, "frozen", False)
# No .exe, os arquivos embutidos são extraídos para sys._MEIPASS.
RESOURCES = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
APP_DIR = Path(sys.executable if FROZEN else __file__).resolve().parent


def get_config() -> dict:
    # Um config.json ao lado do .exe tem prioridade sobre o embutido.
    local = APP_DIR / "config.json"
    return load_config(str(local) if local.exists() else None)


class Api:
    """Métodos chamados pelo JavaScript via window.pywebview.api."""

    def __init__(self):
        self._window = None
        self._result = None
        self._config = None

    def analyze(self, url: str) -> dict:
        self._result = None
        try:
            self._config = get_config()
            self._result = analyze_url(url, self._config)
            notes = build_observations(self._result, self._config)
            return {"ok": True, "data": self._result, "notes": notes, "config": self._config}
        except Exception as error:  # mostra qualquer falha na tela
            return {"ok": False, "error": str(error)}

    def export(self, kind: str) -> dict:
        exporters = {"txt": export_txt, "html": export_html, "csv": export_csv}
        if not self._result or kind not in exporters:
            return {"ok": False, "error": "Analise uma página antes de exportar."}
        try:
            dialog = getattr(webview, "FileDialog", None)
            chosen = self._window.create_file_dialog(
                dialog.SAVE if dialog else webview.SAVE_DIALOG,
                save_filename=f"{default_name(self._result['final_url'])}.{kind}",
            )
            if not chosen:
                return {"ok": False, "error": ""}  # usuário cancelou
            path = Path(chosen if isinstance(chosen, str) else chosen[0])
            if kind == "csv":
                export_csv(self._result, path)
            else:
                exporters[kind](self._result, path, self._config)
            return {"ok": True, "path": str(path)}
        except Exception as error:
            return {"ok": False, "error": f"Não foi possível salvar: {error}"}


if __name__ == "__main__":
    api = Api()
    api._window = webview.create_window(
        "SEO Data Analyzer", str(RESOURCES / "index.html"), js_api=api,
        width=1000, height=760, min_size=(640, 500),
    )
    webview.start()