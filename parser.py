"""
Módulo de parsing e processamento de texto.
Responsável por limpar, formatar e analisar o conteúdo extraído.
"""

import re
from typing import Dict, List, Optional
from bs4 import BeautifulSoup

class ContentParser:
    """Parser de conteúdo web extraído."""
    
    def __init__(self):
        self.min_paragraph_length = 50
        self.min_line_length = 20
        
    def parse_html(self, html: str) -> Dict:
        """Parse HTML completo e extrai elementos estruturados."""
        soup = BeautifulSoup(html, 'lxml')
        
        return {
            'title': self.extract_title(soup),
            'paragraphs': self.extract_paragraphs(soup),
            'lists': self.extract_lists(soup),
            'tables': self.extract_tables(soup),
            'code_blocks': self.extract_code_blocks(soup),
        }
    
    def extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """Extrai título principal."""
        # Tentar h1 primeiro
        h1 = soup.find('h1')
        if h1:
            return h1.get_text(strip=True)
        
        # Depois title tag
        if soup.title:
            return soup.title.string
        
        return None
    
    def extract_paragraphs(self, soup: BeautifulSoup) -> List[str]:
        """Extrai parágrafos relevantes."""
        paragraphs = []
        
        for p in soup.find_all('p'):
            text = p.get_text(strip=True)
            if len(text) >= self.min_paragraph_length:
                paragraphs.append(text)
        
        return paragraphs
    
    def extract_lists(self, soup: BeautifulSoup) -> List[List[str]]:
        """Extrai listas (ul e ol)."""
        lists = []
        
        for list_elem in soup.find_all(['ul', 'ol']):
            items = []
            for li in list_elem.find_all('li'):
                text = li.get_text(strip=True)
                if text:
                    items.append(text)
            
            if items:
                lists.append(items)
        
        return lists
    
    def extract_tables(self, soup: BeautifulSoup) -> List[Dict]:
        """Extrai tabelas."""
        tables = []
        
        for table in soup.find_all('table'):
            rows = []
            headers = []
            
            # Extrair headers
            thead = table.find('thead')
            if thead:
                headers = [th.get_text(strip=True) for th in thead.find_all('th')]
            
            # Extrair rows
            tbody = table.find('tbody') or table
            for tr in tbody.find_all('tr'):
                row = [td.get_text(strip=True) for td in tr.find_all(['td', 'th'])]
                if row:
                    rows.append(row)
            
            if rows:
                tables.append({
                    'headers': headers,
                    'rows': rows
                })
        
        return tables
    
    def extract_code_blocks(self, soup: BeautifulSoup) -> List[str]:
        """Extrai blocos de código."""
        code_blocks = []
        
        for code in soup.find_all(['code', 'pre']):
            text = code.get_text(strip=True)
            if text:
                code_blocks.append(text)
        
        return code_blocks
    
    def clean_text(self, text: str) -> str:
        """Limpa texto removendo artefatos."""
        if not text:
            return ""
        
        # Remover HTML entities
        import html
        text = html.unescape(text)
        
        # Remover URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Remover múltiplos espaços
        text = re.sub(r'\s+', ' ', text)
        
        # Remover caracteres especiais excessivos
        text = re.sub(r'[^\w\s.,!?;:()\-–—\'\"\[\]{}@#$%&*+=/<>|~`]', '', text)
        
        return text.strip()
    
    def split_into_sections(self, text: str) -> List[Dict]:
        """Divide texto em seções baseado em headings."""
        sections = []
        current_section = {'heading': 'Introdução', 'content': []}
        
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Verificar se é heading
            if re.match(r'^[A-Z][A-Za-z\s]{2,50}$', line) and len(line) < 100:
                if current_section['content']:
                    sections.append(current_section)
                current_section = {
                    'heading': line,
                    'content': []
                }
            else:
                current_section['content'].append(line)
        
        if current_section['content']:
            sections.append(current_section)
        
        return sections
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extrai palavras-chave do texto."""
        # Lista de stop words em português
        stop_words = {'de', 'a', 'o', 'que', 'e', 'do', 'da', 'em', 'um', 'para', 
                      'com', 'não', 'uma', 'os', 'no', 'se', 'na', 'por', 'mais',
                      'as', 'dos', 'como', 'mas', 'ao', 'ele', 'das', 'à', 'seu',
                      'sua', 'ou', 'quando', 'muito', 'nos', 'já', 'eu', 'também',
                      'só', 'pelo', 'pela', 'até', 'isso', 'ela', 'entre', 'depois',
                      'sem', 'mesmo', 'aos', 'seus', 'quem', 'nas', 'me', 'esse',
                      'eles', 'você', 'essa', 'num', 'nem', 'suas', 'meu', 'às',
                      'minha', 'numa', 'pelos', 'elas', 'qual', 'nós', 'lhe', 'deles',
                      'essas', 'esses', 'pelas', 'este', 'dele', 'tu', 'te', 'vocês',
                      'vos', 'lhes', 'meus', 'minhas', 'teu', 'tua', 'teus', 'tuas',
                      'nosso', 'nossa', 'nossos', 'nossas', 'dela', 'delas', 'esta',
                      'estes', 'estas', 'aquele', 'aquela', 'aqueles', 'aquelas',
                      'isto', 'aquilo', 'the', 'and', 'for', 'are', 'but', 'not',
                      'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out',
                      'has', 'have', 'been', 'some', 'their', 'what', 'will', 'when',
                      'who', 'how', 'from', 'with', 'this', 'that'}
        
        # Tokenizar e contar palavras
        words = re.findall(r'\b\w+\b', text.lower())
        word_freq = {}
        
        for word in words:
            if word not in stop_words and len(word) > 2:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Ordenar por frequência
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        
        return [word for word, freq in sorted_words[:max_keywords]]
    
    def summarize(self, text: str, max_sentences: int = 3) -> str:
        """Sumarização simples baseada em frequência de palavras."""
        if not text:
            return ""
        
        # Dividir em sentenças
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
        
        if len(sentences) <= max_sentences:
            return text
        
        # Calcular frequência de palavras
        word_freq = {}
        for sentence in sentences:
            words = re.findall(r'\b\w+\b', sentence.lower())
            for word in words:
                if len(word) > 3:
                    word_freq[word] = word_freq.get(word, 0) + 1
        
        # Pontuar sentenças
        sentence_scores = {}
        for i, sentence in enumerate(sentences):
            score = 0
            words = re.findall(r'\b\w+\b', sentence.lower())
            for word in words:
                if word in word_freq:
                    score += word_freq[word]
            sentence_scores[i] = score / len(words) if words else 0
        
        # Selecionar melhores sentenças
        top_sentences = sorted(sentence_scores.items(), 
                              key=lambda x: x[1], 
                              reverse=True)[:max_sentences]
        top_sentences = sorted(top_sentences, key=lambda x: x[0])
        
        return '. '.join([sentences[i] for i, _ in top_sentences]) + '.'