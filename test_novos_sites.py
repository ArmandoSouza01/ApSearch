import sys
sys.path.insert(0, '.')

from services.scraper_service import ScraperService
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

print("=" * 80)
print("TESTE DOS NOVOS SCRAPERS")
print("=" * 80)

service = ScraperService()

# Novos sites adicionados
novos_sites = ['mgfimoveis', 'acheisantos', 'kasaimoveis', 'invistaii', 'cferreira']

print(f"\nNovos sites para testar: {', '.join(novos_sites)}")

# Verifica se estao registrados
print("\nVerificando registros:")
for site in novos_sites:
    if site in service.scrapers:
        print(f"  OK: {site} esta registrado")
    else:
        print(f"  ERRO: {site} NAO esta registrado!")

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

print(f"\n{'=' * 80}")
print("Testando cada site individualmente...")
print("=" * 80)

results_summary = {}

for site_name in novos_sites:
    print(f"\n--- Testando {site_name} ---")
    try:
        results = service.scrape_all(
            city=city,
            property_type=property_type,
            transaction_type=transaction_type,
            sites=[site_name],
            **filters
        )
        
        if site_name in results['by_site']:
            stats = results['by_site'][site_name]
            results_summary[site_name] = {
                'found': stats.get('found', 0),
                'filtered': stats.get('filtered', 0),
                'saved': stats.get('saved', 0),
                'updated': stats.get('updated', 0),
                'error': stats.get('error')
            }
            
            print(f"  Encontrados: {stats.get('found', 0)}")
            print(f"  Filtrados: {stats.get('filtered', 0)}")
            print(f"  Salvos: {stats.get('saved', 0)}")
            print(f"  Atualizados: {stats.get('updated', 0)}")
            if stats.get('error'):
                print(f"  ERRO: {stats['error']}")
        else:
            print(f"  AVISO: Nenhum resultado retornado para {site_name}")
            results_summary[site_name] = {'error': 'Nenhum resultado'}
            
    except Exception as e:
        print(f"  ERRO ao testar {site_name}: {e}")
        results_summary[site_name] = {'error': str(e)}

print(f"\n{'=' * 80}")
print("RESUMO DOS RESULTADOS")
print("=" * 80)

for site, stats in results_summary.items():
    print(f"\n{site}:")
    if 'error' in stats:
        print(f"  ERRO: {stats['error']}")
    else:
        print(f"  Encontrados: {stats['found']}")
        print(f"  Filtrados: {stats['filtered']}")
        print(f"  Salvos: {stats['saved']}")
        print(f"  Atualizados: {stats['updated']}")

print(f"\n{'=' * 80}")
print("TESTE CONCLUIDO")
print("=" * 80)

