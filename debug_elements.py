"""Debug dos elementos encontrados"""
import sys
import os
root_dir = os.path.dirname(os.path.abspath(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from scrapers.imovelweb import ImovelWebScraper
from scrapers.loft import LoftScraper
from bs4 import BeautifulSoup
import logging

logging.basicConfig(level=logging.INFO)

def debug_imovelweb():
    scraper = ImovelWebScraper()
    url = "https://www.imovelweb.com.br/aluguel/apartamento-santos-sp.html?quartos=1&precoMaximo=4500"
    
    soup = scraper.get_page(url, use_selenium=True)
    if soup:
        from scrapers.utils import find_all_possible_listings
        listings = find_all_possible_listings(soup)
        print(f"\nEncontrados {len(listings)} elementos")
        
        for i, elem in enumerate(listings[:3]):
            print(f"\n{'='*70}")
            print(f"Elemento {i+1}:")
            print('='*70)
            print(f"Tag: {elem.name}")
            print(f"Classes: {elem.get('class', [])}")
            print(f"Texto (primeiros 500 chars): {elem.get_text()[:500]}")
            print(f"HTML (primeiros 1000 chars): {str(elem)[:1000]}")

def debug_loft():
    scraper = LoftScraper()
    url = "https://www.loft.com.br/aluguel/apartamento/santos+sp?quartos=1"
    
    soup = scraper.get_page(url, use_selenium=True)
    if soup:
        links = soup.find_all('a', href=True)
        imovel_links = [l for l in links if any(p in l.get('href', '').lower() for p in ['imovel', 'apartamento', 'casa', 'aluguel'])]
        print(f"\nEncontrados {len(imovel_links)} links")
        
        for i, link in enumerate(imovel_links[:3]):
            parent = link.find_parent(['article', 'div', 'section', 'li'])
            if parent:
                print(f"\n{'='*70}")
                print(f"Link {i+1}: {link.get('href')}")
                print(f"Parent tag: {parent.name}")
                print(f"Parent classes: {parent.get('class', [])}")
                print(f"Texto (primeiros 500 chars): {parent.get_text()[:500]}")

if __name__ == '__main__':
    print("Debug ImovelWeb:")
    debug_imovelweb()
    print("\n\nDebug Loft:")
    debug_loft()

