"""
Script para testar URLs manualmente e verificar estrutura real
"""
import requests
from bs4 import BeautifulSoup
import time

def test_url(url, site_name):
    """Testa uma URL e mostra estrutura"""
    print(f"\n{'='*70}")
    print(f"Testando: {site_name}")
    print(f"URL: {url}")
    print('='*70)
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'pt-BR,pt;q=0.9',
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'lxml')
            
            # Procura por preços
            text = soup.get_text()
            precos = []
            import re
            for match in re.finditer(r'R\$\s*[\d.,]+', text):
                precos.append(match.group())
            
            print(f"\nPreços encontrados no texto: {len(precos)}")
            if precos:
                print(f"Exemplos: {precos[:5]}")
            
            # Procura por links de imóveis
            links = soup.find_all('a', href=True)
            links_imoveis = [l for l in links if any(p in l.get('href', '').lower() for p in ['imovel', 'apartamento', 'casa', 'anuncio'])]
            print(f"\nLinks de imóveis: {len(links_imoveis)}")
            if links_imoveis:
                print(f"Exemplos: {links_imoveis[0].get('href')[:80]}")
            
            # Procura por classes comuns
            classes = set()
            for elem in soup.find_all(class_=True):
                classes.update(elem.get('class', []))
            
            classes_relevantes = [c for c in classes if any(p in c.lower() for p in ['card', 'result', 'listing', 'property', 'anuncio', 'imovel'])]
            print(f"\nClasses relevantes encontradas: {len(classes_relevantes)}")
            if classes_relevantes:
                print(f"Exemplos: {classes_relevantes[:10]}")
            
            # Procura por data-attributes
            data_attrs = set()
            for elem in soup.find_all(attrs=lambda x: x and any(k.startswith('data-') for k in x.keys())):
                for attr in elem.attrs:
                    if attr.startswith('data-'):
                        data_attrs.add(attr)
            
            print(f"\nData-attributes encontrados: {len(data_attrs)}")
            if data_attrs:
                print(f"Exemplos: {list(data_attrs)[:10]}")
            
            # Tamanho do HTML
            print(f"\nTamanho do HTML: {len(response.content)} bytes")
            print(f"Total de elementos: {len(soup.find_all())}")
            
        else:
            print(f"Erro: Status {response.status_code}")
            
    except Exception as e:
        print(f"Erro: {e}")

# URLs de teste
urls = [
    ("https://www.zapimoveis.com.br/aluguel/apartamento/santos-sp/", "Zap Imóveis"),
    ("https://www.vivareal.com.br/aluguel/apartamento/santos-sp/", "Viva Real"),
    ("https://www.imovelweb.com.br/aluguel/apartamento-santos-sp.html", "ImovelWeb"),
    ("https://www.quintoandar.com.br/alugar/imovel/santos-sp/apartamento", "QuintoAndar"),
    ("https://www.loft.com.br/aluguel/apartamento/santos+sp", "Loft"),
]

for url, site in urls:
    test_url(url, site)
    time.sleep(2)

