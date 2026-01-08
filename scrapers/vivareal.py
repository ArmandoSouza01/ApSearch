from scrapers.base_scraper import BaseScraper
from scrapers.utils import find_all_possible_listings, save_html_for_debug
from typing import List, Dict, Optional
import logging
import re
import json

logger = logging.getLogger(__name__)

class VivaRealScraper(BaseScraper):
    """Scraper para o site Viva Real"""
    
    def __init__(self):
        super().__init__('vivareal')
        self.initialize_session()
    
    def scrape(self, city: str, property_type: str = 'apartamento',
               transaction_type: str = 'aluguel', **filters) -> List[Dict]:
        """Faz scraping de imóveis do Viva Real com paginação automática"""
        all_properties = []
        seen_links = set()  # Evita duplicatas
        max_pages = 100  # Limite de segurança

        try:
            # Constrói a URL base de busca
            base_url = self._build_search_url(city, property_type, transaction_type, **filters)
            logger.info(f"Iniciando busca paginada em: {base_url}")

            page = 1
            while page <= max_pages:
                # Adiciona número da página à URL
                if page == 1:
                    url = base_url
                else:
                    separator = '&' if '?' in base_url else '?'
                    url = f"{base_url}{separator}pagina={page}"

                logger.info(f"Buscando página {page}...")

                # VivaReal precisa de Selenium sempre
                soup = self.get_page(url, use_selenium=True)

                if not soup:
                    logger.warning(f"Falha ao acessar página {page}, parando paginação")
                    break

                # Extrai de JSON-LD (prioridade)
                json_ld_properties = self._extract_from_json_ld(soup)

                if not json_ld_properties:
                    logger.info(f"Página {page} sem resultados JSON-LD, fim da paginação")
                    break

                logger.info(f"Página {page}: {len(json_ld_properties)} imóveis encontrados")

                # Processa e filtra imóveis
                page_count = 0
                for prop_data in json_ld_properties:
                    try:
                        link = prop_data.get('link')

                        # Evita duplicatas
                        if link and link in seen_links:
                            continue

                        # Aplica filtros locais
                        if not self._matches_filters(prop_data, filters):
                            continue

                        # Normaliza e adiciona
                        normalized = self.normalize_data(prop_data)
                        all_properties.append(normalized)

                        if link:
                            seen_links.add(link)
                        page_count += 1

                    except Exception as e:
                        logger.error(f"Erro ao processar imóvel: {e}")
                        continue

                logger.info(f"Página {page}: {page_count} imóveis válidos após filtros (total: {len(all_properties)})")

                # Se a página retornou menos de 10 imóveis, provavelmente acabou
                if len(json_ld_properties) < 10:
                    logger.info(f"Página {page} retornou apenas {len(json_ld_properties)} imóveis, fim da paginação")
                    break

                page += 1

            logger.info(f"Paginação completa: {len(all_properties)} imóveis únicos em {page} página(s)")
            return all_properties

        except Exception as e:
            logger.error(f"Erro no scraping paginado do Viva Real: {e}")
            return all_properties
    
    def _build_search_url(self, city: str, property_type: str, 
                         transaction_type: str, **filters) -> str:
        """Constrói a URL de busca"""
        # Viva Real usa formato: /{transaction_type}/{estado}/{cidade}/{property_type_residencial}/{quartos}-quarto/?transacao=...&onde=...&tipos=...&banheiros=...&quartos=...&precoMaximo=...&areaMaxima=...
        # Exemplo: https://www.vivareal.com.br/aluguel/sp/santos/apartamento_residencial/1-quarto/?transacao=aluguel&onde=...&tipos=...&banheiros=...&quartos=...&precoMaximo=4500&areaMaxima=1000
        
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
            'apartamento': 'apartamento_residencial',
            'casa': 'casa_residencial',
            'kitnet': 'kitnet_residencial',
            'studio': 'kitnet_residencial'
        }
        tipo_residencial = tipo_map.get(property_type.lower(), 'apartamento_residencial')
        
        # Quartos
        quartos = filters.get('quartos') or filters.get('quartosMinimo') or 1
        
        # Constrói base URL
        base = f"{self.base_url}/{transaction_type}/{estado}/{cidade_nome}/{tipo_residencial}/{quartos}-quarto/"
        
        # Parâmetros
        params = []
        params.append(f"transacao={transaction_type}")
        
        # Onde (coordenadas - pode ser simplificado)
        params.append(f"onde=,São+Paulo,{cidade_nome.capitalize()},,,,,city,BR>Sao+Paulo>NULL>{cidade_nome.capitalize()}")
        
        # Tipos
        tipos_list = [tipo_residencial]
        if property_type.lower() == 'apartamento':
            tipos_list.extend(['casa_residencial', 'kitnet_residencial'])
        params.append(f"tipos={'%2C'.join(tipos_list)}")
        
        # Banheiros
        banheiros = filters.get('banheiros') or filters.get('banheirosMinimo')
        if banheiros:
            banheiros_list = [str(i) for i in range(int(banheiros), 5)]
            params.append(f"banheiros={'%2C'.join(banheiros_list)}")
        
        # Quartos (range)
        quartos_list = [str(i) for i in range(int(quartos), 5)]
        params.append(f"quartos={'%2C'.join(quartos_list)}")
        
        # Preço máximo
        preco_max = filters.get('precoTotalMaximo') or filters.get('precoMaximo')
        if preco_max:
            params.append(f"precoMaximo={preco_max}")
        
        # Área máxima
        area_max = filters.get('areaMaxima')
        if area_max:
            params.append(f"areaMaxima={area_max}")
        
        base += "?" + "&".join(params)
        
        return base
    
    def _find_listings(self, soup) -> List:
        """Encontra anúncios na página"""
        selectors = [
            'article[data-id]',
            '.property-card',
            '[data-type="property"]',
            '.result-item',
            '[data-testid="result-card"]',
            '.card-listing',
            '[class*="property-card"]',
            '[class*="result-card"]'
        ]
        
        for selector in selectors:
            listings = soup.select(selector)
            if listings:
                logger.info(f"Encontrados {len(listings)} anúncios com seletor: {selector}")
                break
        
        return listings if listings else []
    
    def parse_property(self, element) -> Optional[Dict]:
        """Parseia um anúncio do Viva Real"""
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
                    elif '/aluguel/' in href or '/imovel/' in href:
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
                    r'vivareal\.com\.br/aluguel/[^\s\)]+',
                    r'/aluguel/[^\s\)]+',
                    r'/imovel/[^\s\)]+'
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
                price_match = re.search(r'R\$\s*([\d.,]+)', element_text)
                if price_match:
                    data['price'] = self.extract_number(price_match.group(1))
            
            # Aceita se tiver preço OU link
            if not data.get('price') and not data.get('link'):
                return None
            
            # Endereço
            addr_elem = element.select_one('.address, [class*="address"]')
            if addr_elem:
                address_text = self.extract_text(addr_elem)
                data['address'] = address_text
                self._parse_address(address_text, data)
            
            # Características
            features = self._extract_features(element)
            data.update(features)
            
            # Busca por padrões de texto para valores adicionais
            element_text = element.get_text()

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
            
            return data if data.get('price') else None
            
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

    def _matches_filters(self, prop_data: Dict, filters: Dict) -> bool:
        """
        Verifica se a propriedade corresponde aos filtros aplicados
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
        VivaReal embeds structured data in <script type="application/ld+json">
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

                    # VivaReal usa @type: "ItemList" para lista de resultados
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
                        elif data.get('@type') in ['Apartment', 'House', 'RealEstateListing', 'Product', 'Place']:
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
                            elif item.get('@type') in ['Apartment', 'House', 'RealEstateListing', 'Product']:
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
        Parseia um item individual do JSON-LD (Apartment/RealEstateListing)
        Retorna dicionário normalizado ou None
        """
        try:
            data = {}

            # Link/URL
            url = item.get('url') or item.get('@id')
            if url:
                data['link'] = url if url.startswith('http') else self.base_url + url

            # Preço - VivaReal usa offers.price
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
                neighborhood = address.get('addressLocality', '')  # VivaReal usa addressLocality para bairro
                city = address.get('addressRegion', '')
                state = address.get('addressCountry', 'BR')

                # Constrói endereço completo
                if street:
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

            # Quartos
            bedrooms = item.get('numberOfBedrooms') or item.get('numberOfRooms')
            if bedrooms:
                data['bedrooms'] = int(bedrooms)

            # Banheiros
            bathrooms = item.get('numberOfBathroomsTotal') or item.get('bathrooms')
            if bathrooms:
                data['bathrooms'] = int(bathrooms)

            # Vagas - VivaReal não tem parking_spots explicitamente no JSON-LD
            # Tenta extrair da descrição
            desc = data.get('description', '')
            vagas_match = re.search(r'(\d+)\s*vaga', desc, re.IGNORECASE)
            if vagas_match:
                data['parking_spots'] = int(vagas_match.group(1))

            # Área - VivaReal usa floorSize.value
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

