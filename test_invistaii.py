import sys
sys.path.insert(0, '.')

from scrapers.invistaii import InvistaIIScraper
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

print("=" * 80)
print("TESTE DETALHADO INVISTA II")
print("=" * 80)

scraper = InvistaIIScraper()

props = scraper.scrape('santos-sp', 'apartamento', 'aluguel', quartos=1, precoTotalMaximo=4500)

print(f"\nTotal encontrados: {len(props)}")

if props:
    print("\nPrimeiros 5 imoveis:")
    for i, p in enumerate(props[:5], 1):
        print(f"\n{i}. Link: {p.get('link', 'N/A')[:80]}")
        print(f"   Price: {p.get('price', 'N/A')}")
        print(f"   Address: {p.get('address', 'N/A')}")
        print(f"   Neighborhood: {p.get('neighborhood', 'N/A')}")
        print(f"   City: {p.get('city', 'N/A')}")
        print(f"   Bedrooms: {p.get('bedrooms', 'N/A')}")
else:
    print("\nNenhum imovel encontrado!")

