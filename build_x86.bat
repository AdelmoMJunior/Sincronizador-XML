@echo off
echo ===================================================
echo COMPILANDO SINCRONIZADOR XML (MAXIMA COMPATIBILIDADE)
echo ALVO: Windows 7 (x86) ao Windows 11 (x64)
echo USANDO: Python 3.8 32-bits (py -3.6-32)
echo ===================================================

echo.
echo [1/3] Instalando/Verificando dependencias necessarias...
py -3.6-32 -m pip install --upgrade pip
py -3.6-32 -m pip install pyinstaller pystray Pillow

echo.
echo [2/3] Gerando o executavel com PyInstaller...
py -3.6-32 -m PyInstaller build.spec --clean -y

echo.
echo [3/3] Compilacao finalizada! 
echo O arquivo SincronizadorXML.exe esta na pasta "dist".
echo.
pause
