"""
Módulo de exportação de conteúdo em múltiplos formatos.
Suporta TXT, JSON, CSV e Markdown.
"""

import json
import csv
from typing import Dict, List
from datetime import datetime
import os

class Exporter:
    """Exportador de conteúdo em múltiplos formatos."""
    
    def __init__(self):
        self.export_dir = "exports"
        os.makedirs(self.export_dir, exist_ok=True)
    
    def export_txt(self, data: Dict, filename: str = None) -> str:
        """Exporta conteúdo como arquivo TXT."""
        if not filename:
            filename = self._generate_filename('txt')
        
        filepath = os.path.join(self.export_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            # Título
            if data.get('metadata', {}).get('title'):
                f.write(f"{'=' * 60}\n")
                f.write(f"TÍTULO: {data['metadata']['title']}\n")
                f.write(f"{'=' * 60}\n\n")
            
            # Metadados
            f.write("METADADOS:\n")
            f.write(f"{'-' * 60}\n")
            f.write(f"URL: {data.get('url', 'N/A')}\n")
            f.write(f"Data: {datetime.fromtimestamp(data.get('timestamp', 0))}\n")
            if data.get('metadata', {}).get('description'):
                f.write(f"Descrição: {data['metadata']['description']}\n")
            if data.get('metadata', {}).get('author'):
                f.write(f"Autor: {data['metadata']['author']}\n")
            f.write(f"{'-' * 60}\n\n")
            
            # Conteúdo principal
            f.write("CONTEÚDO:\n")
            f.write(f"{'=' * 60}\n\n")
            
            content = data.get('content', {}).get('text', 'Sem conteúdo')
            f.write(content)
            
            # Headings (opcional)
            if data.get('headings'):
                f.write("\n\nESTRUTURA DE HEADINGS:\n")
                f.write(f"{'-' * 60}\n")
                for level, headings in data['headings'].items():
                    if headings:
                        f.write(f"\n{level.upper()}:\n")
                        for h in headings:
                            f.write(f"  - {h}\n")
        
        return filepath
    
    def export_json(self, data: Dict, filename: str = None) -> str:
        """Exporta conteúdo como JSON."""
        if not filename:
            filename = self._generate_filename('json')
        
        filepath = os.path.join(self.export_dir, filename)
        
        # Preparar dados para exportação
        export_data = {
            'export_date': datetime.now().isoformat(),
            'url': data.get('url'),
            'metadata': data.get('metadata', {}),
            'content': data.get('content', {}),
            'headings': data.get('headings', {}),
        }
        
        # Adicionar elementos extras se existirem
        if data.get('links'):
            export_data['links'] = data['links']
        if data.get('images'):
            export_data['images'] = data['images']
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        return filepath
    
    def export_csv(self, data: Dict, filename: str = None) -> str:
        """Exporta conteúdo como CSV."""
        if not filename:
            filename = self._generate_filename('csv')
        
        filepath = os.path.join(self.export_dir, filename)
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Escrever cabeçalho
            writer.writerow(['Campo', 'Valor'])
            
            # Metadados
            writer.writerow(['URL', data.get('url', '')])
            writer.writerow(['Título', data.get('metadata', {}).get('title', '')])
            writer.writerow(['Descrição', data.get('metadata', {}).get('description', '')])
            writer.writerow(['Autor', data.get('metadata', {}).get('author', '')])
            writer.writerow(['Data', datetime.fromtimestamp(data.get('timestamp', 0))])
            
            # Separador
            writer.writerow(['---', '---'])
            
            # Conteúdo por parágrafos
            text = data.get('content', {}).get('text', '')
            paragraphs = text.split('\n\n')
            
            for i, paragraph in enumerate(paragraphs, 1):
                if paragraph.strip():
                    writer.writerow([f'Parágrafo {i}', paragraph.strip()])
        
        return filepath
    
    def export_markdown(self, data: Dict, filename: str = None) -> str:
        """Exporta conteúdo como Markdown."""
        if not filename:
            filename = self._generate_filename('md')
        
        filepath = os.path.join(self.export_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            # Título principal
            title = data.get('metadata', {}).get('title', 'Documento Extraído')
            f.write(f"# {title}\n\n")
            
            # Metadados
            f.write("## Metadados\n\n")
            f.write(f"- **URL:** {data.get('url', 'N/A')}\n")
            f.write(f"- **Data de extração:** {datetime.fromtimestamp(data.get('timestamp', 0))}\n")
            
            if data.get('metadata', {}).get('description'):
                f.write(f"- **Descrição:** {data['metadata']['description']}\n")
            
            if data.get('metadata', {}).get('author'):
                f.write(f"- **Autor:** {data['metadata']['author']}\n")
            
            f.write("\n---\n\n")
            
            # Estrutura de headings
            if data.get('headings'):
                f.write("## Estrutura do Documento\n\n")
                for level, headings in data['headings'].items():
                    if headings:
                        for h in headings:
                            prefix = '#' * (int(level[1]) + 2)
                            f.write(f"{prefix} {h}\n")
                f.write("\n---\n\n")
            
            # Conteúdo principal
            f.write("## Conteúdo\n\n")
            
            text = data.get('content', {}).get('text', '')
            paragraphs = text.split('\n\n')
            
            for paragraph in paragraphs:
                if paragraph.strip():
                    f.write(f"{paragraph.strip()}\n\n")
            
            # Links (se disponíveis)
            if data.get('links'):
                f.write("\n---\n\n")
                f.write("## Links Encontrados\n\n")
                for link in data['links'][:20]:  # Limitar a 20 links
                    f.write(f"- [{link.get('text', 'Link')}]({link.get('url', '#')})\n")
        
        return filepath
    
    def export_sqlite(self, data: Dict, db_path: str = None) -> str:
        """Exporta conteúdo para banco SQLite."""
        import sqlite3
        
        if not db_path:
            db_path = os.path.join(self.export_dir, 'scraped_data.db')
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Criar tabelas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scrapes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT,
                title TEXT,
                description TEXT,
                author TEXT,
                content TEXT,
                source TEXT,
                timestamp DATETIME
            )
        ''')
        
        # Inserir dados
        cursor.execute('''
            INSERT INTO scrapes (url, title, description, author, content, source, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('url'),
            data.get('metadata', {}).get('title'),
            data.get('metadata', {}).get('description'),
            data.get('metadata', {}).get('author'),
            data.get('content', {}).get('text'),
            data.get('content', {}).get('source'),
            datetime.fromtimestamp(data.get('timestamp', 0))
        ))
        
        conn.commit()
        conn.close()
        
        return db_path
    
    def _generate_filename(self, extension: str) -> str:
        """Gera nome de arquivo com timestamp."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"scrape_{timestamp}.{extension}"