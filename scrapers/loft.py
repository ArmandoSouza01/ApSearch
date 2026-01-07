from scrapers.base_scraper import BaseScraper
from typing import List, Dict, Optional
import logging
import re

logger = logging.getLogger(__name__)

class LoftScraper(BaseScraper):
    """Scraper para o site Loft"""
    
    def __init__(self):
        super().__init__('loft')
        self.initialize_session()
    
    def scrape(self, city: str, property_type: str = 'apartamento', 
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """Faz scraping de imóveis do Loft"""
        properties = []
        
        try:
            url = self._build_search_url(city, property_type, **filters)
            logger.info(f"Buscando imóveis em: {url}")
            
            soup = self.get_page(url, use_selenium=False)
            # Se falhou, tenta com Selenium
            if not soup or (hasattr(soup, 'find') and not soup.find('body')):
                logger.warning("Tentando com Selenium...")
                soup = self.get_page(url, use_selenium=True)
            
            if not soup:
                return properties
            
            listings = self._find_listings(soup)
            
            # Se não encontrou, tenta método genérico
            if not listings:
                from scrapers.utils import find_all_possible_listings
                listings = find_all_possible_listings(soup)
            
            # Se ainda não encontrou, busca por links (mas filtra melhor)
            if not listings:
                logger.warning("Buscando por links...")
                links = soup.find_all('a', href=True)
                # Filtra apenas links que parecem ser anúncios específicos (não menus/navegação)
                imovel_links = [
                    l for l in links 
                    if any(p in l.get('href', '').lower() for p in ['/imovel/', '/apartamento/', '/casa/', '/aluguel/'])
                    and '/venda/' not in l.get('href', '').lower()  # Exclui links de venda
                    and len(l.get('href', '')) > 20  # Links de anúncios são mais longos
                    and any(char.isdigit() for char in l.get('href', ''))  # Geralmente têm números
                ]
                if imovel_links:
                    logger.info(f"Encontrados {len(imovel_links)} links de imóveis (filtrados)")
                    for link in imovel_links[:50]:
                        parent = link.find_parent(['article', 'div', 'section', 'li'])
                        if parent and parent not in listings:
                            # Verifica se o parent tem conteúdo relevante
                            parent_text = parent.get_text()
                            if any(word in parent_text.lower() for word in ['r$', 'quarto', 'banheiro', 'm²', 'aluguel']):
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
            logger.error(f"Erro no scraping do Loft: {e}")
        
        return properties
    
    def _build_search_url(self, city: str, property_type: str, **filters) -> str:
        """Constrói a URL de busca"""
        # Loft usa formato: /{transaction_type}/imoveis/{estado}/{cidade}/?q={cidade}&precoMax=...&quartos=...&banheiros=...
        # Exemplo: https://loft.com.br/aluguel/imoveis/sp/santos/?q=Santos&precoMax=4500&quartos=1&banheiros=1
        
        # Normaliza cidade
        city_parts = city.lower().replace(' ', '-').split('-')
        if len(city_parts) >= 2:
            cidade_nome = city_parts[0]
            estado = city_parts[-1] if len(city_parts[-1]) == 2 else 'sp'
        else:
            cidade_nome = city.lower().replace(' ', '-')
            estado = 'sp'
        
        # Constrói base URL
        base = f"{self.base_url}/aluguel/imoveis/{estado}/{cidade_nome}/"
        
        # Parâmetros
        params = []
        params.append(f"q={cidade_nome.capitalize()}")
        
        # Preço máximo
        preco_max = filters.get('precoTotalMaximo') or filters.get('precoMaximo')
        if preco_max:
            params.append(f"precoMax={preco_max}")
        
        # Quartos
        quartos = filters.get('quartos') or filters.get('quartosMinimo')
        if quartos:
            params.append(f"quartos={quartos}")
        
        # Banheiros
        banheiros = filters.get('banheiros') or filters.get('banheirosMinimo')
        if banheiros:
            params.append(f"banheiros={banheiros}")
        
        base += "?" + "&".join(params)
        
        return base
    
    def _find_listings(self, soup) -> List:
        """Encontra anúncios"""
        selectors = [
            '.property-card',
            '[data-property-id]',
            'article.property',
            '[class*="property-item"]'
        ]
        
        for selector in selectors:
            listings = soup.select(selector)
            if listings:
                break
        
        return listings if listings else []
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia um anúncio"""
        try:
            data = {}
            element_text = element.get_text()
            
            # Link - busca em vários lugares
            link_elem = element.find('a', href=True)
            if link_elem:
                href = link_elem.get('href', '')
                if href:
                    if href.startswith('http'):
                        data['link'] = href
                    elif href.startswith('/'):
                        data['link'] = self.base_url + href
                    elif '/imovel/' in href or '/apartamento/' in href:
                        data['link'] = self.base_url + '/' + href.lstrip('/')
                    else:
                        data['link'] = self.base_url + '/' + href
            
            # Tenta buscar em atributos data
            if not data.get('link'):
                data_link = element.get('data-link') or element.get('data-url') or element.get('data-href')
                if data_link:
                    if data_link.startswith('http'):
                        data['link'] = data_link
                    else:
                        data['link'] = self.base_url + '/' + data_link.lstrip('/')
            
            # Tenta extrair do texto
            if not data.get('link'):
                text = element.get_text()
                link_patterns = [
                    r'loft\.com\.br/imovel/[^\s\)]+',
                    r'/imovel/[^\s\)]+',
                    r'/apartamento/[^\s\)]+'
                ]
                for pattern in link_patterns:
                    match = re.search(pattern, text)
                    if match:
                        link_part = match.group(0)
                        if link_part.startswith('http'):
                            data['link'] = link_part
                        else:
                            data['link'] = self.base_url + link_part
                        break
            
            # Preço - múltiplas estratégias
            price_elem = element.select_one('.price, [class*="price"], [data-price], [class*="Price"]')
            if price_elem:
                price_text = self.extract_text(price_elem)
                data['price'] = self.extract_number(price_text)
            
            # Se não encontrou preço, busca por padrão R$ no texto
            if not data.get('price'):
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
            addr_elem = element.select_one('.address, .location')
            if addr_elem:
                address_text = self.extract_text(addr_elem)
                data['address'] = address_text
                self._parse_address(address_text, data)
            
            # Características
            features = self._extract_features(element)
            data.update(features)
            
            # Busca por padrões de texto para valores adicionais
            element_text = element.get_text()
            import re
            
            # Condomínio
            cond_match = re.search(r'condom[íi]nio[:\s]+R\$\s*([\d.,]+)', element_text, re.IGNORECASE)
            if cond_match:
                data['condominium'] = self.extract_number(cond_match.group(1))
            
            # IPTU
            iptu_match = re.search(r'iptu[:\s]+R\$\s*([\d.,]+)', element_text, re.IGNORECASE)
            if iptu_match:
                data['iptu'] = self.extract_number(iptu_match.group(1))
            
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

