import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Database
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'data/properties.db')
    
    # Scraping settings
    SCRAPING_TIMEOUT = int(os.getenv('SCRAPING_TIMEOUT', '30'))  # segundos
    REQUEST_DELAY = float(os.getenv('REQUEST_DELAY', '2.0'))  # segundos entre requisições
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
    
    # Sites URLs
    SITES = {
        'zapimoveis': 'https://www.zapimoveis.com.br',
        'vivareal': 'https://www.vivareal.com.br',
        'imovelweb': 'https://www.imovelweb.com.br',
        'quintoandar': 'https://www.quintoandar.com.br',
        'loft': 'https://www.loft.com.br',
        'r3imoveis': 'https://www.r3imov.com.br',
        'chavesnamao': 'https://www.chavesnamao.com.br',
        'rodaimoveis': 'https://www.rodaimoveis.com.br',
        'familiaimoveis': 'https://www.familiaimoveis.com.br',
        'primesantos': 'https://www.primesantosimoveis.com.br',
        'mgfimoveis': 'https://www.mgfimoveis.com.br',
        'acheisantos': 'https://www.acheisantosimoveis.com.br',
        'kasaimoveis': 'https://www.kasaimoveislitoral.com.br',
        'invistaii': 'https://www.invistaii.com.br',
        'cferreira': 'https://cferreiraimoveis.com.br'
    }
    
    # Default cities (formato: cidade-estado)
    DEFAULT_CITIES = ['sao-paulo-sp', 'santos-sp']
    
    # Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'

