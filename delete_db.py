#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script para deletar o banco de dados
"""
import os
import sys
import time

# Adiciona o diretório raiz ao path
root_dir = os.path.dirname(os.path.abspath(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from config import Config

def delete_database():
    """Deleta o banco de dados"""
    db_path = Config.DATABASE_PATH
    
    if not os.path.exists(db_path):
        print(f"Banco de dados nao encontrado em: {db_path}")
        return False
    
    try:
        # Tenta deletar
        os.remove(db_path)
        print(f"Banco de dados deletado com sucesso: {db_path}")
        return True
    except PermissionError:
        print(f"ERRO: Nao foi possivel deletar o banco de dados.")
        print(f"O arquivo esta sendo usado por outro processo.")
        print(f"\nSiga estes passos:")
        print(f"1. Pare o servidor Flask (Ctrl+C no terminal onde python app.py esta rodando)")
        print(f"2. Execute este script novamente: python delete_db.py")
        print(f"\nOu delete manualmente:")
        print(f"Remove-Item \"{db_path}\" -Force")
        return False
    except Exception as e:
        print(f"Erro ao deletar banco: {e}")
        return False

if __name__ == '__main__':
    delete_database()

