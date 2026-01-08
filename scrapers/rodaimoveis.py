from scrapers.base_scraper import BaseScraper
from scrapers.utils import find_all_possible_listings, save_html_for_debug
from typing import List, Dict, Optional
import logging
import re

logger = logging.getLogger(__name__)

class RodaImoveisScraper(BaseScraper):
    """Scraper para o site Roda Imóveis"""
    
    def __init__(self):
        super().__init__('rodaimoveis')
        self.initialize_session()
    
    def scrape(self, city: str, property_type: str = 'apartamento', 
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """Faz scraping de imóveis do Roda Imóveis"""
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
                    save_html_for_debug(str(soup), f"rodaimoveis_{city}")
            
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
            logger.error(f"Erro no scraping do Roda Imóveis: {e}")
        
        return properties
    
    def _build_search_url(self, city: str, property_type: str, 
                         transaction_type: str, **filters) -> str:
        """Constrói a URL de busca com os filtros"""
        # Roda Imóveis usa formato: /aluguel/residencial_comercial/{cidade}/
        # Exemplo: https://rodaimoveis.com.br/aluguel/residencial_comercial/santos/
        
        # Normaliza cidade
        city_parts = city.lower().replace(' ', '-').split('-')
        if len(city_parts) >= 2:
            cidade_nome = city_parts[0]
        else:
            cidade_nome = city.lower().replace(' ', '-')
        
        # URL base
        base = f"{self.base_url}/{transaction_type}/residencial_comercial/{cidade_nome}/"
        
        # Parâmetros (se necessário)
        params = []
        
        # Quartos
        quartos = filters.get('quartos') or filters.get('quartosMinimo')
        if quartos:
            params.append(f"quartos={quartos}")
        
        # Preço máximo
        preco_max = filters.get('precoTotalMaximo') or filters.get('precoMaximo')
        if preco_max:
            params.append(f"precoMaximo={preco_max}")
        
        if params:
            base += "?" + "&".join(params)
        
        return base
    
    def _find_listings(self, soup) -> List:
        """Encontra anúncios na página"""
        selectors = [
            '.property-card',
            '[class*="property-card"]',
            '[class*="imovel"]',
            '[class*="result"]',
            'article[class*="property"]',
            'div[class*="property"]',
            '[data-id]',
            '.card',
            '[class*="card"]'
        ]
        
        listings = []
        seen_links = set()  # Para evitar duplicatas
        
        for selector in selectors:
            found = soup.select(selector)
            if found:
                # Filtra apenas elementos que parecem ser anúncios (têm link ou preço)
                for elem in found:
                    # Verifica se tem link de imóvel ou preço
                    link_elem = elem.find('a', href=True)
                    link_href = ''
                    if link_elem:
                        link_href = link_elem.get('href', '')
                    
                    # Normaliza link para comparação
                    if link_href:
                        if '/imovel/' in link_href:
                            # Extrai ID do imóvel para comparação única
                            id_match = re.search(r'/imovel/(\d+)/', link_href)
                            if id_match:
                                imovel_id = id_match.group(1)
                                if imovel_id not in seen_links:
                                    seen_links.add(imovel_id)
                                    listings.append(elem)
                            elif link_href not in seen_links:
                                seen_links.add(link_href)
                                listings.append(elem)
                    elif elem.select_one('[class*="price"], [class*="aluguel"], [class*="valor"]'):
                        # Se não tem link mas tem preço, adiciona (mas pode ser duplicata)
                        elem_text = elem.get_text()[:100]  # Primeiros 100 caracteres como identificador
                        if elem_text not in seen_links:
                            seen_links.add(elem_text)
                            listings.append(elem)
                
                if listings:
                    logger.info(f"Encontrados {len(listings)} anúncios únicos com seletor: {selector}")
                    break
        
        return listings
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia um anúncio do Roda Imóveis"""
        try:
            data = {}
            element_text = element.get_text()
            
            # Link - busca em vários lugares
            link_elem = element.find('a', href=True)
            if link_elem:
                href = link_elem.get('href', '')
                if '/imovel/' in href:
                    if href.startswith('http'):
                        data['link'] = href
                    elif href.startswith('/'):
                        data['link'] = self.base_url + href
                    else:
                        data['link'] = self.base_url + '/' + href.lstrip('/')
            
            # Se não encontrou link, tenta buscar no texto
            if not data.get('link'):
                text = element.get_text()
                link_match = re.search(r'/imovel/\d+/', text)
                if link_match:
                    data['link'] = self.base_url + link_match.group()
            
            # Preço - busca em vários lugares
            price_elem = element.select_one('[class*="price"], [class*="aluguel"], [class*="valor"], [class*="Aluguel"]')
            if price_elem:
                price_text = self.extract_text(price_elem)
                # Remove "Aluguel" do texto
                price_text = re.sub(r'aluguel[:\s]*', '', price_text, flags=re.IGNORECASE)
                data['price'] = self.extract_number(price_text)
            
            # Se não encontrou preço, busca por padrão R$ no texto
            if not data.get('price'):
                price_match = re.search(r'R\$\s*([\d.,]+)', element_text)
                if price_match:
                    data['price'] = self.extract_number(price_match.group(1))
            
            # Código (pode ser útil para deduplicação)
            cod_elem = element.select_one('[class*="cod"], [class*="codigo"], strong')
            if cod_elem:
                cod_text = self.extract_text(cod_elem)
                cod_match = re.search(r'(\d{4,})', cod_text)
                if cod_match:
                    data['code'] = cod_match.group(1)
            
            # Endereço e Bairro
            # Formato do site: "Apartamento 2 Quartos Aparecida 52m² Aparecida - Santos/Sp"
            # Extrai bairro do padrão "Bairro - Cidade/Estado" ou "Bairro Xm² Bairro - Cidade"
            
            # Tenta extrair do link primeiro (ex: /imovel/30066/apartamento-2-quartos-bnh-aparecida-santos/)
            if data.get('link'):
                # Padrão: /imovel/...-bnh-aparecida-santos/ ou /imovel/...-boqueirao-santos/
                link_match = re.search(r'(?:apartamento|kitnet|casa)[^/]*?-([a-z]+)-santos', data['link'], re.IGNORECASE)
                if not link_match:
                    # Tenta padrão alternativo
                    link_match = re.search(r'-([a-z-]+)-santos/', data['link'], re.IGNORECASE)
                
                if link_match:
                    neighborhood_slug = link_match.group(1)
                    # Remove palavras comuns do slug
                    neighborhood_slug = re.sub(r'^(apartamento|kitnet|casa|quarto|quartos|dormit[oó]rio|dorm)-\s*', '', neighborhood_slug, flags=re.IGNORECASE)
                    # Converte slug para nome (ex: "aparecida" -> "Aparecida", "ponta-da-praia" -> "Ponta da Praia")
                    neighborhood = neighborhood_slug.replace('-', ' ').title()
                    # Limpa palavras que não são bairros
                    neighborhood = re.sub(r'\s*(apartamento|kitnet|casa|quarto|quartos|dormit[oó]rio|dorm|bnh)\s*$', '', neighborhood, flags=re.IGNORECASE)
                    if neighborhood and len(neighborhood) > 2:
                        data['neighborhood'] = neighborhood.strip()
                        data['address'] = f"{neighborhood.strip()}, Santos"
                        data['city'] = 'Santos'
                        data['state'] = 'SP'
            
            # Se não encontrou, tenta do texto
            if not data.get('neighborhood'):
                # Padrão: "Bairro - Santos/Sp" (último padrão encontrado)
                match = re.search(r'([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ\s]+?)\s*-\s*Santos', element_text)
                if match:
                    neighborhood = match.group(1).strip()
                    # Remove palavras comuns que não são bairros
                    neighborhood = re.sub(r'^(apartamento|kitnet|casa)\s+', '', neighborhood, flags=re.IGNORECASE)
                    neighborhood = re.sub(r'\s+(apartamento|quartos?|dormit[oó]rios?|dorm|m[²2]|privat)\s*$', '', neighborhood, flags=re.IGNORECASE)
                    if neighborhood and len(neighborhood) > 2:
                        data['neighborhood'] = neighborhood.strip()
                        data['address'] = f"{neighborhood.strip()}, Santos"
                        data['city'] = 'Santos'
                        data['state'] = 'SP'
            
            # Se ainda não encontrou, tenta buscar elemento específico
            if not data.get('address'):
                addr_elem = element.select_one('[class*="address"], [class*="endereco"], [class*="location"], [class*="bairro"]')
                if addr_elem:
                    addr_text = self.extract_text(addr_elem)
                    data['address'] = addr_text
                    self._parse_address(addr_text, data)
            
            # Características
            features = self._extract_features(element)
            data.update(features)
            
            # Condomínio, IPTU, etc.
            # Busca no texto por padrões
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
        """Extrai características do imóvel (quartos, banheiros, etc.)"""
        features = {}
        text = element.get_text()
        
        # Quartos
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
            features['bathrooms'] = int(suites_match.group(1))  # Suíte conta como banheiro
        
        # Vagas
        vagas_match = re.search(r'(\d+)\s*(?:vaga|garagem|estacionamento)', text, re.IGNORECASE)
        if vagas_match:
            features['parking_spots'] = int(vagas_match.group(1))
        
        # Área
        area_match = re.search(r'(\d+(?:[.,]\d+)?)\s*m[²2]', text, re.IGNORECASE)
        if area_match:
            features['area'] = self.extract_number(area_match.group(1))
        
        # Área privativa (m²Privat.)
        area_priv_match = re.search(r'(\d+(?:[.,]\d+)?)\s*m[²2]\s*[Pp]rivat', text, re.IGNORECASE)
        if area_priv_match:
            features['area'] = self.extract_number(area_priv_match.group(1))
        
        return features
    
    def _extract_photos(self, element) -> List[str]:
        """Extrai fotos do anúncio"""
        photos = []
        
        # Busca imagens com múltiplos atributos
        img_elements = element.find_all('img')
        for img in img_elements:
            # Tenta src, data-src, data-lazy-src, etc.
            src = (img.get('src') or img.get('data-src') or 
                   img.get('data-lazy-src') or img.get('data-original') or '')
            
            if src and not any(x in src.lower() for x in ['logo', 'icon', 'placeholder', 'default', 'favicon', 'avatar']):
                # Garante URL absoluta
                if src.startswith('http'):
                    photos.append(src)
                elif src.startswith('//'):
                    photos.append('https:' + src)
                elif src.startswith('/'):
                    photos.append(self.base_url + src)
                elif src:
                    photos.append(self.base_url + '/' + src.lstrip('/'))
        
        # Remove duplicatas mantendo ordem
        seen = set()
        unique_photos = []
        for photo in photos:
            if photo not in seen:
                seen.add(photo)
                unique_photos.append(photo)
        
        return unique_photos[:10]  # Limita a 10 fotos
    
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
                # Se não tem "-", assume Santos/SP
                data['city'] = 'Santos'
                data['state'] = 'SP'
        elif not data.get('city'):
            data['city'] = 'Santos'
            data['state'] = 'SP'

