# 🎯 Como o Sistema Funciona - Explicação Simples

## ✅ Respostas às Suas Perguntas

### 1. "Eu coloco os filtros e o projeto busca em todos esses sites?"

**SIM!** Mas há uma diferença importante:

#### 🔍 Filtros DURANTE a Busca (agora implementado!)
- Você preenche os filtros no formulário "Iniciar Busca"
- O sistema busca nos sites **APENAS** imóveis que atendem seus critérios
- Mais eficiente: menos dados para processar
- **Novo**: Agora você pode especificar quartos, preço, área antes de buscar!

#### 📊 Filtros DEPOIS da Busca (já existia)
- Você busca todos os imóveis primeiro
- Depois usa os filtros na seção "Filtros" para visualizar apenas o que quer
- Mais flexível: pode testar diferentes combinações sem buscar de novo

### 2. "Não é preciso separar front e backend?"

**CORRETO!** Tudo está integrado:

```
python app.py
    ↓
Flask inicia servidor
    ↓
Serve HTML/CSS/JS (frontend)
    ↓
Serve API REST (backend)
    ↓
Tudo na mesma porta (5000)
```

**Vantagens:**
- ✅ Um único comando para iniciar tudo
- ✅ Não precisa configurar servidor web separado
- ✅ Não precisa compilar ou buildar nada
- ✅ Simples para iniciantes

### 3. "Apenas rodando python já é suficiente?"

**SIM!** Mas antes precisa:

1. **Instalar dependências** (só uma vez):
   ```bash
   pip install -r requirements.txt
   ```

2. **Inicializar banco** (só uma vez):
   ```bash
   python database/init_db.py
   ```

3. **Rodar o sistema** (sempre que quiser usar):
   ```bash
   python app.py
   ```

## 🔄 Fluxo Completo Passo a Passo

### Passo 1: Você Inicia o Sistema
```bash
python app.py
```

**O que acontece:**
- Flask inicia servidor na porta 5000
- Banco de dados SQLite é criado/verificado
- Todos os scrapers são carregados na memória

### Passo 2: Você Acessa no Navegador
```
http://localhost:5000
```

**O que acontece:**
- Flask serve o arquivo `templates/index.html`
- HTML carrega CSS (`static/css/style.css`)
- HTML carrega JavaScript (`static/js/main.js`)
- Interface aparece na tela

### Passo 3: Você Preenche o Formulário

**Formulário "Iniciar Busca":**
- Cidade: `sao-paulo-sp`
- Tipo: `Apartamento`
- Sites: Deixa vazio (ou seleciona alguns)
- **Filtros de Busca** (novo!):
  - Quartos: 2
  - Preço: 1000 a 3000
  - Área: 50 a 100 m²

### Passo 4: Você Clica "Iniciar Scraping"

**O que acontece no navegador (JavaScript):**
1. Coleta todos os dados do formulário
2. Envia requisição POST para `/api/scrape`
3. Mostra "Processando..." no botão

**O que acontece no servidor (Python):**
1. Recebe os dados em `/api/scrape`
2. Chama `scraper_service.scrape_all()`
3. Para cada site selecionado (ou todos):
   - Cria instância do scraper
   - Constrói URL de busca com filtros
   - Faz requisição HTTP para o site
   - Parseia HTML com BeautifulSoup
   - Extrai dados de cada imóvel
   - Salva no banco SQLite
4. Retorna estatísticas (quantos encontrados, salvos, etc.)

**O que acontece no banco de dados:**
- Cada imóvel é salvo na tabela `properties`
- Se já existe (mesmo link), atualiza
- Se não existe, cria novo registro

**O que acontece no navegador (JavaScript):**
1. Recebe resposta com estatísticas
2. Mostra alerta: "Scraping concluído! X imóveis encontrados"
3. Chama `loadProperties()` automaticamente
4. Lista de imóveis aparece na tela

### Passo 5: Você Visualiza os Imóveis

**Grid de Cards:**
- Cada card mostra: foto, preço, endereço, características
- Clique no card = ver detalhes completos

**Filtros de Visualização:**
- Use para filtrar os dados já coletados
- Não precisa buscar de novo
- Teste diferentes combinações rapidamente

## 📊 Estrutura de Dados

### O que é coletado de cada site:

```
Imóvel {
  site_origin: "zapimoveis" | "vivareal" | etc.
  price: 2500.00
  condominium: 500.00
  iptu: 200.00
  address: "Rua Exemplo, 123"
  neighborhood: "Centro"
  city: "São Paulo"
  state: "SP"
  bedrooms: 2
  bathrooms: 1
  parking_spots: 1
  area: 65.5
  link: "https://..."
  photos: ["url1", "url2", ...]
  description: "Apartamento..."
  created_at: "2024-01-07..."
  updated_at: "2024-01-07..."
}
```

## 🎨 Arquitetura Visual

```
┌─────────────────────────────────────────┐
│         SEU NAVEGADOR                   │
│  (http://localhost:5000)                │
│                                         │
│  ┌──────────────────────────────────┐  │
│  │   HTML (templates/index.html)     │  │
│  │   - Formulário de busca          │  │
│  │   - Filtros                      │  │
│  │   - Grid de imóveis              │  │
│  └──────────────────────────────────┘  │
│           ↕                            │
│  ┌──────────────────────────────────┐  │
│  │   JavaScript (static/js/main.js)  │  │
│  │   - Envia requisições AJAX       │  │
│  │   - Atualiza interface           │  │
│  └──────────────────────────────────┘  │
└─────────────────────────────────────────┘
              ↕ HTTP Requests
┌─────────────────────────────────────────┐
│      FLASK SERVER (app.py)              │
│                                         │
│  ┌──────────────────────────────────┐  │
│  │   Rotas Flask                     │  │
│  │   GET  /          → HTML          │  │
│  │   POST /api/scrape → Executa     │  │
│  │   GET  /api/properties → Lista   │  │
│  │   GET  /api/stats → Estatísticas │  │
│  └──────────────────────────────────┘  │
│           ↕                            │
│  ┌──────────────────────────────────┐  │
│  │   ScraperService                  │  │
│  │   - Orquestra todos scrapers     │  │
│  │   - Salva no banco               │  │
│  └──────────────────────────────────┘  │
│           ↕                            │
│  ┌──────────────────────────────────┐  │
│  │   Scrapers                       │  │
│  │   - zapimoveis.py               │  │
│  │   - vivareal.py                 │  │
│  │   - imovelweb.py                │  │
│  │   - quintoandar.py              │  │
│  │   - loft.py                     │  │
│  │   - r3imoveis.py                │  │
│  │   - chavesnamao.py              │  │
│  └──────────────────────────────────┘  │
│           ↕                            │
│  ┌──────────────────────────────────┐  │
│  │   SQLite Database                │  │
│  │   (data/properties.db)           │  │
│  │   - Tabela: properties          │  │
│  └──────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

## 🚀 Resumo Ultra-Rápido

1. **Um comando**: `python app.py`
2. **Um navegador**: `http://localhost:5000`
3. **Um formulário**: Preenche e clica "Iniciar Scraping"
4. **Múltiplos sites**: Sistema busca em todos automaticamente
5. **Um banco**: Tudo salvo em `data/properties.db`
6. **Filtros**: Use para ver apenas o que quer

**Tudo integrado! Tudo simples! Tudo funcionando!** 🎉

