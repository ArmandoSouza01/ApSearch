from scrapers.base_scraper import BaseScraper
from scrapers.utils import find_all_possible_listings, save_html_for_debug
from typing import List, Dict, Optional
import logging
import re

logger = logging.getLogger(__name__)

class ImovelWebScraper(BaseScraper):
    """Scraper para o site ImovelWeb"""
    
    def __init__(self):
        super().__init__('imovelweb')
        self.initialize_session()
    
    def scrape(self, city: str, property_type: str = 'apartamento', 
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """Faz scraping de imóveis do ImovelWeb"""
        properties = []
        
        try:
            url = self._build_search_url(city, property_type, transaction_type, **filters)
            logger.info(f"Buscando imóveis em: {url}")
            
            soup = self.get_page(url, use_selenium=True)
            if not soup:
                return properties
            
            listings = self._find_listings(soup)
            
            # Se não encontrou, tenta método genérico
            if not listings:
                logger.warning("Tentando método genérico...")
                listings = find_all_possible_listings(soup)
                if not listings:
                    save_html_for_debug(str(soup), f"imovelweb_{city}")
            
            logger.info(f"Encontrados {len(listings)} anúncios")
            
            for listing in listings:
                try:
                    property_data = self.parse_property(listing)
                    if property_data:
                        normalized = self.normalize_data(property_data)
                        properties.append(normalized)
                except Exception as e:
                    logger.error(f"Erro ao processar anúncio: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Erro no scraping do ImovelWeb: {e}")
        
        return properties
    
    def _build_search_url(self, city: str, property_type: str, 
                         transaction_type: str, **filters) -> str:
        """Constrói a URL de busca"""
        # ImovelWeb usa formato: /aluguel/apartamento-cidade-estado.html
        if not '-' in city or not city.split('-')[-1].isalpha() or len(city.split('-')[-1]) != 2:
            city = f"{city}-sp"
        
        base = f"{self.base_url}/{transaction_type}/{property_type}-{city}.html"
        
        params = []
        if filters.get('quartos'):
            params.append(f"quartos={filters['quartos']}")
        if filters.get('precoTotalMinimo'):
            params.append(f"precoMinimo={filters['precoTotalMinimo']}")
        if filters.get('precoTotalMaximo'):
            params.append(f"precoMaximo={filters['precoTotalMaximo']}")
        
        if params:
            base += "?" + "&".join(params)
        
        return base
    
    def _find_listings(self, soup) -> List:
        """Encontra anúncios"""
        selectors = [
            '.posting-card',
            '[data-posting-id]',
            '.property-item',
            'article.posting',
            '[class*="posting"]',
            '[class*="property"]',
            '.card-posting'
        ]
        
        for selector in selectors:
            listings = soup.select(selector)
            if listings:
                logger.info(f"Encontrados {len(listings)} anúncios com seletor: {selector}")
                break
        
        return listings if listings else []
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia um anúncio"""
        try:
            data = {}
            element_text = element.get_text()
            
            # Link - busca em vários lugares
            link_elem = element.find('a', href=True)
            if not link_elem:
                # Tenta buscar qualquer link dentro do elemento
                link_elem = element.select_one('a[href*="imovel"], a[href*="apartamento"], a[href*="anuncio"]')
            
            if link_elem:
                href = link_elem.get('href', '')
                if href:
                    data['link'] = href if href.startswith('http') else self.base_url + href
            
            # Se não encontrou link, tenta extrair do texto
            if not data.get('link'):
                import re
                link_match = re.search(r'(https?://[^\s\)]+|/[^\s\)]+)', element_text)
                if link_match and ('imovel' in link_match.group() or 'apartamento' in link_match.group()):
                    data['link'] = link_match.group() if link_match.group().startswith('http') else self.base_url + link_match.group()
            
            # Preço - múltiplas estratégias
            price_elem = element.select_one('.price, [class*="price"], [data-price], [class*="Price"], [class*="valor"], [class*="preco"]')
            if price_elem:
                price_text = self.extract_text(price_elem)
                data['price'] = self.extract_number(price_text)
            
            # Se não encontrou preço, busca por padrão R$ no texto
            if not data.get('price'):
                import re
                price_match = re.search(r'R\$\s*([\d.,]+)', element_text)
                if price_match:
                    data['price'] = self.extract_number(price_match.group(1))
            
            # Se não tem preço, tenta buscar mais agressivamente
            if not data.get('price'):
                # Busca por vários padrões de preço
                import re
                patterns = [
                    r'R\$\s*([\d.,]+)',
                    r'(\d+\.?\d*)\s*reais?',
                    r'valor[:\s]*R?\$?\s*([\d.,]+)',
                    r'aluguel[:\s]*R?\$?\s*([\d.,]+)',
                ]
                for pattern in patterns:
                    match = re.search(pattern, element_text, re.IGNORECASE)
                    if match:
                        price_str = match.group(1) if match.groups() else match.group(0)
                        price_num = self.extract_number(price_str)
                        if price_num and price_num > 100:  # Preço mínimo razoável
                            data['price'] = price_num
                            break
            
            # Não aceita sem preço - é obrigatório
            if not data.get('price'):
                return None
            
            # Endereço
            addr_elem = element.select_one('.location, .address')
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
            
            # Aceita se tiver preço OU link OU características
            if data.get('price') or data.get('link'):
                return data
            
            # Se não tem preço nem link, mas tem características, aceita mesmo assim
            if data.get('bedrooms') or data.get('bathrooms') or data.get('area'):
                return data
            
            return None
            
        except Exception as e:
            logger.error(f"Erro ao parsear anúncio: {e}")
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
            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src') or img.get('data-original')
            if src:
                # Se não começa com http, tenta adicionar o domínio
                if not src.startswith('http'):
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        src = self.base_url + src
                    else:
                        src = self.base_url + '/' + src
                
                # Filtra imagens de placeholder/ícones
                if any(skip in src.lower() for skip in ['placeholder', 'icon', 'logo', 'avatar', 'default', 'loading']):
                    continue
                    
                if src not in photos:
                    photos.append(src)
        return photos[:10]

