from abc import ABC, abstractmethod
import requests
from bs4 import BeautifulSoup
import time
import random
import logging
from typing import List, Dict, Optional
from config import Config

# Import Selenium para fallback (opcional)
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, WebDriverException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    logger.warning("Selenium não disponível. Fallback para navegador não funcionará.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BaseScraper(ABC):
    """Classe base abstrata para todos os scrapers"""
    
    def __init__(self, site_name: str):
        self.site_name = site_name
        self.base_url = Config.SITES.get(site_name, '')
        self.session = requests.Session()
        
        # Headers completos para simular navegador real e evitar bloqueios
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'DNT': '1'
        })
    
    def initialize_session(self):
        """Inicializa a sessão visitando a página inicial para obter cookies"""
        try:
            # Visita página inicial para obter cookies e simular navegação real
            self.session.get(
                self.base_url,
                timeout=Config.SCRAPING_TIMEOUT,
                allow_redirects=True
            )
            time.sleep(1)  # Pequeno delay após inicialização
        except:
            pass  # Se falhar, continua mesmo assim
    
    def get_page(self, url: str, retries: int = None, add_referer: bool = True, use_selenium: bool = False, force_selenium: bool = False) -> Optional[BeautifulSoup]:
        """
        Faz uma requisição HTTP e retorna o conteúdo parseado
        
        Args:
            url: URL para fazer a requisição
            retries: Número de tentativas (usa Config.MAX_RETRIES se None)
            add_referer: Se True, adiciona referer header
            use_selenium: Se True, usa Selenium mesmo na primeira tentativa
            force_selenium: Se True, força uso de Selenium sem tentar requests
        
        Returns:
            BeautifulSoup object ou None em caso de erro
        """
        if retries is None:
            retries = Config.MAX_RETRIES
        
        # Se force_selenium ou use_selenium é True, usa Selenium direto
        if (force_selenium or use_selenium) and SELENIUM_AVAILABLE:
            return self._get_page_selenium(url)
        
        # Adiciona referer se solicitado
        headers = {}
        if add_referer:
            headers['Referer'] = self.base_url
        
        for attempt in range(retries):
            try:
                # Delay aleatório entre requisições (simula comportamento humano)
                delay = Config.REQUEST_DELAY + random.uniform(0, 1.5)
                time.sleep(delay)
                
                response = self.session.get(
                    url,
                    headers=headers,
                    timeout=Config.SCRAPING_TIMEOUT,
                    allow_redirects=True
                )
                
                # Se retornar 403, tenta Selenium como fallback
                if response.status_code == 403 and SELENIUM_AVAILABLE and attempt == retries - 1:
                    logger.warning(f"403 Forbidden detectado. Tentando com Selenium...")
                    return self._get_page_selenium(url)
                
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'lxml')
                return soup
                
            except requests.exceptions.HTTPError as e:
                # Se for 403 e Selenium disponível, tenta como fallback
                if e.response.status_code == 403 and SELENIUM_AVAILABLE:
                    logger.warning(f"403 Forbidden. Tentando com Selenium como fallback...")
                    selenium_result = self._get_page_selenium(url)
                    if selenium_result:
                        return selenium_result
                
                logger.warning(f"Tentativa {attempt + 1}/{retries} falhou para {url}: {e}")
                if attempt < retries - 1:
                    # Backoff exponencial com jitter
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                    time.sleep(wait_time)
                else:
                    logger.error(f"Falha ao acessar {url} após {retries} tentativas")
                    return None
            except requests.exceptions.RequestException as e:
                logger.warning(f"Tentativa {attempt + 1}/{retries} falhou para {url}: {e}")
                if attempt < retries - 1:
                    # Backoff exponencial com jitter
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                    time.sleep(wait_time)
                else:
                    logger.error(f"Falha ao acessar {url} após {retries} tentativas")
                    return None
        
        return None
    
    def _get_page_selenium(self, url: str) -> Optional[BeautifulSoup]:
        """
        Usa Selenium para acessar página quando requests falha
        
        Args:
            url: URL para acessar
        
        Returns:
            BeautifulSoup object ou None em caso de erro
        """
        if not SELENIUM_AVAILABLE:
            logger.error("Selenium não disponível")
            return None
        
        driver = None
        try:
            logger.info(f"Usando Selenium para acessar: {url}")
            
            # Configura Chrome em modo headless
            chrome_options = Options()
            chrome_options.add_argument('--headless=new')  # Novo modo headless
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Habilita performance logs para interceptar chamadas de rede
            chrome_options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
            
            driver = webdriver.Chrome(options=chrome_options)
            
            # Executa script para esconder webdriver
            driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': '''
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                    window.chrome = { runtime: {} };
                    Object.defineProperty(navigator, 'plugins', {
                        get: () => [1, 2, 3, 4, 5]
                    });
                '''
            })
            
            # Acessa a URL
            driver.get(url)
            
            # Aguarda carregamento inicial
            try:
                wait = WebDriverWait(driver, 20)
                wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            except TimeoutException:
                logger.warning("Timeout aguardando carregamento inicial")
            
            # Aguarda JavaScript carregar (sites modernos usam SPA)
            logger.info("Aguardando JavaScript carregar...")
            time.sleep(8)  # Aumentado para 8 segundos
            
            # Tenta encontrar elementos de anúncios com múltiplas estratégias
            selectors_espera = [
                '[data-testid*="result"]',
                '[data-testid*="card"]',
                '[data-testid*="listing"]',
                '.result-card',
                '.property-card',
                '.listing-card',
                'article[data-id]',
                '[class*="result-card"]',
                '[class*="property-card"]',
                '[class*="listing-card"]',
                '[id*="result"]',
                '[id*="listing"]'
            ]
            
            elemento_encontrado = False
            for selector in selectors_espera:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        logger.info(f"Encontrados {len(elements)} elementos com seletor: {selector}")
                        elemento_encontrado = True
                        break
                except:
                    continue
            
            if not elemento_encontrado:
                logger.warning("Nenhum elemento encontrado. Aguardando mais tempo...")
                time.sleep(5)  # Aguarda mais 5 segundos
            
            # Rola a página múltiplas vezes para carregar lazy-load
            logger.info("Rolando página para carregar conteúdo...")
            for i in range(5):
                scroll_position = i * 400
                driver.execute_script(f"window.scrollTo(0, {scroll_position});")
                time.sleep(0.8)
            
            # Rola até o final
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)
            
            # Rola de volta e aguarda
            driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(2)
            
            # Tenta clicar em "Ver mais" ou botões similares se existirem
            try:
                ver_mais_buttons = driver.find_elements(By.XPATH, "//button[contains(text(), 'Ver mais') or contains(text(), 'Carregar mais') or contains(text(), 'Mais resultados')]")
                if ver_mais_buttons:
                    logger.info("Clicando em 'Ver mais'...")
                    ver_mais_buttons[0].click()
                    time.sleep(3)
            except:
                pass
            
            # Obtém HTML final
            html = driver.page_source
            
            # Tenta extrair dados de chamadas de rede (se disponível)
            try:
                logs = driver.get_log('performance')
                for log in logs:
                    message = log.get('message', '')
                    if 'response' in message.lower() and ('api' in message.lower() or 'json' in message.lower()):
                        logger.info(f"Chamada de API detectada: {message[:200]}")
            except:
                pass
            
            # Fecha navegador
            driver.quit()
            driver = None
            
            # Parseia HTML
            soup = BeautifulSoup(html, 'lxml')
            logger.info("Selenium conseguiu acessar a página com sucesso")
            return soup
            
        except WebDriverException as e:
            logger.error(f"Erro do Selenium: {e}")
            if driver:
                try:
                    driver.quit()
                except:
                    pass
            return None
        except Exception as e:
            logger.error(f"Erro ao usar Selenium: {e}")
            import traceback
            logger.error(traceback.format_exc())
            if driver:
                try:
                    driver.quit()
                except:
                    pass
            return None
    
    def extract_text(self, element, default: str = '') -> str:
        """Extrai texto de um elemento BeautifulSoup"""
        if element:
            text = element.get_text(strip=True)
            return text if text else default
        return default
    
    def extract_number(self, text: str) -> Optional[float]:
        """Extrai número de uma string, removendo caracteres não numéricos
        Suporta formato brasileiro: R$ 3.600,50 → 3600.50
        """
        if not text:
            return None
        import re
        # Remove tudo exceto números, vírgula e ponto
        cleaned = re.sub(r'[^\d,.]', '', str(text))
        
        # Se não tem vírgula nem ponto, retorna direto
        if ',' not in cleaned and '.' not in cleaned:
            try:
                return float(cleaned)
            except:
                return None
        
        # Formato brasileiro: ponto para milhares, vírgula para decimais
        # Ex: "3.600,50" ou "3600,50" ou "3.600.50" (formato incorreto mas comum)
        if ',' in cleaned:
            # Tem vírgula - assume formato brasileiro (vírgula = decimais)
            # Remove pontos (milhares) e substitui vírgula por ponto
            cleaned = cleaned.replace('.', '').replace(',', '.')
        else:
            # Só tem ponto - pode ser formato americano ou brasileiro sem decimais
            # Se tem mais de um ponto, assume que são milhares e remove todos
            if cleaned.count('.') > 1:
                cleaned = cleaned.replace('.', '')
            # Se tem um ponto, precisa decidir: milhares (BR) ou decimais (US)
            elif '.' in cleaned:
                parts = cleaned.split('.')
                if len(parts) == 2:
                    # Se a parte depois do ponto tem exatamente 2 dígitos, pode ser decimais (US) ou milhares (BR)
                    # Heurística: se a parte antes do ponto tem 4+ dígitos, provavelmente são decimais
                    # Se tem 1-3 dígitos antes, provavelmente são milhares
                    if len(parts[1]) == 2 and len(parts[0]) >= 4:
                        # Provavelmente formato americano com decimais: "3600.50" → 3600.50
                        pass  # Mantém o ponto
                    elif len(parts[1]) <= 3:
                        # Provavelmente milhares sem decimais (formato brasileiro)
                        # Ex: "3.600" → 3600, "1.700" → 1700
                        cleaned = cleaned.replace('.', '')
                    else:
                        # Mais de 3 dígitos depois do ponto = formato inválido, assume milhares
                        cleaned = cleaned.replace('.', '')
        
        try:
            value = float(cleaned)
            
            # Heurística para corrigir preços com 3 casas decimais após vírgula (formato especial QuintoAndar)
            # Ex: "47.005,811" está sendo interpretado como 47005.811 quando deveria ser 4700.5811
            # Detecta se o texto original tinha formato X.XXX,XXX (com 3 dígitos após vírgula)
            original_text = str(text).strip()
            if ',' in original_text:
                # Conta dígitos após vírgula
                after_comma = original_text.split(',')[-1].strip()
                # Remove caracteres não numéricos
                digits_after_comma = ''.join(c for c in after_comma if c.isdigit())
                
                # Se tem exatamente 3 dígitos após vírgula e valor > 10000, pode estar errado
                # Ex: "47.005,811" -> 47005.811 -> deveria ser 4700.5811 (divide por 10)
                if len(digits_after_comma) == 3 and value > 10000 and value < 100000:
                    # Divide por 10 se o resultado fizer sentido (ex: < 50000)
                    corrected = value / 10.0
                    if corrected < 50000 and corrected > 100:
                        logger.warning(f"Preço com 3 decimais detectado: {value} (texto: '{text}'). Corrigindo para {corrected}.")
                        value = corrected
            
            # Heurística para corrigir preços em milhões que foram lidos como unidades
            # Se o valor é muito alto (ex: > 10 milhões), divide por 1000
            if value > 10000000:
                logger.warning(f"Preço muito alto detectado: {value}. Tentando dividir por 1000.")
                value /= 1000.0
            
            return value
        except:
            return None
    
    def extract_integer(self, text: str) -> Optional[int]:
        """Extrai número inteiro de uma string"""
        num = self.extract_number(text)
        return int(num) if num else None
    
    @abstractmethod
    def scrape(self, city: str, property_type: str = 'apartamento', **filters) -> List[Dict]:
        """
        Método principal de scraping - deve ser implementado por cada scraper
        
        Args:
            city: Cidade para buscar (formato: cidade-estado)
            property_type: Tipo de propriedade (apartamento, casa, etc.)
            **filters: Filtros adicionais (quartos, banheiros, preço, etc.)
        
        Returns:
            Lista de dicionários com dados dos imóveis
        """
        pass
    
    @abstractmethod
    def parse_property(self, element) -> Optional[Dict]:
        """
        Parseia um elemento HTML de um anúncio em um dicionário
        
        Args:
            element: Elemento BeautifulSoup do anúncio
        
        Returns:
            Dicionário com dados do imóvel ou None
        """
        pass
    
    def normalize_data(self, data: Dict) -> Dict:
        """
        Normaliza os dados do imóvel para o formato padrão
        
        Args:
            data: Dicionário com dados brutos do imóvel
        
        Returns:
            Dicionário normalizado
        """
        normalized = {
            'site_origin': self.site_name,
            'price': data.get('price'),
            'condominium': data.get('condominium'),
            'iptu': data.get('iptu'),
            'address': data.get('address', ''),
            'neighborhood': data.get('neighborhood'),
            'city': data.get('city', ''),
            'state': data.get('state', ''),
            'bedrooms': data.get('bedrooms'),
            'bathrooms': data.get('bathrooms'),
            'parking_spots': data.get('parking_spots'),
            'area': data.get('area'),
            'link': data.get('link', ''),
            'photos': data.get('photos', []),
            'description': data.get('description', '')
        }
        
        # Garante que o link é absoluto
        if normalized['link'] and not normalized['link'].startswith('http'):
            normalized['link'] = self.base_url + normalized['link']
        
        return normalized

