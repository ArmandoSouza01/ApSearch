"""
Scraper específico para Zap Imóveis usando Selenium com estratégias avançadas
"""
from scrapers.base_scraper import BaseScraper
from typing import List, Dict, Optional
import logging
import re
import json
import time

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

logger = logging.getLogger(__name__)

class ZapImoveisSeleniumScraper(BaseScraper):
    """Scraper avançado para Zap Imóveis usando Selenium"""
    
    def __init__(self):
        super().__init__('zapimoveis')
    
    def scrape(self, city: str, property_type: str = 'apartamento', 
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """Faz scraping usando Selenium com estratégias avançadas"""
        properties = []
        
        if not SELENIUM_AVAILABLE:
            logger.error("Selenium não disponível")
            return properties
        
        driver = None
        try:
            url = self._build_search_url(city, property_type, transaction_type, **filters)
            logger.info(f"Buscando imóveis em: {url}")
            
            # Configura Chrome
            chrome_options = Options()
            chrome_options.add_argument('--headless=new')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            driver = webdriver.Chrome(options=chrome_options)
            
            # Esconde webdriver
            driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
            })
            
            # Acessa URL
            driver.get(url)
            time.sleep(10)  # Aguarda carregamento
            
            # Tenta múltiplas estratégias para encontrar anúncios
            listings = []
            
            # Estratégia 1: Buscar por seletores CSS
            selectors = [
                'article[data-id]',
                '[data-testid*="result"]',
                '[data-testid*="card"]',
                '.result-card',
                '.card-listing',
                '[class*="result-card"]',
                '[class*="listing-card"]'
            ]
            
            for selector in selectors:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        logger.info(f"Encontrados {len(elements)} elementos com: {selector}")
                        listings = elements
                        break
                except:
                    continue
            
            # Estratégia 2: Buscar em scripts JSON
            if not listings:
                logger.info("Tentando extrair dados de scripts JSON...")
                scripts = driver.find_elements(By.TAG_NAME, 'script')
                for script in scripts:
                    try:
                        script_text = script.get_attribute('innerHTML')
                        if script_text and ('imovel' in script_text.lower() or 'property' in script_text.lower()):
                            # Tenta extrair JSON
                            json_match = re.search(r'\{.*"properties".*\}', script_text, re.DOTALL)
                            if json_match:
                                data = json.loads(json_match.group())
                                logger.info("Dados JSON encontrados em script")
                                # Processa dados JSON
                    except:
                        continue
            
            # Estratégia 3: Buscar por texto "R$" e elementos próximos
            if not listings:
                logger.info("Tentando buscar por padrões de preço...")
                try:
                    # Busca elementos que contêm "R$"
                    price_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'R$')]")
                    if price_elements:
                        logger.info(f"Encontrados {len(price_elements)} elementos com preço")
                        # Tenta encontrar elementos pais que podem ser cards
                        for price_elem in price_elements[:20]:  # Limita a 20
                            try:
                                parent = price_elem.find_element(By.XPATH, "./ancestor::article | ./ancestor::div[contains(@class, 'card')] | ./ancestor::div[contains(@class, 'result')]")
                                if parent and parent not in listings:
                                    listings.append(parent)
                            except:
                                continue
                except:
                    pass
            
            logger.info(f"Total de anúncios encontrados: {len(listings)}")
            
            # Processa cada anúncio
            for listing in listings:
                try:
                    # Obtém HTML do elemento
                    html = listing.get_attribute('outerHTML')
                    from bs4 import BeautifulSoup
                    soup_elem = BeautifulSoup(html, 'lxml')
                    
                    property_data = self.parse_property(soup_elem)
                    if property_data:
                        normalized = self.normalize_data(property_data)
                        properties.append(normalized)
                except Exception as e:
                    logger.error(f"Erro ao processar anúncio: {e}")
                    continue
            
            driver.quit()
            
        except Exception as e:
            logger.error(f"Erro no scraping: {e}")
            if driver:
                try:
                    driver.quit()
                except:
                    pass
        
        return properties
    
    def _build_search_url(self, city: str, property_type: str, 
                         transaction_type: str, **filters) -> str:
        """Constrói URL de busca"""
        city = city.lower().strip().replace(' ', '-')
        parts = city.split('-')
        if len(parts) < 2 or len(parts[-1]) != 2:
            city = f"{city}-sp"
        
        base = f"{self.base_url}/{transaction_type}/{property_type}/{city}/"
        
        params = []
        if filters.get('quartos'):
            params.append(f"quartos={filters['quartos']}")
        if filters.get('banheiros'):
            params.append(f"banheiros={filters['banheiros']}")
        if filters.get('precoTotalMaximo'):
            params.append(f"precoMaximo={filters['precoTotalMaximo']}")
        if filters.get('areaMaxima'):
            params.append(f"areaMaxima={filters['areaMaxima']}")
        
        if params:
            base += "?" + "&".join(params)
        
        return base
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia elemento de anúncio"""
        try:
            data = {}
            
            # Link
            link_elem = element.find('a', href=True)
            if link_elem:
                href = link_elem.get('href', '')
                data['link'] = href if href.startswith('http') else self.base_url + href
            
            if not data.get('link'):
                # Tenta buscar em atributos
                data_link = element.get('data-link') or element.get('data-url')
                if data_link:
                    data['link'] = data_link if data_link.startswith('http') else self.base_url + data_link
            
            if not data.get('link'):
                return None
            
            # Preço
            text = element.get_text()
            price_match = re.search(r'R\$\s*([\d.,]+)', text)
            if price_match:
                data['price'] = self.extract_number(price_match.group(1))
            
            # Endereço
            addr_elem = element.select_one('.address, [class*="address"], [class*="location"]')
            if addr_elem:
                address_text = self.extract_text(addr_elem)
                data['address'] = address_text
                self._parse_address(address_text, data)
            
            # Características
            features = self._extract_features(element)
            data.update(features)
            
            # Fotos
            photos = self._extract_photos(element)
            if photos:
                data['photos'] = photos
            
            return data if data.get('price') else None
            
        except Exception as e:
            logger.error(f"Erro ao parsear: {e}")
            return None
    
    def _parse_address(self, address_text: str, data: Dict):
        """Extrai informações do endereço"""
        parts = address_text.split(',')
        if len(parts) >= 2:
            data['neighborhood'] = parts[0].strip()
            city_state = parts[-1].strip()
            city_state_parts = city_state.split('-')
            if len(city_state_parts) >= 2:
                data['city'] = city_state_parts[0].strip()
                data['state'] = city_state_parts[-1].strip().upper()
    
    def _extract_features(self, element) -> Dict:
        """Extrai características"""
        features = {}
        text = element.get_text()
        
        quartos_match = re.search(r'(\d+)\s*(?:quarto|dorm)', text, re.IGNORECASE)
        if quartos_match:
            features['bedrooms'] = int(quartos_match.group(1))
        
        banheiros_match = re.search(r'(\d+)\s*(?:banheiro|wc)', text, re.IGNORECASE)
        if banheiros_match:
            features['bathrooms'] = int(banheiros_match.group(1))
        
        area_match = re.search(r'(\d+(?:[.,]\d+)?)\s*m[²2]', text, re.IGNORECASE)
        if area_match:
            features['area'] = self.extract_number(area_match.group(1))
        
        return features
    
    def _extract_photos(self, element) -> List[str]:
        """Extrai fotos"""
        photos = []
        img_tags = element.find_all('img')
        for img in img_tags:
            src = img.get('src') or img.get('data-src')
            if src and 'http' in src:
                photos.append(src)
        return photos[:10]

