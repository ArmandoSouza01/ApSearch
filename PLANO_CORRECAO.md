# 🔧 Plano de Correção - ApSearch

## 📋 Análise dos Problemas

### 1. Erro 403 Forbidden (Zap Imóveis, Viva Real, ImovelWeb)
**Causa**: Sites detectam requisições automatizadas e bloqueiam
- Headers HTTP incompletos
- Falta de cookies/sessões
- User-Agent pode estar desatualizado
- Sem referer ou outros headers que navegadores reais enviam

### 2. Erro 404 Not Found (QuintoAndar, R3 Imóveis, Chaves na Mão)
**Causa**: URLs de busca estão incorretas
- Estrutura de URL diferente do esperado
- Parâmetros de busca incorretos
- Formato de cidade/localização errado

### 3. Melhorias no Frontend
- Busca por CEP com seleção de cidade
- Melhor visualização de sites selecionados
- Seleção múltipla de tipos de imóvel

---

## 🎯 Plano de Ação

### FASE 1: Corrigir Anti-Bot (403 Forbidden) - PRIORIDADE ALTA

#### 1.1 Melhorar Headers HTTP
- [ ] Adicionar headers completos de navegador real
- [ ] Incluir Accept, Accept-Language, Accept-Encoding
- [ ] Adicionar Referer
- [ ] Atualizar User-Agent para versão mais recente
- [ ] Adicionar Connection: keep-alive

#### 1.2 Implementar Sessões com Cookies
- [ ] Fazer requisição inicial para obter cookies
- [ ] Manter sessão ativa entre requisições
- [ ] Simular navegação (visitar página inicial primeiro)

#### 1.3 Adicionar Delays Aleatórios
- [ ] Implementar delays aleatórios entre requisições
- [ ] Simular comportamento humano (variação de tempo)

#### 1.4 Considerar Selenium para Sites Bloqueados
- [ ] Para sites que bloqueiam muito, usar Selenium como fallback
- [ ] Navegador headless (Chrome/Firefox)

---

### FASE 2: Corrigir URLs de Busca (404 Not Found) - PRIORIDADE ALTA

#### 2.1 Estudar Estrutura de URLs de Cada Site

**Zap Imóveis:**
- Formato correto: `https://www.zapimoveis.com.br/aluguel/apartamento/santos-sp/`
- Parâmetros: `?quartos=1&precoMaximo=4500`

**Viva Real:**
- Formato: `https://www.vivareal.com.br/aluguel/apartamento/santos-sp/`
- Parâmetros similares ao Zap

**ImovelWeb:**
- Formato: `https://www.imovelweb.com.br/aluguel/apartamento-santos-sp.html`
- Parâmetros: `?quartos=1&precoMaximo=4500`

**QuintoAndar:**
- Formato: `https://www.quintoandar.com.br/alugar/imovel/santos-sp/apartamento`
- Parâmetros: `?precoMaximo=4500&quartos=1`
- NÃO usa `/aluguel/` mas `/alugar/imovel/`

**Loft:**
- Formato: `https://www.loft.com.br/aluguel/apartamento/santos-sp`
- Pode precisar de API ou estrutura diferente

**R3 Imóveis:**
- Verificar estrutura real do site
- Pode ser imobiliária local com estrutura diferente

**Chaves na Mão:**
- Verificar estrutura real do site
- Pode usar formato diferente

#### 2.2 Implementar Validação de URLs
- [ ] Testar URLs antes de fazer scraping
- [ ] Verificar se página existe (200 OK)
- [ ] Ajustar formato conforme necessário

---

### FASE 3: Melhorias no Frontend - PRIORIDADE MÉDIA

#### 3.1 Busca por CEP
- [ ] Adicionar campo de CEP
- [ ] Integrar API de CEP (ViaCEP ou similar)
- [ ] Preencher cidade automaticamente
- [ ] Permitir seleção manual de cidade

#### 3.2 Melhorar Seleção de Sites
- [ ] Usar checkboxes ao invés de select multiple
- [ ] Mostrar visualmente quais sites estão selecionados
- [ ] Adicionar "Selecionar Todos" / "Desselecionar Todos"

#### 3.3 Seleção Múltipla de Tipos de Imóvel
- [ ] Mudar de select para checkboxes
- [ ] Permitir selecionar: Apartamento, Casa, Kitnet, etc.
- [ ] Enviar array de tipos para API

---

### FASE 4: Melhorias Adicionais - PRIORIDADE BAIXA

#### 4.1 Logging e Debug
- [ ] Adicionar modo debug detalhado
- [ ] Salvar HTML de páginas que falharam
- [ ] Log de headers enviados/recebidos

#### 4.2 Tratamento de Erros
- [ ] Mensagens de erro mais amigáveis
- [ ] Sugestões de correção
- [ ] Retry inteligente

#### 4.3 Performance
- [ ] Scraping paralelo (com cuidado)
- [ ] Cache de resultados
- [ ] Otimização de requisições

---

## 🔍 Ordem de Implementação Recomendada

1. **FASE 1.1 e 1.2** - Melhorar headers e sessões (resolve 403)
2. **FASE 2.1** - Estudar e corrigir URLs (resolve 404)
3. **FASE 3** - Melhorias no frontend
4. **FASE 1.3 e 1.4** - Delays e Selenium (se ainda necessário)
5. **FASE 4** - Melhorias adicionais

---

## 📝 Notas Importantes

- **Respeitar robots.txt**: Verificar antes de fazer scraping
- **Rate Limiting**: Não sobrecarregar servidores
- **Termos de Uso**: Verificar se scraping é permitido
- **Alternativas**: Considerar APIs oficiais se disponíveis

---

## 🧪 Testes Necessários

Para cada site:
1. Testar URL de busca manualmente no navegador
2. Verificar estrutura HTML da página de resultados
3. Testar com diferentes filtros
4. Verificar se precisa de JavaScript
5. Testar headers necessários

---

## ⚠️ Limitações Conhecidas

- Alguns sites podem ter proteção anti-bot muito forte
- Estrutura HTML pode mudar (scrapers precisam manutenção)
- Alguns sites podem exigir autenticação
- Rate limiting pode ser necessário

