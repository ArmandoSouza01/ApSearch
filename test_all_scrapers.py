import sys
sys.path.insert(0, '.')

from services.scraper_service import ScraperService
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

service = ScraperService()

# Parâmetros de teste
city = 'santos-sp'
property_type = 'apartamento'
transaction_type = 'aluguel'
filters = {
    'quartos': 1,
    'quartosMinimo': 1,
    'banheiros': 1,
    'banheirosMinimo': 1,
    'vagas': 0,
    'precoTotalMinimo': 0,
    'precoTotalMaximo': 4500,
    'areaMinima': 0,
    'areaMaxima': 1000
}

sites = ['zapimoveis', 'vivareal', 'imovelweb', 'quintoandar', 'loft', 'r3imoveis', 'chavesnamao']

print("=" * 80)
print("TESTANDO TODOS OS SCRAPERS")
print("=" * 80)
print(f"Cidade: {city}")
print(f"Tipo: {property_type}")
print(f"Filtros: {filters}")
print(f"Sites: {sites}")
print("=" * 80)

results = service.scrape_all(
    city=city,
    property_type=property_type,
    transaction_type=transaction_type,
    sites=sites,
    **filters
)

print("\n" + "=" * 80)
print("RESULTADOS FINAIS")
print("=" * 80)
print(f"Total encontrado: {results['total_found']}")
print(f"Total salvo: {results['total_saved']}")
print(f"Total atualizado: {results['total_updated']}")
print("\nPor site:")
for site, stats in results['by_site'].items():
    print(f"  {site}:")
    print(f"    Encontrados: {stats.get('found', 0)}")
    print(f"    Salvos: {stats.get('saved', 0)}")
    print(f"    Atualizados: {stats.get('updated', 0)}")
    if stats.get('error'):
        print(f"    ERRO: {stats['error']}")

print("=" * 80)

