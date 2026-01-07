"""
Script para analisar HTMLs salvos e encontrar padrões de anúncios
"""
from bs4 import BeautifulSoup
import re
import os

def analisar_html(arquivo):
    """Analisa um HTML e tenta encontrar padrões de anúncios"""
    print(f"\n{'='*70}")
    print(f"Analisando: {arquivo}")
    print('='*70)
    
    try:
        with open(arquivo, 'r', encoding='utf-8') as f:
            html = f.read()
        
        soup = BeautifulSoup(html, 'lxml')
        
        # Procura por padrões comuns
        print("\n1. Procurando por elementos com 'data-id' ou 'data-testid':")
        elementos_data = soup.find_all(attrs={'data-id': True}) + soup.find_all(attrs={'data-testid': True})
        print(f"   Encontrados: {len(elementos_data)} elementos")
        if elementos_data:
            for i, elem in enumerate(elementos_data[:5]):
                print(f"   [{i+1}] {elem.name} - {elem.get('class', [])} - {elem.get('data-id', elem.get('data-testid', ''))}")
        
        print("\n2. Procurando por classes com 'card', 'listing', 'property':")
        classes_relevantes = soup.find_all(class_=re.compile(r'card|listing|property|result|posting', re.I))
        print(f"   Encontrados: {len(classes_relevantes)} elementos")
        if classes_relevantes:
            for i, elem in enumerate(classes_relevantes[:5]):
                print(f"   [{i+1}] {elem.name} - {elem.get('class', [])}")
        
        print("\n3. Procurando por preços (R$):")
        textos = soup.get_text()
        precos = re.findall(r'R\$\s*[\d.,]+', textos)
        print(f"   Encontrados: {len(precos)} menções de preço")
        if precos:
            print(f"   Exemplos: {precos[:10]}")
        
        print("\n4. Procurando por links que podem ser anúncios:")
        links = soup.find_all('a', href=True)
        links_imoveis = [l for l in links if any(palavra in l.get('href', '').lower() for palavra in ['imovel', 'apartamento', 'casa', 'anuncio', 'property'])]
        print(f"   Encontrados: {len(links_imoveis)} links relevantes")
        if links_imoveis:
            for i, link in enumerate(links_imoveis[:5]):
                print(f"   [{i+1}] {link.get('href', '')[:80]}")
        
        print("\n5. Estrutura geral da página:")
        print(f"   Total de elementos: {len(soup.find_all())}")
        print(f"   Scripts: {len(soup.find_all('script'))}")
        print(f"   Divs: {len(soup.find_all('div'))}")
        print(f"   Articles: {len(soup.find_all('article'))}")
        
        # Verifica se há conteúdo JSON
        print("\n6. Procurando por dados JSON:")
        scripts = soup.find_all('script')
        json_encontrado = False
        for script in scripts:
            if script.string and ('imovel' in script.string.lower() or 'property' in script.string.lower() or 'listing' in script.string.lower()):
                print(f"   Script com possível conteúdo JSON encontrado")
                json_encontrado = True
                # Mostra um trecho
                texto = script.string[:500] if len(script.string) > 500 else script.string
                print(f"   Trecho: {texto[:200]}...")
                break
        
        if not json_encontrado:
            print("   Nenhum JSON relevante encontrado em scripts")
        
    except Exception as e:
        print(f"Erro ao analisar: {e}")

if __name__ == '__main__':
    # Analisa todos os HTMLs de debug
    arquivos = [f for f in os.listdir('.') if f.startswith('debug_') and f.endswith('.html')]
    
    if not arquivos:
        print("Nenhum arquivo HTML de debug encontrado.")
        print("Execute test_scrapers.py primeiro para gerar os arquivos.")
    else:
        for arquivo in arquivos:
            analisar_html(arquivo)

