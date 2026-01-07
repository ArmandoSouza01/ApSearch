import sys
import logging
from scrapers.quintoandar import QuintoAndarScraper
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

scraper = QuintoAndarScraper()

url = scraper._build_search_url('santos-sp', 'apartamento', quartos=1, precoTotalMinimo=2000, precoTotalMaximo=5000)
soup = scraper.get_page(url, use_selenium=True)

if soup:
    # Salvar HTML completo
    with open('quintoandar_page.html', 'w', encoding='utf-8') as f:
        f.write(str(soup.prettify()))
    print("HTML salvo em quintoandar_page.html")

    # Extrair e mostrar JSON-LD
    json_ld_scripts = soup.find_all('script', type='application/ld+json')
    print(f"\nEncontrados {len(json_ld_scripts)} scripts JSON-LD\n")

    for i, script in enumerate(json_ld_scripts, 1):
        if script.string:
            try:
                data = json.loads(script.string)
                print(f"=== JSON-LD Script {i} ===")
                print(f"@type: {data.get('@type') if isinstance(data, dict) else 'array'}")
                if isinstance(data, dict):
                    print(json.dumps(data, indent=2, ensure_ascii=False)[:500])
                print()
            except:
                pass
