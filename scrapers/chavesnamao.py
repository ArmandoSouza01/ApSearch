from scrapers.base_scraper import BaseScraper
from typing import List, Dict, Optional
import logging
import re

logger = logging.getLogger(__name__)

class ChavesNaMaoScraper(BaseScraper):
    """Scraper para o site Chaves na Mão"""
    
    def __init__(self):
        super().__init__('chavesnamao')
        self.initialize_session()
    
    def scrape(self, city: str, property_type: str = 'apartamento', 
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """Faz scraping de imóveis do Chaves na Mão"""
        properties = []
        
        try:
            url = self._build_search_url(city, property_type, transaction_type, **filters)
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
            logger.error(f"Erro no scraping do Chaves na Mão: {e}")
        
        return properties
    
    def _build_search_url(self, city: str, property_type: str, 
                         transaction_type: str, **filters) -> str:
        """Constrói a URL de busca"""
        # Chaves na Mão usa formato: /{property_type}s-para-{transaction_type}/{estado}-{cidade}/{quartos}-quarto/?filtro=...
        # Exemplo: https://www.chavesnamao.com.br/apartamentos-para-alugar/sp-santos/1-quarto/?filtro=tim:[4+16],ban:1,pmax:4500,amax:1000
        
        # Normaliza cidade
        city_parts = city.lower().replace(' ', '-').split('-')
        if len(city_parts) >= 2:
            cidade_nome = city_parts[0]
            estado = city_parts[-1] if len(city_parts[-1]) == 2 else 'sp'
        else:
            cidade_nome = city.lower().replace(' ', '-')
            estado = 'sp'
        
        # Mapeia tipos
        tipo_map = {
            'apartamento': 'apartamentos',
            'casa': 'casas',
            'kitnet': 'kitnets',
            'studio': 'studios'
        }
        tipo_plural = tipo_map.get(property_type.lower(), 'apartamentos')
        
        # Mapeia transação
        trans_map = {
            'aluguel': 'alugar',
            'venda': 'vender'
        }
        trans = trans_map.get(transaction_type.lower(), 'alugar')
        
        # Constrói base URL
        base = f"{self.base_url}/{tipo_plural}-para-{trans}/{estado}-{cidade_nome}"
        
        # Adiciona quartos se especificado
        quartos = filters.get('quartos') or filters.get('quartosMinimo')
        if quartos:
            base += f"/{quartos}-quarto"
        
        # Constrói filtros
        filtro_parts = []
        
        # Tipo de imóvel (tim)
        tipo_ids = {
            'apartamento': 4,
            'casa': 16,
            'kitnet': 4,
            'studio': 4
        }
        tipo_id = tipo_ids.get(property_type.lower(), 4)
        filtro_parts.append(f"tim:[{tipo_id}+16]")
        
        # Banheiros
        banheiros = filters.get('banheiros') or filters.get('banheirosMinimo')
        if banheiros:
            filtro_parts.append(f"ban:{banheiros}")
        
        # Preço máximo
        preco_max = filters.get('precoTotalMaximo') or filters.get('precoMaximo')
        if preco_max:
            filtro_parts.append(f"pmax:{preco_max}")
        
        # Área máxima
        area_max = filters.get('areaMaxima')
        if area_max:
            filtro_parts.append(f"amax:{area_max}")
        
        if filtro_parts:
            base += f"/?filtro={','.join(filtro_parts)}"
        
        return base
    
    def _find_listings(self, soup) -> List:
        """Encontra anúncios na página"""
        selectors = [
            '.property-card',
            '.anuncio-item',
            '[class*="property"]',
            '[class*="anuncio"]',
            'article.property',
            'div[data-anuncio-id]',
            '.listing-item'
        ]
        
        for selector in selectors:
            listings = soup.select(selector)
            if listings:
                logger.info(f"Encontrados anúncios usando seletor: {selector}")
                break
        
        return listings if listings else []
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia um anúncio do Chaves na Mão"""
        try:
            data = {}
            
            # Link - busca em vários lugares
            link_elem = element.find('a', href=True)
            if link_elem:
                href = link_elem.get('href', '')
                if href:
                    # Garante URL completa
                    if href.startswith('http'):
                        data['link'] = href
                    elif href.startswith('/'):
                        data['link'] = self.base_url + href
                    elif '/imovel/' in href or '/apartamento/' in href or '/kitnet/' in href:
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
            
            # Tenta extrair do texto se contém padrão de link
            if not data.get('link'):
                text = element.get_text()
                link_patterns = [
                    r'chavesnamao\.com\.br/imovel/[^\s\)]+',
                    r'/imovel/[^\s\)]+',
                    r'/apartamento/[^\s\)]+',
                    r'/kitnet/[^\s\)]+'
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
            
            # Aceita se tiver preço OU link
            if not data.get('link') and not data.get('price'):
                # Tenta buscar preço no texto
                element_text = element.get_text()
                price_match = re.search(r'R\$\s*([\d.,]+)', element_text)
                if price_match:
                    data['price'] = self.extract_number(price_match.group(1))
            
            if not data.get('link') and not data.get('price'):
                return None
            
            # Preço
            price_selectors = [
                '.price',
                '[class*="price"]',
                '[class*="valor"]',
                '[class*="preco"]',
                '[data-price]'
            ]
            
            for selector in price_selectors:
                price_elem = element.select_one(selector)
                if price_elem:
                    price_text = self.extract_text(price_elem)
                    data['price'] = self.extract_number(price_text)
                    break
            
            # Se não encontrou preço, tenta buscar em atributos
            if not data.get('price'):
                price_attr = element.get('data-price') or element.get('data-rent')
                if price_attr:
                    data['price'] = self.extract_number(price_attr)
            
            # Endereço
            address_selectors = [
                '.address',
                '[class*="address"]',
                '[class*="endereco"]',
                '[class*="localizacao"]',
                '.location'
            ]
            
            for selector in address_selectors:
                addr_elem = element.select_one(selector)
                if addr_elem:
                    address_text = self.extract_text(addr_elem)
                    data['address'] = address_text
                    self._parse_address(address_text, data)
                    break
            
            # Características
            features = self._extract_features(element)
            data.update(features)
            
            # Condomínio e IPTU
            condominium = self._extract_condominium(element)
            if condominium:
                data['condominium'] = condominium
            
            iptu = self._extract_iptu(element)
            if iptu:
                data['iptu'] = iptu
            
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
            
            # Fotos
            photos = self._extract_photos(element)
            if photos:
                data['photos'] = photos
            
            # Descrição
            desc_elem = element.select_one('.description, [class*="description"], [class*="descricao"]')
            if desc_elem:
                data['description'] = self.extract_text(desc_elem)
            
            # Aceita se tiver preço OU link
            if data.get('price') or data.get('link'):
                return data
            
            return None
            
        except Exception as e:
            logger.error(f"Erro ao parsear anúncio: {e}")
            return None
    
    def _parse_address(self, address_text: str, data: Dict):
        """Extrai informações do endereço"""
        if not address_text:
            return
        
        parts = address_text.split(',')
        if len(parts) >= 2:
            data['neighborhood'] = parts[0].strip()
            city_state = parts[-1].strip()
            
            city_state_parts = city_state.split('-')
            if len(city_state_parts) >= 2:
                data['city'] = city_state_parts[0].strip()
                data['state'] = city_state_parts[-1].strip().upper()
            else:
                data['city'] = city_state
        else:
            data['address'] = address_text
    
    def _extract_features(self, element) -> Dict:
        """Extrai características do imóvel"""
        features = {}
        text = element.get_text()
        
        # Quartos
        quartos_match = re.search(r'(\d+)\s*(?:quarto|dormitório|dorm)', text, re.IGNORECASE)
        if quartos_match:
            features['bedrooms'] = int(quartos_match.group(1))
        
        # Banheiros
        banheiros_match = re.search(r'(\d+)\s*(?:banheiro|wc|lavabo)', text, re.IGNORECASE)
        if banheiros_match:
            features['bathrooms'] = int(banheiros_match.group(1))
        
        # Vagas
        vagas_match = re.search(r'(\d+)\s*(?:vaga|garagem|estacionamento)', text, re.IGNORECASE)
        if vagas_match:
            features['parking_spots'] = int(vagas_match.group(1))
        
        # Área
        area_match = re.search(r'(\d+(?:[.,]\d+)?)\s*m[²2]', text, re.IGNORECASE)
        if area_match:
            features['area'] = self.extract_number(area_match.group(1))
        
        return features
    
    def _extract_condominium(self, element) -> Optional[float]:
        """Extrai valor do condomínio"""
        text = element.get_text()
        cond_match = re.search(r'cond[oô]m[íi]nio[:\s]*R?\$?\s*(\d+(?:[.,]\d+)?)', text, re.IGNORECASE)
        if cond_match:
            return self.extract_number(cond_match.group(1))
        return None
    
    def _extract_iptu(self, element) -> Optional[float]:
        """Extrai valor do IPTU"""
        text = element.get_text()
        iptu_match = re.search(r'IPTU[:\s]*R?\$?\s*(\d+(?:[.,]\d+)?)', text, re.IGNORECASE)
        if iptu_match:
            return self.extract_number(iptu_match.group(1))
        return None
    
    def _extract_photos(self, element) -> List[str]:
        """Extrai URLs das fotos"""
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
        
        return photos[:10]  # Limita a 10 fotos

