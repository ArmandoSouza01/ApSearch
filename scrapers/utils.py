"""
Utilitários para debug e análise de HTML
"""
import logging

logger = logging.getLogger(__name__)

def save_html_for_debug(html: str, filename: str):
    """Salva HTML para debug"""
    try:
        with open(f"debug_{filename}.html", "w", encoding="utf-8") as f:
            f.write(html)
        logger.info(f"HTML salvo para debug: debug_{filename}.html")
    except Exception as e:
        logger.error(f"Erro ao salvar HTML: {e}")

def find_all_possible_listings(soup):
    """Tenta encontrar anúncios usando múltiplos seletores comuns"""
    all_selectors = [
        # Zap Imóveis / Viva Real
        'article[data-id]',
        '.result-card',
        '.card-listing',
        '[data-testid="result-card"]',
        '.listing-card',
        'div[data-type="listing"]',
        '.property-card',
        '[class*="property"]',
        '[class*="listing"]',
        '[class*="card"]',
        'article.property',
        'article.listing',
        # ImovelWeb
        '.posting-card',
        '[data-posting-id]',
        '.property-item',
        'article.posting',
        # QuintoAndar
        '[data-testid="property-card"]',
        # Genéricos
        'div[data-property-id]',
        'div[data-anuncio-id]',
        '[class*="anuncio"]',
        '[class*="imovel"]'
    ]
    
    found = []
    for selector in all_selectors:
        elements = soup.select(selector)
        if elements:
            logger.info(f"Encontrados {len(elements)} elementos com seletor: {selector}")
            found.extend(elements)
    
    # Remove duplicatas mantendo ordem
    seen = set()
    unique = []
    for elem in found:
        elem_id = id(elem)
        if elem_id not in seen:
            seen.add(elem_id)
            unique.append(elem)
    
    return unique

