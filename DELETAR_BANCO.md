# Como Deletar o Banco de Dados

O banco de dados está sendo usado pelo servidor Flask. Siga estes passos:

## Opção 1: Via Terminal (Recomendado)

1. **Pare o servidor Flask:**
   - No terminal onde `python app.py` está rodando, pressione `Ctrl+C`
   - Aguarde até ver a mensagem de que o servidor parou

2. **Execute o script de deleção:**
   ```powershell
   python delete_db.py
   ```

3. **Ou delete manualmente:**
   ```powershell
   Remove-Item "data\properties.db" -Force
   ```

4. **Reinicie o banco:**
   ```powershell
   python database/init_db.py
   ```

5. **Inicie o servidor novamente:**
   ```powershell
   python app.py
   ```

## Opção 2: Via PowerShell (Forçar)

Se o servidor não parar, você pode forçar:

```powershell
# Encontra processos Python
Get-Process python* | Stop-Process -Force

# Deleta o banco
Remove-Item "data\properties.db" -Force

# Reinicia o banco
python database/init_db.py
```

## Opção 3: Reiniciar o Computador

Se nada funcionar, reinicie o computador e depois delete o arquivo `data\properties.db` manualmente.

