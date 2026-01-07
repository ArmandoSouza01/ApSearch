"""
Serviço para buscar informações de CEP usando API ViaCEP
"""
import requests
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class CEPService:
    """Serviço para consultar CEPs"""
    
    VIACEP_URL = "https://viacep.com.br/ws/{cep}/json/"
    
    @staticmethod
    def buscar_cep(cep: str) -> Optional[Dict]:
        """
        Busca informações de um CEP usando ViaCEP
        
        Args:
            cep: CEP no formato "12345678" ou "12345-678"
        
        Returns:
            Dicionário com informações do CEP ou None
        """
        try:
            # Remove formatação do CEP
            cep_limpo = cep.replace('-', '').replace('.', '').strip()
            
            if len(cep_limpo) != 8 or not cep_limpo.isdigit():
                logger.warning(f"CEP inválido: {cep}")
                return None
            
            url = CEPService.VIACEP_URL.format(cep=cep_limpo)
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                
                # ViaCEP retorna erro se CEP não encontrado
                if 'erro' in data:
                    logger.warning(f"CEP não encontrado: {cep}")
                    return None
                
                return {
                    'cep': data.get('cep', ''),
                    'logradouro': data.get('logradouro', ''),
                    'complemento': data.get('complemento', ''),
                    'bairro': data.get('bairro', ''),
                    'cidade': data.get('localidade', ''),
                    'estado': data.get('uf', ''),
                    'ibge': data.get('ibge', '')
                }
            else:
                logger.error(f"Erro ao buscar CEP {cep}: Status {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Erro ao buscar CEP {cep}: {e}")
            return None
    
    @staticmethod
    def normalizar_cidade(cidade: str, estado: str = None) -> str:
        """
        Normaliza nome da cidade para formato usado nos sites (cidade-estado)
        
        Args:
            cidade: Nome da cidade
            estado: Sigla do estado (opcional)
        
        Returns:
            String no formato "cidade-estado" (ex: "santos-sp")
        """
        if not cidade:
            return ""
        
        # Remove acentos e caracteres especiais, converte para minúsculas
        import unicodedata
        cidade_normalizada = unicodedata.normalize('NFD', cidade.lower())
        cidade_normalizada = ''.join(c for c in cidade_normalizada if unicodedata.category(c) != 'Mn')
        
        # Remove caracteres especiais, mantém apenas letras, números e espaços
        import re
        cidade_normalizada = re.sub(r'[^a-z0-9\s]', '', cidade_normalizada)
        
        # Substitui espaços por hífens
        cidade_normalizada = cidade_normalizada.replace(' ', '-')
        
        # Remove hífens duplicados
        cidade_normalizada = re.sub(r'-+', '-', cidade_normalizada)
        cidade_normalizada = cidade_normalizada.strip('-')
        
        # Adiciona estado se fornecido
        if estado:
            estado_normalizado = estado.lower().strip()
            if len(estado_normalizado) == 2:
                cidade_normalizada = f"{cidade_normalizada}-{estado_normalizado}"
        
        return cidade_normalizada

