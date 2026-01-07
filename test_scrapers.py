"""
Script de teste automatizado para validar scrapers
Testa com parâmetros específicos: Santos-SP, apartamento, etc.
"""
import sys
import os

# Adiciona diretório raiz ao path
root_dir = os.path.dirname(os.path.abspath(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from services.scraper_service import ScraperService
from database.init_db import init_database
import logging

# Configura logging detalhado
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def test_scrapers():
    """Testa todos os scrapers com parâmetros específicos"""
    
    print("="*70)
    print("TESTE AUTOMATIZADO DE SCRAPERS")
    print("="*70)
    print("\nParametros de teste:")
    print("  - Cidade: santos-sp")
    print("  - Tipo: apartamento")
    print("  - Quartos: 1 (minimo)")
    print("  - Banheiros: 1 (minimo)")
    print("  - Vagas: 0 (minimo)")
    print("  - Preco: 0 - 4500")
    print("  - Area: 0 - 1000 m²")
    print("  - Sites: TODOS")
    print("\n" + "="*70 + "\n")
    
    # Inicializa banco
    try:
        init_database()
        print("[OK] Banco de dados inicializado\n")
    except Exception as e:
        print(f"[ERRO] Falha ao inicializar banco: {e}\n")
        return
    
    # Cria serviço de scraping
    scraper_service = ScraperService()
    
    # Parâmetros de teste
    test_params = {
        'city': 'santos-sp',
        'property_type': 'apartamento',
        'transaction_type': 'aluguel',
        'sites': None,  # Todos os sites
        'quartos': 1,
        'banheiros': 1,
        'vagas': 0,
        'precoTotalMinimo': 0,
        'precoTotalMaximo': 4500,
        'areaMinima': 0,
        'areaMaxima': 1000
    }
    
    print("Iniciando teste de scraping...\n")
    
    try:
        # Executa scraping
        stats = scraper_service.scrape_all(**test_params)
        
        # Mostra resultados
        print("\n" + "="*70)
        print("RESULTADOS DO TESTE")
        print("="*70)
        print(f"\nTotal encontrado: {stats['total_found']}")
        print(f"Total salvo: {stats['total_saved']}")
        print(f"Total atualizado: {stats['total_updated']}")
        
        print("\nPor site:")
        for site, site_stats in stats['by_site'].items():
            status = "[OK]" if site_stats.get('found', 0) > 0 or site_stats.get('saved', 0) > 0 else "[FALHOU]"
            print(f"  {status} {site}:")
            print(f"    - Encontrados: {site_stats.get('found', 0)}")
            print(f"    - Salvos: {site_stats.get('saved', 0)}")
            print(f"    - Atualizados: {site_stats.get('updated', 0)}")
            if 'error' in site_stats:
                print(f"    - ERRO: {site_stats['error']}")
        
        print("\n" + "="*70)
        
        # Análise
        sites_com_sucesso = sum(1 for s in stats['by_site'].values() if s.get('found', 0) > 0)
        sites_com_erro = sum(1 for s in stats['by_site'].values() if 'error' in s)
        
        print(f"\nANALISE:")
        print(f"  Sites com sucesso: {sites_com_sucesso}/{len(stats['by_site'])}")
        print(f"  Sites com erro: {sites_com_erro}/{len(stats['by_site'])}")
        print(f"  Total de imoveis coletados: {stats['total_saved']}")
        
        if stats['total_saved'] > 0:
            print("\n[SUCESSO] Teste concluido! Alguns imoveis foram coletados.")
        else:
            print("\n[ATENCAO] Nenhum imovel foi coletado. Verifique os erros acima.")
        
    except Exception as e:
        print(f"\n[ERRO CRITICO] Falha no teste: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_scrapers()

