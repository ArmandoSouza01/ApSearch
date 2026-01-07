// Estado da aplicação
const state = {
    currentPage: 1,
    perPage: 100, // Aumentado para mostrar mais imóveis
    filters: {},
    sortBy: 'created_at',
    sortOrder: 'desc'
};

// Inicialização
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

function initializeApp() {
    setupEventListeners();
    loadProperties();
    loadStats();
    loadSites();
}

// Event Listeners
function setupEventListeners() {
    // Formulário de scraping
    document.getElementById('scrapeForm').addEventListener('submit', handleScrape);
    
    // Busca por CEP
    document.getElementById('btnBuscarCep').addEventListener('click', buscarCEP);
    document.getElementById('cep').addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            buscarCEP();
        }
    });
    
    // Máscara de CEP
    document.getElementById('cep').addEventListener('input', formatarCEP);
    
    // Seleção de sites
    document.getElementById('btnSelectAllSites').addEventListener('click', () => {
        document.querySelectorAll('input[name="sites"]').forEach(cb => cb.checked = true);
    });
    document.getElementById('btnDeselectAllSites').addEventListener('click', () => {
        document.querySelectorAll('input[name="sites"]').forEach(cb => cb.checked = false);
    });
    
    // Filtros
    document.getElementById('toggleFilters').addEventListener('click', toggleFilters);
    document.getElementById('applyFilters').addEventListener('click', applyFilters);
    document.getElementById('clearFilters').addEventListener('click', clearFilters);
    
    // Ordenação
    document.getElementById('sortBy').addEventListener('change', handleSortChange);
    
    // Deletar todos
    document.getElementById('btnDeleteAll').addEventListener('click', deleteAllProperties);
    
    // Modal
    const modal = document.getElementById('propertyModal');
    document.querySelector('.modal-close').addEventListener('click', () => {
        modal.style.display = 'none';
    });
    
    window.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.style.display = 'none';
        }
    });
}

// Busca por CEP
async function buscarCEP() {
    const cepInput = document.getElementById('cep');
    const cityInput = document.getElementById('city');
    const cep = cepInput.value.replace(/\D/g, '');
    
    if (cep.length !== 8) {
        showMessageModal('warning', 'CEP Inválido', 'Digite um CEP com 8 dígitos.');
        return;
    }
    
    try {
        const response = await fetch(`/api/cep/${cep}`);
        const data = await response.json();
        
        if (response.ok && data.cidade_normalizada) {
            cityInput.value = data.cidade_normalizada;
            showMessageModal('success', 'CEP Encontrado!', 
                `Cidade: ${data.cidade}, ${data.estado}\nBairro: ${data.bairro || 'Não informado'}`);
        } else {
            showMessageModal('warning', 'CEP Não Encontrado', 'Digite a cidade manualmente.');
        }
    } catch (error) {
        showMessageModal('error', 'Erro', 'Erro ao buscar CEP: ' + error.message);
    }
}

// Formata CEP
function formatarCEP(e) {
    let value = e.target.value.replace(/\D/g, '');
    if (value.length > 5) {
        value = value.substring(0, 5) + '-' + value.substring(5, 8);
    }
    e.target.value = value;
}

// Scraping
async function handleScrape(e) {
    e.preventDefault();
    
    const form = e.target;
    const btn = document.getElementById('scrapeBtn');
    const btnText = btn.querySelector('.btn-text');
    const btnLoader = btn.querySelector('.btn-loader');
    
    const city = document.getElementById('city').value;
    
    // Coleta tipos de imóvel selecionados
    const propertyTypes = Array.from(document.querySelectorAll('input[name="property_type"]:checked'))
        .map(cb => cb.value);
    
    // Se nenhum tipo selecionado, usa apartamento como padrão
    const propertyType = propertyTypes.length > 0 ? propertyTypes[0] : 'apartamento';
    // Nota: API atual suporta apenas um tipo, mas podemos melhorar depois
    
    // Coleta sites selecionados
    const sites = Array.from(document.querySelectorAll('input[name="sites"]:checked'))
        .map(cb => cb.value);
    
    // Coleta filtros de busca
    const scrapeData = {
        city: city,
        property_type: propertyType,
        sites: sites.length > 0 ? sites : null
    };
    
    // Adiciona filtros opcionais se preenchidos
    const quartos = document.getElementById('scrape_quartos').value;
    if (quartos) scrapeData.quartos = parseInt(quartos);
    
    const banheiros = document.getElementById('scrape_banheiros').value;
    if (banheiros) scrapeData.banheiros = parseInt(banheiros);
    
    const vagas = document.getElementById('scrape_vagas').value;
    if (vagas) scrapeData.vagas = parseInt(vagas);
    
    const precoMin = document.getElementById('scrape_preco_min').value;
    if (precoMin) scrapeData.preco_minimo = parseFloat(precoMin);
    
    const precoMax = document.getElementById('scrape_preco_max').value;
    if (precoMax) scrapeData.preco_maximo = parseFloat(precoMax);
    
    const areaMin = document.getElementById('scrape_area_min').value;
    if (areaMin) scrapeData.area_minima = parseFloat(areaMin);
    
    const areaMax = document.getElementById('scrape_area_max').value;
    if (areaMax) scrapeData.area_maxima = parseFloat(areaMax);
    
    // Desabilita botão
    btn.disabled = true;
    btnText.style.display = 'none';
    btnLoader.style.display = 'inline';
    
    try {
        const response = await fetch('/api/scrape', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(scrapeData)
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showMessageModal('success', 'Busca Concluída!', 
                `Encontrados: ${data.stats.total_found} imóveis\nSalvos: ${data.stats.total_saved}\nAtualizados: ${data.stats.total_updated}`);
            loadProperties();
            loadStats();
        } else {
            showMessageModal('error', 'Erro na Busca', data.error || 'Ocorreu um erro ao realizar a busca.');
        }
    } catch (error) {
        showMessageModal('error', 'Erro', 'Erro ao fazer busca: ' + error.message);
    } finally {
        btn.disabled = false;
        btnText.style.display = 'inline';
        btnLoader.style.display = 'none';
    }
}

// Carregar propriedades
async function loadProperties() {
    const grid = document.getElementById('propertiesGrid');
    grid.innerHTML = '<div class="loading"><p>Carregando imóveis...</p></div>';
    
    try {
        const params = new URLSearchParams({
            page: state.currentPage,
            per_page: state.perPage,
            sort: state.sortBy,
            order: state.sortOrder,
            ...state.filters
        });
        
        const response = await fetch(`/api/properties?${params}`);
        const data = await response.json();
        
        if (response.ok) {
            displayProperties(data.properties);
            displayPagination(data.pagination);
        } else {
            grid.innerHTML = `<div class="loading"><p>Erro: ${data.error}</p></div>`;
        }
    } catch (error) {
        grid.innerHTML = `<div class="loading"><p>Erro ao carregar: ${error.message}</p></div>`;
    }
}

// Exibir propriedades
function displayProperties(properties) {
    const grid = document.getElementById('propertiesGrid');
    
    if (properties.length === 0) {
        grid.innerHTML = '<div class="loading"><p>Nenhum imóvel encontrado</p></div>';
        return;
    }
    
    grid.innerHTML = properties.map(prop => createPropertyCard(prop)).join('');
    
    // Adiciona event listeners aos cards (mas não nos botões de ação)
    document.querySelectorAll('.property-card').forEach(card => {
        card.addEventListener('click', (e) => {
            // Não abre modal se clicou em botão de ação
            if (e.target.closest('.property-card-actions') || e.target.closest('.btn-notes')) {
                return;
            }
            const id = card.dataset.id;
            showPropertyDetails(id);
        });
    });
}

// Criar card de propriedade
function createPropertyCard(prop) {
    // Parseia fotos se for string JSON
    let photos = [];
    if (prop.photos) {
        if (typeof prop.photos === 'string') {
            try {
                photos = JSON.parse(prop.photos);
            } catch (e) {
                photos = [];
            }
        } else if (Array.isArray(prop.photos)) {
            photos = prop.photos;
        }
    }
    
    // Primeira foto ou placeholder - tenta múltiplas URLs
    let photoHtml = '<div class="property-image">🏠</div>';
    if (photos.length > 0 && photos[0]) {
        const photoUrl = photos[0];
        // Se a URL não começa com http, tenta adicionar o domínio
        const fullUrl = photoUrl.startsWith('http') ? photoUrl : 
                       (photoUrl.startsWith('//') ? 'https:' + photoUrl : photoUrl);
        photoHtml = `<img src="${fullUrl}" alt="Imóvel" class="property-image" 
                     onerror="this.onerror=null; this.parentElement.innerHTML='<div class=\\'property-image\\'>🏠</div>'">`;
    }
    
    const price = formatCurrency(prop.price);
    const totalPrice = formatCurrency(prop.total_price);
    const condominium = prop.condominium ? ` + Cond: ${formatCurrency(prop.condominium)}` : '';
    const iptu = prop.iptu ? ` + IPTU: ${formatCurrency(prop.iptu)}` : '';
    const water = prop.water ? ` + Água: ${formatCurrency(prop.water)}` : '';
    const electricity = prop.electricity ? ` + Luz: ${formatCurrency(prop.electricity)}` : '';
    const otherFees = prop.other_fees ? ` + Outras: ${formatCurrency(prop.other_fees)}` : '';
    
    const features = [];
    if (prop.bedrooms) features.push(`🛏️ ${prop.bedrooms}`);
    if (prop.bathrooms) features.push(`🚿 ${prop.bathrooms}`);
    if (prop.parking_spots) features.push(`🚗 ${prop.parking_spots}`);
    if (prop.area) features.push(`📐 ${prop.area}m²`);
    
    const favoriteClass = prop.favorite ? 'favorited' : '';
    const favoriteIcon = prop.favorite ? '⭐' : '☆';
    
    return `
        <div class="property-card ${favoriteClass}" data-id="${prop.id}">
            <div class="property-card-actions">
                <button class="btn-favorite" onclick="toggleFavorite(${prop.id}, event)" title="${prop.favorite ? 'Remover dos favoritos' : 'Adicionar aos favoritos'}">
                    ${favoriteIcon}
                </button>
                <button class="btn-delete" onclick="deleteProperty(${prop.id}, event)" title="Deletar imóvel">
                    🗑️
                </button>
            </div>
            ${photoHtml}
            <div class="property-content">
                <div class="property-price">${price}</div>
                <div class="property-price-details">
                    Total: ${totalPrice}${condominium}${iptu}${water}${electricity}${otherFees}
                </div>
                <div class="property-address">${prop.address || 'Endereço não informado'}</div>
                <div class="property-features">
                    ${features.map(f => `<span class="feature-badge">${f}</span>`).join('')}
                </div>
                ${prop.notes ? `<div class="property-notes" title="${prop.notes}">📝 ${prop.notes.substring(0, 50)}${prop.notes.length > 50 ? '...' : ''}</div>` : ''}
                <div class="property-card-footer">
                    <span class="property-site">${prop.site_origin}</span>
                    <button class="btn-notes" onclick="editNotes(${prop.id}, event)" title="Editar observações">📝</button>
                </div>
            </div>
        </div>
    `;
}

// Formatar moeda
function formatCurrency(value) {
    if (!value && value !== 0) return 'R$ 0,00';
    // Garante que é número
    const numValue = typeof value === 'string' ? parseFloat(value) : value;
    if (isNaN(numValue)) return 'R$ 0,00';
    // Se o valor for muito pequeno (menor que 10), pode estar em milhares
    // Mas vamos confiar no valor do banco
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(numValue);
}

// Paginação
function displayPagination(pagination) {
    const paginationEl = document.getElementById('pagination');
    
    if (pagination.pages <= 1) {
        paginationEl.innerHTML = '';
        return;
    }
    
    let html = '';
    
    // Botão anterior
    html += `<button ${pagination.page === 1 ? 'disabled' : ''} onclick="changePage(${pagination.page - 1})">« Anterior</button>`;
    
    // Páginas
    for (let i = 1; i <= pagination.pages; i++) {
        if (i === 1 || i === pagination.pages || (i >= pagination.page - 2 && i <= pagination.page + 2)) {
            html += `<button class="${i === pagination.page ? 'active' : ''}" onclick="changePage(${i})">${i}</button>`;
        } else if (i === pagination.page - 3 || i === pagination.page + 3) {
            html += `<span>...</span>`;
        }
    }
    
    // Botão próximo
    html += `<button ${pagination.page === pagination.pages ? 'disabled' : ''} onclick="changePage(${pagination.page + 1})">Próximo »</button>`;
    
    paginationEl.innerHTML = html;
}

function changePage(page) {
    state.currentPage = page;
    loadProperties();
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Filtros
function toggleFilters() {
    const content = document.getElementById('filtersContent');
    content.style.display = content.style.display === 'none' ? 'block' : 'none';
}

function applyFilters() {
    state.filters = {};
    state.currentPage = 1;
    
    const site = document.getElementById('filter_site').value;
    if (site) state.filters.site = site;
    
    const city = document.getElementById('filter_city').value;
    if (city) state.filters.city = city;
    
    const neighborhood = document.getElementById('filter_neighborhood').value;
    if (neighborhood) state.filters.neighborhood = neighborhood;
    
    const bedrooms = document.getElementById('filter_bedrooms').value;
    if (bedrooms) state.filters.bedrooms = bedrooms;
    
    const bathrooms = document.getElementById('filter_bathrooms').value;
    if (bathrooms) state.filters.bathrooms = bathrooms;
    
    const parking = document.getElementById('filter_parking').value;
    if (parking) state.filters.parking = parking;
    
    const priceMin = document.getElementById('filter_price_min').value;
    if (priceMin) state.filters.price_min = priceMin;
    
    const priceMax = document.getElementById('filter_price_max').value;
    if (priceMax) state.filters.price_max = priceMax;
    
    const totalMin = document.getElementById('filter_total_min').value;
    if (totalMin) state.filters.total_min = totalMin;
    
    const totalMax = document.getElementById('filter_total_max').value;
    if (totalMax) state.filters.total_max = totalMax;
    
    const areaMin = document.getElementById('filter_area_min').value;
    if (areaMin) state.filters.area_min = areaMin;
    
    const areaMax = document.getElementById('filter_area_max').value;
    if (areaMax) state.filters.area_max = areaMax;
    
    const search = document.getElementById('filter_search').value;
    if (search) state.filters.search = search;
    
    loadProperties();
}

function clearFilters() {
    document.querySelectorAll('#filtersContent input, #filtersContent select').forEach(el => {
        if (el.id !== 'filter_site') el.value = '';
    });
    state.filters = {};
    state.currentPage = 1;
    loadProperties();
}

// Ordenação
function handleSortChange(e) {
    const option = e.target.options[e.target.selectedIndex];
    state.sortBy = option.value;
    state.sortOrder = option.dataset.order || 'asc';
    state.currentPage = 1;
    loadProperties();
}

// Estatísticas
async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        if (response.ok) {
            displayStats(data);
        }
    } catch (error) {
        console.error('Erro ao carregar estatísticas:', error);
    }
}

function displayStats(stats) {
    const grid = document.getElementById('statsGrid');
    
    grid.innerHTML = `
        <div class="stat-card">
            <div class="stat-value">${stats.total || 0}</div>
            <div class="stat-label">Total de Imóveis</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">${formatCurrency(stats.avg_price || 0)}</div>
            <div class="stat-label">Preço Médio</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">${formatCurrency(stats.min_price || 0)}</div>
            <div class="stat-label">Preço Mínimo</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">${formatCurrency(stats.max_price || 0)}</div>
            <div class="stat-label">Preço Máximo</div>
        </div>
    `;
}

// Sites
async function loadSites() {
    try {
        const response = await fetch('/api/sites');
        const data = await response.json();
        
        if (response.ok) {
            const select = document.getElementById('filter_site');
            data.sites.forEach(site => {
                const option = document.createElement('option');
                option.value = site;
                option.textContent = site.charAt(0).toUpperCase() + site.slice(1);
                select.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Erro ao carregar sites:', error);
    }
}

// Modal de mensagens
function showMessageModal(type, title, message) {
    const modal = document.getElementById('messageModal');
    const body = document.getElementById('messageModalBody');
    
    const icons = {
        success: '✅',
        error: '❌',
        warning: '⚠️',
        info: 'ℹ️'
    };
    
    const colors = {
        success: 'var(--success-color)',
        error: 'var(--danger-color)',
        warning: 'var(--warning-color)',
        info: 'var(--primary-color)'
    };
    
    body.innerHTML = `
        <div class="message-modal-content" style="text-align: center;">
            <div class="message-icon" style="font-size: 4rem; margin-bottom: 1rem;">${icons[type] || icons.info}</div>
            <h2 style="margin-bottom: 1rem; color: ${colors[type] || colors.info};">${title}</h2>
            <p style="color: var(--text-secondary); white-space: pre-line; line-height: 1.8;">${message}</p>
            <button class="btn btn-primary" onclick="closeMessageModal()" style="margin-top: 1.5rem;">Fechar</button>
        </div>
    `;
    
    modal.style.display = 'block';
}

function closeMessageModal() {
    document.getElementById('messageModal').style.display = 'none';
}

// Deletar propriedade
async function deleteProperty(id, event) {
    if (event) {
        event.stopPropagation();
    }
    
    if (!confirm('Tem certeza que deseja deletar este imóvel?')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/properties/${id}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showMessageModal('success', 'Imóvel Deletado', 'O imóvel foi deletado com sucesso.');
            loadProperties();
            loadStats();
        } else {
            showMessageModal('error', 'Erro', data.error || 'Erro ao deletar imóvel.');
        }
    } catch (error) {
        showMessageModal('error', 'Erro', 'Erro ao deletar imóvel: ' + error.message);
    }
}

// Deletar todos os imóveis
async function deleteAllProperties() {
    if (!confirm('Tem certeza que deseja deletar TODOS os imóveis? Esta ação não pode ser desfeita!')) {
        return;
    }
    
    if (!confirm('Confirme novamente: Deletar TODOS os imóveis?')) {
        return;
    }
    
    try {
        const response = await fetch('/api/properties', {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showMessageModal('success', 'Imóveis Deletados', data.message || 'Todos os imóveis foram deletados.');
            loadProperties();
            loadStats();
        } else {
            showMessageModal('error', 'Erro', data.error || 'Erro ao deletar imóveis.');
        }
    } catch (error) {
        showMessageModal('error', 'Erro', 'Erro ao deletar imóveis: ' + error.message);
    }
}

// Favoritar/desfavoritar
async function toggleFavorite(id, event) {
    if (event) {
        event.stopPropagation();
    }
    
    try {
        const response = await fetch(`/api/properties/${id}/favorite`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({})
        });
        
        const data = await response.json();
        
        if (response.ok) {
            loadProperties();
        } else {
            showMessageModal('error', 'Erro', data.error || 'Erro ao atualizar favorito.');
        }
    } catch (error) {
        showMessageModal('error', 'Erro', 'Erro ao atualizar favorito: ' + error.message);
    }
}

// Editar observações
async function editNotes(id, event) {
    if (event) {
        event.stopPropagation();
    }
    
    // Busca as observações atuais
    let currentNotes = '';
    try {
        const response = await fetch(`/api/properties/${id}`);
        if (response.ok) {
            const prop = await response.json();
            currentNotes = prop.notes || '';
        }
    } catch (e) {
        // Ignora erro
    }
    
    const notes = prompt('Digite suas observações sobre este imóvel:', currentNotes);
    
    if (notes === null) {
        return; // Usuário cancelou
    }
    
    try {
        const response = await fetch(`/api/properties/${id}/notes`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ notes: notes })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showMessageModal('success', 'Observações Salvas', 'Suas observações foram salvas com sucesso.');
            loadProperties();
        } else {
            showMessageModal('error', 'Erro', data.error || 'Erro ao salvar observações.');
        }
    } catch (error) {
        showMessageModal('error', 'Erro', 'Erro ao salvar observações: ' + error.message);
    }
}

// Detalhes do imóvel
async function showPropertyDetails(id) {
    const modal = document.getElementById('propertyModal');
    const body = document.getElementById('modalBody');
    
    body.innerHTML = '<div class="loading"><p>Carregando...</p></div>';
    modal.style.display = 'block';
    
    try {
        const response = await fetch(`/api/properties/${id}`);
        const prop = await response.json();
        
        if (response.ok) {
            body.innerHTML = createPropertyModal(prop);
        } else {
            body.innerHTML = `<div class="loading"><p>Erro: ${prop.error}</p></div>`;
        }
    } catch (error) {
        body.innerHTML = `<div class="loading"><p>Erro ao carregar: ${error.message}</p></div>`;
    }
}

function createPropertyModal(prop) {
    // Parseia fotos se for string JSON
    let photos = [];
    if (prop.photos) {
        if (typeof prop.photos === 'string') {
            try {
                photos = JSON.parse(prop.photos);
            } catch (e) {
                photos = [];
            }
        } else if (Array.isArray(prop.photos)) {
            photos = prop.photos;
        }
    }
    
    // Corrige URLs de fotos
    photos = photos.map(photo => {
        if (!photo) return null;
        if (photo.startsWith('http')) return photo;
        if (photo.startsWith('//')) return 'https:' + photo;
        if (photo.startsWith('/')) return (prop.site_origin === 'quintoandar' ? 'https://www.quintoandar.com.br' : '') + photo;
        return photo;
    }).filter(p => p);
    
    // Galeria de fotos
    let photosHtml = '<p style="color: var(--text-secondary);">Sem fotos disponíveis</p>';
    if (photos.length > 0) {
        photosHtml = `
            <div class="photo-gallery">
                ${photos.map((photo, index) => `
                    <img src="${photo}" alt="Foto ${index + 1}" class="gallery-photo" 
                         onclick="openPhotoViewer(${index}, ${JSON.stringify(photos).replace(/"/g, '&quot;')})"
                         onerror="this.style.display='none'">
                `).join('')}
            </div>
        `;
    }
    
    return `
        <div class="modal-property-header">
            <h2 style="margin: 0 0 1rem 0; color: var(--primary-color);">Detalhes do Imóvel</h2>
        </div>
        
        <div class="modal-price-section">
            <div class="modal-main-price">${formatCurrency(prop.price)}</div>
            <div class="modal-price-breakdown">
                <div><strong>Aluguel:</strong> ${formatCurrency(prop.price)}</div>
                ${prop.condominium ? `<div><strong>Condomínio:</strong> ${formatCurrency(prop.condominium)}</div>` : ''}
                ${prop.iptu ? `<div><strong>IPTU:</strong> ${formatCurrency(prop.iptu)}</div>` : ''}
                ${prop.water ? `<div><strong>Água:</strong> ${formatCurrency(prop.water)}</div>` : ''}
                ${prop.electricity ? `<div><strong>Luz:</strong> ${formatCurrency(prop.electricity)}</div>` : ''}
                ${prop.other_fees ? `<div><strong>Outras Taxas:</strong> ${formatCurrency(prop.other_fees)}</div>` : ''}
                <div class="modal-total-price"><strong>Total:</strong> ${formatCurrency(prop.total_price)}</div>
            </div>
        </div>
        
        <div class="modal-section">
            <h3>📍 Endereço</h3>
            <p>${prop.address || 'Não informado'}</p>
            ${prop.neighborhood ? `<p><strong>Bairro:</strong> ${prop.neighborhood}</p>` : ''}
            <p><strong>Cidade:</strong> ${prop.city}, ${prop.state}</p>
        </div>
        
        <div class="modal-section">
            <h3>🏠 Características</h3>
            <div class="modal-features">
                ${prop.bedrooms ? `<div class="feature-item"><span class="feature-icon">🛏️</span><span>${prop.bedrooms} Quarto${prop.bedrooms > 1 ? 's' : ''}</span></div>` : ''}
                ${prop.bathrooms ? `<div class="feature-item"><span class="feature-icon">🚿</span><span>${prop.bathrooms} Banheiro${prop.bathrooms > 1 ? 's' : ''}</span></div>` : ''}
                ${prop.parking_spots ? `<div class="feature-item"><span class="feature-icon">🚗</span><span>${prop.parking_spots} Vaga${prop.parking_spots > 1 ? 's' : ''}</span></div>` : ''}
                ${prop.area ? `<div class="feature-item"><span class="feature-icon">📐</span><span>${prop.area}m²</span></div>` : ''}
            </div>
        </div>
        
        ${prop.description ? `
            <div class="modal-section">
                <h3>📝 Descrição</h3>
                <p style="line-height: 1.8; color: var(--text-secondary);">${prop.description}</p>
            </div>
        ` : ''}
        
        <div class="modal-section">
            <h3>📸 Fotos (${photos.length})</h3>
            ${photosHtml}
        </div>
        
        <div class="modal-actions">
            <a href="${prop.link}" target="_blank" class="btn btn-primary" style="text-decoration: none;">🔗 Ver no site original</a>
        </div>
        
        <div class="modal-footer">
            <small style="color: var(--text-secondary);">
                <strong>Site:</strong> ${prop.site_origin}<br>
                <strong>Coletado em:</strong> ${new Date(prop.created_at).toLocaleString('pt-BR')}
            </small>
        </div>
    `;
}

// Viewer de fotos em tela cheia
function openPhotoViewer(index, photos) {
    // Implementação simples - pode ser melhorada depois
    const photo = photos[index];
    if (photo) {
        window.open(photo, '_blank');
    }
}

