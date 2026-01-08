from scrapers.base_scraper import BaseScraper
from scrapers.utils import find_all_possible_listings, save_html_for_debug
from typing import List, Dict, Optional
import logging
import re

logger = logging.getLogger(__name__)

class MgfImoveisScraper(BaseScraper):
    """Scraper para o site MGF Imóveis"""
    
    def __init__(self):
        super().__init__('mgfimoveis')
        self.initialize_session()
    
    def scrape(self, city: str, property_type: str = 'apartamento', 
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """Faz scraping de imóveis do MGF Imóveis"""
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
                    save_html_for_debug(str(soup), f"mgfimoveis_{city}")
            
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
            logger.error(f"Erro no scraping do MGF Imóveis: {e}")
        
        return properties
    
    def _build_search_url(self, city: str, property_type: str, 
                         transaction_type: str, **filters) -> str:
        """Constrói a URL de busca com os filtros"""
        # MGF Imóveis usa formato: /aluguel/imoveis/sp-{cidade}-{rua}
        # Para busca geral: /aluguel/imoveis/sp-{cidade}
        
        city_parts = city.lower().replace(' ', '-').split('-')
        if len(city_parts) >= 2:
            cidade_nome = city_parts[0]
        else:
            cidade_nome = city.lower().replace(' ', '-')
        
        # URL base para busca geral em Santos
        base = f"{self.base_url}/{transaction_type}/imoveis/sp-{cidade_nome}"
        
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
                        # MGF Imóveis usa URLs como: /bnh-aparecida-apartamento-reformado-03-dormitorios-aluguel-sp-santos-300822508
                        if href and ('/aluguel/' in href or '/imovel/' in href or href.startswith('http')):
                            # Normaliza link
                            if href.startswith('http'):
                                link_key = href
                            elif href.startswith('/'):
                                link_key = href
                            else:
                                link_key = '/' + href.lstrip('/')
                            
                            if link_key not in seen_links:
                                seen_links.add(link_key)
                                listings.append(elem)
                    
                    # Se não tem link mas tem preço, pode ser um card válido
                    if not link_elem and elem.select_one('[class*="price"], [class*="valor"], [class*="aluguel"]'):
                        elem_text = elem.get_text()[:100]
                        if elem_text not in seen_links:
                            seen_links.add(elem_text)
                            listings.append(elem)
                
                if listings:
                    logger.info(f"Encontrados {len(listings)} anúncios únicos com seletor: {selector}")
                    break
        
        return listings
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia um anúncio do MGF Imóveis"""
        try:
            data = {}
            element_text = element.get_text()
            
            # Link
            link_elem = element.find('a', href=True)
            if link_elem:
                href = link_elem.get('href', '')
                if href:
                    if href.startswith('http'):
                        data['link'] = href
                    elif href.startswith('/'):
                        # URLs podem ser relativas (sp.mgfimoveis.com.br) ou absolutas (www.mgfimoveis.com.br)
                        data['link'] = self.base_url.replace('www.', 'sp.') + href if 'sp.' not in self.base_url else self.base_url + href
                    else:
                        data['link'] = self.base_url + '/' + href.lstrip('/')
            
            # Preço - formato: "R$1.200 /mês" ou "R$ 1.200 /mês" ou "AluguelR$1.200 /mês"
            price_match = re.search(r'aluguel[:\s]*R\$\s*([\d.,]+)', element_text, re.IGNORECASE)
            if not price_match:
                price_match = re.search(r'R\$\s*([\d.,]+)', element_text)
            
            if price_match:
                data['price'] = self.extract_number(price_match.group(1))
            
            # Endereço e Bairro
            # Formato: "BNH / Aparecida - Apartamento" ou "Aparecida, Santos - SP"
            address_match = re.search(r'([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ\s/]+?)\s*-\s*(?:Apartamento|Casa|Kitnet)', element_text, re.IGNORECASE)
            if address_match:
                addr_text = address_match.group(1).strip()
                # Remove "BNH /" se houver
                addr_text = re.sub(r'^BNH\s*/\s*', '', addr_text, flags=re.IGNORECASE)
                
                if ',' in addr_text:
                    parts = addr_text.split(',')
                    data['neighborhood'] = parts[0].strip()
                    if len(parts) >= 2:
                        city_state = parts[-1].strip()
                        if '-' in city_state:
                            data['city'] = city_state.split('-')[0].strip()
                            data['state'] = city_state.split('-')[-1].strip().upper()
                        else:
                            data['city'] = 'Santos'
                            data['state'] = 'SP'
                    else:
                        data['city'] = 'Santos'
                        data['state'] = 'SP'
                else:
                    data['neighborhood'] = addr_text.strip()
                    data['city'] = 'Santos'
                    data['state'] = 'SP'
                
                data['address'] = f"{data.get('neighborhood', '')}, {data.get('city', 'Santos')}"
            
            # Tenta extrair do link se não encontrou
            if not data.get('neighborhood') and data.get('link'):
                # Exemplo: /bnh-aparecida-apartamento-reformado-03-dormitorios-aluguel-sp-santos-300822508
                link_parts = data['link'].split('/')
                if len(link_parts) >= 2:
                    slug = link_parts[-1]
                    # Extrai bairro do slug
                    match = re.search(r'([a-z-]+)-apartamento|casa|kitnet', slug, re.IGNORECASE)
                    if match:
                        neighborhood_raw = match.group(1).replace('-', ' ').title()
                        neighborhood_raw = re.sub(r'\b(bnh)\b', '', neighborhood_raw, flags=re.IGNORECASE).strip()
                        if neighborhood_raw:
                            data['neighborhood'] = neighborhood_raw
                            data['city'] = 'Santos'
                            data['state'] = 'SP'
                            data['address'] = f"{neighborhood_raw}, Santos"
            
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
            
            # Retorna se tem pelo menos link ou preço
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
        
        # Quartos/Dormitórios
        quartos_match = re.search(r'(\d+)\s*(?:quarto|dormit[oó]rio|dorm)', text, re.IGNORECASE)
        if quartos_match:
            features['bedrooms'] = int(quartos_match.group(1))
        
        # Banheiros
        banheiros_match = re.search(r'(\d+)\s*(?:banheiro|wc|lavabo)', text, re.IGNORECASE)
        if banheiros_match:
            features['bathrooms'] = int(banheiros_match.group(1))
        
        # Suítes
        suites_match = re.search(r'(\d+)\s*(?:su[íi]te|suite)', text, re.IGNORECASE)
        if suites_match:
            if not features.get('bathrooms'):
                features['bathrooms'] = int(suites_match.group(1))
            else:
                features['bathrooms'] = features['bathrooms'] + int(suites_match.group(1))
        
        # Vagas
        vagas_match = re.search(r'(\d+)\s*(?:vaga|garagem|estacionamento)', text, re.IGNORECASE)
        if vagas_match:
            features['parking_spots'] = int(vagas_match.group(1))
        
        # Área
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

