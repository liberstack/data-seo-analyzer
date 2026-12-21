@echo off
cd /d "%~dp0"
python -m venv .venv || goto :erro
call .venv\Scripts\activate.bat
pip install -r requirements.txt pyinstaller || goto :erro
pyinstaller --noconfirm --clean --onefile --windowed --name SEOAnalyzer --add-data "index.html;." --add-data "config.json;." app.py || goto :erro
echo Pronto: dist\SEOAnalyzer.exe
pause
exit /b 0
:erro
echo Falhou. Veja a mensagem acima.
pause
exit /b 1