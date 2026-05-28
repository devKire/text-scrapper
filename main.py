#!/usr/bin/env python3
"""
Text Scraper Pro - Aplicativo de Extração de Texto Web
Versão: 1.0.0
Autor: Sistema de Extração Inteligente

Aplicativo desktop profissional para extração de conteúdo textual de páginas web,
com interface moderna e múltiplas opções de exportação.
"""

import sys
import os

def setup_environment():
    """Configura ambiente de execução."""
    # Adicionar diretório atual ao path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    # Criar diretórios necessários
    os.makedirs('exports', exist_ok=True)
    os.makedirs('logs', exist_ok=True)

def check_dependencies():
    """Verifica dependências instaladas."""
    required_packages = {
    'customtkinter': 'customtkinter',
    'requests': 'requests',
    'bs4': 'beautifulsoup4',       
    'lxml': 'lxml',
}
    
    missing = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print("Pacotes necessários não encontrados:")
        for pkg in missing:
            print(f"  - {pkg}")
        print("\nInstale com: pip install -r requirements.txt")
        sys.exit(1)

def main():
    """Função principal."""
    print("=" * 60)
    print("  Text Scraper Pro - Extrator de Texto Web")
    print("=" * 60)
    print()
    
    # Configurar ambiente
    setup_environment()
    
    # Verificar dependências
    check_dependencies()
    
    # Importar GUI
    from gui import TextScraperGUI
    
    # Iniciar aplicação
    app = TextScraperGUI()
    
    print("✓ Aplicação iniciada")
    print("  Interface carregada com sucesso")
    print("  Aguardando interação do usuário...")
    
    app.run()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nAplicação encerrada pelo usuário.")
        sys.exit(0)
    except Exception as e:
        print(f"\nErro fatal: {str(e)}")
        sys.exit(1)