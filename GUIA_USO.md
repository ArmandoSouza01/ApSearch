# 📖 Guia de Uso do ApSearch

## 🎯 Como o Sistema Funciona

### Arquitetura Simplificada

O sistema é **tudo integrado em um único comando**:
- ✅ **Frontend e Backend juntos**: Flask serve tanto a interface web quanto a API
- ✅ **Não precisa separar**: Um único comando `python app.py` inicia tudo
- ✅ **Banco de dados local**: SQLite (arquivo local, sem servidor separado)

### Fluxo de Funcionamento

```
1. Você roda: python app.py
   ↓
2. Flask inicia servidor na porta 5000
   ↓
3. Você acessa: http://localhost:5000
   ↓
4. Interface web carrega (HTML + CSS + JavaScript)
   ↓
5. Você preenche o formulário e clica "Iniciar Scraping"
   ↓
6. JavaScript envia requisição para /api/scrape
   ↓
7. Backend executa scrapers em TODOS os sites selecionados
   ↓
8. Dados são salvos no banco SQLite (data/properties.db)
   ↓
9. Interface atualiza automaticamente mostrando os imóveis
   ↓
10. Você usa os filtros para visualizar apenas o que quer
```

## 🚀 Como Usar

### Passo 1: Instalar Dependências (só uma vez)

```bash
pip install -r requirements.txt
```

### Passo 2: Inicializar Banco de Dados (só uma vez)

```bash
python database/init_db.py
```

### Passo 3: Iniciar o Sistema

```bash
python app.py
```

**Isso é tudo!** O sistema inicia e você verá:
```
 * Running on http://127.0.0.1:5000
```

### Passo 4: Acessar no Navegador

Abra seu navegador e acesse:
```
http://localhost:5000
```

## 📋 Como Fazer uma Busca

### 1. Iniciar Scraping

No formulário "Iniciar Busca":
- **Cidade**: Digite no formato `cidade-estado` (ex: `sao-paulo-sp`, `santos-sp`)
- **Tipo de Imóvel**: Selecione (Apartamento, Casa, Kitnet)
- **Sites**: 
  - Deixe vazio = busca em TODOS os sites
  - Ou selecione sites específicos (segure Ctrl/Cmd para múltiplos)
- Clique em **"Iniciar Scraping"**

### 2. O Sistema Faz a Mágica

O sistema vai:
1. ✅ Conectar em TODOS os sites selecionados
2. ✅ Buscar imóveis com os critérios básicos
3. ✅ Extrair todas as informações (preço, endereço, quartos, etc.)
4. ✅ Salvar no banco de dados
5. ✅ Mostrar quantos foram encontrados

**⚠️ IMPORTANTE**: Os filtros avançados (quartos, preço, área) são aplicados **DEPOIS** da busca, na visualização. Durante o scraping, o sistema busca o máximo possível de imóveis.

### 3. Filtrar e Visualizar

Depois que os imóveis foram coletados:

1. Clique em **"Mostrar/Ocultar Filtros"**
2. Preencha os filtros que deseja:
   - **Site**: Filtrar por site específico
   - **Cidade/Bairro**: Localização
   - **Quartos/Banheiros/Vagas**: Mínimos
   - **Preço**: Faixa de preço do aluguel
   - **Preço Total**: Aluguel + Condomínio + IPTU
   - **Área**: Mínima e máxima em m²
   - **Busca**: Por endereço ou bairro
3. Clique em **"Aplicar Filtros"**

### 4. Visualizar Detalhes

- Clique em qualquer card de imóvel para ver detalhes completos
- Use a ordenação para ver por preço, área ou data
- Navegue pelas páginas se houver muitos resultados

## 🔍 Diferença Entre Filtros de Busca e Filtros de Visualização

### ❌ Filtros DURANTE o Scraping (não implementado no frontend ainda)

Atualmente, quando você inicia o scraping, o sistema busca **todos os imóveis disponíveis** nos sites. Os filtros avançados (quartos, preço, área) não são enviados para os sites durante a busca.

### ✅ Filtros DEPOIS do Scraping (implementado)

Os filtros na seção "Filtros" são aplicados **nos dados já coletados** no banco de dados. Isso permite:
- Filtrar rapidamente sem fazer nova busca
- Comparar imóveis de diferentes sites
- Testar diferentes combinações de filtros

## 💡 Dica: Como Buscar com Filtros Específicos

Se você quer buscar imóveis com critérios específicos **durante o scraping**, você tem duas opções:

### Opção 1: Usar a API diretamente (avançado)

Você pode fazer uma requisição POST para `/api/scrape` com filtros:

```json
{
  "city": "sao-paulo-sp",
  "property_type": "apartamento",
  "quartos": 2,
  "preco_minimo": 1000,
  "preco_maximo": 3000,
  "area_minima": 50
}
```

### Opção 2: Melhorar o Frontend (recomendado)

Posso adicionar campos de filtros no formulário de scraping para que você possa especificar critérios antes de buscar. Quer que eu faça isso?

## 📊 O Que o Sistema Coleta

Para cada imóvel, o sistema extrai:

- ✅ **Preço do aluguel**
- ✅ **Condomínio** (se disponível)
- ✅ **IPTU** (se disponível)
- ✅ **Endereço completo**
- ✅ **Bairro, Cidade, Estado**
- ✅ **Quartos, Banheiros, Vagas**
- ✅ **Área em m²**
- ✅ **Link do anúncio original**
- ✅ **Fotos** (até 10 fotos)
- ✅ **Descrição** (se disponível)
- ✅ **Site de origem**

## 🗄️ Banco de Dados

- **Localização**: `data/properties.db`
- **Tipo**: SQLite (arquivo local)
- **Vantagem**: Não precisa instalar servidor de banco
- **Dados persistem**: Mesmo fechando o servidor, os dados ficam salvos

## 🔄 Atualização de Dados

- Se você buscar novamente a mesma cidade, o sistema:
  - ✅ **Atualiza** imóveis que já existem (pelo link)
  - ✅ **Adiciona** novos imóveis encontrados
  - ✅ **Não duplica** imóveis

## ⚙️ Configurações

Edite `config.py` para ajustar:
- Delay entre requisições (para não sobrecarregar sites)
- Timeout de requisições
- Cidades padrão

## 🐛 Troubleshooting

### Erro ao iniciar
- Verifique se instalou as dependências: `pip install -r requirements.txt`
- Verifique se inicializou o banco: `python database/init_db.py`

### Nenhum imóvel encontrado
- Os scrapers podem precisar de ajuste nos seletores CSS
- Verifique se a cidade está no formato correto: `cidade-estado`
- Alguns sites podem ter bloqueado requisições (normal em scraping)

### Scraping muito lento
- Aumente o `REQUEST_DELAY` em `config.py` (mas será mais lento)
- Ou diminua para ser mais rápido (mas pode ser bloqueado)

## 📝 Resumo Rápido

1. **Instalar**: `pip install -r requirements.txt`
2. **Inicializar**: `python database/init_db.py`
3. **Rodar**: `python app.py`
4. **Acessar**: http://localhost:5000
5. **Buscar**: Preencha cidade e clique "Iniciar Scraping"
6. **Filtrar**: Use os filtros para ver apenas o que quer
7. **Visualizar**: Clique nos cards para ver detalhes

**Tudo em um único comando! Sem separar front e backend!** 🎉

