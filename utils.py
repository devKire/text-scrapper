"""
Módulo de utilidades para o Text Scraper.
Fornece funções auxiliares para validação, logging e formatação.
"""

import re
import logging
from urllib.parse import urlparse
from datetime import datetime
import threading
from typing import Optional

class Logger:
    """Sistema de logging colorido para a interface."""
    
    def __init__(self):
        self.logs = []
        self.callback = None
    
    def set_callback(self, callback):
        """Define callback para atualizar GUI."""
        self.callback = callback
    
    def log(self, message: str, level: str = "INFO"):
        """Adiciona mensagem de log."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted = f"[{timestamp}] [{level}] {message}"
        self.logs.append(formatted)
        
        if self.callback:
            self.callback(formatted, level)
        
        return formatted
    
    def info(self, message: str):
        """Log nível INFO."""
        return self.log(message, "INFO")
    
    def success(self, message: str):
        """Log nível SUCCESS."""
        return self.log(message, "SUCCESS")
    
    def warning(self, message: str):
        """Log nível WARNING."""
        return self.log(message, "WARNING")
    
    def error(self, message: str):
        """Log nível ERROR."""
        return self.log(message, "ERROR")
    
    def debug(self, message: str):
        """Log nível DEBUG."""
        return self.log(message, "DEBUG")

class URLValidator:
    """Validador de URLs."""
    
    @staticmethod
    def validate(url: str) -> bool:
        """Valida se a URL é válida."""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    @staticmethod
    def normalize(url: str) -> str:
        """Normaliza a URL adicionando http:// se necessário."""
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url

class TextAnalyzer:
    """Analisador de texto."""
    
    @staticmethod
    def count_words(text: str) -> int:
        """Conta palavras no texto."""
        if not text:
            return 0
        return len(re.findall(r'\b\w+\b', text))
    
    @staticmethod
    def count_characters(text: str) -> int:
        """Conta caracteres no texto."""
        return len(text) if text else 0
    
    @staticmethod
    def count_lines(text: str) -> int:
        """Conta linhas no texto."""
        return len(text.splitlines()) if text else 0
    
    @staticmethod
    def count_paragraphs(text: str) -> int:
        """Conta parágrafos no texto."""
        if not text:
            return 0
        return len([p for p in text.split('\n\n') if p.strip()])
    
    @staticmethod
    def get_reading_time(text: str, wpm: int = 200) -> float:
        """Estima tempo de leitura em minutos."""
        words = TextAnalyzer.count_words(text)
        return round(words / wpm, 2)

class RateLimiter:
    """Controlador de taxa de requisições."""
    
    def __init__(self, max_requests: int = 10, time_window: int = 60):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = []
        self.lock = threading.Lock()
    
    def can_request(self) -> bool:
        """Verifica se pode fazer nova requisição."""
        with self.lock:
            now = datetime.now()
            self.requests = [req for req in self.requests 
                           if (now - req).seconds < self.time_window]
            
            if len(self.requests) < self.max_requests:
                self.requests.append(now)
                return True
            return False

class UserAgentRotator:
    """Rotacionador de User-Agents."""
    
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/119.0",
    ]
    
    def __init__(self):
        self.index = 0
    
    def get_next(self) -> str:
        """Retorna próximo User-Agent."""
        ua = self.USER_AGENTS[self.index]
        self.index = (self.index + 1) % len(self.USER_AGENTS)
        return ua

# Logger global
logger = Logger()