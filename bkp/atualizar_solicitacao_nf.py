# -*- coding: utf-8 -*-
"""
atualizar_solicitacao_nf.py
Atualiza:
  - GeradorCotacao.py -> botão "Solicitação de Notas Fiscais" no grupo E-mails
                         (abaixo de E-mail Ordem, antes de FERIADOS) + dica
  - Emails.py         -> texto padrão + tela "Solicitação de Notas Fiscais"
Faz backup (.bak_AAAAMMDD_HHMMSS) antes de modificar e informa o que não foi localizado.
"""

import os
import re
import shutil
import datetime

PASTA = os.path.dirname(os.path.abspath(__file__))
ARQ_GERADOR = os.path.join(PASTA, "GeradorCotacao.py")
ARQ_EMAILS = os.path.join(PASTA, "Emails.py")

# ----------------------------------------------------------------------
# TRECHOS A INSERIR EM Emails.py
# ----------------------------------------------------------------------
CONSTANTE_NF = '''

# ----------------------------------------------------------------------
# SOLICITAÇÃO DE NOTAS FISCAIS — texto default (a última edição fica
# salva em config_padrao.json, chave "texto_solicitacao_nf")
# ----------------------------------------------------------------------
MARCADOR_COTACAO_NF = "COTAÇÃO +COTAÇÃO/ANO DESCRIÇÃO RESUMIDA ITENS"

TEXTO_SOLICITACAO_NF_PADRAO = "\\n".join([
    "Prezado Fornecedor,",
    "",
    MARCADOR_COTACAO_NF,
    "Solicitamos envio de NOTAS FISCAIS de V.Sa emitida para outros órgãos públicos ou "
    "privados de itens de mesma natureza para efetivarmos o fechamento do pleito, conforme "
    "legislação vigente:",
    "",
    "LEI Nº 14.133, DE 1º DE ABRIL DE 2021",
    "Art. 23. O valor previamente estimado da contratação deverá ser compatível com os "
    "valores praticados pelo mercado, considerados os preços constantes de bancos de dados "
    "públicos e as quantidades a serem contratadas, observadas a potencial economia de "
    "escala e as peculiaridades do local de execução do objeto.",
    "IV - pesquisa na base nacional de notas fiscais eletrônicas, na forma de regulamento.",
    "§ 4º Nas contratações diretas por inexigibilidade ou por dispensa, quando não for "
    "possível estimar o valor do objeto na forma estabelecida nos §§ 1º, 2º e 3º deste "
    "artigo, o contratado deverá comprovar previamente que os preços estão em conformidade "
    "com os praticados em contratações semelhantes de objetos de mesma natureza, por meio "
    "da apresentação de notas fiscais emitidas para outros contratantes no período de até "
    "1 (um) ano anterior à data da contratação pela Administração, ou por outro meio idôneo.",
    "",
    "",
    "DECRETO Nº 44.330, DE 16 DE MARÇO DE 2023 (*)",
    "Art. 105. Nas contratações diretas por inexigibilidade ou dispensa de licitação, "
    "aplica-se o disposto no art. 90 deste Regulamento. (Artigo Alterado(a) pelo(a) "
    "Decreto 46308 de 25/09/2024)",
    "§ 1º Quando não for possível estimar o valor do objeto na forma estabelecida no "
    "art. 90 deste Regulamento, a justificativa de preços será dada com base em valores "
    "de contratações de objetos idênticos comercializados pela futura contratada, "
    "comprovados mediante apresentação de notas fiscais emitidas para outros contratantes, "
    "públicos ou privados, no período de até 1 ano anterior à data da contratação pela "
    "Administração, ou comprovados por outro meio idôneo. (Parágrafo Alterado(a) pelo(a) "
    "Decreto 46308 de 25/09/2024)",
    "§ 2º Excepcionalmente, caso a futura contratada não tenha comercializado o objeto "
    "anteriormente, a justificativa de preço de que trata o parágrafo anterior poderá ser "
    "realizada com objetos semelhantes de mesma natureza, devendo apresentar especificações "
    "técnicas que demonstrem similaridade com o objeto pretendido.",
])
'''

METODO_NF = '''
    # ==================================================================
    # SOLICITAÇÃO DE NOTAS FISCAIS
    # ==================================================================
    def _linhas_cotacao_solicitacao_nf(self):
        """Monta as linhas 'COTAÇÃO 604/2026 - OBJETO' a partir das cotações
        preenchidas na tela principal. Sem cotações, devolve lista vazia
        (o marcador permanece no texto). Falha na leitura da Matrix não
        bloqueia: usa apenas código/ano."""
        try:
            ano = self.entry_ano.get().strip()
            codigos = [e.get().strip().zfill(3) for e in self.entradas_cotacao
                       if e.get().strip()]
        except Exception:
            return []
        if not codigos:
            return []

        objetos = {}
        try:
            caminho_arquivo = self._obter_caminho_arquivo()
            if caminho_arquivo and ano and len(ano) == 4:
                linhas = buscar_cotacoes_na_planilha(caminho_arquivo, codigos, ano)
                for codigo in codigos:
                    linhas_do_codigo = [l for l in linhas if l["COTACAO"] == codigo]
                    if linhas_do_codigo:
                        objetos[codigo] = gerar_objeto_automatico(
                            [{"descricao": l.get("DESCRICAO") or ""} for l in linhas_do_codigo])
        except Exception:
            pass

        resultado = []
        for codigo in codigos:
            objeto = (objetos.get(codigo) or "").strip()
            base = f"COTAÇÃO {codigo}/{ano}" if ano else f"COTAÇÃO {codigo}"
            resultado.append(f"{base} - {objeto}" if objeto else base)
        return resultado

    def acao_solicitacao_notas_fiscais(self):
        """Tela com o texto padrão de Solicitação de Notas Fiscais (editável).
        A última edição é salva em config_padrao.json (texto_solicitacao_nf).
        Ao copiar, a linha marcadora é substituída pelas cotações da tela."""
        texto_inicial = (self.config_dados.get("texto_solicitacao_nf")
                         or TEXTO_SOLICITACAO_NF_PADRAO)
        linhas_cotacao = self._linhas_cotacao_solicitacao_nf()

        janela = ctk.CTkToplevel(self)
        janela.title("Solicitação de Notas Fiscais")
        janela.configure(fg_color=COR_FUNDO_APP)
        janela.geometry("1000x780")
        centralizar_janela(janela)
        janela.grab_set()

        fonte_secao = ctk.CTkFont(family="Segoe UI", size=17, weight="bold")
        fonte_corpo = ctk.CTkFont(family="Segoe UI", size=16)
        fonte_botao = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        fonte_info = ctk.CTkFont(family="Segoe UI", size=13)

        topo = ctk.CTkFrame(janela, fg_color="transparent")
        topo.pack(fill="x", padx=16, pady=(10, 4))
        ctk.CTkLabel(topo, text="SOLICITAÇÃO DE NOTAS FISCAIS", font=fonte_secao,
                     text_color=COR_TEXTO).pack(side="left")
        ctk.CTkLabel(topo, text=VERSAO_APP, font=fonte_info,
                     text_color=COR_TEXTO_SEC).pack(side="right")

        if linhas_cotacao:
            info = ("Ao copiar, a linha \\"" + MARCADOR_COTACAO_NF + "\\" será substituída por:\\n"
                    + "\\n".join(linhas_cotacao))
        else:
            info = ("Nenhuma COTAÇÃO preenchida na tela principal: a linha \\""
                    + MARCADOR_COTACAO_NF + "\\" será copiada como está.")
        ctk.CTkLabel(janela, text=info, font=fonte_info, text_color=COR_TEXTO_SEC,
                     justify="left", anchor="w", wraplength=960
                     ).pack(fill="x", padx=16, pady=(0, 6))

        rodape = ctk.CTkFrame(janela, fg_color="transparent")
        rodape.pack(side="bottom", fill="x", padx=16, pady=(8, 12))

        caixa = ctk.CTkTextbox(janela, font=fonte_corpo, wrap="word")
        caixa.pack(fill="both", expand=True, padx=16)
        caixa.insert("1.0", texto_inicial)
        caixa.see("1.0")

        def texto_atual():
            return caixa.get("1.0", "end-1c")

        def salvar(mostrar_aviso=False):
            self.config_dados["texto_solicitacao_nf"] = texto_atual()
            salvar_config(self.config_dados)
            if mostrar_aviso:
                messagebox.showinfo("Sucesso", "Texto salvo como padrão.")

        def copiar():
            texto = texto_atual()
            if linhas_cotacao and MARCADOR_COTACAO_NF in texto:
                texto = texto.replace(MARCADOR_COTACAO_NF, "\\n".join(linhas_cotacao))
            salvar()
            self._copiar_para_area_transferencia(texto)

        def restaurar():
            if not messagebox.askyesno(
                    "Restaurar padrão",
                    "Substituir o texto atual pelo texto default original?"):
                return
            caixa.delete("1.0", "end")
            caixa.insert("1.0", TEXTO_SOLICITACAO_NF_PADRAO)
            salvar()

        def fechar():
            try:
                salvar()
            finally:
                janela.destroy()

        ctk.CTkButton(rodape, text="Fechar", font=fonte_botao, height=34,
                      command=fechar).pack(side="right")
        ctk.CTkButton(rodape, text="Copiar texto", font=fonte_botao, height=34,
                      fg_color=COR_DESTAQUE, command=copiar
                      ).pack(side="right", padx=(0, 8))
        ctk.CTkButton(rodape, text="Salvar como padrão", font=fonte_botao, height=34,
                      command=lambda: salvar(True)).pack(side="left")
        ctk.CTkButton(rodape, text="Restaurar padrão", font=fonte_botao, height=34,
                      fg_color="#C0392B", hover_color="#A93226",
                      command=restaurar).pack(side="left", padx=(8, 0))

        janela.protocol("WM_DELETE_WINDOW", fechar)
'''


# ----------------------------------------------------------------------
# FUNÇÕES AUXILIARES
# ----------------------------------------------------------------------
def ler(caminho):
    with open(caminho, "r", encoding="utf-8", newline="") as f:
        bruto = f.read()
    crlf = "\r\n" in bruto
    return bruto.replace("\r\n", "\n"), crlf


def gravar(caminho, texto, crlf):
    if crlf:
        texto = texto.replace("\n", "\r\n")
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        f.write(texto)


def backup(caminho):
    destino = f"{caminho}.bak_{datetime.datetime.now():%Y%m%d_%H%M%S}"
    shutil.copy2(caminho, destino)
    print(f"  Backup: {os.path.basename(destino)}")


def aplicar_regex(texto, padrao, substituicao, descricao, falhas):
    novo, qtd = re.subn(padrao, substituicao, texto, count=1)
    if qtd:
        print(f"  [OK] {descricao}")
    else:
        print(f"  [NÃO LOCALIZADO] {descricao}")
        falhas.append(descricao)
    return novo


# ----------------------------------------------------------------------
# ATUALIZAÇÕES
# ----------------------------------------------------------------------
def atualizar_gerador(falhas):
    print(f"\nArquivo: {ARQ_GERADOR}")
    if not os.path.isfile(ARQ_GERADOR):
        print("  [ERRO] Arquivo não encontrado.")
        falhas.append("GeradorCotacao.py inexistente")
        return
    texto, crlf = ler(ARQ_GERADOR)
    if "acao_solicitacao_notas_fiscais" in texto:
        print("  Já atualizado. Nada a fazer.")
        return
    original = texto

    texto = aplicar_regex(
        texto,
        r'(\("E-mail Ordem", self\.acao_email_ordem\),\n)([ \t]*)(\("FERIADOS")',
        lambda m: (m.group(1) + m.group(2)
                   + '("Solicitação de Notas Fiscais", self.acao_solicitacao_notas_fiscais),\n'
                   + m.group(2) + m.group(3)),
        "Botão no grupo E-mails (entre E-mail Ordem e FERIADOS)", falhas)

    texto = aplicar_regex(
        texto,
        r'("E-mail Ordem": "[^"\n]*",\n)([ \t]*)("FERIADOS":)',
        lambda m: (m.group(1) + m.group(2)
                   + '"Solicitação de Notas Fiscais": "Abre o texto padrão de solicitação de '
                   'notas fiscais ao fornecedor (Lei nº 14.133/2021, art. 23, § 4º).",\n'
                   + m.group(2) + m.group(3)),
        "Dica do botão", falhas)

    if texto != original:
        backup(ARQ_GERADOR)
        gravar(ARQ_GERADOR, texto, crlf)
        print("  Arquivo salvo.")


def atualizar_emails(falhas):
    print(f"\nArquivo: {ARQ_EMAILS}")
    if not os.path.isfile(ARQ_EMAILS):
        print("  [ERRO] Arquivo não encontrado.")
        falhas.append("Emails.py inexistente")
        return
    texto, crlf = ler(ARQ_EMAILS)
    if "def acao_solicitacao_notas_fiscais" in texto:
        print("  Já atualizado. Nada a fazer.")
        return
    original = texto

    texto = aplicar_regex(
        texto,
        r'(VERSAO_APP = "[^"\n]*"\n)',
        lambda m: m.group(1) + CONSTANTE_NF,
        "Texto padrão (TEXTO_SOLICITACAO_NF_PADRAO)", falhas)

    texto = aplicar_regex(
        texto,
        r'(\n    # =+\n    # FERIADOS — cadastro)',
        lambda m: "\n" + METODO_NF.rstrip("\n") + "\n" + m.group(1),
        "Método acao_solicitacao_notas_fiscais (antes de FERIADOS)", falhas)

    if texto != original:
        backup(ARQ_EMAILS)
        gravar(ARQ_EMAILS, texto, crlf)
        print("  Arquivo salvo.")


if __name__ == "__main__":
    falhas = []
    atualizar_gerador(falhas)
    atualizar_emails(falhas)
    print("\n" + "=" * 60)
    if falhas:
        print("Concluído COM PENDÊNCIAS. Não localizado:")
        for f in falhas:
            print(f"  - {f}")
    else:
        print("Concluído com sucesso.")
    input("\nPressione ENTER para sair...")
