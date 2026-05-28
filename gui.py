"""
Interface gráfica moderna usando CustomTkinter.
Design inspirado em ferramentas profissionais como DevTools e VSCode.
"""

import customtkinter as ctk
from tkinter import messagebox, filedialog
import threading
import time
from datetime import datetime
from typing import Optional, Dict

# Configurar tema
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class TextScraperGUI:
    """Interface gráfica principal do Text Scraper."""
    
    def __init__(self):
        self.window = ctk.CTk()
        self.window.title("Text Scraper Pro - Extrator de Texto Web")
        self.window.geometry("1400x900")
        
        # Configurar grid
        self.window.grid_columnconfigure(1, weight=1)
        self.window.grid_rowconfigure(0, weight=1)
        
        # Inicializar variáveis
        self.current_data: Optional[Dict] = None
        self.scraping_thread = None
        self.logger = None
        self.scraper = None  # Guardar referência do scraper
        
        # Criar interface
        self.create_sidebar()
        self.create_main_area()
        self.create_status_bar()
        
        # Configurar fechamento
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def create_sidebar(self):
        """Cria barra lateral com controles."""
        sidebar = ctk.CTkFrame(self.window, width=320, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        
        # Área scrollável para sidebar (caso muitos controles)
        sidebar_content = ctk.CTkScrollableFrame(sidebar, fg_color="transparent")
        sidebar_content.pack(fill="both", expand=True)
        
        # Logo/Título
        title_frame = ctk.CTkFrame(sidebar_content, fg_color="transparent")
        title_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(
            title_frame,
            text="📄 Text Scraper",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            title_frame,
            text="Extrator de Texto Inteligente",
            font=ctk.CTkFont(size=12),
            text_color="gray70"
        ).pack(anchor="w")
        
        # Separador
        ctk.CTkFrame(sidebar_content, height=2, fg_color="gray30").pack(fill="x", padx=20, pady=10)
        
        # Seção URL
        url_section = ctk.CTkFrame(sidebar_content, fg_color="transparent")
        url_section.pack(fill="x", padx=20, pady=(10, 5))
        
        ctk.CTkLabel(
            url_section,
            text="🌐 URL do Site",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        
        # Frame para URL com botão colar
        url_input_frame = ctk.CTkFrame(sidebar_content, fg_color="transparent")
        url_input_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        self.url_entry = ctk.CTkEntry(
            url_input_frame,
            placeholder_text="https://exemplo.com",
            height=40,
            font=ctk.CTkFont(size=13)
        )
        self.url_entry.pack(fill="x", side="left", expand=True)
        
        # Botão colar URL
        paste_btn = ctk.CTkButton(
            url_input_frame,
            text="📋",
            width=40,
            height=40,
            command=self.paste_url,
            font=ctk.CTkFont(size=16)
        )
        paste_btn.pack(side="right", padx=(5, 0))
        
        # Opções de extração
        options_section = ctk.CTkFrame(sidebar_content, fg_color="transparent")
        options_section.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(
            options_section,
            text="⚙️ Opções de Extração",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", pady=(0, 10))
        
        # Checkboxes
        self.extract_links_var = ctk.BooleanVar(value=True)
        self.extract_links_cb = ctk.CTkCheckBox(
            options_section,
            text="🔗 Extrair Links",
            variable=self.extract_links_var,
            font=ctk.CTkFont(size=13)
        )
        self.extract_links_cb.pack(anchor="w", pady=3)
        
        self.extract_images_var = ctk.BooleanVar(value=False)
        self.extract_images_cb = ctk.CTkCheckBox(
            options_section,
            text="🖼️ Extrair Imagens",
            variable=self.extract_images_var,
            font=ctk.CTkFont(size=13)
        )
        self.extract_images_cb.pack(anchor="w", pady=3)
        
        self.extract_metadata_var = ctk.BooleanVar(value=True)
        self.extract_metadata_cb = ctk.CTkCheckBox(
            options_section,
            text="📋 Extrair Metadados",
            variable=self.extract_metadata_var,
            font=ctk.CTkFont(size=13)
        )
        self.extract_metadata_cb.pack(anchor="w", pady=3)
        
        # NOVA OPÇÃO: Forçar Selenium
        self.force_selenium_var = ctk.BooleanVar(value=False)
        self.force_selenium_cb = ctk.CTkCheckBox(
            options_section,
            text="🚀 Forçar Selenium (Sites Dinâmicos)",
            variable=self.force_selenium_var,
            font=ctk.CTkFont(size=13),
            fg_color="#E67E22",
            hover_color="#D35400"
        )
        self.force_selenium_cb.pack(anchor="w", pady=3)
        
        # Label explicativa
        ctk.CTkLabel(
            options_section,
            text="⚠️ Selenium é mais lento, mas extrai\nconteúdo de sites com JavaScript",
            font=ctk.CTkFont(size=10),
            text_color="gray60"
        ).pack(anchor="w", pady=(0, 5))
        
        # Separador
        ctk.CTkFrame(sidebar_content, height=2, fg_color="gray30").pack(fill="x", padx=20, pady=10)
        
        # Botão Extrair
        self.extract_button = ctk.CTkButton(
            sidebar_content,
            text="🚀 Extrair Texto",
            command=self.start_scraping,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#2563eb",
            hover_color="#1d4ed8"
        )
        self.extract_button.pack(fill="x", padx=20, pady=(10, 5))
        
        # Botão Parar (inicialmente escondido)
        self.stop_button = ctk.CTkButton(
            sidebar_content,
            text="⏹️ Parar Extração",
            command=self.stop_scraping,
            height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#E74C3C",
            hover_color="#C0392B"
        )
        # Não empacotar ainda, será mostrado durante scraping
        
        # Barra de progresso
        self.progress_frame = ctk.CTkFrame(sidebar_content, fg_color="transparent")
        self.progress_frame.pack(fill="x", padx=20, pady=(10, 5))
        
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame)
        self.progress_bar.pack(fill="x")
        self.progress_bar.set(0)
        
        self.progress_label = ctk.CTkLabel(
            self.progress_frame,
            text="0%",
            font=ctk.CTkFont(size=10),
            text_color="gray70"
        )
        self.progress_label.pack(anchor="e")
        
        # Separador
        ctk.CTkFrame(sidebar_content, height=2, fg_color="gray30").pack(fill="x", padx=20, pady=10)
        
        # Botões de ação
        actions_section = ctk.CTkFrame(sidebar_content, fg_color="transparent")
        actions_section.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkLabel(
            actions_section,
            text="🔧 Ações",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        
        self.copy_button = ctk.CTkButton(
            actions_section,
            text="📋 Copiar Texto",
            command=self.copy_text,
            font=ctk.CTkFont(size=13),
            height=38
        )
        self.copy_button.pack(fill="x", pady=2)
        
        self.clear_button = ctk.CTkButton(
            actions_section,
            text="🗑️ Limpar Tudo",
            command=self.clear_all,
            font=ctk.CTkFont(size=13),
            fg_color="gray30",
            hover_color="gray40",
            height=38
        )
        self.clear_button.pack(fill="x", pady=2)
        
        # Seção Exportação
        export_section = ctk.CTkFrame(sidebar_content, fg_color="transparent")
        export_section.pack(fill="x", padx=20, pady=(15, 10))
        
        ctk.CTkLabel(
            export_section,
            text="💾 Exportar Como",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", pady=(0, 10))
        
        # Grid de botões de exportação
        export_grid = ctk.CTkFrame(export_section, fg_color="transparent")
        export_grid.pack(fill="x")
        export_grid.grid_columnconfigure((0, 1), weight=1)
        
        self.export_txt_btn = ctk.CTkButton(
            export_grid,
            text="📝 TXT",
            command=lambda: self.export_data('txt'),
            font=ctk.CTkFont(size=13),
            fg_color="#059669",
            hover_color="#047857",
            height=38
        )
        self.export_txt_btn.grid(row=0, column=0, padx=(0, 2), pady=2, sticky="ew")
        
        self.export_json_btn = ctk.CTkButton(
            export_grid,
            text="📊 JSON",
            command=lambda: self.export_data('json'),
            font=ctk.CTkFont(size=13),
            fg_color="#059669",
            hover_color="#047857",
            height=38
        )
        self.export_json_btn.grid(row=0, column=1, padx=(2, 0), pady=2, sticky="ew")
        
        self.export_csv_btn = ctk.CTkButton(
            export_grid,
            text="📈 CSV",
            command=lambda: self.export_data('csv'),
            font=ctk.CTkFont(size=13),
            fg_color="#059669",
            hover_color="#047857",
            height=38
        )
        self.export_csv_btn.grid(row=1, column=0, padx=(0, 2), pady=2, sticky="ew")
        
        self.export_md_btn = ctk.CTkButton(
            export_grid,
            text="📋 Markdown",
            command=lambda: self.export_data('markdown'),
            font=ctk.CTkFont(size=13),
            fg_color="#059669",
            hover_color="#047857",
            height=38
        )
        self.export_md_btn.grid(row=1, column=1, padx=(2, 0), pady=2, sticky="ew")
        
        # Botão exportar SQLite
        self.export_sqlite_btn = ctk.CTkButton(
            export_grid,
            text="🗄️ SQLite",
            command=lambda: self.export_data('sqlite'),
            font=ctk.CTkFont(size=13),
            fg_color="#8B5CF6",
            hover_color="#7C3AED",
            height=38
        )
        self.export_sqlite_btn.grid(row=2, column=0, columnspan=2, pady=2, sticky="ew")
        
    def create_main_area(self):
        """Cria área principal com abas."""
        main_container = ctk.CTkFrame(self.window, fg_color="transparent")
        main_container.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        main_container.grid_columnconfigure(0, weight=1)
        main_container.grid_rowconfigure(1, weight=1)
        
        # Abas
        self.tabview = ctk.CTkTabview(
            main_container,
            fg_color="transparent"
        )
        self.tabview.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        self.tabview.add("📄 Texto Extraído")
        self.tabview.add("📊 Logs")
        self.tabview.add("🔍 Análise")
        self.tabview.add("🖼️ Preview")
        
        # Configurar tab de texto
        text_tab = self.tabview.tab("📄 Texto Extraído")
        text_tab.grid_rowconfigure(0, weight=1)
        text_tab.grid_columnconfigure(0, weight=1)
        
        # Área de texto principal com scrollbar
        self.text_area = ctk.CTkTextbox(
            text_tab,
            font=ctk.CTkFont(size=13, family="Consolas"),
            wrap="word",
            border_width=1,
            border_color="gray30"
        )
        self.text_area.grid(row=0, column=0, sticky="nsew")
        
        # Área de logs
        log_tab = self.tabview.tab("📊 Logs")
        log_tab.grid_rowconfigure(0, weight=1)
        log_tab.grid_columnconfigure(0, weight=1)
        
        self.log_area = ctk.CTkTextbox(
            log_tab,
            font=ctk.CTkFont(size=12, family="Consolas"),
            wrap="word",
            fg_color="#0a0a0a",
            text_color="#00ff00"
        )
        self.log_area.grid(row=0, column=0, sticky="nsew")
        
        # Área de análise
        self.analysis_frame = ctk.CTkScrollableFrame(
            self.tabview.tab("🔍 Análise"),
            fg_color="transparent"
        )
        self.analysis_frame.pack(fill="both", expand=True)
        
        # Área de preview (para futura visualização HTML)
        preview_tab = self.tabview.tab("🖼️ Preview")
        preview_tab.grid_rowconfigure(0, weight=1)
        preview_tab.grid_columnconfigure(0, weight=1)
        
        self.preview_label = ctk.CTkLabel(
            preview_tab,
            text="Preview do conteúdo extraído\n(selecione uma URL com imagens)",
            font=ctk.CTkFont(size=14),
            text_color="gray70"
        )
        self.preview_label.grid(row=0, column=0, sticky="nsew")
        
    def create_status_bar(self):
        """Cria barra de status inferior."""
        status_bar = ctk.CTkFrame(self.window, height=45, corner_radius=0)
        status_bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        status_bar.grid_propagate(False)
        
        # Grid para organizar status bar
        status_bar.grid_columnconfigure(0, weight=1)
        status_bar.grid_columnconfigure(1, weight=2)
        status_bar.grid_columnconfigure(2, weight=1)
        
        # Status
        self.status_label = ctk.CTkLabel(
            status_bar,
            text="✅ Pronto",
            font=ctk.CTkFont(size=12)
        )
        self.status_label.grid(row=0, column=0, padx=20, pady=5, sticky="w")
        
        # Contadores
        self.stats_label = ctk.CTkLabel(
            status_bar,
            text="Caracteres: 0 | Palavras: 0 | Linhas: 0 | Parágrafos: 0",
            font=ctk.CTkFont(size=11),
            text_color="gray70"
        )
        self.stats_label.grid(row=0, column=1, pady=5)
        
        # Relógio
        self.time_label = ctk.CTkLabel(
            status_bar,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="gray60"
        )
        self.time_label.grid(row=0, column=2, padx=20, pady=5, sticky="e")
        
        # Atualizar relógio
        self.update_clock()
        
    def update_clock(self):
        """Atualiza relógio na barra de status."""
        self.time_label.configure(text=datetime.now().strftime("%H:%M:%S"))
        self.window.after(1000, self.update_clock)
        
    def paste_url(self):
        """Cola URL do clipboard."""
        try:
            clipboard_text = self.window.clipboard_get()
            if clipboard_text:
                self.url_entry.delete(0, "end")
                self.url_entry.insert(0, clipboard_text)
        except:
            pass
        
    def start_scraping(self):
        """Inicia processo de scraping em thread separada."""
        url = self.url_entry.get().strip()
        
        if not url:
            messagebox.showwarning("Aviso", "Por favor, insira uma URL.")
            return
        
        # Desabilitar botão extrair e mostrar botão parar
        self.extract_button.configure(state="disabled", text="⏳ Extraindo...")
        self.stop_button.pack(fill="x", padx=20, pady=(0, 10))
        self.progress_bar.set(0)
        self.progress_label.configure(text="0%")
        
        # Iniciar scraping em thread
        self.scraping_thread = threading.Thread(
            target=self.scraping_worker,
            args=(url,),
            daemon=True
        )
        self.scraping_thread.start()
        
        # Animar progresso
        self.animate_progress()
        
    def stop_scraping(self):
        """Para o processo de scraping."""
        if self.scraper:
            self.scraper.close()
        self.scraping_thread = None
        self.finish_scraping()
        self.add_log("Scraping interrompido pelo usuário", "WARNING")
        
    def scraping_worker(self, url: str):
        """Worker para processo de scraping."""
        try:
            from scraper import WebScraper
            from utils import Logger
            
            logger = Logger()
            logger.set_callback(self.add_log)
            self.logger = logger
            
            scraper = WebScraper(logger)
            self.scraper = scraper
            
            # Realizar scraping com opção force_selenium
            data = scraper.scrape(
                url,
                extract_links=self.extract_links_var.get(),
                extract_images=self.extract_images_var.get(),
                force_selenium=self.force_selenium_var.get()  # NOVA OPÇÃO
            )
            
            if data:
                self.current_data = data
                self.window.after(0, self.display_results, data)
                logger.success("✅ Extração concluída com sucesso!")
            else:
                logger.error("❌ Falha na extração - nenhum dado retornado")
                
        except Exception as e:
            if self.logger:
                self.logger.error(f"❌ Erro crítico: {str(e)}")
        finally:
            self.window.after(0, self.finish_scraping)
    
    def animate_progress(self):
        """Anima barra de progresso."""
        if self.scraping_thread and self.scraping_thread.is_alive():
            current = self.progress_bar.get()
            if current < 0.95:
                # Progresso mais realista
                increment = 0.05 if current < 0.3 else 0.02 if current < 0.7 else 0.005
                self.progress_bar.set(current + increment)
                self.progress_label.configure(text=f"{int((current + increment) * 100)}%")
            self.window.after(300, self.animate_progress)
        else:
            self.progress_bar.set(1.0)
            self.progress_label.configure(text="100%")
    
    def display_results(self, data: Dict):
        """Exibe resultados na interface."""
        # Limpar área de texto
        self.text_area.delete("1.0", "end")
        
        # Inserir metadados
        metadata = data.get('metadata', {})
        content = data.get('content', {})
        
        # Título
        if metadata.get('title'):
            self.text_area.insert("end", f"{metadata['title']}\n", "title")
            self.text_area.insert("end", "=" * 80 + "\n\n")
        
        # Metadados
        self.text_area.insert("end", "📋 METADADOS:\n", "subtitle")
        self.text_area.insert("end", "-" * 80 + "\n")
        self.text_area.insert("end", f"📍 URL: {data.get('url', 'N/A')}\n")
        self.text_area.insert("end", f"📡 Fonte de Extração: {content.get('source', 'N/A')}\n")
        self.text_area.insert("end", f"🕐 Timestamp: {datetime.fromtimestamp(data.get('timestamp', 0)).strftime('%d/%m/%Y %H:%M:%S')}\n")
        
        if metadata.get('title'):
            self.text_area.insert("end", f"📌 Título: {metadata['title']}\n")
        
        if metadata.get('description'):
            self.text_area.insert("end", f"📝 Descrição: {metadata['description']}\n")
        
        if metadata.get('author'):
            self.text_area.insert("end", f"👤 Autor: {metadata['author']}\n")
        
        if metadata.get('keywords'):
            self.text_area.insert("end", f"🏷️ Keywords: {metadata['keywords']}\n")
        
        self.text_area.insert("end", "=" * 80 + "\n\n")
        
        # Headings encontrados
        if data.get('headings'):
            headings = data['headings']
            if any(headings.values()):
                self.text_area.insert("end", "📑 ESTRUTURA DE HEADINGS:\n", "subtitle")
                self.text_area.insert("end", "-" * 80 + "\n")
                for level, texts in headings.items():
                    if texts:
                        self.text_area.insert("end", f"  {level.upper()} ({len(texts)}):\n")
                        for h in texts[:5]:  # Mostrar primeiros 5
                            self.text_area.insert("end", f"    • {h}\n")
                        if len(texts) > 5:
                            self.text_area.insert("end", f"    ... e mais {len(texts) - 5}\n")
                self.text_area.insert("end", "=" * 80 + "\n\n")
        
        # Conteúdo principal
        self.text_area.insert("end", "📄 CONTEÚDO EXTRAÍDO:\n", "subtitle")
        self.text_area.insert("end", "-" * 80 + "\n\n")
        
        text = content.get('text', 'Sem conteúdo disponível')
        self.text_area.insert("end", text)
        
        # Links (se disponíveis)
        if data.get('links') and len(data['links']) > 0:
            self.text_area.insert("end", "\n\n" + "=" * 80 + "\n")
            self.text_area.insert("end", f"🔗 LINKS ENCONTRADOS: ({len(data['links'])})\n", "subtitle")
            self.text_area.insert("end", "-" * 80 + "\n")
            for i, link in enumerate(data['links'][:20], 1):
                self.text_area.insert("end", f"  {i}. {link.get('text', 'Sem texto')}\n")
                self.text_area.insert("end", f"     {link.get('url', 'N/A')}\n\n")
            if len(data['links']) > 20:
                self.text_area.insert("end", f"  ... e mais {len(data['links']) - 20} links\n")
        
        # Configurar tags de formatação
        self.text_area.tag_config("title", font=ctk.CTkFont(size=18, weight="bold"), foreground="#60A5FA")
        self.text_area.tag_config("subtitle", font=ctk.CTkFont(size=14, weight="bold"), foreground="#34D399")
        
        # Atualizar análise
        self.update_analysis(data)
        
        # Atualizar status
        self.update_stats(text)
        
        # Atualizar preview
        self.update_preview(data)
    
    def update_preview(self, data: Dict):
        """Atualiza tab de preview."""
        preview_tab = self.tabview.tab("🖼️ Preview")
        
        # Limpar preview anterior
        for widget in preview_tab.winfo_children():
            widget.destroy()
        
        # Se tem imagens, mostrar primeira
        if data.get('images') and len(data['images']) > 0:
            preview_frame = ctk.CTkScrollableFrame(preview_tab, fg_color="transparent")
            preview_frame.pack(fill="both", expand=True)
            
            ctk.CTkLabel(
                preview_frame,
                text=f"🖼️ {len(data['images'])} imagens encontradas",
                font=ctk.CTkFont(size=14, weight="bold")
            ).pack(pady=10)
            
            for i, img in enumerate(data['images'][:10]):
                img_frame = ctk.CTkFrame(preview_frame, fg_color="gray20")
                img_frame.pack(fill="x", padx=10, pady=5)
                
                ctk.CTkLabel(
                    img_frame,
                    text=f"Imagem {i+1}: {img.get('alt', 'Sem descrição')}",
                    font=ctk.CTkFont(size=12)
                ).pack(anchor="w", padx=10, pady=5)
                
                ctk.CTkLabel(
                    img_frame,
                    text=img.get('url', 'N/A'),
                    font=ctk.CTkFont(size=10),
                    text_color="gray70"
                ).pack(anchor="w", padx=10, pady=(0, 5))
        else:
            ctk.CTkLabel(
                preview_tab,
                text="Nenhuma imagem encontrada\n\nMarque 'Extrair Imagens' para buscar imagens",
                font=ctk.CTkFont(size=14),
                text_color="gray70"
            ).pack(expand=True)
    
    def update_analysis(self, data: Dict):
        """Atualiza painel de análise."""
        # Limpar frame de análise
        for widget in self.analysis_frame.winfo_children():
            widget.destroy()
        
        text = data.get('content', {}).get('text', '')
        
        # Título da análise
        ctk.CTkLabel(
            self.analysis_frame,
            text="📊 Análise do Conteúdo",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=10, pady=(10, 5))
        
        # Cards de estatísticas
        stats_frame = ctk.CTkFrame(self.analysis_frame, fg_color="transparent")
        stats_frame.pack(fill="x", padx=10, pady=10)
        
        stats = [
            ("📝 Palavras", str(len(text.split()))),
            ("🔤 Caracteres", str(len(text))),
            ("📄 Parágrafos", str(len([p for p in text.split('\n\n') if p.strip()]))),
            ("📏 Linhas", str(len(text.splitlines()))),
            ("⏱️ Tempo Leitura", f"{len(text.split()) // 200} min"),
        ]
        
        for i, (label, value) in enumerate(stats):
            card = ctk.CTkFrame(stats_frame, fg_color="gray20")
            card.pack(fill="x", pady=3)
            
            card_content = ctk.CTkFrame(card, fg_color="transparent")
            card_content.pack(fill="x", padx=15, pady=10)
            
            ctk.CTkLabel(
                card_content,
                text=label,
                font=ctk.CTkFont(size=12),
                text_color="gray70"
            ).pack(anchor="w")
            
            ctk.CTkLabel(
                card_content,
                text=value,
                font=ctk.CTkFont(size=24, weight="bold"),
                text_color="#60A5FA"
            ).pack(anchor="w")
        
        # Headings
        if data.get('headings'):
            headings = data['headings']
            if any(headings.values()):
                heading_frame = ctk.CTkFrame(self.analysis_frame, fg_color="gray20")
                heading_frame.pack(fill="x", padx=10, pady=10)
                
                ctk.CTkLabel(
                    heading_frame,
                    text="📑 Estrutura de Headings",
                    font=ctk.CTkFont(size=14, weight="bold")
                ).pack(anchor="w", padx=10, pady=(10, 5))
                
                for level in ['h1', 'h2', 'h3']:
                    if headings[level]:
                        ctk.CTkLabel(
                            heading_frame,
                            text=f"{level.upper()}: {len(headings[level])} encontrados",
                            font=ctk.CTkFont(size=12)
                        ).pack(anchor="w", padx=20, pady=2)
        
        # Links
        if data.get('links'):
            links_frame = ctk.CTkFrame(self.analysis_frame, fg_color="gray20")
            links_frame.pack(fill="x", padx=10, pady=10)
            
            ctk.CTkLabel(
                links_frame,
                text="🔗 Links",
                font=ctk.CTkFont(size=14, weight="bold")
            ).pack(anchor="w", padx=10, pady=(10, 5))
            
            internal = sum(1 for l in data['links'] if l.get('type') == 'internal')
            external = len(data['links']) - internal
            
            ctk.CTkLabel(
                links_frame,
                text=f"Internos: {internal}",
                font=ctk.CTkFont(size=12)
            ).pack(anchor="w", padx=20, pady=2)
            
            ctk.CTkLabel(
                links_frame,
                text=f"Externos: {external}",
                font=ctk.CTkFont(size=12)
            ).pack(anchor="w", padx=20, pady=2)
        
        # Metadados
        metadata = data.get('metadata', {})
        if any(metadata.values()):
            meta_frame = ctk.CTkFrame(self.analysis_frame, fg_color="gray20")
            meta_frame.pack(fill="x", padx=10, pady=10)
            
            ctk.CTkLabel(
                meta_frame,
                text="📋 Metadados",
                font=ctk.CTkFont(size=14, weight="bold")
            ).pack(anchor="w", padx=10, pady=(10, 5))
            
            meta_fields = [
                ('Título', metadata.get('title')),
                ('Descrição', metadata.get('description')),
                ('Autor', metadata.get('author')),
                ('Keywords', metadata.get('keywords')),
                ('OG Title', metadata.get('og_title')),
                ('OG Description', metadata.get('og_description')),
            ]
            
            for field, value in meta_fields:
                if value:
                    ctk.CTkLabel(
                        meta_frame,
                        text=f"{field}: {value[:100]}{'...' if len(str(value)) > 100 else ''}",
                        font=ctk.CTkFont(size=11),
                        text_color="gray70"
                    ).pack(anchor="w", padx=20, pady=2)
    
    def add_log(self, message: str, level: str):
        """Adiciona mensagem ao log."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Cores por nível
        colors = {
            "INFO": "#60A5FA",      # Azul
            "SUCCESS": "#34D399",   # Verde
            "WARNING": "#FBBF24",   # Amarelo
            "ERROR": "#F87171",     # Vermelho
            "DEBUG": "#9CA3AF"      # Cinza
        }
        
        color = colors.get(level, "#FFFFFF")
        
        self.log_area.insert("end", f"[{timestamp}] ", "time")
        self.log_area.insert("end", f"[{level}] ", color)
        self.log_area.insert("end", f"{message}\n")
        
        # Configurar tags
        self.log_area.tag_config("time", foreground="#6B7280")
        self.log_area.tag_config(color, foreground=color)
        
        # Auto-scroll
        self.log_area.see("end")
        
        # Atualizar status
        status_msg = message[:60] + "..." if len(message) > 60 else message
        self.status_label.configure(text=f"📡 {status_msg}")
    
    def finish_scraping(self):
        """Finaliza processo de scraping."""
        self.extract_button.configure(state="normal", text="🚀 Extrair Texto")
        self.stop_button.pack_forget()  # Esconder botão parar
        self.progress_bar.set(1.0)
        self.progress_label.configure(text="100%")
        self.status_label.configure(text="✅ Pronto")
        
        # Fechar scraper se existir
        if self.scraper:
            self.scraper.close()
            self.scraper = None
    
    def copy_text(self):
        """Copia texto para clipboard."""
        text = self.text_area.get("1.0", "end").strip()
        if text:
            self.window.clipboard_clear()
            self.window.clipboard_append(text)
            self.status_label.configure(text="✅ Texto copiado para área de transferência!")
            self.window.after(3000, lambda: self.status_label.configure(text="✅ Pronto"))
        else:
            messagebox.showinfo("Info", "Nenhum texto para copiar.")
    
    def clear_all(self):
        """Limpa todos os campos."""
        self.text_area.delete("1.0", "end")
        self.log_area.delete("1.0", "end")
        self.url_entry.delete(0, "end")
        self.current_data = None
        self.progress_bar.set(0)
        self.progress_label.configure(text="0%")
        self.update_stats("")
        self.status_label.configure(text="🗑️ Limpo")
        
        # Limpar análise
        for widget in self.analysis_frame.winfo_children():
            widget.destroy()
        
        # Limpar preview
        preview_tab = self.tabview.tab("🖼️ Preview")
        for widget in preview_tab.winfo_children():
            widget.destroy()
        ctk.CTkLabel(
            preview_tab,
            text="Preview do conteúdo extraído\n(selecione uma URL com imagens)",
            font=ctk.CTkFont(size=14),
            text_color="gray70"
        ).pack(expand=True)
    
    def export_data(self, format_type: str):
        """Exporta dados no formato selecionado."""
        if not self.current_data:
            messagebox.showwarning("Aviso", "Nada para exportar. Extraia um texto primeiro.")
            return
        
        try:
            from exporter import Exporter
            exporter = Exporter()
            
            export_methods = {
                'txt': exporter.export_txt,
                'json': exporter.export_json,
                'csv': exporter.export_csv,
                'markdown': exporter.export_markdown,
                'sqlite': exporter.export_sqlite,
            }
            
            if format_type in export_methods:
                filepath = export_methods[format_type](self.current_data)
                self.status_label.configure(text=f"✅ Exportado com sucesso!")
                messagebox.showinfo("Sucesso", f"Arquivo exportado com sucesso!\n\n📁 {filepath}")
            else:
                messagebox.showerror("Erro", f"Formato desconhecido: {format_type}")
            
        except Exception as e:
            messagebox.showerror("Erro", f"Falha na exportação:\n\n{str(e)}")
    
    def update_stats(self, text: str):
        """Atualiza estatísticas na barra de status."""
        if text:
            words = len(text.split())
            chars = len(text)
            lines = len(text.splitlines())
            paragraphs = len([p for p in text.split('\n\n') if p.strip()])
        else:
            words = chars = lines = paragraphs = 0
        
        self.stats_label.configure(
            text=f"Caracteres: {chars:,} | Palavras: {words:,} | Linhas: {lines:,} | Parágrafos: {paragraphs:,}"
        )
    
    def on_closing(self):
        """Manipula fechamento da janela."""
        if self.scraper:
            self.scraper.close()
        self.window.destroy()
    
    def run(self):
        """Inicia a aplicação."""
        self.window.mainloop()