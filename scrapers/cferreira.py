from scrapers.base_scraper import BaseScraper
from scrapers.utils import find_all_possible_listings, save_html_for_debug
from typing import List, Dict, Optional
import logging
import re

logger = logging.getLogger(__name__)

class CFerreiraScraper(BaseScraper):
    """Scraper para o site C Ferreira Imóveis"""
    
    def __init__(self):
        super().__init__('cferreira')
        self.initialize_session()
    
    def scrape(self, city: str, property_type: str = 'apartamento', 
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """Faz scraping de imóveis do C Ferreira Imóveis"""
        properties = []
        
        try:
            url = self._build_search_url(city, property_type, transaction_type, **filters)
            logger.info(f"Buscando imóveis em: {url}")
            
            soup = self.get_page(url, use_selenium=True)
            if not soup:
                return properties
            
            listings = self._find_listings(soup)
            
            if not listings:
                logger.warning("Tentando método genérico...")
                listings = find_all_possible_listings(soup)
                if not listings:
                    save_html_for_debug(str(soup), f"cferreira_{city}")
            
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
            logger.error(f"Erro no scraping do C Ferreira Imóveis: {e}")
        
        return properties
    
    def _build_search_url(self, city: str, property_type: str, 
                         transaction_type: str, **filters) -> str:
        """Constrói a URL de busca com os filtros"""
        # C Ferreira usa formato: /busca/alugar/{cidade}-{estado}
        # Exemplo: https://cferreiraimoveis.com.br/busca/alugar/santos-sp?filters=...
        
        city_parts = city.lower().replace(' ', '-').split('-')
        if len(city_parts) >= 2:
            cidade_nome = city_parts[0]
            estado_sigla = city_parts[-1]
        else:
            cidade_nome = city.lower().replace(' ', '-')
            estado_sigla = 'sp'
        
        base = f"{self.base_url}/busca/alugar/{cidade_nome}-{estado_sigla}"
        
        # Filtros básicos (o site pode usar JSON codificado)
        params = []
        
        quartos = filters.get('quartos') or filters.get('quartosMinimo')
        if quartos:
            params.append(f"quartos={quartos}")
        
        preco_max = filters.get('precoTotalMaximo') or filters.get('precoMaximo')
        if preco_max:
            params.append(f"precoMaximo={preco_max}")
        
        if params:
            base += "?" + "&".join(params)
        
        return base
    
    def _find_listings(self, soup) -> List:
        """Encontra anúncios na página"""
        selectors = [
            '[class*="property"]',
            '[class*="imovel"]',
            '[class*="listing"]',
            '[class*="card"]',
            '[data-id]',
            'article',
            '.property-item'
        ]
        
        listings = []
        seen_links = set()
        
        for selector in selectors:
            found = soup.select(selector)
            if found:
                for elem in found:
                    link_elem = elem.find('a', href=True)
                    if link_elem:
                        href = link_elem.get('href', '')
                        if href and ('/detalhes/imovel/' in href or '/imovel/' in href):
                            if href not in seen_links:
                                seen_links.add(href)
                                listings.append(elem)
                    elif elem.select_one('[class*="price"], [class*="valor"], [class*="aluguel"]'):
                        elem_text = elem.get_text()[:100]
                        if elem_text not in seen_links:
                            seen_links.add(elem_text)
                            listings.append(elem)
                
                if listings:
                    logger.info(f"Encontrados {len(listings)} anúncios únicos com seletor: {selector}")
                    break
        
        return listings
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia um anúncio do C Ferreira Imóveis"""
        try:
            data = {}
            element_text = element.get_text()
            
            # Link
            link_elem = element.find('a', href=True)
            if link_elem:
                href = link_elem.get('href', '')
                if href and ('/detalhes/imovel/' in href or '/imovel/' in href):
                    data['link'] = href if href.startswith('http') else self.base_url + href
            
            # Preço
            price_match = re.search(r'R\$\s*([\d.,]+)', element_text)
            if price_match:
                data['price'] = self.extract_number(price_match.group(1))
            
            # Endereço e Bairro - tenta extrair do link
            if data.get('link'):
                # Exemplo: /detalhes/imovel/Apartamento/Santos/Gonzaga/codigo/AP15411
                link_parts = data['link'].split('/')
                if len(link_parts) >= 5:
                    # Formato: /detalhes/imovel/Tipo/Cidade/Bairro/codigo/COD
                    if 'detalhes' in link_parts:
                        idx = link_parts.index('detalhes')
                        if idx + 4 < len(link_parts):
                            data['city'] = link_parts[idx + 3].title()
                            data['neighborhood'] = link_parts[idx + 4].title()
                            data['state'] = 'SP'
                            data['address'] = f"{link_parts[idx + 4].title()}, {link_parts[idx + 3].title()}"
            
            # Características
            features = self._extract_features(element)
            data.update(features)
            
            # Condomínio, IPTU
            cond_match = re.search(r'condom[íi]nio[:\s]*R?\$?\s*([\d.,]+)', element_text, re.IGNORECASE)
            if cond_match:
                data['condominium'] = self.extract_number(cond_match.group(1))
            
            iptu_match = re.search(r'iptu[:\s]*R?\$?\s*([\d.,]+)', element_text, re.IGNORECASE)
            if iptu_match:
                data['iptu'] = self.extract_number(iptu_match.group(1))
            
            # Fotos
            photos = self._extract_photos(element)
            if photos:
                data['photos'] = photos
            
            # Descrição
            desc_elem = element.select_one('[class*="desc"], [class*="description"]')
            if desc_elem:
                data['description'] = self.extract_text(desc_elem)
            
            if not data.get('link') and not data.get('price'):
                return None
            
            return data
            
        except Exception as e:
            logger.error(f"Erro ao parsear anúncio: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def _extract_features(self, element) -> Dict:
        """Extrai características do imóvel"""
        features = {}
        text = element.get_text()
        
        quartos_match = re.search(r'(\d+)\s*(?:quarto|dormit[oó]rio|dorm)', text, re.IGNORECASE)
        if quartos_match:
            features['bedrooms'] = int(quartos_match.group(1))
        
        banheiros_match = re.search(r'(\d+)\s*(?:banheiro|wc|lavabo)', text, re.IGNORECASE)
        if banheiros_match:
            features['bathrooms'] = int(banheiros_match.group(1))
        
        vagas_match = re.search(r'(\d+)\s*(?:vaga|garagem|estacionamento)', text, re.IGNORECASE)
        if vagas_match:
            features['parking_spots'] = int(vagas_match.group(1))
        
        area_match = re.search(r'(\d+(?:[.,]\d+)?)\s*m[²2]', text, re.IGNORECASE)
        if area_match:
            features['area'] = self.extract_number(area_match.group(1))
        
        return features
    
    def _extract_photos(self, element) -> List[str]:
        """Extrai URLs das fotos"""
        photos = []
        img_tags = element.select('img[src], img[data-src], img[data-lazy-src]')
        for img in img_tags:
            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
            if src and not any(x in src.lower() for x in ['logo', 'icon', 'placeholder', 'default', 'favicon', 'avatar']):
                if src.startswith('http'):
                    photos.append(src)
                elif src.startswith('//'):
                    photos.append('https:' + src)
                elif src.startswith('/'):
                    photos.append(self.base_url + src)
        
        return list(set(photos))[:10]

