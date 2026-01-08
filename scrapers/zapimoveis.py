from scrapers.base_scraper import BaseScraper
from scrapers.utils import find_all_possible_listings, save_html_for_debug
from typing import List, Dict, Optional
import logging
import re
import json

logger = logging.getLogger(__name__)

class ZapImoveisScraper(BaseScraper):
    """Scraper para o site Zap Imóveis"""
    
    def __init__(self):
        super().__init__('zapimoveis')
        # Inicializa sessão visitando página inicial
        self.initialize_session()
    
    def scrape(self, city: str, property_type: str = 'apartamento', 
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """
        Faz scraping de imóveis do Zap Imóveis
        
        Args:
            city: Cidade no formato 'cidade-estado' (ex: 'sao-paulo-sp')
            property_type: Tipo de propriedade (apartamento, casa, etc.)
            transaction_type: Tipo de transação (aluguel, venda)
            **filters: Filtros adicionais
        """
        properties = []
        
        try:
            # Constrói a URL de busca
            url = self._build_search_url(city, property_type, transaction_type, **filters)
            logger.info(f"Buscando imóveis em: {url}")
            
            # Tenta primeiro com requests
            soup = self.get_page(url, use_selenium=False)
            
            # Se falhou ou não encontrou resultados, tenta com Selenium direto
            if not soup:
                logger.warning("Requests falhou, tentando Selenium direto...")
                soup = self.get_page(url, use_selenium=True)
            
            if not soup:
                logger.error("Falha ao acessar página de busca")
                return properties

            # PRIORIDADE 1: Tenta extrair de JSON-LD (mais confiável)
            logger.info("Tentando extração via JSON-LD...")
            json_ld_properties = self._extract_from_json_ld(soup)
            if json_ld_properties:
                logger.info(f"Sucesso! Extraídas {len(json_ld_properties)} propriedades do JSON-LD")
                # Normaliza e filtra localmente
                for prop_data in json_ld_properties:
                    try:
                        # Aplica filtros locais ANTES de normalizar
                        if not self._matches_filters(prop_data, filters):
                            logger.debug(f"Imóvel filtrado localmente: {prop_data.get('link', 'sem link')}")
                            continue

                        normalized = self.normalize_data(prop_data)
                        properties.append(normalized)
                    except Exception as e:
                        logger.error(f"Erro ao normalizar propriedade do JSON-LD: {e}")
                        continue

                logger.info(f"Após filtragem local: {len(properties)} imóveis")
                return properties

            # FALLBACK: HTML scraping se JSON-LD falhar
            logger.warning("JSON-LD não retornou resultados, tentando HTML scraping...")

            # Tenta encontrar os anúncios na página
            listings = self._find_listings(soup)
            
            # Se não encontrou, tenta método genérico
            if not listings:
                logger.warning("Nenhum anúncio encontrado com seletores específicos. Tentando método genérico...")
                listings = find_all_possible_listings(soup)
            
            # Se ainda não encontrou, tenta buscar por padrões de preço
            if not listings:
                logger.warning("Tentando buscar por padrões de preço no HTML...")
                # Busca elementos que podem conter preços
                all_elements = soup.find_all(['div', 'article', 'section'])
                for elem in all_elements:
                    text = elem.get_text()
                    if 'R$' in text and any(word in text.lower() for word in ['quarto', 'banheiro', 'm²', 'm2']):
                        # Pode ser um anúncio
                        listings.append(elem)
                        if len(listings) >= 50:  # Limita busca
                            break
                logger.info(f"Encontrados {len(listings)} elementos potenciais por padrão de preço")
            
            if not listings:
                logger.warning("Nenhum anúncio encontrado na página após todas as tentativas")
                # Salva HTML para análise
                save_html_for_debug(str(soup), f"zapimoveis_{city}")
                return properties
            
            logger.info(f"Encontrados {len(listings)} anúncios na página")
            
            # Processa cada anúncio
            for listing in listings:
                try:
                    property_data = self.parse_property(listing)
                    if property_data:
                        normalized = self.normalize_data(property_data)
                        properties.append(normalized)
                except Exception as e:
                    logger.error(f"Erro ao processar anúncio: {e}")
                    continue
            
            logger.info(f"Processados {len(properties)} imóveis com sucesso")
            
        except Exception as e:
            logger.error(f"Erro no scraping do Zap Imóveis: {e}")
        
        return properties
    
    def _build_search_url(self, city: str, property_type: str,
                         transaction_type: str, **filters) -> str:
        """Constrói a URL de busca com os filtros"""
        # Formato: /aluguel/apartamentos/sp+santos/1-quarto/?transacao=aluguel&tipos=...&quartos=...&precoMaximo=...

        # Normaliza cidade: extrai nome e estado
        # Entrada pode ser: 'santos-sp', 'sao-paulo-sp', 'santos'
        city_lower = city.lower().replace(' ', '-')

        # Se tem "-brasil", remove
        if '-brasil' in city_lower:
            city_lower = city_lower.replace('-brasil', '')

        # Separa cidade e estado
        parts = city_lower.split('-')
        if len(parts) >= 2 and len(parts[-1]) == 2:
            # Último elemento é estado
            estado = parts[-1]
            cidade_nome = '-'.join(parts[:-1])  # Junta o resto (para "sao-paulo")
        else:
            # Sem estado identificável, assume SP
            estado = 'sp'
            cidade_nome = city_lower

        # Mapeia tipos (plural)
        tipo_map = {
            'apartamento': 'apartamentos',
            'casa': 'casas',
            'kitnet': 'kitnets',
            'studio': 'kitnets'
        }
        tipo_plural = tipo_map.get(property_type.lower(), 'apartamentos')
        tipo_singular = property_type.lower()

        # Quartos para path (usa 1 se não especificado)
        quartos = filters.get('quartos') or filters.get('quartosMinimo') or 1

        # Constrói base URL
        base = f"{self.base_url}/{transaction_type}/{tipo_plural}/{estado}+{cidade_nome}/{quartos}-quarto/"

        # Parâmetros query
        params = []
        params.append(f"transacao={transaction_type}")

        # Tipos - apenas o tipo solicitado (não adiciona extras!)
        params.append(f"tipos={tipo_singular}_residencial")

        # Quartos - permite range para pegar resultados similares
        # Se usuário quer 1 quarto, aceita 1,2,3,4
        quartos_list = [str(i) for i in range(int(quartos), min(int(quartos) + 4, 5))]
        params.append(f"quartos={','.join(quartos_list)}")

        # Banheiros
        banheiros = filters.get('banheiros') or filters.get('banheirosMinimo')
        if banheiros:
            banheiros_list = [str(i) for i in range(int(banheiros), min(int(banheiros) + 4, 5))]
            params.append(f"banheiros={','.join(banheiros_list)}")

        # Preço máximo
        preco_max = filters.get('precoTotalMaximo') or filters.get('precoMaximo')
        if preco_max:
            params.append(f"precoMaximo={preco_max}")

        # Preço mínimo
        preco_min = filters.get('precoTotalMinimo') or filters.get('precoMinimo')
        if preco_min:
            params.append(f"precoMinimo={preco_min}")

        # Área máxima
        area_max = filters.get('areaMaxima')
        if area_max:
            params.append(f"areaMaxima={area_max}")

        # Área mínima
        area_min = filters.get('areaMinima')
        if area_min:
            params.append(f"areaMinima={area_min}")

        base += "?" + "&".join(params)

        logger.info(f"ZapImóveis URL construída: {base}")
        logger.info(f"Filtros aplicados: {filters}")

        return base
    
    def _find_listings(self, soup) -> List:
        """Encontra todos os anúncios na página"""
        listings = []
        
        # Tenta diferentes seletores CSS comuns do Zap Imóveis
        selectors = [
            'article[data-id]',
            '.result-card',
            '.card-listing',
            '[data-testid="result-card"]',
            '.listing-card',
            'div[data-type="listing"]'
        ]
        
        for selector in selectors:
            listings = soup.select(selector)
            if listings:
                logger.info(f"Encontrados anúncios usando seletor: {selector}")
                break
        
        # Se não encontrou, tenta buscar por scripts JSON-LD ou dados inline
        if not listings:
            scripts = soup.find_all('script', type='application/ld+json')
            for script in scripts:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and data.get('@type') == 'ItemList':
                        # Processa itens do JSON-LD
                        pass
                except:
                    continue
        
        return listings
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia um elemento de anúncio"""
        try:
            data = {}
            
            # Link do anúncio - busca em vários lugares
            link_elem = element.find('a', href=True)
            if link_elem:
                href = link_elem.get('href', '')
                if href:
                    if href.startswith('http'):
                        data['link'] = href
                    elif href.startswith('/'):
                        data['link'] = self.base_url + href
                    elif '/imovel/' in href or '/aluguel/' in href:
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
                    r'zapimoveis\.com\.br/imovel/[^\s\)]+',
                    r'/imovel/[^\s\)]+',
                    r'/aluguel/[^\s\)]+'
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
            
            # Não retorna None se não tiver link - pode ter preço
            
            # Preço - múltiplas estratégias
            price_selectors = [
                '[data-testid="price"]',
                '.price',
                '.listing-price',
                '[class*="price"]',
                '[data-price]',
                '[class*="Price"]'
            ]
            
            for selector in price_selectors:
                price_elem = element.select_one(selector)
                if price_elem:
                    price_text = self.extract_text(price_elem)
                    data['price'] = self._parse_price(price_text)
                    if data.get('price'):
                        break
            
            # Se não encontrou preço, tenta buscar em atributos
            if not data.get('price'):
                price_attr = element.get('data-price') or element.get('data-rent')
                if price_attr:
                    data['price'] = self.extract_number(price_attr)
            
            # Se ainda não encontrou, busca por padrão R$ no texto
            if not data.get('price'):
                element_text = element.get_text()
                price_match = re.search(r'R\$\s*([\d.,]+)', element_text)
                if price_match:
                    data['price'] = self.extract_number(price_match.group(1))
            
            # Endereço
            address_selectors = [
                '[data-testid="address"]',
                '.address',
                '.listing-address',
                '[class*="address"]'
            ]
            
            for selector in address_selectors:
                addr_elem = element.select_one(selector)
                if addr_elem:
                    address_text = self.extract_text(addr_elem)
                    data['address'] = address_text
                    # Tenta extrair bairro, cidade, estado
                    self._parse_address(address_text, data)
                    break
            
            # Características (quartos, banheiros, vagas, área)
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
            desc_elem = element.select_one('.description, [class*="description"]')
            if desc_elem:
                data['description'] = self.extract_text(desc_elem)
            
            # Aceita se tiver preço OU link (mais flexível)
            if data.get('price') or data.get('link'):
                return data
            
            return None
            
        except Exception as e:
            logger.error(f"Erro ao parsear anúncio: {e}")
            return None
    
    def _parse_price(self, text: str) -> Optional[float]:
        """Parseia o preço de uma string"""
        if not text:
            return None
        
        # Usa a função extract_number da classe base que já trata formato brasileiro
        return self.extract_number(text)
    
    def _parse_address(self, address_text: str, data: Dict):
        """Extrai bairro, cidade e estado do endereço"""
        if not address_text:
            return
        
        parts = address_text.split(',')
        if len(parts) >= 2:
            data['neighborhood'] = parts[0].strip()
            city_state = parts[-1].strip()
            
            # Tenta separar cidade e estado
            city_state_parts = city_state.split('-')
            if len(city_state_parts) >= 2:
                data['city'] = city_state_parts[0].strip()
                data['state'] = city_state_parts[-1].strip().upper()
            else:
                data['city'] = city_state
        else:
            data['address'] = address_text
    
    def _extract_features(self, element) -> Dict:
        """Extrai características do imóvel (quartos, banheiros, etc.)"""
        features = {}
        
        # Busca por ícones ou textos que indicam características
        feature_text = element.get_text()
        
        # Quartos
        quartos_match = re.search(r'(\d+)\s*(?:quarto|dormitório|dorm)', feature_text, re.IGNORECASE)
        if quartos_match:
            features['bedrooms'] = int(quartos_match.group(1))
        
        # Banheiros
        banheiros_match = re.search(r'(\d+)\s*(?:banheiro|wc|lavabo)', feature_text, re.IGNORECASE)
        if banheiros_match:
            features['bathrooms'] = int(banheiros_match.group(1))
        
        # Vagas
        vagas_match = re.search(r'(\d+)\s*(?:vaga|garagem|estacionamento)', feature_text, re.IGNORECASE)
        if vagas_match:
            features['parking_spots'] = int(vagas_match.group(1))
        
        # Área
        area_match = re.search(r'(\d+(?:[.,]\d+)?)\s*m[²2]', feature_text, re.IGNORECASE)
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
        
        # Busca imagens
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

    def _matches_filters(self, prop_data: Dict, filters: Dict) -> bool:
        """
        Verifica se a propriedade corresponde aos filtros aplicados
        Necessário porque ZapImóveis usa ranges que podem incluir valores fora do desejado
        """
        # Filtro de quartos (mínimo)
        if filters.get('quartos') or filters.get('quartosMinimo'):
            quartos_filter = filters.get('quartos') or filters.get('quartosMinimo')
            quartos_prop = prop_data.get('bedrooms')
            if quartos_prop and quartos_prop < quartos_filter:
                logger.debug(f"Filtrado por quartos: tem {quartos_prop}, mínimo={quartos_filter}")
                return False

        # Filtro de preço máximo
        if filters.get('precoTotalMaximo') or filters.get('precoMaximo'):
            preco_max = filters.get('precoTotalMaximo') or filters.get('precoMaximo')
            preco_prop = prop_data.get('price')
            if preco_prop and preco_prop > preco_max:
                logger.debug(f"Filtrado por preço: R$ {preco_prop} > R$ {preco_max}")
                return False

        # Filtro de preço mínimo
        if filters.get('precoTotalMinimo') or filters.get('precoMinimo'):
            preco_min = filters.get('precoTotalMinimo') or filters.get('precoMinimo')
            preco_prop = prop_data.get('price')
            if preco_prop and preco_prop < preco_min:
                logger.debug(f"Filtrado por preço: R$ {preco_prop} < R$ {preco_min}")
                return False

        # Filtro de área máxima
        if filters.get('areaMaxima'):
            area_max = filters['areaMaxima']
            area_prop = prop_data.get('area')
            if area_prop and area_prop > area_max:
                logger.debug(f"Filtrado por área: {area_prop} > {area_max}")
                return False

        # Filtro de área mínima
        if filters.get('areaMinima'):
            area_min = filters['areaMinima']
            area_prop = prop_data.get('area')
            if area_prop and area_prop < area_min:
                logger.debug(f"Filtrado por área: {area_prop} < {area_min}")
                return False

        # Filtro de banheiros (mínimo)
        if filters.get('banheiros') or filters.get('banheirosMinimo'):
            banheiros_filter = filters.get('banheiros') or filters.get('banheirosMinimo')
            banheiros_prop = prop_data.get('bathrooms')
            if banheiros_prop and banheiros_prop < banheiros_filter:
                logger.debug(f"Filtrado por banheiros: tem {banheiros_prop}, mínimo={banheiros_filter}")
                return False

        # Filtro de vagas (mínimo)
        if filters.get('vagas') or filters.get('vagasMinimo'):
            vagas_filter = filters.get('vagas') or filters.get('vagasMinimo')
            vagas_prop = prop_data.get('parking_spots')
            if vagas_prop and vagas_prop < vagas_filter:
                logger.debug(f"Filtrado por vagas: tem {vagas_prop}, mínimo={vagas_filter}")
                return False

        return True

    def _extract_from_json_ld(self, soup) -> List[Dict]:
        """
        Extrai dados de JSON-LD estruturado do Schema.org
        ZapImóveis embeds structured data in <script type="application/ld+json">
        """
        properties = []

        try:
            # Busca todos os scripts JSON-LD
            json_ld_scripts = soup.find_all('script', type='application/ld+json')
            logger.info(f"Encontrados {len(json_ld_scripts)} scripts JSON-LD")

            for script in json_ld_scripts:
                try:
                    if not script.string:
                        continue

                    data = json.loads(script.string)

                    # ZapImóveis usa @type: "ItemList" para lista de resultados
                    if isinstance(data, dict):
                        # Trata ItemList (lista de resultados)
                        if data.get('@type') == 'ItemList':
                            items = data.get('itemListElement', [])
                            logger.info(f"Encontrado ItemList com {len(items)} itens")
                            for item in items:
                                # Cada item é um ListItem com 'item' dentro
                                if item.get('@type') == 'ListItem':
                                    real_item = item.get('item')
                                    if real_item:
                                        prop_data = self._parse_json_ld_item(real_item)
                                        if prop_data:
                                            properties.append(prop_data)
                                else:
                                    # Caso seja direto
                                    prop_data = self._parse_json_ld_item(item)
                                    if prop_data:
                                        properties.append(prop_data)

                        # Trata item individual
                        elif data.get('@type') in ['RealEstateListing', 'Product', 'Apartment', 'Place']:
                            prop_data = self._parse_json_ld_item(data)
                            if prop_data:
                                properties.append(prop_data)

                    elif isinstance(data, list):
                        # Array de objetos JSON-LD
                        for item in data:
                            if item.get('@type') == 'ItemList':
                                for sub_item in item.get('itemListElement', []):
                                    if sub_item.get('@type') == 'ListItem':
                                        real_item = sub_item.get('item')
                                        if real_item:
                                            prop_data = self._parse_json_ld_item(real_item)
                                            if prop_data:
                                                properties.append(prop_data)
                            elif item.get('@type') in ['RealEstateListing', 'Product', 'Apartment']:
                                prop_data = self._parse_json_ld_item(item)
                                if prop_data:
                                    properties.append(prop_data)

                except json.JSONDecodeError as e:
                    logger.debug(f"Falha ao parsear script JSON-LD: {e}")
                    continue
                except Exception as e:
                    logger.error(f"Erro ao processar script JSON-LD: {e}")
                    continue

        except Exception as e:
            logger.error(f"Erro na extração JSON-LD: {e}")

        logger.info(f"Extraídas {len(properties)} propriedades do JSON-LD")
        return properties

    def _parse_json_ld_item(self, item: Dict) -> Optional[Dict]:
        """
        Parseia um item individual do JSON-LD (RealEstateListing)
        Retorna dicionário normalizado ou None
        """
        try:
            data = {}

            # Link/URL
            url = item.get('url') or item.get('@id')
            if url:
                data['link'] = url if url.startswith('http') else self.base_url + url

            # DEBUG: Log da estrutura do item se não tiver preço
            if not item.get('offers') or not item.get('offers', {}).get('price'):
                logger.warning(f"Item JSON-LD sem preço detectado. @type: {item.get('@type')}, keys: {list(item.keys())[:10]}")

            # Preço - ZapImóveis usa offers.price
            offers = item.get('offers', {})
            if isinstance(offers, dict):
                price = offers.get('price')
                if price:
                    try:
                        data['price'] = float(price)
                        logger.debug(f"JSON-LD preço (offers): {data['price']}")
                    except (ValueError, TypeError):
                        data['price'] = self.extract_number(str(price))
                        logger.debug(f"JSON-LD preço (offers parseado): {data['price']}")

            # Fallback: potentialAction.priceSpecification.price
            if not data.get('price') and offers.get('potentialAction'):
                potential = offers['potentialAction']
                if isinstance(potential, dict):
                    price_spec = potential.get('priceSpecification', {})
                    if isinstance(price_spec, dict):
                        price = price_spec.get('price')
                        if price:
                            try:
                                data['price'] = float(price)
                            except:
                                data['price'] = self.extract_number(str(price))

            # Endereço
            address = item.get('address', {})
            if isinstance(address, dict):
                street = address.get('streetAddress', '')
                neighborhood = address.get('addressLocality', '')
                city = address.get('addressRegion', '')
                state = address.get('addressCountry', 'BR')

                # Constrói endereço completo
                if street and neighborhood:
                    data['address'] = f"{street}, {neighborhood}"
                elif street:
                    data['address'] = street
                elif neighborhood:
                    data['address'] = neighborhood

                data['neighborhood'] = neighborhood
                data['city'] = city
                data['state'] = state
            elif isinstance(address, str):
                data['address'] = address

            # Nome/Título/Descrição
            name = item.get('name') or item.get('title') or item.get('description')
            if name:
                data['description'] = name

            # Quartos - ZapImóveis usa numberOfBedrooms e numberOfRooms
            bedrooms = item.get('numberOfBedrooms') or item.get('numberOfRooms')
            if bedrooms:
                data['bedrooms'] = int(bedrooms)

            # Banheiros
            bathrooms = item.get('numberOfBathroomsTotal') or item.get('bathrooms')
            if bathrooms:
                data['bathrooms'] = int(bathrooms)

            # Vagas
            parking = item.get('numberOfParkingSpaces') or item.get('parking_spots')
            if parking:
                data['parking_spots'] = int(parking)

            # Área - ZapImóveis usa floorSize.value
            floor_size = item.get('floorSize', {})
            if isinstance(floor_size, dict):
                area_value = floor_size.get('value')
                if area_value:
                    data['area'] = float(area_value)
            elif floor_size:
                try:
                    data['area'] = float(floor_size)
                except:
                    pass

            # Imagens
            images = item.get('image', [])
            if isinstance(images, list):
                data['photos'] = images
            elif isinstance(images, str):
                data['photos'] = [images]

            # Valida que tem dados mínimos suficientes
            # Deve ter pelo menos preço OU (link E pelo menos 1 outro campo relevante)
            has_price = data.get('price') is not None and data.get('price') > 0
            has_link = data.get('link') is not None
            has_other_data = any([
                data.get('bedrooms'),
                data.get('bathrooms'),
                data.get('area'),
                data.get('address'),
                data.get('neighborhood')
            ])

            if has_price or (has_link and has_other_data):
                return data
            else:
                logger.debug(f"Item JSON-LD ignorado por falta de dados: link={has_link}, price={has_price}, other_data={has_other_data}")
                return None

        except Exception as e:
            logger.error(f"Erro ao parsear item JSON-LD: {e}")
            return None

