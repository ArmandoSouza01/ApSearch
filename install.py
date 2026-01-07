"""
Script de instalação automatizado para ApSearch
Resolve problemas comuns de instalação no Windows
"""

import sys
import os
import subprocess

def print_step(step, message):
    """Imprime uma etapa do processo"""
    print(f"\n{'='*60}")
    print(f"ETAPA {step}: {message}")
    print('='*60)

def run_command(command, description):
    """Executa um comando e trata erros"""
    print(f"\n>> {description}...")
    try:
        result = subprocess.run(
            command,
            shell=True,
            check=True,
            capture_output=True,
            text=True
        )
        print(f"[OK] {description} - Sucesso!")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERRO] {description} - Erro!")
        print(f"Erro: {e.stderr}")
        return False

def install_dependencies():
    """Instala todas as dependências com workarounds"""
    print_step(1, "Instalando Dependências")
    
    # Lista de pacotes para instalar
    # SQLAlchemy 2.0.23 não é compatível com Python 3.13, usando versão mais recente
    packages = [
        "Flask==3.0.0",
        "SQLAlchemy>=2.0.0",  # Versão mais recente compatível com Python 3.13
        "requests==2.31.0",
        "beautifulsoup4==4.12.2",
        "selenium==4.15.2",
        "python-dotenv==1.0.0"
    ]
    
    # Instala pacotes normais
    print("\n[INFO] Instalando pacotes principais...")
    for package in packages:
        if not run_command(f"pip install {package}", f"Instalando {package}"):
            print(f"[AVISO] Falha ao instalar {package}, mas continuando...")
    
    # Tenta instalar lxml com workaround
    print("\n[INFO] Instalando lxml (pode demorar)...")
    print("       Tentando instalar versão pré-compilada...")
    
    # Tenta primeiro com --only-binary
    if not run_command("pip install lxml --only-binary :all:", "Instalando lxml (pré-compilado)"):
        print("       Tentando instalar versão mais recente...")
        if not run_command("pip install lxml", "Instalando lxml (versão mais recente)"):
            print("       [AVISO] lxml falhou, mas não é obrigatório. Continuando...")
            print("       (BeautifulSoup funciona sem lxml)")
    
    return True

def init_database():
    """Inicializa o banco de dados"""
    print_step(2, "Inicializando Banco de Dados")
    
    # Adiciona o diretório raiz ao path do Python
    root_dir = os.path.dirname(os.path.abspath(__file__))
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    
    try:
        # Importa e executa a inicialização
        from database.init_db import init_database
        print("\n[INFO] Criando banco de dados...")
        init_database()
        print("[OK] Banco de dados inicializado com sucesso!")
        return True
    except ImportError as e:
        print(f"[ERRO] Erro ao importar módulos: {e}")
        print("\n[INFO] Tentando método alternativo...")
        
        # Método alternativo: executa o script diretamente
        script_path = os.path.join(root_dir, "database", "init_db.py")
        if os.path.exists(script_path):
            # Adiciona o diretório ao PYTHONPATH
            env = os.environ.copy()
            if 'PYTHONPATH' in env:
                env['PYTHONPATH'] = f"{root_dir};{env['PYTHONPATH']}"
            else:
                env['PYTHONPATH'] = root_dir
            
            result = subprocess.run(
                [sys.executable, script_path],
                cwd=root_dir,
                env=env,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                print("[OK] Banco de dados inicializado com sucesso!")
                if result.stdout:
                    print(result.stdout)
                return True
            else:
                print(f"[ERRO] Erro: {result.stderr}")
                return False
        else:
            print(f"[ERRO] Arquivo não encontrado: {script_path}")
            return False
    except Exception as e:
        print(f"[ERRO] Erro ao inicializar banco: {e}")
        return False

def verify_installation():
    """Verifica se a instalação foi bem-sucedida"""
    print_step(3, "Verificando Instalação")
    
    checks = []
    
    # Verifica se os pacotes estão instalados
    required_packages = ['flask', 'sqlalchemy', 'requests', 'bs4']
    print("\n[INFO] Verificando pacotes instalados...")
    for package in required_packages:
        try:
            __import__(package)
            print(f"       [OK] {package}")
            checks.append(True)
        except ImportError:
            print(f"       [ERRO] {package} - NAO INSTALADO")
            checks.append(False)
    
    # Verifica se o banco foi criado
    db_path = os.path.join(os.path.dirname(__file__), "data", "properties.db")
    if os.path.exists(db_path):
        print(f"\n       [OK] Banco de dados criado: {db_path}")
        checks.append(True)
    else:
        print(f"\n       [AVISO] Banco de dados nao encontrado (sera criado na primeira execucao)")
        checks.append(True)  # Não é erro crítico
    
    return all(checks)

def main():
    """Função principal"""
    print("\n" + "="*60)
    print("  ApSearch - Script de Instalacao Automatizada")
    print("="*60)
    
    # Verifica se está no diretório correto
    if not os.path.exists("app.py"):
        print("\n[ERRO] Execute este script a partir do diretorio raiz do projeto!")
        print("       Diretorio atual:", os.getcwd())
        print("       Certifique-se de estar em: C:\\Users\\arman\\Desktop\\ApSearch")
        sys.exit(1)
    
    # Instala dependências
    if not install_dependencies():
        print("\n[AVISO] Alguns pacotes falharam, mas continuando...")
    
    # Inicializa banco
    if not init_database():
        print("\n[ERRO] Falha ao inicializar banco de dados!")
        print("       Voce pode tentar executar manualmente:")
        print("       python database/init_db.py")
        sys.exit(1)
    
    # Verifica instalação
    if verify_installation():
        print("\n" + "="*60)
        print("  [OK] INSTALACAO CONCLUIDA COM SUCESSO!")
        print("="*60)
        print("\n[INFO] Proximos passos:")
        print("       1. Execute: python app.py")
        print("       2. Acesse: http://localhost:5000")
        print("\nBom uso do ApSearch!")
    else:
        print("\n[AVISO] Instalacao concluida com avisos.")
        print("        Alguns componentes podem nao estar funcionando corretamente.")

if __name__ == "__main__":
    main()

