"""Testa diferentes formatos de URL para descobrir a estrutura correta"""
import requests
from bs4 import BeautifulSoup

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

def test_url(url):
    try:
        r = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
        print(f"URL: {url}")
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            soup = BeautifulSoup(r.content, 'lxml')
            text = soup.get_text()
            if 'R$' in text or 'imovel' in text.lower() or 'apartamento' in text.lower():
                print("✓ Parece ter conteúdo de imóveis!")
            else:
                print("✗ Não parece ter conteúdo de imóveis")
        print()
    except Exception as e:
        print(f"Erro: {e}\n")

# Testa diferentes formatos para R3
print("="*70)
print("Testando R3 Imóveis")
print("="*70)
test_urls_r3 = [
    "https://www.r3imov.com.br/aluguel/apartamento/santos-sp",
    "https://www.r3imov.com.br/aluguel/apartamento/santos",
    "https://www.r3imov.com.br/imoveis/aluguel/santos-sp",
    "https://www.r3imov.com.br/imoveis/aluguel/apartamento/santos-sp",
    "https://www.r3imov.com.br/busca/aluguel/apartamento/santos-sp",
    "https://www.r3imov.com.br/aluguel/santos-sp/apartamento",
]

for url in test_urls_r3:
    test_url(url)

# Testa diferentes formatos para Chaves na Mão
print("="*70)
print("Testando Chaves na Mão")
print("="*70)
test_urls_chaves = [
    "https://www.chavesnamao.com.br/aluguel/apartamento/santos-sp",
    "https://www.chavesnamao.com.br/aluguel/apartamento/santos",
    "https://www.chavesnamao.com.br/imoveis/aluguel/santos-sp",
    "https://www.chavesnamao.com.br/imoveis/aluguel/apartamento/santos-sp",
    "https://www.chavesnamao.com.br/busca/aluguel/apartamento/santos-sp",
    "https://www.chavesnamao.com.br/aluguel/santos-sp/apartamento",
]

for url in test_urls_chaves:
    test_url(url)

