"""
Módulo de scraping para extração de conteúdo web.
Suporta scraping estático e dinâmico com múltiplas estratégias.
"""

import requests
from bs4 import BeautifulSoup
from typing import Dict, Optional, List
import time
from readability import Document
import newspaper
from utils import Logger, UserAgentRotator, URLValidator
import urllib3

# Desabilitar avisos de SSL inseguro
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class WebScraper:
    """Scraper web inteligente com múltiplas estratégias."""
    
    def __init__(self, logger: Logger):
        self.logger = logger
        self.user_agent_rotator = UserAgentRotator()
        self.session = requests.Session()
        self.timeout = 30
        self.max_retries = 3
        
        # Configurar Selenium (inicialização lazy)
        self.driver = None
        
    def _init_selenium(self):
        """Inicializa o Selenium WebDriver."""
        if self.driver is None:
            try:
                from selenium import webdriver
                from selenium.webdriver.chrome.service import Service
                from selenium.webdriver.chrome.options import Options
                from webdriver_manager.chrome import ChromeDriverManager
                
                self.logger.info("Inicializando Chrome WebDriver...")
                
                chrome_options = Options()
                chrome_options.add_argument('--headless')  # Modo headless
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                chrome_options.add_argument('--disable-gpu')
                chrome_options.add_argument('--window-size=1920,1080')
                chrome_options.add_argument('--ignore-certificate-errors')
                chrome_options.add_argument('--disable-blink-features=AutomationControlled')
                chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
                chrome_options.add_experimental_option('useAutomationExtension', False)
                
                # User agent
                chrome_options.add_argument(f'user-agent={self.user_agent_rotator.get_next()}')
                
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
                self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                
                self.logger.success("Chrome WebDriver inicializado")
                
            except Exception as e:
                self.logger.error(f"Falha ao inicializar Selenium: {str(e)}")
                self.driver = None
    
    def fetch_with_selenium(self, url: str) -> Optional[str]:
        """Busca página renderizada com JavaScript usando Selenium."""
        try:
            self._init_selenium()
            
            if self.driver is None:
                return None
            
            self.logger.info("Carregando página com Selenium (renderização JS)...")
            self.driver.get(url)
            
            # Aguardar carregamento da página
            time.sleep(3)  # Aguarda renderização inicial
            
            # Tentar detectar quando a página termina de carregar
            try:
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                from selenium.webdriver.common.by import By
                
                # Esperar por elementos comuns em SPAs
                WebDriverWait(self.driver, 10).until(
                    lambda driver: driver.execute_script("return document.readyState") == "complete"
                )
                
                # Aguardar um pouco mais para conteúdo dinâmico
                time.sleep(2)
                
            except Exception as e:
                self.logger.warning(f"Aguardando timeout de renderização: {str(e)[:50]}")
            
            # Rolar a página para carregar conteúdo lazy
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(0.5)
            
            # Obter HTML renderizado
            html = self.driver.page_source
            self.logger.success(f"Página renderizada obtida: {len(html)} caracteres")
            
            return html
            
        except Exception as e:
            self.logger.error(f"Erro no Selenium: {str(e)}")
            return None
    
    def fetch_url(self, url: str, headers: Optional[Dict] = None) -> Optional[str]:
        """Busca conteúdo de uma URL com retry automático."""
        if not headers:
            headers = {
                'User-Agent': self.user_agent_rotator.get_next(),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
        
        # Primeiro tenta com requests normal
        ssl_configs = [
            {'verify': True},
            {'verify': False},
        ]
        
        for config in ssl_configs:
            for attempt in range(self.max_retries):
                try:
                    self.logger.info(f"Tentativa {attempt + 1} (SSL verify={config['verify']})")
                    
                    response = self.session.get(
                        url, 
                        headers=headers, 
                        timeout=self.timeout,
                        **config
                    )
                    response.raise_for_status()
                    response.encoding = response.apparent_encoding
                    
                    if not config['verify']:
                        self.logger.warning("⚠️ Conexão sem verificação SSL")
                    
                    self.logger.success(f"✅ Página carregada: HTTP {response.status_code}")
                    
                    # Verificar se a página tem pouco conteúdo (possível SPA)
                    if len(response.text) < 5000 and self._is_likely_spa(response.text):
                        self.logger.warning("🔍 Possível SPA detectada, tentando com Selenium...")
                        selenium_html = self.fetch_with_selenium(url)
                        if selenium_html:
                            return selenium_html
                    
                    return response.text
                    
                except requests.exceptions.SSLError as e:
                    self.logger.warning(f"❌ Erro SSL: {str(e)[:80]}")
                    break
                    
                except requests.exceptions.Timeout:
                    self.logger.warning(f"⏱️ Timeout na tentativa {attempt + 1}")
                    if attempt < self.max_retries - 1:
                        time.sleep(2 ** attempt)
                        
                except requests.RequestException as e:
                    self.logger.warning(f"❌ Tentativa {attempt + 1} falhou: {str(e)[:80]}")
                    if attempt < self.max_retries - 1:
                        time.sleep(2 ** attempt)
        
        # Se todas as tentativas falharam, tenta Selenium
        self.logger.warning("Requests falhou, tentando com Selenium...")
        selenium_html = self.fetch_with_selenium(url)
        if selenium_html:
            return selenium_html
        
        self.logger.error(f"🚫 Falha definitiva após todas as tentativas")
        return None
    
    def _is_likely_spa(self, html: str) -> bool:
        """Verifica se a página parece ser uma SPA."""
        soup = BeautifulSoup(html, 'lxml')
        
        # Indicadores de SPA
        spa_indicators = [
            soup.find('div', id='root'),
            soup.find('div', id='app'),
            soup.find('div', id='__next'),  # Next.js
            soup.find('div', id='__nuxt'),  # Nuxt.js
            soup.find('script', src=lambda x: x and ('react' in x.lower() or 'vue' in x.lower() or 'angular' in x.lower())),
        ]
        
        # Verificar se tem pouco texto visível
        body_text = soup.get_text(strip=True)
        has_little_text = len(body_text) < 500
        
        return any(spa_indicators) or has_little_text
    
    def detect_dynamic_content(self, html: str) -> bool:
        """Detecta páginas que realmente dependem de JavaScript para o conteúdo principal.

        Ter arquivos JavaScript na página não significa que o conteúdo seja dinâmico.
        O comportamento antigo marcava praticamente qualquer site moderno como dinâmico.
        """
        return self._is_likely_spa(html)
    
    def extract_with_readability(self, html: str) -> Dict:
        """Extrai conteúdo usando readability-lxml."""
        try:
            doc = Document(html)
            return {
                'title': doc.title(),
                'content': doc.summary(),
                'text': BeautifulSoup(doc.summary(), 'lxml').get_text(separator='\n', strip=True)
            }
        except Exception as e:
            self.logger.error(f"Erro na extração readability: {str(e)}")
            return None
    
    def extract_with_newspaper(self, url: str, html: str) -> Dict:
        """Extrai conteúdo usando newspaper3k."""
        try:
            from newspaper import Article
            article = Article(url)
            article.download(input_html=html)
            article.parse()
            
            # Tentar extrair também linguagem natural
            try:
                article.nlp()
                keywords = article.keywords
                summary = article.summary
            except:
                keywords = []
                summary = ''
            
            return {
                'title': article.title,
                'text': article.text,
                'authors': article.authors,
                'publish_date': str(article.publish_date) if article.publish_date else None,
                'top_image': article.top_image,
                'images': list(article.images),
                'keywords': keywords,
                'summary': summary,
            }
        except Exception as e:
            self.logger.error(f"Erro na extração newspaper: {str(e)}")
            return None
    
    def _find_main_content(self, soup: BeautifulSoup):
        """Localiza o container mais provável do conteúdo editorial.

        Os seletores mais específicos vêm primeiro para evitar sidebar, navegação,
        posts relacionados e outros blocos que costumam existir dentro de <main>.
        """
        selectors = [
            '[itemprop="articleBody"]',
            '.entry-content',
            '.post-content',
            '.td-post-content',
            '.article-content',
            '.single-post-content',
            '.post-body',
            '.article-body',
            'article .content',
            'article',
            'main',
        ]

        for selector in selectors:
            try:
                for candidate in soup.select(selector):
                    text = candidate.get_text(' ', strip=True)
                    if len(text) >= 300:
                        return candidate
            except Exception:
                continue

        return soup.body or soup

    def _element_text(self, element) -> str:
        """Extrai texto de um elemento preservando espaços inline e <br>."""
        import re

        # Trabalhar em uma cópia HTML para não alterar a árvore original.
        fragment = BeautifulSoup(str(element), 'lxml')
        copied = fragment.find(element.name)
        if copied is None:
            return ''

        # Um <li> pode conter outra lista. Remover a lista filha evita duplicação.
        if element.name == 'li':
            for nested_list in copied.find_all(['ul', 'ol']):
                nested_list.decompose()

        # Preservar quebras explícitas sem colar o texto antes/depois delas.
        for br in copied.find_all('br'):
            br.replace_with('|||TEXT_SCRAPER_BR|||')

        text = copied.get_text(' ', strip=True)
        text = re.sub(r'\s*\|\|\|TEXT_SCRAPER_BR\|\|\|\s*', '\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r' *\n *', '\n', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def extract_structured_content(self, html: str) -> Dict:
        """Extrai o artigo em ordem de DOM, preservando títulos e parágrafos.

        Em vez de buscar todos os headings, depois todos os parágrafos e depois
        todas as listas, percorremos os elementos de bloco na sequência em que
        aparecem na página.
        """
        if not html:
            return {'text': '', 'blocks': [], 'headings': {}}

        soup = BeautifulSoup(html, 'lxml')
        main_content = self._find_main_content(soup)

        # Clonar somente o container principal para podermos limpar sem afetar
        # metadados, links e imagens extraídos da página original.
        cleaned = BeautifulSoup(str(main_content), 'lxml')

        # Elementos que nunca fazem parte do texto editorial.
        for tag in cleaned.find_all([
            'script', 'style', 'noscript', 'iframe', 'form', 'button', 'input',
            'select', 'textarea', 'svg', 'canvas', 'nav', 'footer', 'aside'
        ]):
            tag.decompose()

        # Ruídos comuns de WordPress/CMS. Como estamos dentro do container do
        # artigo, estes seletores são usados apenas para blocos auxiliares.
        noise_selectors = [
            '.related-posts', '.related_posts', '.yarpp-related', '.jp-relatedposts',
            '.post-navigation', '.navigation', '.nav-links', '.sharedaddy',
            '.share', '.social-share', '.social-sharing', '.comments-area',
            '#comments', '.author-box', '.author-info', '.advertisement',
            '.adsbygoogle', '.adsense', '.sidebar', '.widget-area', '.entry-footer',
            '.post-tags', '.tags-links', '.breadcrumbs', '.breadcrumb'
        ]
        for selector in noise_selectors:
            try:
                for node in cleaned.select(selector):
                    node.decompose()
            except Exception:
                pass

        block_tags = ['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'li', 'figcaption', 'pre']
        blocks = []
        headings = {f'h{i}': [] for i in range(1, 7)}

        # Se um heading de ruído conhecido aparecer depois do conteúdo, paramos
        # antes da seção de recomendações/sidebar.
        stop_headings = {
            'artigos relacionados', 'posts relacionados', 'related posts',
            'posts recentes', 'recent posts'
        }

        previous_signature = None
        for element in cleaned.find_all(block_tags):
            # Evitar duplicidade em <li><p>...</p></li>.
            if element.name == 'p' and element.find_parent('li') is not None:
                continue

            text_value = self._element_text(element)
            if not text_value:
                continue

            normalized_heading = ' '.join(text_value.lower().split()).rstrip(':')
            if element.name in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
                if normalized_heading in stop_headings and len(blocks) >= 5:
                    break

                level = int(element.name[1])
                block = {
                    'type': 'heading',
                    'level': level,
                    'tag': element.name,
                    'text': text_value,
                }
                headings[element.name].append(text_value)
            elif element.name == 'li':
                block = {'type': 'list_item', 'text': text_value}
            elif element.name == 'pre':
                block = {'type': 'pre', 'text': text_value}
            elif element.name == 'figcaption':
                block = {'type': 'caption', 'text': text_value}
            else:
                block = {'type': 'paragraph', 'text': text_value}

            signature = (block.get('type'), block.get('level'), block['text'])
            if signature == previous_signature:
                continue

            blocks.append(block)
            previous_signature = signature

        # Formato texto: cada bloco permanece separado, na ordem original.
        text_parts = []
        for block in blocks:
            if block['type'] == 'list_item':
                text_parts.append(f"• {block['text']}")
            else:
                text_parts.append(block['text'])

        return {
            'text': '\n\n'.join(text_parts).strip(),
            'blocks': blocks,
            'headings': {k: v for k, v in headings.items() if v},
        }

    def extract_text_fallback(self, html: str) -> str:
        """Fallback estrutural que mantém a ordem original do documento."""
        structured = self.extract_structured_content(html)
        if structured.get('text'):
            return structured['text']

        soup = BeautifulSoup(html, 'lxml')
        return soup.get_text(separator='\n', strip=True)

    def extract_metadata(self, soup: BeautifulSoup) -> Dict:
        """Extrai metadados da página."""
        metadata = {
            'title': None,
            'description': None,
            'keywords': None,
            'author': None,
            'og_title': None,
            'og_description': None,
            'og_image': None,
            'twitter_card': None,
        }
        
        # Title
        if soup.title:
            metadata['title'] = soup.title.string
        
        # Meta tags
        for meta in soup.find_all('meta'):
            name = meta.get('name', '').lower()
            property_ = meta.get('property', '').lower()
            content = meta.get('content', '')
            
            if name == 'description':
                metadata['description'] = content
            elif name == 'keywords':
                metadata['keywords'] = content
            elif name == 'author':
                metadata['author'] = content
            elif property_ == 'og:title':
                metadata['og_title'] = content
            elif property_ == 'og:description':
                metadata['og_description'] = content
            elif property_ == 'og:image':
                metadata['og_image'] = content
            elif name == 'twitter:card':
                metadata['twitter_card'] = content
        
        return metadata
    
    def extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """Extrai links da página."""
        links = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            text = a.get_text(strip=True)
            
            # Normalizar URL
            if href.startswith('/'):
                from urllib.parse import urljoin
                href = urljoin(base_url, href)
            
            if href.startswith(('http://', 'https://')):
                links.append({
                    'url': href,
                    'text': text,
                    'type': 'internal' if base_url in href else 'external'
                })
        
        return links
    
    def extract_images(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """Extrai imagens da página."""
        images = []
        for img in soup.find_all('img', src=True):
            src = img['src']
            alt = img.get('alt', '')
            
            # Normalizar URL
            if src.startswith('/'):
                from urllib.parse import urljoin
                src = urljoin(base_url, src)
            
            if src.startswith(('http://', 'https://', 'data:')):
                images.append({
                    'url': src,
                    'alt': alt,
                    'width': img.get('width'),
                    'height': img.get('height')
                })
        
        return images
    
    def extract_headings(self, soup: BeautifulSoup) -> Dict:
        """Extrai estrutura de headings."""
        headings = {
            'h1': [h.get_text(strip=True) for h in soup.find_all('h1')],
            'h2': [h.get_text(strip=True) for h in soup.find_all('h2')],
            'h3': [h.get_text(strip=True) for h in soup.find_all('h3')],
        }
        return headings
    
    def scrape(self, url: str, extract_links: bool = False, 
               extract_images: bool = False, force_selenium: bool = False) -> Dict:
        """Método principal de scraping."""
        
        # Validar URL
        if not URLValidator.validate(url):
            self.logger.error("URL inválida")
            return None
        
        url = URLValidator.normalize(url)
        self.logger.info(f"Iniciando scraping de: {url}")
        
        # Buscar HTML (com fallback para Selenium se necessário)
        if force_selenium:
            html = self.fetch_with_selenium(url)
        else:
            html = self.fetch_url(url)
            
        if not html:
            return None
        
        # Parsear HTML
        soup = BeautifulSoup(html, 'lxml')
        
        # Detectar conteúdo dinâmico
        is_dynamic = self.detect_dynamic_content(html)
        if is_dynamic and not force_selenium:
            self.logger.warning("Conteúdo dinâmico detectado, usando Selenium...")
            html = self.fetch_with_selenium(url)
            if html:
                soup = BeautifulSoup(html, 'lxml')
        
        # Extrair metadados
        metadata = self.extract_metadata(soup)

        # Compilar resultado
        result = {
            'url': url,
            'timestamp': time.time(),
            'metadata': metadata,
            'content': {},
        }

        # Estratégia principal: DOM estruturado em ordem real.
        # Readability/newspaper ficam apenas como fallback; não escolhemos mais
        # simplesmente o maior texto, pois isso costuma trazer sidebar e relacionados.
        structured_data = self.extract_structured_content(html)

        if structured_data.get('text'):
            result['content']['text'] = self.clean_text(structured_data['text'])
            result['content']['blocks'] = structured_data.get('blocks', [])
            result['content']['source'] = 'structured_dom'
            result['headings'] = structured_data.get('headings', {})
            self.logger.info(
                f"Fonte do conteúdo: structured_dom "
                f"({len(result['content']['text'])} caracteres / "
                f"{len(structured_data.get('blocks', []))} blocos)"
            )
        else:
            readability_data = self.extract_with_readability(html)
            newspaper_data = self.extract_with_newspaper(url, html)

            if readability_data and readability_data.get('text'):
                result['content']['text'] = self.clean_text(readability_data['text'])
                result['content']['source'] = 'readability'
            elif newspaper_data and newspaper_data.get('text'):
                result['content']['text'] = self.clean_text(newspaper_data['text'])
                result['content']['source'] = 'newspaper3k'
            else:
                fallback_text = self.extract_text_fallback(html)
                result['content']['text'] = self.clean_text(fallback_text) if fallback_text else "Nenhum conteúdo textual encontrado"
                result['content']['source'] = 'fallback' if fallback_text else 'none'
        
        # Extrair elementos adicionais
        if extract_links:
            result['links'] = self.extract_links(soup, url)
            self.logger.info(f"Links extraídos: {len(result['links'])}")
        
        if extract_images:
            result['images'] = self.extract_images(soup, url)
            self.logger.info(f"Imagens extraídas: {len(result['images'])}")
        
        # Extrair headings da página apenas se a estratégia estruturada não
        # tiver produzido headings do corpo do artigo.
        if not result.get('headings'):
            result['headings'] = self.extract_headings(soup)
        
        self.logger.success("✅ Scraping concluído com sucesso")
        return result
    
    def clean_text(self, text: str) -> str:
        """Limpa e formata o texto extraído."""
        import re
        
        if not text:
            return ""
        
        # Remover múltiplos espaços
        text = re.sub(r' +', ' ', text)
        
        # Remover múltiplas quebras de linha (mais de 2)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remover espaços no início e fim de cada linha
        lines = [line.strip() for line in text.split('\n')]
        
        # Remover linhas muito curtas e duplicadas consecutivas
        cleaned_lines = []
        prev_line = None
        
        for line in lines:
            # Pular linhas vazias consecutivas
            if not line and prev_line == '':
                continue
            # Manter linhas com conteúdo significativo
            if len(line) >= 2 or line == '':
                if line != prev_line:
                    cleaned_lines.append(line)
                    prev_line = line
        
        return '\n'.join(cleaned_lines)
    
    def scrape_multiple(self, urls: List[str], **kwargs) -> List[Dict]:
        """Scrape múltiplas URLs."""
        results = []
        
        for i, url in enumerate(urls, 1):
            self.logger.info(f"Processando URL {i}/{len(urls)}")
            result = self.scrape(url, **kwargs)
            if result:
                results.append(result)
            
            # Delay entre requisições
            if i < len(urls):
                time.sleep(2)
        
        return results
    
    def close(self):
        """Fecha o WebDriver se estiver aberto."""
        if self.driver:
            try:
                self.driver.quit()
                self.logger.info("WebDriver fechado")
            except:
                pass