"""
Script para testar um site específico e debugar
"""
import sys
import os
root_dir = os.path.dirname(os.path.abspath(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from scrapers.imovelweb import ImovelWebScraper
from scrapers.loft import LoftScraper
from scrapers.r3imoveis import R3ImoveisScraper
from scrapers.chavesnamao import ChavesNaMaoScraper
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def test_site(site_name):
    """Testa um site específico"""
    scrapers = {
        'imovelweb': ImovelWebScraper(),
        'loft': LoftScraper(),
        'r3imoveis': R3ImoveisScraper(),
        'chavesnamao': ChavesNaMaoScraper()
    }
    
    if site_name not in scrapers:
        print(f"Site {site_name} não encontrado")
        return
    
    scraper = scrapers[site_name]
    print(f"\n{'='*70}")
    print(f"Testando: {site_name}")
    print('='*70)
    
    try:
        results = scraper.scrape(
            city='santos-sp',
            property_type='apartamento',
            transaction_type='aluguel',
            quartos=1,
            precoTotalMaximo=4500
        )
        
        print(f"\nResultados: {len(results)} imóveis encontrados")
        if results:
            print(f"\nPrimeiro imóvel:")
            for key, value in list(results[0].items())[:10]:
                print(f"  {key}: {value}")
    except Exception as e:
        print(f"Erro: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    import sys
    site = sys.argv[1] if len(sys.argv) > 1 else 'imovelweb'
    test_site(site)

