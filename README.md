# ApSearch - Sistema de Scraping de Imóveis

Sistema completo de scraping de sites de aluguel de apartamentos com interface web moderna para visualização e comparação de preços.

## 🚀 Funcionalidades

- **Scraping Multi-site**: Suporta Zap Imóveis, Viva Real, ImovelWeb, QuintoAndar, Loft, R3 Imóveis e Chaves na Mão
- **Interface Web Moderna**: Frontend responsivo e intuitivo
- **Filtros Avançados**: Filtre por preço, área, quartos, banheiros, bairro, cidade e muito mais
- **Comparação de Preços**: Visualize e compare imóveis de diferentes sites
- **Estatísticas**: Veja preços médios, mínimos e máximos
- **Banco de Dados SQLite**: Fácil de usar, sem necessidade de servidor de banco separado

## 📋 Pré-requisitos

- Python 3.8 ou superior
- pip (gerenciador de pacotes Python)

## 🔧 Instalação

1. Clone ou baixe este repositório

2. Instale as dependências:
```bash
pip install -r requirements.txt
```

3. Inicialize o banco de dados:
```bash
python database/init_db.py
```

## 🎯 Como Usar

1. Inicie o servidor Flask:
```bash
python app.py
```

2. Acesse no navegador:
```
http://localhost:5000
```

3. Na interface web:
   - Digite a cidade no formato `cidade-estado` (ex: `sao-paulo-sp`)
   - Selecione o tipo de imóvel
   - Opcionalmente, selecione sites específicos (ou deixe vazio para todos)
   - Clique em "Iniciar Scraping"

4. Use os filtros para encontrar imóveis específicos:
   - Filtre por preço, área, quartos, banheiros, etc.
   - Busque por endereço ou bairro
   - Ordene por preço, área ou data

5. Clique em um imóvel para ver detalhes completos

## 📁 Estrutura do Projeto

```
ApSearch/
├── app.py                 # Aplicação Flask principal
├── config.py             # Configurações
├── requirements.txt      # Dependências
├── database/
│   └── init_db.py       # Inicialização do banco
├── models/
│   └── property.py      # Modelo de dados
├── scrapers/
│   ├── base_scraper.py  # Classe base
│   ├── zapimoveis.py
│   ├── vivareal.py
│   ├── imovelweb.py
│   ├── quintoandar.py
│   ├── loft.py
│   ├── r3imoveis.py
│   └── chavesnamao.py
├── services/
│   └── scraper_service.py
├── templates/
│   ├── base.html
│   └── index.html
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
└── data/
    └── properties.db    # Banco SQLite (gerado automaticamente)
```

## ⚙️ Configuração

Edite `config.py` para personalizar:
- Timeout de requisições
- Delay entre requisições
- Cidades padrão
- Outras configurações

## 🔍 API Endpoints

- `GET /` - Interface web
- `POST /api/scrape` - Iniciar scraping
- `GET /api/properties` - Listar imóveis (com filtros)
- `GET /api/properties/<id>` - Detalhes de um imóvel
- `GET /api/stats` - Estatísticas
- `GET /api/sites` - Lista de sites disponíveis

## 📝 Notas Importantes

- Os scrapers podem precisar de ajustes conforme os sites mudam sua estrutura HTML
- Respeite os termos de uso dos sites ao fazer scraping
- Implemente delays adequados para não sobrecarregar os servidores
- O banco de dados SQLite é criado automaticamente na pasta `data/`

## 🛠️ Tecnologias Utilizadas

- **Flask** - Framework web
- **SQLAlchemy** - ORM para banco de dados
- **BeautifulSoup4** - Parsing HTML
- **Requests** - Requisições HTTP
- **SQLite** - Banco de dados

## 📄 Licença

Este projeto é para uso pessoal/educacional.

