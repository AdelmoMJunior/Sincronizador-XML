@echo off
echo ===================================================
echo COMPILANDO SINCRONIZADOR XML (MAXIMA COMPATIBILIDADE)
echo ALVO: Windows 11/10 (x64)
echo USANDO: Python 3.12 -bits (py -3.12)
echo ===================================================

echo.
echo [1/3] Instalando/Verificando dependencias necessarias...
py -3.12 -m pip install --upgrade pip
py -3.12 -m pip install pyinstaller pystray Pillow

echo.
echo [2/3] Gerando o executavel com PyInstaller...
py -3.12 -m PyInstaller build.spec --clean -y

echo.
echo [3/3] Compilacao finalizada! 
echo O arquivo SincronizadorXML.exe esta na pasta "dist".
echo.
pause
