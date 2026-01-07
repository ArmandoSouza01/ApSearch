# 📦 Guia de Instalação - ApSearch

## 🚀 Instalação Automatizada (Recomendado)

### Opção 1: Script Python (Funciona em qualquer sistema)

```bash
python install.py
```

### Opção 2: Script Batch (Windows - Duplo clique)

1. Dê duplo clique em `install.bat`
2. Ou execute no terminal: `install.bat`

## 🔧 Instalação Manual

Se preferir instalar manualmente ou se o script automático falhar:

### Passo 1: Instalar Dependências

```bash
# Instala pacotes principais
pip install Flask==3.0.0 SQLAlchemy==2.0.23 requests==2.31.0 beautifulsoup4==4.12.2 selenium==4.15.2 python-dotenv==1.0.0

# Instala lxml (pode falhar no Windows - não é obrigatório)
pip install lxml --only-binary :all:
```

**Se o lxml falhar:**
- Não é obrigatório! O BeautifulSoup funciona sem ele
- Ou instale Microsoft C++ Build Tools: https://visualstudio.microsoft.com/visual-cpp-build-tools/

### Passo 2: Inicializar Banco de Dados

```bash
python database/init_db.py
```

**Se der erro de "ModuleNotFoundError: No module named 'config'":**
- Certifique-se de estar no diretório raiz: `C:\Users\arman\Desktop\ApSearch`
- O script foi corrigido para funcionar de qualquer lugar, mas se ainda der erro:
  ```bash
  python -m database.init_db
  ```

## ✅ Verificar Instalação

Após instalar, verifique se tudo está funcionando:

```bash
python app.py
```

Se o servidor iniciar sem erros, está tudo OK! Acesse: http://localhost:5000

## 🐛 Problemas Comuns

### Erro: "Microsoft Visual C++ 14.0 or greater is required"

**Solução:**
- O `lxml` não é obrigatório, pode ignorar este erro
- Ou instale: https://visualstudio.microsoft.com/visual-cpp-build-tools/

### Erro: "ModuleNotFoundError: No module named 'config'"

**Solução:**
- Certifique-se de estar no diretório raiz do projeto
- Execute: `python -m database.init_db`
- Ou use o script de instalação automatizado

### Erro: "pip não é reconhecido"

**Solução:**
- Instale Python do site oficial: https://www.python.org/
- Marque a opção "Add Python to PATH" durante a instalação

## 📝 Notas

- O script de instalação automatizado resolve a maioria dos problemas
- Se algo falhar, tente a instalação manual
- O `lxml` é opcional - o sistema funciona sem ele

