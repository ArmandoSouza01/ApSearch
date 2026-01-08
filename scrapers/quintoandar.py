from scrapers.base_scraper import BaseScraper
from scrapers.utils import find_all_possible_listings
from typing import List, Dict, Optional
import logging
import re
import json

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
            
            soup = self.get_page(url, use_selenium=True)
            if not soup:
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

                logger.info(f"Após filtragem local: {len(properties)} propriedades")
                return properties

            # FALLBACK: HTML scraping se JSON-LD falhar
            logger.warning("JSON-LD não retornou resultados, tentando HTML scraping...")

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
        # QuintoAndar usa formato: /alugar/imovel/cidade-estado-brasil/tipo/filtros-como-slugs
        # Garante formato cidade-estado-brasil
        if not '-brasil' in city.lower():
            if not '-' in city or not city.split('-')[-1].isalpha() or len(city.split('-')[-1]) != 2:
                city = f"{city}-sp-brasil"
            else:
                city = f"{city}-brasil"

        base = f"{self.base_url}/alugar/imovel/{city}/{property_type}"

        # QuintoAndar usa SLUGS na URL, não query parameters
        # Formato: /1-quartos, /2-quartos, /q-ate-2000, etc.
        slugs = []

        # Filtro de quartos: /1-quartos, /2-quartos, etc.
        if filters.get('quartos'):
            quartos = filters['quartos']
            # QuintoAndar usa plural "quartos" mesmo para 1
            slugs.append(f"{quartos}-quartos")

        # Filtro de preço máximo: /q-ate-VALOR
        # QuintoAndar usa faixas predefinidas: até 1500, até 2000, até 2500, etc.
        if filters.get('precoTotalMaximo'):
            preco_max = int(filters['precoTotalMaximo'])
            # Arredonda para a faixa mais próxima (500, 1000, 1500, 2000, etc.)
            if preco_max <= 1500:
                faixa = 1500
            elif preco_max <= 2000:
                faixa = 2000
            elif preco_max <= 2500:
                faixa = 2500
            elif preco_max <= 3000:
                faixa = 3000
            elif preco_max <= 3500:
                faixa = 3500
            elif preco_max <= 4000:
                faixa = 4000
            elif preco_max <= 4500:
                faixa = 4500
            elif preco_max <= 5000:
                faixa = 5000
            else:
                # Para valores acima de 5000, usa múltiplos de 1000
                faixa = ((preco_max + 999) // 1000) * 1000

            slugs.append(f"q-ate-{faixa}")

        # Adiciona slugs à URL
        if slugs:
            base += "/" + "/".join(slugs)

        logger.info(f"QuintoAndar URL construída: {base}")
        logger.info(f"Filtros aplicados: {filters}")
        logger.info(f"Slugs gerados: {slugs}")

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
                logger.debug(f"Texto de preço extraído do elemento: '{price_text}'")
                extracted_price = self.extract_number(price_text)
                logger.debug(f"Preço parseado: {extracted_price}")
                data['price'] = extracted_price

            # Tenta buscar por padrão R$ no texto (sempre tenta)
            if not data.get('price'):
                text = element.get_text()
                price_match = re.search(r'R\$\s*([\d.,]+)', text)
                if price_match:
                    raw_match = price_match.group(1)
                    logger.debug(f"Regex encontrou preço: '{raw_match}'")
                    extracted_price = self.extract_number(raw_match)
                    logger.debug(f"Regex preço parseado: {extracted_price}")
                    data['price'] = extracted_price
            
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

    def _matches_filters(self, prop_data: Dict, filters: Dict) -> bool:
        """
        Verifica se a propriedade corresponde aos filtros aplicados
        Necessário porque QuintoAndar usa faixas de preço que podem incluir valores acima do desejado
        """
        # Filtro de quartos (mínimo)
        if filters.get('quartos') or filters.get('quartosMinimo'):
            quartos_filter = filters.get('quartos') or filters.get('quartosMinimo')
            quartos_prop = prop_data.get('bedrooms')
            if quartos_prop and quartos_prop < quartos_filter:
                logger.debug(f"Filtrado por quartos: tem {quartos_prop}, mínimo={quartos_filter}")
                return False

        # Filtro de preço máximo
        if filters.get('precoTotalMaximo'):
            preco_max = filters['precoTotalMaximo']
            preco_prop = prop_data.get('price')
            if preco_prop and preco_prop > preco_max:
                logger.debug(f"Filtrado por preço: R$ {preco_prop} > R$ {preco_max}")
                return False

        # Filtro de preço mínimo
        if filters.get('precoTotalMinimo'):
            preco_min = filters['precoTotalMinimo']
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
        QuintoAndar embeds structured data in <script type="application/ld+json">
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

                    # QuintoAndar pode usar @type: "ItemList" ou "Product" ou "Apartment"
                    if isinstance(data, dict):
                        # Trata ItemList (lista de resultados)
                        if data.get('@type') == 'ItemList':
                            items = data.get('itemListElement', [])
                            logger.info(f"Encontrado ItemList com {len(items)} itens")
                            for item in items:
                                prop_data = self._parse_json_ld_item(item)
                                if prop_data:
                                    properties.append(prop_data)

                        # Trata item individual (Product, Apartment, RealEstateListing)
                        elif data.get('@type') in ['Product', 'Apartment', 'RealEstateListing', 'Place']:
                            prop_data = self._parse_json_ld_item(data)
                            if prop_data:
                                properties.append(prop_data)

                    elif isinstance(data, list):
                        # Array de objetos JSON-LD
                        for item in data:
                            if item.get('@type') in ['Product', 'Apartment', 'RealEstateListing', 'ItemList']:
                                if item.get('@type') == 'ItemList':
                                    for sub_item in item.get('itemListElement', []):
                                        prop_data = self._parse_json_ld_item(sub_item)
                                        if prop_data:
                                            properties.append(prop_data)
                                else:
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
        Parseia um item individual do JSON-LD
        Retorna dicionário normalizado ou None
        """
        try:
            data = {}

            # Link/URL
            url = item.get('url') or item.get('@id')
            if url:
                data['link'] = url if url.startswith('http') else self.base_url + url

            # Preço - múltiplos formatos possíveis
            # Schema.org: offers.price ou priceSpecification

            # Formato 1: potentialAction.price (QuintoAndar usa esse)
            potential_action = item.get('potentialAction', {})
            if isinstance(potential_action, dict):
                price = potential_action.get('price')
                if price:
                    try:
                        data['price'] = float(price)
                        logger.debug(f"JSON-LD preço (potentialAction): {data['price']}")
                    except (ValueError, TypeError):
                        data['price'] = self.extract_number(str(price))
                        logger.debug(f"JSON-LD preço (potentialAction parseado): {data['price']}")

            # Formato 2: offers.price
            if not data.get('price'):
                offers = item.get('offers', {})
                if isinstance(offers, dict):
                    price = offers.get('price') or offers.get('priceSpecification', {}).get('price')
                    if price:
                        try:
                            data['price'] = float(price)
                            logger.debug(f"JSON-LD preço (offers): {data['price']}")
                        except (ValueError, TypeError):
                            data['price'] = self.extract_number(str(price))
                            logger.debug(f"JSON-LD preço (offers parseado): {data['price']}")

            # Formato 3: propriedade 'price' direta
            if not data.get('price') and item.get('price'):
                try:
                    data['price'] = float(item['price'])
                except:
                    data['price'] = self.extract_number(str(item['price']))

            # Endereço
            address = item.get('address', {})
            if isinstance(address, dict):
                street = address.get('streetAddress', '')
                neighborhood = address.get('addressLocality', '')
                city = address.get('addressRegion', '')
                state = address.get('addressCountry', '')

                data['address'] = f"{street}, {neighborhood}".strip(', ')
                data['neighborhood'] = neighborhood
                data['city'] = city
                data['state'] = state
            elif isinstance(address, str):
                data['address'] = address

            # Nome/Título
            name = item.get('name') or item.get('title')
            if name:
                data['description'] = name

            # Características - pode estar em diferentes lugares
            # Schema.org: numberOfRooms, floorSize
            bedrooms = item.get('numberOfRooms') or item.get('bedrooms')
            if bedrooms:
                data['bedrooms'] = int(bedrooms)

            bathrooms = item.get('numberOfBathroomsTotal') or item.get('bathrooms')
            if bathrooms:
                data['bathrooms'] = int(bathrooms)

            area = item.get('floorSize', {})
            if isinstance(area, dict):
                area_value = area.get('value')
                if area_value:
                    data['area'] = float(area_value)
            elif area:
                try:
                    data['area'] = float(area)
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

