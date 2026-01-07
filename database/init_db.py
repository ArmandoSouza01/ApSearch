import os
import sys

# Adiciona o diretório raiz ao path para permitir imports
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config import Config
from models.property import Base

def init_database():
    """Inicializa o banco de dados SQLite"""
    # Garante que o diretório data existe
    db_dir = os.path.dirname(Config.DATABASE_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir)
    
    # Cria engine e conexão
    engine = create_engine(f'sqlite:///{Config.DATABASE_PATH}', echo=False)
    
    # Cria todas as tabelas
    Base.metadata.create_all(engine)
    
    print(f"Banco de dados inicializado em: {Config.DATABASE_PATH}")
    return engine

def get_session():
    """Retorna uma sessão do banco de dados"""
    engine = create_engine(f'sqlite:///{Config.DATABASE_PATH}', echo=False)
    Session = sessionmaker(bind=engine)
    return Session()

if __name__ == '__main__':
    init_database()

