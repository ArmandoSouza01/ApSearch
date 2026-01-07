# 🔄 Sistema de Teste Contínuo

## Como Usar

Execute o script de teste sempre que fizer alterações nos scrapers:

```bash
python test_scrapers.py
```

## Parâmetros de Teste Padrão

O script testa automaticamente com:
- **Cidade**: santos-sp
- **Tipo**: apartamento
- **Quartos**: 1 (mínimo)
- **Banheiros**: 1 (mínimo)
- **Vagas**: 0 (mínimo)
- **Preço**: 0 - 4500
- **Área**: 0 - 1000 m²
- **Sites**: TODOS

## O Que o Teste Faz

1. Inicializa banco de dados
2. Executa scraping em todos os sites
3. Mostra estatísticas por site
4. Salva HTMLs para debug quando não encontra anúncios
5. Mostra análise final

## Interpretando Resultados

### ✅ Sucesso
- `[OK] site: Encontrados: X, Salvos: Y`
- Significa que o scraper funcionou

### ❌ Falha
- `[FALHOU] site: Encontrados: 0`
- Pode ser:
  - Seletores CSS incorretos (verificar HTML de debug)
  - Site bloqueou (403)
  - URL incorreta (404)
  - Conteúdo carregado via JavaScript (precisa aguardar mais)

## Arquivos de Debug

Quando um scraper não encontra anúncios, salva:
- `debug_zapimoveis_santos-sp.html`
- `debug_vivareal_santos-sp.html`
- etc.

Use `analisar_html.py` para analisar esses arquivos:
```bash
python analisar_html.py
```

## Melhorias Contínuas

Após cada teste:
1. Analise os HTMLs de debug
2. Ajuste seletores CSS
3. Melhore parsers
4. Teste novamente

Repita até todos os scrapers funcionarem!

