import sys
sys.path.insert(0, '.')

from services.scraper_service import ScraperService
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

print("=" * 80)
print("TESTE COMPLETO DO SCRAPER FAMILIA IMOVEIS")
print("=" * 80)

service = ScraperService()

# Verifica se esta registrado
if 'familiaimoveis' not in service.scrapers:
    print("ERRO: Familia Imoveis nao esta registrado!")
    sys.exit(1)

print("OK: Familia Imoveis esta registrado no servico")

# Parametros de teste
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

print(f"\nParametros:")
print(f"  Cidade: {city}")
print(f"  Tipo: {property_type}")
print(f"  Filtros: {filters}")

print(f"\n{'=' * 80}")
print("Executando scraping...")
print("=" * 80)

# Testa scraping apenas do Familia Imoveis
results = service.scrape_all(
    city=city,
    property_type=property_type,
    transaction_type=transaction_type,
    sites=['familiaimoveis'],
    **filters
)

print(f"\n{'=' * 80}")
print("RESULTADOS")
print("=" * 80)
print(f"Total encontrado: {results['total_found']}")
print(f"Total salvo: {results['total_saved']}")
print(f"Total atualizado: {results['total_updated']}")

if 'familiaimoveis' in results['by_site']:
    stats = results['by_site']['familiaimoveis']
    print(f"\nFamilia Imoveis:")
    print(f"  Encontrados: {stats.get('found', 0)}")
    print(f"  Salvos: {stats.get('saved', 0)}")
    print(f"  Atualizados: {stats.get('updated', 0)}")
    if stats.get('error'):
        print(f"  ERRO: {stats['error']}")

print(f"\n{'=' * 80}")
print("TESTE CONCLUIDO")
print("=" * 80)

if results['total_found'] > 0:
    print("OK: Scraper esta funcionando corretamente!")
    sys.exit(0)
else:
    print("AVISO: Nenhum imovel foi encontrado. Verifique os logs acima.")
    sys.exit(1)

