@echo off
REM Script de instalação para Windows - ApSearch
echo.
echo ============================================================
echo   ApSearch - Script de Instalação para Windows
echo ============================================================
echo.

REM Verifica se está no diretório correto
if not exist "app.py" (
    echo ERRO: Execute este script a partir do diretório raiz do projeto!
    echo Diretório atual: %CD%
    echo Certifique-se de estar em: C:\Users\arman\Desktop\ApSearch
    pause
    exit /b 1
)

REM Executa o script Python de instalação
echo Executando script de instalação Python...
python install.py

REM Pausa para o usuário ver o resultado
echo.
pause

