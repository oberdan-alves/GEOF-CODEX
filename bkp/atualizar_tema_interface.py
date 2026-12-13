# -*- coding: utf-8 -*-
"""
Atualizador: adiciona a opção "Tema Interface" (Tema Escuro / Tema Claro)
na tela "Controle de Cotações - Tela de Entrada".

Arquivo atualizado: GeradorCotacao.py (mesma pasta deste script)
Cria backup: GeradorCotacao_backup_AAAAMMDD_HHMMSS.py
"""

import os
import re
import shutil
import sys
import datetime

PASTA = os.path.dirname(os.path.abspath(__file__))
ARQUIVO = os.path.join(PASTA, "GeradorCotacao.py")

# ----------------------------------------------------------------------
# 1) CONSTANTES / PALETAS / PERSISTÊNCIA LOCAL DO TEMA
# ----------------------------------------------------------------------
ANCORA_CONSTANTES = 'COR_DESTAQUE       = "#3b82f6"\n'
BLOCO_CONSTANTES = ANCORA_CONSTANTES + '''
# ----------------------------------------------------------------------
# TEMAS DA INTERFACE (Tema Escuro = cores originais do sistema)
# ----------------------------------------------------------------------
TEMA_ESCURO = "Tema Escuro"
TEMA_CLARO = "Tema Claro"
TEMAS_INTERFACE = [TEMA_ESCURO, TEMA_CLARO]

# Preferência individual (pasta local de configuração, não compartilhada)
PREFERENCIAS_INTERFACE_FILE = str(caminho_configuracao("preferencias_interface.json"))

PALETAS_TEMA = {
    TEMA_ESCURO: {
        "fundo": "#1a1a1a", "card": "#242424", "scroll": "#161616",
        "texto": "#f2f2f2", "texto_sec": "#c9c9c9", "destaque": "#3b82f6",
        "botao_sec": "#3a3a3a", "botao_sec_hover": "#4a4a4a",
        "texto_botao_sec": ("#DCE4EE", "#DCE4EE"),
        "cot_ativa_fg": "#4a4110", "cot_inativa_fg": ("gray20", "gray20"),
        "tree_bg": "#1f1f1f", "tree_head": "#2f2f2f",
    },
    TEMA_CLARO: {
        "fundo": "#eef1f5", "card": "#ffffff", "scroll": "#f6f8fa",
        "texto": "#1f2328", "texto_sec": "#4b5563", "destaque": "#2563eb",
        "botao_sec": "#d5dbe3", "botao_sec_hover": "#c3cad4",
        "texto_botao_sec": "#1f2328",
        "cot_ativa_fg": "#fff1b8", "cot_inativa_fg": "#f9f9fa",
        "tree_bg": "#ffffff", "tree_head": "#e3e7ec",
    },
}

# Quais chaves da paleta podem ser trocadas em cada tipo de atributo de cor
CHAVES_TEMA_FUNDO = ("fundo", "card", "scroll", "botao_sec", "botao_sec_hover",
                     "destaque", "cot_ativa_fg")
CHAVES_TEMA_TEXTO = ("texto", "texto_sec", "destaque")
ATRIBUTOS_COR_FUNDO = ("fg_color", "hover_color", "button_color",
                       "button_hover_color", "border_color")


def carregar_tema_interface():
    """Lê o tema salvo; Tema Escuro se não houver preferência válida."""
    try:
        with open(PREFERENCIAS_INTERFACE_FILE, "r", encoding="utf-8") as f:
            tema = json.load(f).get("tema_interface", TEMA_ESCURO)
        return tema if tema in PALETAS_TEMA else TEMA_ESCURO
    except (OSError, ValueError, AttributeError):
        return TEMA_ESCURO


def salvar_tema_interface(tema):
    try:
        pasta = os.path.dirname(PREFERENCIAS_INTERFACE_FILE)
        if pasta:
            os.makedirs(pasta, exist_ok=True)
        with open(PREFERENCIAS_INTERFACE_FILE, "w", encoding="utf-8") as f:
            json.dump({"tema_interface": tema}, f, ensure_ascii=False, indent=2)
    except OSError:
        pass
'''

# ----------------------------------------------------------------------
# 2) CABEÇALHO: versão + seletor "Tema Interface"
# ----------------------------------------------------------------------
REGEX_TITULO = re.compile(
    r'        titulo = ctk\.CTkLabel\(self, text=(".*?"),\n'
    r'\s+font=FONTE_TITULO, text_color=COR_TEXTO\)\n'
    r'        titulo\.pack\(pady=\(8, 6\)\)\n'
)
MODELO_TITULO = '''        cabecalho_titulo = ctk.CTkFrame(self, fg_color=COR_FUNDO_APP)
        cabecalho_titulo.pack(pady=(8, 6))
        titulo = ctk.CTkLabel(cabecalho_titulo, text=__TEXTO__,
                               font=FONTE_TITULO, text_color=COR_TEXTO)
        titulo.pack(side="left")

        # --- TEMA INTERFACE (logo após a versão) ---
        ctk.CTkLabel(cabecalho_titulo, text="Tema Interface:", font=FONTE_SECAO,
                     text_color=COR_TEXTO).pack(side="left", padx=(24, 6))
        self.var_tema_interface = tk.StringVar(value=TEMA_ESCURO)
        self.combo_tema_interface = ctk.CTkOptionMenu(
            cabecalho_titulo, values=TEMAS_INTERFACE, variable=self.var_tema_interface,
            font=FONTE_LABEL, dropdown_font=FONTE_LABEL, width=150, height=30,
            command=self._on_selecionar_tema)
        self.combo_tema_interface.pack(side="left")
'''

# ----------------------------------------------------------------------
# 3) APLICA O TEMA SALVO AO ABRIR
# ----------------------------------------------------------------------
ANCORA_INIT = ("        self._montar_layout()\n"
               "        self._preencher_defaults()\n"
               "        self._sincronizar_pasta_compartilhada()\n")
NOVO_INIT = ANCORA_INIT + "        self._aplicar_tema_inicial()\n"

# ----------------------------------------------------------------------
# 4) CORES DA COTAÇÃO ATIVA/INATIVA CONFORME O TEMA
# ----------------------------------------------------------------------
ANTIGO_INATIVA = 'border_color=COR_COTACAO_INATIVA, fg_color=("gray20", "gray20"))'
NOVO_INATIVA = 'border_color=COR_COTACAO_INATIVA, fg_color=self._cor_cotacao_inativa())'
ANTIGO_ATIVA = 'border_color=COR_COTACAO_ATIVA, fg_color="#4a4110")'
NOVO_ATIVA = 'border_color=COR_COTACAO_ATIVA, fg_color=self._cor_cotacao_ativa())'

# ----------------------------------------------------------------------
# 5) MÉTODOS DE TEMA (inseridos antes da COLUNA ESQUERDA)
# ----------------------------------------------------------------------
ANCORA_METODOS = ("    # ------------------------------------------------------------------\n"
                  "    # COLUNA ESQUERDA")
BLOCO_METODOS = '''    # ------------------------------------------------------------------
    # TEMA DA INTERFACE (Tema Escuro / Tema Claro)
    # ------------------------------------------------------------------
    def _paleta_tema(self):
        return PALETAS_TEMA.get(getattr(self, "_tema_atual", TEMA_ESCURO),
                                PALETAS_TEMA[TEMA_ESCURO])

    def _cor_cotacao_ativa(self):
        return self._paleta_tema()["cot_ativa_fg"]

    def _cor_cotacao_inativa(self):
        return self._paleta_tema()["cot_inativa_fg"]

    def _aplicar_tema_inicial(self):
        tema = carregar_tema_interface()
        self.var_tema_interface.set(tema)
        if tema != TEMA_ESCURO:
            self._aplicar_tema(tema, salvar=False)

    def _on_selecionar_tema(self, tema):
        self._aplicar_tema(tema, salvar=True)

    def _aplicar_tema(self, tema, salvar=True):
        global COR_FUNDO_APP, COR_CARD, COR_TEXTO, COR_TEXTO_SEC, COR_BORDA, COR_DESTAQUE
        if tema not in PALETAS_TEMA:
            tema = TEMA_ESCURO
        anterior = getattr(self, "_tema_atual", TEMA_ESCURO)
        if salvar:
            salvar_tema_interface(tema)
        if tema == anterior:
            return
        origem, destino = PALETAS_TEMA[anterior], PALETAS_TEMA[tema]

        def montar_mapa(chaves):
            mapa = {}
            for chave in chaves:
                valor = origem[chave]
                if isinstance(valor, str):
                    mapa.setdefault(valor.lower(), destino[chave])
            return mapa

        mapa_fundo = montar_mapa(CHAVES_TEMA_FUNDO)
        mapa_texto = montar_mapa(CHAVES_TEMA_TEXTO)

        self._tema_atual = tema
        ctk.set_appearance_mode("light" if tema == TEMA_CLARO else "dark")

        # Janelas criadas depois (neste módulo) já nascem com o tema escolhido
        COR_FUNDO_APP = destino["fundo"]
        COR_CARD = destino["card"]
        COR_TEXTO = destino["texto"]
        COR_TEXTO_SEC = destino["texto_sec"]
        COR_BORDA = destino["botao_sec"]
        COR_DESTAQUE = destino["destaque"]

        self.configure(fg_color=destino["fundo"])
        self._recolorir_widgets(self, mapa_fundo, mapa_texto, destino)
        self._ajustar_bg_widgets(self, destino["fundo"])
        self._aplicar_cores_cotacoes(origem, destino)
        self._aplicar_estilo_tabela(tema, destino)
        self.update_idletasks()

    def _recolorir_widgets(self, pai, mapa_fundo, mapa_texto, destino):
        grupos = {c.lower() for c in (COR_GRUPO_1, COR_GRUPO_2, COR_GRUPO_3, COR_GRUPO_4)}
        botoes_sec = {PALETAS_TEMA[TEMA_ESCURO]["botao_sec"].lower(),
                      PALETAS_TEMA[TEMA_CLARO]["botao_sec"].lower()}
        for w in pai.winfo_children():
            if not type(w).__module__.startswith("customtkinter"):
                self._recolorir_widgets(w, mapa_fundo, mapa_texto, destino)
                continue
            try:
                fg = w.cget("fg_color")
            except Exception:
                fg = None
            # Grupos dos passos (cores pastel) permanecem inalterados
            if isinstance(fg, str) and fg.lower() in grupos:
                continue
            novos = {}
            for attr in ATRIBUTOS_COR_FUNDO:
                try:
                    valor = w.cget(attr)
                except Exception:
                    continue
                if isinstance(valor, str) and valor.lower() in mapa_fundo:
                    novos[attr] = mapa_fundo[valor.lower()]
            try:
                valor = w.cget("text_color")
                if isinstance(valor, str) and valor.lower() in mapa_texto:
                    novos["text_color"] = mapa_texto[valor.lower()]
            except Exception:
                pass
            if isinstance(w, ctk.CTkButton) and isinstance(fg, str) and fg.lower() in botoes_sec:
                novos["text_color"] = destino["texto_botao_sec"]
            if novos:
                try:
                    w.configure(**novos)
                except Exception:
                    pass
            self._recolorir_widgets(w, mapa_fundo, mapa_texto, destino)

    def _ajustar_bg_widgets(self, pai, cor_pai):
        """Atualiza bg_color (cantos arredondados) conforme o fundo do contêiner pai."""
        for w in pai.winfo_children():
            cor_filho = cor_pai
            eh_ctk = type(w).__module__.startswith("customtkinter")
            if eh_ctk and isinstance(w, ctk.CTkToplevel):
                try:
                    cor_filho = w.cget("fg_color")
                except Exception:
                    pass
            elif eh_ctk:
                try:
                    w.configure(bg_color=cor_pai)
                except Exception:
                    pass
                try:
                    fg = w.cget("fg_color")
                    if fg and fg != "transparent":
                        cor_filho = fg
                except Exception:
                    pass
            self._ajustar_bg_widgets(w, cor_filho)

    def _aplicar_cores_cotacoes(self, origem, destino):
        def normalizar(v):
            if isinstance(v, (list, tuple)):
                return tuple(v)
            return v.lower() if isinstance(v, str) else v

        inativa_origem = normalizar(origem["cot_inativa_fg"])
        for i, entrada in enumerate(self.entradas_cotacao):
            if i == self.indice_cotacao_ativa:
                entrada.configure(fg_color=destino["cot_ativa_fg"])
                continue
            try:
                if normalizar(entrada.cget("fg_color")) == inativa_origem:
                    entrada.configure(fg_color=destino["cot_inativa_fg"])
            except Exception:
                pass

    def _aplicar_estilo_tabela(self, tema, p):
        style = ttk.Style()
        style.configure("Custom.Treeview", background=p["tree_bg"],
                        fieldbackground=p["tree_bg"], foreground=p["texto"])
        style.configure("Custom.Treeview.Heading", background=p["tree_head"],
                        foreground=p["texto"])
        style.map("Custom.Treeview", background=[("selected", p["destaque"])],
                  foreground=[("selected", "#ffffff")] if tema == TEMA_CLARO else [])

'''


def main():
    if not os.path.isfile(ARQUIVO):
        print(f"[ERRO] Arquivo não encontrado: {ARQUIVO}")
        sys.exit(1)

    with open(ARQUIVO, "r", encoding="utf-8", newline="") as f:
        bruto = f.read()
    crlf = "\r\n" in bruto
    texto = bruto.replace("\r\n", "\n")

    if "TEMAS_INTERFACE" in texto:
        print("[AVISO] O arquivo já contém a opção de Tema Interface. Nada foi alterado.")
        return

    falhas = []

    def substituir(antigo, novo, descricao):
        nonlocal texto
        qtd = texto.count(antigo)
        if qtd != 1:
            falhas.append(f"{descricao} (ocorrências encontradas: {qtd})")
            return
        texto = texto.replace(antigo, novo, 1)
        print(f"[OK] {descricao}")

    substituir(ANCORA_CONSTANTES, BLOCO_CONSTANTES, "Constantes e paletas de tema")

    m = REGEX_TITULO.search(texto)
    if m:
        bloco = MODELO_TITULO.replace("__TEXTO__", m.group(1))
        texto = texto[:m.start()] + bloco + texto[m.end():]
        print("[OK] Cabeçalho com seletor 'Tema Interface'")
    else:
        falhas.append("Cabeçalho/título da versão em _montar_layout")

    substituir(ANCORA_INIT, NOVO_INIT, "Aplicação do tema salvo na inicialização")
    substituir(ANTIGO_INATIVA, NOVO_INATIVA, "Cor da cotação inativa por tema")
    substituir(ANTIGO_ATIVA, NOVO_ATIVA, "Cor da cotação ativa por tema")
    substituir(ANCORA_METODOS, BLOCO_METODOS + ANCORA_METODOS, "Métodos de tema")

    if falhas:
        print("\n[ERRO] Alterações esperadas não localizadas — arquivo NÃO modificado:")
        for item in falhas:
            print(f"   - {item}")
        sys.exit(1)

    carimbo = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = os.path.join(PASTA, f"GeradorCotacao_backup_{carimbo}.py")
    shutil.copy2(ARQUIVO, backup)
    print(f"\n[BACKUP] {backup}")

    if crlf:
        texto = texto.replace("\n", "\r\n")
    with open(ARQUIVO, "w", encoding="utf-8", newline="") as f:
        f.write(texto)

    try:
        compile(texto, ARQUIVO, "exec")
        print("[OK] Sintaxe validada.")
    except SyntaxError as erro:
        shutil.copy2(backup, ARQUIVO)
        print(f"[ERRO] Sintaxe inválida ({erro}); original restaurado do backup.")
        sys.exit(1)

    print(f"[CONCLUÍDO] Arquivo atualizado: {ARQUIVO}")


if __name__ == "__main__":
    main()
