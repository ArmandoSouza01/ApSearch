from flask import Flask, render_template, request, jsonify
from database.init_db import init_database, get_session
from models.property import Property
from services.scraper_service import ScraperService
from services.cep_service import CEPService
from config import Config
from sqlalchemy import func, and_, or_, distinct
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = Config.SECRET_KEY

# Inicializa o banco de dados na startup
init_database()

scraper_service = ScraperService()

@app.route('/')
def index():
    """Página principal do frontend"""
    return render_template('index.html')

@app.route('/api/cep/<cep>', methods=['GET'])
def buscar_cep(cep):
    """Endpoint para buscar informações de CEP"""
    try:
        dados = CEPService.buscar_cep(cep)
        if dados:
            # Normaliza cidade para formato usado nos sites
            cidade_normalizada = CEPService.normalizar_cidade(
                dados['cidade'], 
                dados['estado']
            )
            dados['cidade_normalizada'] = cidade_normalizada
            return jsonify(dados), 200
        else:
            return jsonify({'error': 'CEP não encontrado'}), 404
    except Exception as e:
        logger.error(f"Erro ao buscar CEP: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/scrape', methods=['POST'])
def scrape():
    """Endpoint para iniciar o scraping"""
    try:
        data = request.get_json() or {}
        
        city = data.get('city')
        if not city:
            return jsonify({'error': 'Parâmetro "city" é obrigatório'}), 400
        
        # Normaliza cidade para formato correto (cidade-estado)
        # Se já está no formato correto, mantém; senão, tenta normalizar
        if '-' in city and len(city.split('-')[-1]) == 2:
            # Já está no formato cidade-estado
            city_normalized = city.lower().strip()
        else:
            # Normaliza cidade
            city_normalized = CEPService.normalizar_cidade(city)
            # Se não tem estado, assume SP (pode ser melhorado)
            if '-' not in city_normalized or len(city_normalized.split('-')[-1]) != 2:
                city_normalized = f"{city_normalized}-sp"
        
        logger.info(f"Cidade original: {city}, Normalizada: {city_normalized}")
        
        property_type = data.get('property_type', 'apartamento')
        transaction_type = data.get('transaction_type', 'aluguel')
        sites = data.get('sites')  # Lista de sites ou None para todos
        
        # Filtros
        filters = {
            'quartos': data.get('quartos'),
            'banheiros': data.get('banheiros'),
            'vagas': data.get('vagas'),
            'precoTotalMinimo': data.get('preco_minimo'),
            'precoTotalMaximo': data.get('preco_maximo'),
            'areaMinima': data.get('area_minima'),
            'areaMaxima': data.get('area_maxima')
        }
        
        # Remove filtros None
        filters = {k: v for k, v in filters.items() if v is not None}
        
        logger.info(f"Iniciando scraping para {city}...")
        
        # Executa scraping com cidade normalizada
        stats = scraper_service.scrape_all(
            city=city_normalized,
            property_type=property_type,
            transaction_type=transaction_type,
            sites=sites,
            **filters
        )
        
        return jsonify({
            'message': 'Scraping concluído com sucesso',
            'stats': stats
        }), 200
        
    except Exception as e:
        logger.error(f"Erro no scraping: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/properties', methods=['GET'])
def get_properties():
    """Endpoint para listar imóveis com filtros"""
    try:
        session = get_session()
        
        # Filtros da query string
        filters = {}
        
        # Filtro por site
        site = request.args.get('site')
        if site:
            filters['site_origin'] = site
        
        # Filtro por cidade
        city = request.args.get('city')
        if city:
            filters['city'] = city
        
        # Filtro por bairro
        neighborhood = request.args.get('neighborhood')
        if neighborhood:
            filters['neighborhood'] = neighborhood
        
        # Filtro por quartos
        bedrooms = request.args.get('bedrooms', type=int)
        if bedrooms:
            filters['bedrooms'] = bedrooms
        
        # Filtro por banheiros
        bathrooms = request.args.get('bathrooms', type=int)
        if bathrooms:
            filters['bathrooms'] = bathrooms
        
        # Filtro por vagas
        parking = request.args.get('parking', type=int)
        if parking:
            filters['parking_spots'] = parking
        
        # Filtro de preço
        price_min = request.args.get('price_min', type=float)
        price_max = request.args.get('price_max', type=float)
        
        # Filtro de área
        area_min = request.args.get('area_min', type=float)
        area_max = request.args.get('area_max', type=float)
        
        # Filtro de preço total (aluguel + condomínio + IPTU)
        total_min = request.args.get('total_min', type=float)
        total_max = request.args.get('total_max', type=float)
        
        # Busca por endereço
        search = request.args.get('search')
        
        # Ordenação
        sort_by = request.args.get('sort', 'created_at')
        sort_order = request.args.get('order', 'desc')
        
        # Paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 100, type=int)  # Aumentado para 100
        
        # Constrói query
        query = session.query(Property)
        
        # Aplica filtros simples
        for key, value in filters.items():
            query = query.filter(getattr(Property, key) == value)
        
        # Filtro de preço
        if price_min:
            query = query.filter(Property.price >= price_min)
        if price_max:
            query = query.filter(Property.price <= price_max)
        
        # Filtro de área
        if area_min:
            query = query.filter(Property.area >= area_min)
        if area_max:
            query = query.filter(Property.area <= area_max)
        
        # Filtro de preço total
        if total_min or total_max:
            # Calcula preço total usando expressão SQL
            total_expr = func.coalesce(Property.price, 0) + \
                         func.coalesce(Property.condominium, 0) + \
                         func.coalesce(Property.iptu, 0)
            
            if total_min:
                query = query.filter(total_expr >= total_min)
            if total_max:
                query = query.filter(total_expr <= total_max)
        
        # Busca por endereço
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Property.address.ilike(search_term),
                    Property.neighborhood.ilike(search_term),
                    Property.city.ilike(search_term)
                )
            )
        
        # Remove duplicatas ANTES de ordenar: agrupa por link e pega o mais recente
        # Usa subquery para pegar apenas um registro por link
        subquery = session.query(
            Property.link,
            func.max(Property.id).label('max_id')
        ).group_by(Property.link).subquery()
        
        query = query.join(
            subquery,
            and_(
                Property.link == subquery.c.link,
                Property.id == subquery.c.max_id
            )
        )
        
        # Ordenação (após remover duplicatas)
        if hasattr(Property, sort_by):
            sort_column = getattr(Property, sort_by)
            if sort_order == 'desc':
                query = query.order_by(sort_column.desc())
            else:
                query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(Property.created_at.desc())
        
        # Conta total após remover duplicatas
        total = query.count()
        
        # Paginação
        properties = query.offset((page - 1) * per_page).limit(per_page).all()
        
        # Converte para dicionários
        properties_data = [prop.to_dict() for prop in properties]
        
        session.close()
        
        return jsonify({
            'properties': properties_data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Erro ao buscar propriedades: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/properties/<int:property_id>', methods=['GET'])
def get_property(property_id):
    """Endpoint para obter detalhes de um imóvel"""
    try:
        session = get_session()
        property_obj = session.query(Property).filter_by(id=property_id).first()
        
        if not property_obj:
            session.close()
            return jsonify({'error': 'Imóvel não encontrado'}), 404
        
        data = property_obj.to_dict()
        session.close()
        
        return jsonify(data), 200
        
    except Exception as e:
        logger.error(f"Erro ao buscar propriedade: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/properties/<int:property_id>', methods=['DELETE'])
def delete_property(property_id):
    """Endpoint para deletar um imóvel"""
    try:
        session = get_session()
        property_obj = session.query(Property).filter_by(id=property_id).first()
        
        if not property_obj:
            session.close()
            return jsonify({'error': 'Imóvel não encontrado'}), 404
        
        session.delete(property_obj)
        session.commit()
        session.close()
        
        return jsonify({'message': 'Imóvel deletado com sucesso'}), 200
        
    except Exception as e:
        logger.error(f"Erro ao deletar propriedade: {e}")
        session.rollback()
        session.close()
        return jsonify({'error': str(e)}), 500

@app.route('/api/properties', methods=['DELETE'])
def delete_all_properties():
    """Endpoint para deletar todos os imóveis"""
    try:
        session = get_session()
        count = session.query(Property).count()
        session.query(Property).delete()
        session.commit()
        session.close()
        
        return jsonify({'message': f'{count} imóveis deletados com sucesso'}), 200
        
    except Exception as e:
        logger.error(f"Erro ao deletar todos os imóveis: {e}")
        session.rollback()
        session.close()
        return jsonify({'error': str(e)}), 500

@app.route('/api/properties/<int:property_id>/favorite', methods=['PUT'])
def toggle_favorite(property_id):
    """Endpoint para favoritar/desfavoritar um imóvel"""
    session = None
    try:
        session = get_session()
        property_obj = session.query(Property).filter_by(id=property_id).first()
        
        if not property_obj:
            if session:
                session.close()
            return jsonify({'error': 'Imóvel não encontrado'}), 404
        
        data = request.get_json() or {}
        favorite = data.get('favorite', not bool(property_obj.favorite))
        
        property_obj.favorite = 1 if favorite else 0
        session.commit()
        
        result = {'message': 'Favorito atualizado', 'favorite': bool(property_obj.favorite)}
        session.close()
        session = None
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Erro ao atualizar favorito: {e}")
        import traceback
        logger.error(traceback.format_exc())
        if session:
            session.rollback()
            session.close()
        return jsonify({'error': str(e)}), 500

@app.route('/api/properties/<int:property_id>/notes', methods=['PUT'])
def update_notes(property_id):
    """Endpoint para atualizar observações de um imóvel"""
    session = None
    try:
        session = get_session()
        property_obj = session.query(Property).filter_by(id=property_id).first()
        
        if not property_obj:
            if session:
                session.close()
            return jsonify({'error': 'Imóvel não encontrado'}), 404
        
        data = request.get_json() or {}
        notes = data.get('notes', '')
        
        property_obj.notes = notes
        session.commit()
        
        result = {'message': 'Observações atualizadas', 'notes': notes}
        session.close()
        session = None
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Erro ao atualizar observações: {e}")
        import traceback
        logger.error(traceback.format_exc())
        if session:
            session.rollback()
            session.close()
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Endpoint para obter estatísticas dos imóveis"""
    try:
        session = get_session()
        
        # Remove duplicatas para estatísticas
        subquery = session.query(
            Property.link,
            func.max(Property.id).label('max_id')
        ).group_by(Property.link).subquery()
        
        query_stats = session.query(Property).join(
            subquery,
            and_(
                Property.link == subquery.c.link,
                Property.id == subquery.c.max_id
            )
        )
        
        # Estatísticas gerais (sem duplicatas)
        total = query_stats.count()
        
        # Preço médio, mínimo e máximo usando total_price (aluguel + condomínio + IPTU + água + luz + outras taxas)
        # Calcula total_price para cada propriedade
        total_price_expr = func.coalesce(Property.price, 0) + \
                          func.coalesce(Property.condominium, 0) + \
                          func.coalesce(Property.iptu, 0) + \
                          func.coalesce(Property.water, 0) + \
                          func.coalesce(Property.electricity, 0) + \
                          func.coalesce(Property.other_fees, 0)
        
        # Usa subquery para calcular estatísticas com total_price
        stats_subquery = session.query(
            total_price_expr.label('total_price')
        ).select_from(
            query_stats.subquery()
        ).subquery()
        
        avg_price = session.query(func.avg(stats_subquery.c.total_price)).scalar() or 0
        min_price = session.query(func.min(stats_subquery.c.total_price)).scalar() or 0
        max_price = session.query(func.max(stats_subquery.c.total_price)).scalar() or 0
        
        # Área média
        avg_area = session.query(func.avg(Property.area)).scalar() or 0
        
        # Por site (usando total_price e sem duplicatas)
        by_site = {}
        sites = session.query(Property.site_origin).distinct().all()
        for (site,) in sites:
            site_query = query_stats.filter(Property.site_origin == site)
            count = site_query.count()
            site_total_expr = func.coalesce(Property.price, 0) + \
                             func.coalesce(Property.condominium, 0) + \
                             func.coalesce(Property.iptu, 0)
            # Calcula média usando subquery com total_price completo
            site_total_expr = func.coalesce(Property.price, 0) + \
                             func.coalesce(Property.condominium, 0) + \
                             func.coalesce(Property.iptu, 0) + \
                             func.coalesce(Property.water, 0) + \
                             func.coalesce(Property.electricity, 0) + \
                             func.coalesce(Property.other_fees, 0)
            site_stats = session.query(site_total_expr.label('total')).filter(
                Property.site_origin == site
            ).join(
                subquery,
                and_(
                    Property.link == subquery.c.link,
                    Property.id == subquery.c.max_id
                )
            ).subquery()
            avg = session.query(func.avg(site_stats.c.total)).scalar() or 0
            by_site[site] = {
                'count': count,
                'avg_price': round(avg, 2)
            }
        
        # Por cidade (usando total_price e sem duplicatas)
        by_city = {}
        cities = session.query(Property.city).distinct().all()
        for (city,) in cities:
            city_query = query_stats.filter(Property.city == city)
            count = city_query.count()
            city_total_expr = func.coalesce(Property.price, 0) + \
                             func.coalesce(Property.condominium, 0) + \
                             func.coalesce(Property.iptu, 0)
            # Calcula média usando subquery com total_price completo
            city_total_expr = func.coalesce(Property.price, 0) + \
                             func.coalesce(Property.condominium, 0) + \
                             func.coalesce(Property.iptu, 0) + \
                             func.coalesce(Property.water, 0) + \
                             func.coalesce(Property.electricity, 0) + \
                             func.coalesce(Property.other_fees, 0)
            city_stats = session.query(city_total_expr.label('total')).filter(
                Property.city == city
            ).join(
                subquery,
                and_(
                    Property.link == subquery.c.link,
                    Property.id == subquery.c.max_id
                )
            ).subquery()
            avg = session.query(func.avg(city_stats.c.total)).scalar() or 0
            by_city[city] = {
                'count': count,
                'avg_price': round(avg, 2)
            }
        
        session.close()
        
        return jsonify({
            'total': total,
            'avg_price': round(avg_price, 2),
            'min_price': round(min_price, 2),
            'max_price': round(max_price, 2),
            'avg_area': round(avg_area, 2),
            'by_site': by_site,
            'by_city': by_city
        }), 200
        
    except Exception as e:
        logger.error(f"Erro ao buscar estatísticas: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/sites', methods=['GET'])
def get_sites():
    """Retorna lista de sites disponíveis"""
    sites = scraper_service.get_available_sites()
    return jsonify({'sites': sites}), 200

if __name__ == '__main__':
    app.run(debug=Config.DEBUG, host='0.0.0.0', port=5000)

