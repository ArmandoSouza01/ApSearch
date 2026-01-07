from scrapers.base_scraper import BaseScraper
from scrapers.utils import find_all_possible_listings
from typing import List, Dict, Optional
import logging
import re

logger = logging.getLogger(__name__)

class QuintoAndarScraper(BaseScraper):
    """Scraper para o site QuintoAndar"""
    
    def __init__(self):
        super().__init__('quintoandar')
        self.initialize_session()
    
    def scrape(self, city: str, property_type: str = 'apartamento', 
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """Faz scraping de imóveis do QuintoAndar"""
        properties = []
        
        try:
            # O QuintoAndar geralmente usa API ou estrutura diferente
            url = self._build_search_url(city, property_type, **filters)
            logger.info(f"Buscando imóveis em: {url}")
            
            soup = self.get_page(url, use_selenium=False)
            if not soup:
                return properties
            
            listings = self._find_listings(soup)
            
            # Se não encontrou, tenta método genérico
            if not listings:
                logger.warning("Tentando método genérico...")
                listings = find_all_possible_listings(soup)
            
            # Se ainda não encontrou, busca por links de imóveis
            if not listings:
                logger.warning("Buscando por links de imóveis...")
                links = soup.find_all('a', href=True)
                imovel_links = [l for l in links if '/alugar/imovel/' in l.get('href', '')]
                logger.info(f"Encontrados {len(imovel_links)} links de imóveis")
                
                # Tenta encontrar elementos pais dos links
                for link in imovel_links[:50]:  # Limita a 50
                    parent = link.find_parent(['article', 'div', 'section'])
                    if parent and parent not in listings:
                        listings.append(parent)
            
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
            logger.error(f"Erro no scraping do QuintoAndar: {e}")
        
        return properties
    
    def _build_search_url(self, city: str, property_type: str, **filters) -> str:
        """Constrói a URL de busca"""
        # QuintoAndar usa formato: /alugar/imovel/cidade-estado/tipo
        # Garante formato cidade-estado
        if not '-' in city or not city.split('-')[-1].isalpha() or len(city.split('-')[-1]) != 2:
            city = f"{city}-sp"  # Assume SP se não especificado
        
        base = f"{self.base_url}/alugar/imovel/{city}/{property_type}"
        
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
            '[data-testid="property-card"]',
            '[data-testid*="card"]',
            '.property-card',
            'article.property',
            '[class*="property-card"]',
            '[class*="PropertyCard"]',
            'a[href*="/alugar/imovel/"]',
            'article a[href*="/alugar/imovel/"]',
            'div a[href*="/alugar/imovel/"]'
        ]
        
        listings = []
        for selector in selectors:
            found = soup.select(selector)
            if found:
                logger.info(f"Encontrados {len(found)} elementos com seletor: {selector}")
                # Se for link, pega o elemento pai
                if selector.startswith('a['):
                    for link in found:
                        parent = link.find_parent(['article', 'div', 'section', 'li'])
                        if parent and parent not in listings:
                            listings.append(parent)
                else:
                    listings.extend(found)
                if listings:
                    break
        
        return listings
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia um anúncio"""
        try:
            data = {}
            
            # Link - busca em vários lugares
            link_elem = element.find('a', href=True)
            if not link_elem:
                # Tenta buscar qualquer link dentro do elemento
                link_elem = element.select_one('a[href*="/alugar/imovel/"]')
            
            if link_elem:
                href = link_elem.get('href', '')
                if href:
                    data['link'] = href if href.startswith('http') else self.base_url + href
            
            if not data.get('link'):
                # Tenta extrair do texto ou atributos
                text = element.get_text()
                if '/alugar/imovel/' in text:
                    match = re.search(r'/alugar/imovel/[^\s\)]+', text)
                    if match:
                        data['link'] = self.base_url + match.group()
            
            # Não retorna None se não tiver link - pode ter preço
            
            # Preço (QuintoAndar mostra aluguel + condomínio separados)
            price_elem = element.select_one('.price, [class*="price"], [data-price], [class*="Price"]')
            if price_elem:
                price_text = self.extract_text(price_elem)
                data['price'] = self.extract_number(price_text)
            
            # Tenta buscar por padrão R$ no texto (sempre tenta)
            if not data.get('price'):
                text = element.get_text()
                price_match = re.search(r'R\$\s*([\d.,]+)', text)
                if price_match:
                    data['price'] = self.extract_number(price_match.group(1))
            
            # Condomínio (geralmente separado no QuintoAndar)
            cond_elem = element.select_one('[class*="condominium"], [class*="condominio"], [class*="cond"]')
            if cond_elem:
                cond_text = self.extract_text(cond_elem)
                data['condominium'] = self.extract_number(cond_text)
            
            # IPTU
            iptu_elem = element.select_one('[class*="iptu"], [class*="IPTU"]')
            if iptu_elem:
                iptu_text = self.extract_text(iptu_elem)
                data['iptu'] = self.extract_number(iptu_text)
            
            # Busca por padrões de texto para valores adicionais
            element_text = element.get_text()
            
            # Água
            water_match = re.search(r'água[:\s]+R\$\s*([\d.,]+)', element_text, re.IGNORECASE)
            if water_match:
                data['water'] = self.extract_number(water_match.group(1))
            
            # Luz/Eletricidade
            electricity_match = re.search(r'(luz|eletricidade)[:\s]+R\$\s*([\d.,]+)', element_text, re.IGNORECASE)
            if electricity_match:
                data['electricity'] = self.extract_number(electricity_match.group(2))
            
            # Outras taxas
            fees_match = re.search(r'(taxa|outras)[:\s]+R\$\s*([\d.,]+)', element_text, re.IGNORECASE)
            if fees_match:
                data['other_fees'] = self.extract_number(fees_match.group(2))
            
            # Endereço
            addr_elem = element.select_one('.address, .location, [class*="address"]')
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
            
            # Se não tem preço, tenta buscar no texto
            if not data.get('price'):
                text = element.get_text()
                price_match = re.search(r'R\$\s*([\d.,]+)', text)
                if price_match:
                    data['price'] = self.extract_number(price_match.group(1))
            
            # Se ainda não tem preço, busca em todo o texto do elemento
            if not data.get('price'):
                element_text = element.get_text()
                # Tenta múltiplos padrões de preço
                price_patterns = [
                    r'R\$\s*([\d.,]+)',
                    r'(\d+[.,]\d+)\s*reais',
                    r'aluguel[:\s]+R\$\s*([\d.,]+)',
                    r'valor[:\s]+R\$\s*([\d.,]+)'
                ]
                for pattern in price_patterns:
                    price_match = re.search(pattern, element_text, re.IGNORECASE)
                    if price_match:
                        extracted = self.extract_number(price_match.group(1))
                        if extracted and extracted > 0:
                            data['price'] = extracted
                            break
            
            # Valida preço extraído - se for muito grande (provavelmente erro), tenta dividir por 1000
            if data.get('price') and data['price'] > 1000000:
                logger.warning(f"Preço muito alto detectado: {data['price']}, tentando corrigir...")
                # Pode ser que o valor esteja sendo multiplicado incorretamente
                # Tenta dividir por 1000 se for muito grande
                if data['price'] > 10000000:
                    data['price'] = data['price'] / 1000
                    logger.info(f"Preço corrigido para: {data['price']}")
            
            # Aceita se tiver preço OU link (mais flexível)
            if data.get('price') or data.get('link'):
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
                if any(skip in src.lower() for skip in ['placeholder', 'icon', 'logo', 'avatar', 'default']):
                    continue
                    
                if src not in photos:
                    photos.append(src)
        return photos[:10]

