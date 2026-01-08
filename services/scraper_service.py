from scrapers.zapimoveis import ZapImoveisScraper
from scrapers.vivareal import VivaRealScraper
from scrapers.imovelweb import ImovelWebScraper
from scrapers.quintoandar import QuintoAndarScraper
from scrapers.loft import LoftScraper
from scrapers.r3imoveis import R3ImoveisScraper
from scrapers.chavesnamao import ChavesNaMaoScraper
from scrapers.rodaimoveis import RodaImoveisScraper
from scrapers.familiaimoveis import FamiliaImoveisScraper
from scrapers.primesantos import PrimeSantosScraper
from scrapers.mgfimoveis import MgfImoveisScraper
from scrapers.acheisantos import AcheiSantosScraper
from scrapers.kasaimoveis import KasaImoveisScraper
from scrapers.invistaii import InvistaIIScraper
from scrapers.cferreira import CFerreiraScraper
from database.init_db import get_session
from models.property import Property
import json
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

class ScraperService:
    """Serviço para orquestrar todos os scrapers"""
    
    def __init__(self):
        self.scrapers = {
            'zapimoveis': ZapImoveisScraper(),
            'vivareal': VivaRealScraper(),
            'imovelweb': ImovelWebScraper(),
            'quintoandar': QuintoAndarScraper(),
            'loft': LoftScraper(),
            'r3imoveis': R3ImoveisScraper(),
            'chavesnamao': ChavesNaMaoScraper(),
            'rodaimoveis': RodaImoveisScraper(),
            'familiaimoveis': FamiliaImoveisScraper(),
            'primesantos': PrimeSantosScraper(),
            'mgfimoveis': MgfImoveisScraper(),
            'acheisantos': AcheiSantosScraper(),
            'kasaimoveis': KasaImoveisScraper(),
            'invistaii': InvistaIIScraper(),
            'cferreira': CFerreiraScraper()
        }
    
    def scrape_all(self, city: str, property_type: str = 'apartamento', 
                   transaction_type: str = 'aluguel', sites: List[str] = None, **filters) -> Dict:
        """
        Executa scraping em todos os sites ou nos sites especificados
        
        Args:
            city: Cidade para buscar
            property_type: Tipo de propriedade
            transaction_type: Tipo de transação
            sites: Lista de sites para fazer scraping (None = todos)
            **filters: Filtros adicionais
        
        Returns:
            Dicionário com estatísticas do scraping
        """
        if sites is None:
            sites = list(self.scrapers.keys())
        
        all_properties = []
        stats = {
            'total_found': 0,
            'total_saved': 0,
            'total_updated': 0,
            'by_site': {}
        }
        
        session = get_session()
        
        try:
            for site_name in sites:
                if site_name not in self.scrapers:
                    logger.warning(f"Scraper não encontrado: {site_name}")
                    continue
                
                scraper = self.scrapers[site_name]
                logger.info(f"Iniciando scraping do {site_name}...")
                
                try:
                    properties = scraper.scrape(city, property_type, transaction_type, **filters)
                    logger.info(f"{site_name}: {len(properties)} imóveis encontrados pelo scraper")
                    
                    # Filtra propriedades por preço ANTES de processar
                    preco_max = filters.get('precoTotalMaximo') or filters.get('precoMaximo')
                    preco_min = filters.get('precoTotalMinimo') or filters.get('precoMinimo', 0)
                    
                    properties_filtered = []
                    for prop in properties:
                        prop_price = prop.get('price', 0) or 0
                        
                        # Calcula total_price se não tiver (price + condominium + iptu + etc)
                        if not prop.get('total_price'):
                            total = prop_price
                            if prop.get('condominium'):
                                total += prop.get('condominium', 0)
                            if prop.get('iptu'):
                                total += prop.get('iptu', 0)
                            if prop.get('water'):
                                total += prop.get('water', 0)
                            if prop.get('electricity'):
                                total += prop.get('electricity', 0)
                            if prop.get('other_fees'):
                                total += prop.get('other_fees', 0)
                            prop['total_price'] = total
                        
                        # Usa total_price para validação
                        price_to_check = prop.get('total_price', prop_price)
                        
                        # Valida preço mínimo
                        if preco_min and price_to_check and price_to_check < preco_min:
                            logger.debug(f"{site_name}: Imóvel pulado - preço {price_to_check:.2f} abaixo do mínimo {preco_min}")
                            continue
                        
                        # Valida preço máximo
                        if preco_max and price_to_check and price_to_check > preco_max:
                            logger.info(f"{site_name}: Imóvel FILTRADO - preço R$ {price_to_check:.2f} acima do máximo R$ {preco_max}")
                            continue
                        
                        properties_filtered.append(prop)
                    
                    logger.info(f"{site_name}: {len(properties_filtered)} imóveis após filtrar por preço (min: {preco_min}, max: {preco_max})")
                    
                    stats['by_site'][site_name] = {
                        'found': len(properties),
                        'filtered': len(properties_filtered),
                        'saved': 0,
                        'updated': 0
                    }
                    
                    for idx, prop_data in enumerate(properties_filtered):
                        logger.debug(f"{site_name}: Processando imóvel {idx+1}/{len(properties)}")
                        try:
                            # Valida campos obrigatórios
                            if not prop_data.get('link'):
                                logger.warning(f"{site_name}: Imóvel {idx+1} sem link, pulando...")
                                continue
                            
                            # Preço - validação mais flexível, mas tenta extrair se não tiver
                            price_value = prop_data.get('price')
                            
                            # Se não tem preço, tenta extrair do texto do elemento
                            if price_value is None or price_value == 0:
                                # Tenta buscar preço em qualquer texto disponível
                                element_text = prop_data.get('description', '') + ' ' + prop_data.get('address', '')
                                if 'R$' in element_text:
                                    import re
                                    price_match = re.search(r'R\$\s*([\d.,]+)', element_text)
                                    if price_match:
                                        price_value = scraper.extract_number(price_match.group(1))
                                        if price_value and price_value > 0:
                                            prop_data['price'] = price_value
                                            logger.info(f"{site_name}: Preço extraído do texto: {price_value}")
                            
                            # Se ainda não tem preço válido, mas tem link, aceita com preço padrão baixo
                            if (price_value is None or price_value == 0) and prop_data.get('link'):
                                logger.warning(f"{site_name}: Imóvel {idx+1} sem preço válido, mas com link. Usando preço temporário 1.0")
                                prop_data['price'] = 1.0  # Preço temporário para permitir salvamento
                            
                            # Se ainda não tem preço E não tem link, pula
                            if (not prop_data.get('price') or prop_data.get('price') == 0) and not prop_data.get('link'):
                                logger.warning(f"{site_name}: Imóvel {idx+1} sem preço e sem link, pulando...")
                                continue
                            
                            # Garante que price é float
                            try:
                                price_float = float(prop_data.get('price', 0))
                                # Valida se preço é muito grande (provavelmente erro de extração)
                                if price_float > 1000000:
                                    logger.warning(f"{site_name}: Imóvel {idx+1} com preço suspeito (muito alto): {price_float}")
                                    # Tenta dividir por 1000 se for muito grande
                                    if price_float > 10000000:
                                        price_float = price_float / 1000
                                        logger.info(f"{site_name}: Preço corrigido de {prop_data.get('price')} para {price_float}")
                                prop_data['price'] = price_float
                            except (ValueError, TypeError) as e:
                                logger.warning(f"{site_name}: Imóvel {idx+1} com preço inválido: {prop_data.get('price')} (erro: {e})")
                                if prop_data.get('link'):
                                    prop_data['price'] = 1.0  # Preço temporário
                                else:
                                    continue
                            
                            if not prop_data.get('address'):
                                prop_data['address'] = 'Endereço não informado'
                            
                            if not prop_data.get('state'):
                                # Tenta extrair do city ou usa padrão
                                if '-' in prop_data.get('city', ''):
                                    parts = prop_data['city'].split('-')
                                    if len(parts) >= 2:
                                        prop_data['state'] = parts[-1].strip().upper()[:2]
                                if not prop_data.get('state'):
                                    prop_data['state'] = 'SP'  # Padrão
                            
                            if not prop_data.get('city'):
                                # Tenta extrair do address ou usa padrão
                                if prop_data.get('address') and prop_data['address'] != 'Endereço não informado':
                                    # Tenta extrair cidade do endereço
                                    parts = prop_data['address'].split(',')
                                    if len(parts) >= 2:
                                        city_part = parts[-1].strip()
                                        if '-' in city_part:
                                            prop_data['city'] = city_part.split('-')[0].strip()
                                        else:
                                            prop_data['city'] = city_part
                                if not prop_data.get('city'):
                                    prop_data['city'] = 'Cidade não informada'
                            
                            # Garante site_origin
                            if not prop_data.get('site_origin'):
                                prop_data['site_origin'] = site_name
                            
                            # Verifica se já existe (por link primeiro)
                            existing = session.query(Property).filter_by(link=prop_data['link']).first()
                            
                            # Se não encontrou por link, verifica por endereço + preço similar (dentro de 5%)
                            if not existing and prop_data.get('address') and prop_data.get('price'):
                                similar_props = session.query(Property).filter(
                                    Property.address == prop_data['address'],
                                    Property.price.between(
                                        prop_data['price'] * 0.95,
                                        prop_data['price'] * 1.05
                                    )
                                ).all()
                                
                                if similar_props:
                                    existing = similar_props[0]  # Pega o primeiro similar
                            
                            if existing:
                                # Atualiza propriedade existente
                                for key, value in prop_data.items():
                                    if key == 'photos':
                                        # Converte lista para JSON string
                                        if isinstance(value, list):
                                            setattr(existing, key, json.dumps(value))
                                        else:
                                            setattr(existing, key, value)
                                    elif hasattr(existing, key):
                                        setattr(existing, key, value)
                                
                                session.commit()
                                stats['by_site'][site_name]['updated'] += 1
                                stats['total_updated'] += 1
                            else:
                                # Cria nova propriedade
                                if 'photos' in prop_data and isinstance(prop_data['photos'], list):
                                    prop_data['photos'] = json.dumps(prop_data['photos'])
                                
                                # Garante que campos opcionais não causem erro
                                prop_data.setdefault('favorite', 0)
                                prop_data.setdefault('water', None)
                                prop_data.setdefault('electricity', None)
                                prop_data.setdefault('other_fees', None)
                                prop_data.setdefault('notes', None)
                                prop_data.setdefault('condominium', None)
                                prop_data.setdefault('iptu', None)
                                prop_data.setdefault('neighborhood', None)
                                prop_data.setdefault('bedrooms', None)
                                prop_data.setdefault('bathrooms', None)
                                prop_data.setdefault('parking_spots', None)
                                prop_data.setdefault('area', None)
                                prop_data.setdefault('description', None)
                                
                                # Remove campos que não existem no modelo
                                valid_fields = {k: v for k, v in prop_data.items() 
                                              if hasattr(Property, k)}
                                
                                try:
                                    # Valida campos obrigatórios antes de criar
                                    required_fields = ['site_origin', 'price', 'address', 'city', 'state', 'link']
                                    missing_fields = [f for f in required_fields if f not in valid_fields or valid_fields[f] is None]
                                    if missing_fields:
                                        logger.warning(f"{site_name}: Imóvel {idx+1} faltando campos obrigatórios: {missing_fields}")
                                        continue
                                    
                                    new_property = Property(**valid_fields)
                                    session.add(new_property)
                                    session.commit()
                                    stats['by_site'][site_name]['saved'] += 1
                                    stats['total_saved'] += 1
                                    logger.info(f"{site_name}: ✓ Imóvel {idx+1}/{len(properties)} salvo - {prop_data.get('address', 'Sem endereço')[:50]} - R$ {prop_data.get('price', 0):.2f}")
                                except Exception as save_error:
                                    logger.error(f"{site_name}: ✗ Erro ao criar Property {idx+1}/{len(properties)}: {save_error}")
                                    logger.error(f"Campos presentes: {list(valid_fields.keys())}")
                                    logger.error(f"Valores: {dict((k, str(v)[:100]) for k, v in valid_fields.items())}")
                                    import traceback
                                    logger.error(traceback.format_exc())
                                    session.rollback()
                                    # Continua processando outros imóveis
                                    continue
                            
                            all_properties.append(prop_data)
                            
                        except Exception as e:
                            logger.error(f"Erro ao salvar propriedade do {site_name}: {e}")
                            logger.error(f"Dados da propriedade: {prop_data}")
                            import traceback
                            logger.error(traceback.format_exc())
                            session.rollback()
                            continue
                    
                    stats['total_found'] += len(properties_filtered)
                    logger.info(f"Scraping do {site_name} concluído: {len(properties)} imóveis encontrados, {len(properties_filtered)} dentro do filtro de preço")
                    
                except Exception as e:
                    logger.error(f"Erro no scraping do {site_name}: {e}")
                    stats['by_site'][site_name] = {
                        'found': 0,
                        'saved': 0,
                        'updated': 0,
                        'error': str(e)
                    }
        
        finally:
            session.close()
        
        return stats
    
    def get_available_sites(self) -> List[str]:
        """Retorna lista de sites disponíveis"""
        return list(self.scrapers.keys())

