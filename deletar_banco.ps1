# Script para deletar o banco de dados
# Para o servidor Flask se estiver rodando e deleta o banco

Write-Host "=== Deletando Banco de Dados ===" -ForegroundColor Cyan

# Tenta parar processos Python que possam estar usando o banco
Write-Host "`nParando processos Python..." -ForegroundColor Yellow
$pythonProcesses = Get-Process | Where-Object {$_.ProcessName -like "*python*"}
if ($pythonProcesses) {
    Write-Host "Encontrados $($pythonProcesses.Count) processo(s) Python" -ForegroundColor Yellow
    $pythonProcesses | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    Write-Host "Processos Python parados" -ForegroundColor Green
} else {
    Write-Host "Nenhum processo Python encontrado" -ForegroundColor Green
}

# Deleta o banco
$dbPath = "data\properties.db"
if (Test-Path $dbPath) {
    try {
        Remove-Item $dbPath -Force
        Write-Host "`nBanco de dados deletado com sucesso!" -ForegroundColor Green
        Write-Host "Arquivo: $dbPath" -ForegroundColor Gray
    } catch {
        Write-Host "`nERRO ao deletar banco: $_" -ForegroundColor Red
        Write-Host "`nTente:" -ForegroundColor Yellow
        Write-Host "1. Pare o servidor Flask manualmente (Ctrl+C)" -ForegroundColor Yellow
        Write-Host "2. Execute: Remove-Item '$dbPath' -Force" -ForegroundColor Yellow
        exit 1
    }
} else {
    Write-Host "`nBanco de dados nao encontrado em: $dbPath" -ForegroundColor Yellow
}

# Reinicia o banco
Write-Host "`nReiniciando banco de dados..." -ForegroundColor Cyan
python database/init_db.py

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n=== Banco de dados resetado com sucesso! ===" -ForegroundColor Green
    Write-Host "Agora voce pode fazer uma nova busca com dados corretos." -ForegroundColor Green
} else {
    Write-Host "`nERRO ao reiniciar banco de dados" -ForegroundColor Red
    exit 1
}

