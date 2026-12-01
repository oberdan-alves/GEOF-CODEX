# -*- coding: utf-8 -*-
"""Atualizador para a versão de AdjudicacaoOrdem.py analisada."""

import argparse
import ast
from datetime import datetime
import io
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import tokenize


MARCADOR = "# ADJUDICACAO_ART88II_V1"


class ErroAtualizacao(Exception):
    pass


class Edicao:
    def __init__(self, texto):
        self.texto = texto

    def trocar(self, nome, antigo, novo, quantidade=1):
        achados = self.texto.count(antigo)
        if achados != quantidade:
            raise ErroAtualizacao(
                f"{nome}: esperado {quantidade} trecho(s), localizado(s) {achados}."
            )
        self.texto = self.texto.replace(antigo, novo)

    def intervalo(self, nome, inicio, fim, novo):
        if self.texto.count(inicio) != 1 or self.texto.count(fim) != 1:
            raise ErroAtualizacao(f"{nome}: limites do bloco não localizados de forma única.")
        a = self.texto.index(inicio)
        b = self.texto.index(fim)
        if b <= a:
            raise ErroAtualizacao(f"{nome}: ordem inesperada dos limites do bloco.")
        self.texto = self.texto[:a] + novo + self.texto[b:]


MODELO = '''
# ADJUDICACAO_ART88II_V1
PERGUNTA_CESTA = "As propostas vão compor a cesta de preços?"
AVISO_CESTA_SEM_PROPOSTAS = (
    "Não. As propostas de fornecedores não compõem a cesta de preços "
    "e não foram consideradas na média, na mediana ou no preço de referência."
)


def precos_publicos_item(item):
    """Lê o formato atual ou adapta o segundo valor de um cadastro antigo."""
    if item.get("precos_publicos") is not None:
        return item["precos_publicos"]
    valor = valores_pesquisa(item)[1]
    if valor is None:
        return []
    titulos = item.get("titulos_pesquisa") or []
    descricao = str(titulos[1] or "").strip() if len(titulos) > 1 else ""
    if descricao in ("", "Mediana² Painel Federal", "Art. 88, II", "PNCP"):
        descricao = "PNCP"
    return [{"descricao": descricao, "unitario": valor}]


def fontes_pesquisa_item(item, titulo_padrao=TITULOS_PESQUISA_PADRAO[0]):
    titulos = item.get("titulos_pesquisa") or []
    titulo = (titulos[0] if titulos else None) or titulo_padrao
    fontes = [(titulo, valores_pesquisa(item)[0])]
    fontes.extend(
        (f"Preço Público {i} — {registro['descricao']}", registro["unitario"])
        for i, registro in enumerate(precos_publicos_item(item), 1)
    )
    return fontes


def propostas_na_cesta(item):
    return item.get("propostas_na_cesta", True) is not False


def propostas_para_calculo(item):
    return item["propostas"] if propostas_na_cesta(item) else []


def valores_cesta(item):
    return ([p["unitario"] for p in propostas_para_calculo(item)]
            + [valor for _, valor in fontes_pesquisa_item(item) if valor is not None])


def texto_unitario_edicao(valor):
    """Preserva o valor ao reabrir a edição, sem arredondá-lo para centavos."""
    if valor is None:
        return ""
    return format(Decimal(str(valor)), "f").replace(".", ",")


_METODOLOGIA_ANTIGA = (
    "Cada pesquisa externa preenchida representa um valor no conjunto, "
    "assim como cada proposta de fornecedor mantida."
)
_METODOLOGIA_CESTA = (
    "Cada pesquisa externa preenchida representa um valor no conjunto. "
    "As propostas mantidas entram no cálculo somente quando habilitadas para o item."
)


def sincronizar_analise_cesta(texto, texto_auto):
    """Atualiza a seção automática sem substituir as demais seções editadas."""
    inicio = "3. ANÁLISE POR ITEM"
    fim = "4. PESQUISA DE PREÇOS E JUSTIFICATIVA"
    destino = texto.replace(_METODOLOGIA_ANTIGA, _METODOLOGIA_CESTA).splitlines()
    origem = texto_auto.splitlines()
    a_auto = origem.index(inicio)
    b_auto = origem.index(fim, a_auto + 1)
    atual = origem[a_auto:b_auto]
    try:
        a = destino.index(inicio)
        b = destino.index(fim, a + 1)
    except ValueError:
        # Não descarta texto personalizado quando seus títulos foram alterados.
        destino.extend(["", *atual])
    else:
        destino[a:b] = atual
    return "\\n".join(destino)


def avisos_cesta_presentes(texto, texto_auto):
    """Confere o aviso obrigatório dentro do bloco do respectivo item."""
    inicio = "3. ANÁLISE POR ITEM"
    fim = "4. PESQUISA DE PREÇOS E JUSTIFICATIVA"

    def itens_com_aviso(conteudo):
        itens = set()
        cabecalho = None
        em_itens = False
        for linha in conteudo.splitlines():
            if linha == inicio:
                em_itens = True
                cabecalho = None
            elif linha == fim:
                em_itens = False
            elif em_itens and linha.startswith("ITEM "):
                cabecalho = linha
            elif em_itens and cabecalho and linha == AVISO_CESTA_SEM_PROPOSTAS:
                itens.add(cabecalho)
        return itens

    return itens_com_aviso(texto_auto) <= itens_com_aviso(texto)


'''


SUBTELA = '''
        def abrir_precos_publicos():
            if ler() is None:
                return
            item = atuais()
            filha = ctk.CTkToplevel(janela)
            filha.title(f"Art. 88, II — Pesquisa de preços — Item {item['numero_item']}")
            filha.geometry("780x480")
            filha.minsize(650, 360)
            filha.transient(janela)
            centralizar_janela(filha)
            filha.grab_set()
            ctk.CTkLabel(filha, text="Art. 88, II — Preços públicos",
                         font=destaque).pack(anchor="w", padx=16, pady=(12, 2))
            ctk.CTkLabel(
                filha, text="Informe a descrição da fonte e o valor unitário de cada registro.",
                font=("Segoe UI", 14)
            ).pack(anchor="w", padx=16, pady=(0, 6))
            acoes = ctk.CTkFrame(filha, fg_color="transparent")
            acoes.pack(side="bottom", fill="x", padx=12, pady=12)
            grade = ctk.CTkScrollableFrame(filha)
            grade.pack(fill="both", expand=True, padx=12, pady=6)
            grade.grid_columnconfigure(1, weight=1)
            for coluna, titulo in enumerate(("IDENTIFICAÇÃO", "DESCRIÇÃO", "UNITÁRIO")):
                ctk.CTkLabel(grade, text=titulo, font=("Segoe UI", 13, "bold")).grid(
                    row=0, column=coluna, padx=6, pady=6, sticky="w"
                )
            linhas = []

            def fechar_subtela():
                filha.destroy()
                janela.grab_set()

            def alinhar():
                for i, widgets in enumerate(linhas, 1):
                    widgets[0].configure(text=f"Preço Público {i}")
                    for coluna, widget in enumerate(widgets):
                        widget.grid(row=i, column=coluna, padx=6, pady=4, sticky="ew")

            def excluir(widgets):
                linhas.remove(widgets)
                for widget in widgets:
                    widget.destroy()
                alinhar()

            def incluir(registro=None):
                rotulo = ctk.CTkLabel(grade, font=("Segoe UI", 14), anchor="w")
                descricao = ctk.CTkEntry(grade, font=("Segoe UI", 14))
                unitario = ctk.CTkEntry(grade, font=("Segoe UI", 14), width=115)
                botao = ctk.CTkButton(grade, text="EXCLUIR", width=78,
                                      command=lambda: excluir(widgets))
                widgets = (rotulo, descricao, unitario, botao)
                descricao.insert(0, registro["descricao"] if registro else "PNCP")
                if registro:
                    unitario.insert(0, texto_unitario_edicao(registro["unitario"]))
                linhas.append(widgets)
                alinhar()
                if registro is None:
                    unitario.focus_set()

            def gravar_subtela():
                registros = []
                for i, (_, descricao, unitario, _) in enumerate(linhas, 1):
                    try:
                        valor = numero_pesquisa(unitario.get())
                    except ValueError:
                        valor = None
                    if valor is None:
                        messagebox.showwarning(
                            "Preço inválido",
                            f"Informe um valor unitário positivo para Preço Público {i} "
                            "ou exclua a linha.",
                            parent=filha,
                        )
                        unitario.focus_set()
                        return
                    registros.append(dict(descricao=descricao.get().strip() or "PNCP",
                                          unitario=valor))
                anteriores = item["precos_publicos"]
                item["precos_publicos"] = registros
                if not salvar_atual():
                    item["precos_publicos"] = anteriores
                    recalcular_referencias(item)
                    return
                fechar_subtela()
                aplicado[0] = list(item["pesquisas"])
                atualizar_revisao()

            for registro in precos_publicos_item(item):
                incluir(registro)
            ctk.CTkButton(acoes, text="INCLUIR PREÇO", command=incluir).pack(side="left", padx=4)
            ctk.CTkButton(acoes, text="SALVAR PREÇOS", command=gravar_subtela).pack(side="right", padx=4)
            ctk.CTkButton(acoes, text="CANCELAR", command=fechar_subtela).pack(side="right", padx=4)
            filha.protocol("WM_DELETE_WINDOW", fechar_subtela)

        def alterar_participacao(valor, variavel):
            item = atuais()
            anterior = propostas_na_cesta(item)
            item["propostas_na_cesta"] = valor
            if not salvar_atual():
                item["propostas_na_cesta"] = anterior
                recalcular_referencias(item)
                variavel.set("Sim" if anterior else "Não")
                return
            aplicado[0] = list(item["pesquisas"])
            atualizar_revisao()

'''


def atualizar_modelo(e):
    e.trocar("Título padrão", '("Média¹ Mapa GDF", "Mediana² Painel Federal")',
             '("Média¹ Mapa GDF", "Art. 88, II")')
    e.trocar(
        "Justificativa padrão — fonte pública",
        "2 - A mediana do Painel de Preços Federal no Compras.gov, conforme o art. 23, § 1º, inciso I, da Lei nº 14.133/2021 e art. 88, inciso II, do Decreto 44.330/2023;",
        "2 - Preços públicos registrados por item, conforme o art. 88, inciso II, do Decreto 44.330/2023;",
    )
    e.trocar(
        "Justificativa padrão — participação das propostas",
        "3 - Pesquisa direta com fornecedores, conforme art. 88, inciso IV e art. 108 do Decreto 44.330/2023.",
        "3 - Pesquisa direta com fornecedores, conforme art. 88, inciso IV e art. 108 do Decreto 44.330/2023. "
        "A inclusão das propostas na cesta é indicada por item.",
    )
    e.trocar(
        "Observação padrão — referência às fontes",
        "pesquisas realizadas no Painel de Preços Federal, Mapa de Preços do DF o preço apresentado ",
        "pesquisas de preços registradas, o preço apresentado ",
    )
    entrada = "def montar_texto_relatorio_pesquisa(itens, codigo, ano, dados, sei=\"\"):"
    e.trocar("Funções compartilhadas da cesta", entrada, MODELO + entrada)

    e.trocar(
        "Cálculo central",
        '    valores = [p["unitario"] for p in item["propostas"]]\n'
        '    valores += [v for v in valores_pesquisa(item) if v is not None]',
        "    valores = valores_cesta(item)",
    )

    e.trocar(
        "Leitura do JSON",
        '                          "titulos_pesquisa", "justificativas_retirada", "retiradas_pendentes"):\n'
        '                if campo in decisao:\n'
        '                    item[campo] = decisao[campo]',
        '                          "titulos_pesquisa", "justificativas_retirada", "retiradas_pendentes",\n'
        '                          "precos_publicos", "propostas_na_cesta"):\n'
        '                if campo in decisao:\n'
        '                    item[campo] = decisao[campo]\n'
        '            item["precos_publicos"] = precos_publicos_item(item)\n'
        '            item["propostas_na_cesta"] = propostas_na_cesta(item)',
    )
    e.trocar(
        "Gravação definitiva da adjudicação",
        '                "pesquisas": valores_pesquisa(item),',
        '                "pesquisas": [valores_pesquisa(item)[0], None],\n'
        '                "precos_publicos": precos_publicos_item(item),\n'
        '                "propostas_na_cesta": propostas_na_cesta(item),',
    )


def atualizar_tela(e):
    e.trocar(
        "Campos da primeira pesquisa",
        "        for i, default in enumerate(TITULOS_PESQUISA_PADRAO):",
        "        for i, default in enumerate(TITULOS_PESQUISA_PADRAO[:1]):",
    )
    e.trocar(
        "Acesso à subtela",
        "            entradas.append(valor)\n        corpo = ctk.CTkScrollableFrame(janela)",
        '            entradas.append(valor)\n'
        '        botao_publicos = ctk.CTkButton(\n'
        '            cabecalho, text="Art. 88, II — Preços públicos",\n'
        '            font=("Segoe UI", 15, "bold"), height=38,\n'
        '            command=lambda: abrir_precos_publicos(),\n'
        '        )\n'
        '        botao_publicos.pack(side="left", padx=8, pady=8)\n'
        '        corpo = ctk.CTkScrollableFrame(janela)',
    )
    e.trocar(
        "Títulos das pesquisas",
        "            return [e.get().strip() or default for e, default in zip(titulos, TITULOS_PESQUISA_PADRAO)]",
        "            return [titulos[0].get().strip() or TITULOS_PESQUISA_PADRAO[0],\n"
        "                    TITULOS_PESQUISA_PADRAO[1]]",
    )
    e.trocar(
        "Leitura da primeira pesquisa",
        "                return [numero_pesquisa(e.get()) for e in entradas]",
        "                return [numero_pesquisa(entradas[0].get()), None]",
    )
    e.trocar(
        "Rotinas da subtela e da classificação",
        "        def abrir_simulacao():",
        SUBTELA + "        def abrir_simulacao():",
    )
    e.trocar(
        "Carga do item na tela",
        '            item["pesquisas"] = valores_pesquisa(item)\n'
        '            recalcular_referencias(item)',
        '            item["precos_publicos"] = precos_publicos_item(item)\n'
        '            item["pesquisas"] = [valores_pesquisa(item)[0], None]\n'
        '            item["propostas_na_cesta"] = propostas_na_cesta(item)\n'
        '            recalcular_referencias(item)',
    )
    e.trocar(
        "Contador de preços públicos",
        '            status_texto = texto_status_item(item)\n            if status_texto:',
        '            botao_publicos.configure(\n'
        '                text=f"Art. 88, II — Preços públicos ({len(precos_publicos_item(item))})"\n'
        '            )\n'
        '            status_texto = texto_status_item(item)\n'
        '            if status_texto:',
    )
    e.trocar(
        "Opção Sim/Não no início da classificação",
        '            classificacao = ctk.CTkScrollableFrame(rodape, height=180)',
        '''            opcoes_cesta = ctk.CTkFrame(rodape, fg_color="transparent")
            opcoes_cesta.pack(fill="x", padx=12, pady=(0, 5))
            ctk.CTkLabel(opcoes_cesta, text=PERGUNTA_CESTA,
                         font=("Segoe UI", 15, "bold")).pack(side="left", padx=(0, 12))
            escolha_cesta = tk.StringVar(master=opcoes_cesta,
                                        value="Sim" if propostas_na_cesta(item) else "Não")
            for rotulo, incluir in (("Sim", True), ("Não", False)):
                ctk.CTkRadioButton(
                    opcoes_cesta, text=rotulo, variable=escolha_cesta, value=rotulo,
                    width=58, font=("Segoe UI", 14),
                    command=lambda valor=incluir, var=escolha_cesta: alterar_participacao(valor, var),
                ).pack(side="left", padx=(0, 5))
            if not propostas_na_cesta(item):
                ctk.CTkLabel(opcoes_cesta, text="Fora dos cálculos; classificação mantida.",
                             font=("Segoe UI", 13)).pack(side="left", padx=8)
            classificacao = ctk.CTkScrollableFrame(rodape, height=150)''',
    )
    e.trocar(
        "Gravação pela tela",
        '                           "justificativas_retirada", "retiradas_pendentes")',
        '                           "justificativas_retirada", "retiradas_pendentes",\n'
        '                           "precos_publicos", "propostas_na_cesta")',
    )
    e.trocar(
        "Limpar dados do item",
        "            item.update(pesquisas=[None, None], titulos_pesquisa=list(TITULOS_PESQUISA_PADRAO),",
        "            item.update(pesquisas=[None, None], titulos_pesquisa=list(TITULOS_PESQUISA_PADRAO),\n"
        "                        precos_publicos=[], propostas_na_cesta=True,",
    )
    e.trocar(
        "Dados enviados ao simulador",
        '                item_simulado = dict(atuais(), vencedor_idx=vencedor.get())\n'
        '                self._abrir_simulador_referencia(janela, item_simulado, precos, nomes())',
        '                item_simulado = dict(atuais(), vencedor_idx=vencedor.get(),\n'
        '                                     pesquisas=precos, titulos_pesquisa=nomes())\n'
        '                self._abrir_simulador_referencia(janela, item_simulado, precos, nomes())',
    )
    e.trocar(
        "Cesta inicial do simulador",
        '                      p.get("fornecedor_chave", p["fornecedor"]) in chaves_ativas)\n'
        '        for i, valor in enumerate(pesquisas):\n'
        '            adicionar(f"Pesquisa {i+1} — {titulos[i]}", valor, valor is not None)',
        '                      propostas_na_cesta(item) and\n'
        '                      p.get("fornecedor_chave", p["fornecedor"]) in chaves_ativas)\n'
        '        item_fontes = dict(item, pesquisas=pesquisas, titulos_pesquisa=titulos)\n'
        '        for titulo, valor in fontes_pesquisa_item(item_fontes):\n'
        '            adicionar(titulo, valor, valor is not None)',
    )


def atualizar_relatorio(e):
    e.trocar(
        "Metodologia do relatório",
        '              "Cada pesquisa externa preenchida representa um valor no conjunto, assim como cada proposta de fornecedor mantida. "\n'
        '              "Campo sem valor informado não participa do cálculo.",',
        '              + _METODOLOGIA_CESTA + " Campo sem valor informado não participa do cálculo.",',
    )
    e.intervalo(
        "Fontes externas no relatório",
        '        titulos = item.get("titulos_pesquisa") or dados.get("titulos_pesquisa")',
        '        linhas.append("Propostas mantidas após a revisão:")',
        '''        titulos_mapa = dados.get("titulos_pesquisa") or TITULOS_PESQUISA_PADRAO
        fontes = fontes_pesquisa_item(item, titulos_mapa[0])
        for titulo, valor in fontes:
            linhas.append(f"- {titulo}: {moeda(valor)}" + (" — não integra o cálculo." if valor is None else "."))
        linhas.append(PERGUNTA_CESTA)
        linhas.append("Sim. As propostas mantidas estão habilitadas para a cesta."
                      if propostas_na_cesta(item) else AVISO_CESTA_SEM_PROPOSTAS)
''',
    )
    inicio = '        valores = sorted([p["unitario"] for p in propostas] + [v for v in pesquisas if v is not None])'
    fim = '        idx = item.get("vencedor_idx")\n        if not texto_status_item(item)'
    a = e.texto.find('        media, mediana = mean(valores), median(valores)\n')
    b = e.texto.find(fim)
    if a < 0 or b <= a:
        raise ErroAtualizacao("Cálculos detalhados: bloco de média e mediana não localizado.")
    calculo = "".join("    " + linha if linha.strip() else linha
                      for linha in e.texto[a:b].splitlines(keepends=True))
    e.intervalo(
        "Conjunto final e cenário sem valores",
        inicio, fim,
        '''        valores = sorted(valores_cesta(item))
        qtd_propostas = len(propostas_para_calculo(item))
        qtd_fontes = sum(valor is not None for _, valor in fontes)
        linhas.append(f"Conjunto final: {qtd_propostas} proposta(s) incluída(s) e "
                      f"{qtd_fontes} valor(es) de pesquisas externas, totalizando {len(valores)} valor(es).")
        if not valores:
            linhas.append("Não há valores para calcular média, mediana ou referência.")
        else:
''' + calculo,
    )
    e.intervalo(
        "Aviso do editor de relatórios",
        '        aviso = ("Os dados da pesquisa mudaram desde a última versão.',
        "        ctk.CTkLabel(janela, text=aviso",
        '''        dados_mudaram = bool(salvo and salvo.get("base") != texto_auto)
        aviso = (
            "Os dados mudaram. A seção automática de análise por item foi atualizada; "
            "as demais seções editadas foram mantidas. Use ATUALIZAR COM DADOS ATUAIS "
            "para reconstruir todo o texto."
            if dados_mudaram else
            "Revise o texto antes de gerar o PDF. SALVAR TEXTO guarda as edições e atualiza o PDF do relatório."
        )
''',
    )
    e.trocar(
        "Atualização do relatório anteriormente salvo",
        '        texto.insert("1.0", salvo.get("texto", texto_auto))',
        '''        texto_inicial = salvo.get("texto", texto_auto)
        if dados_mudaram or not avisos_cesta_presentes(texto_inicial, texto_auto):
            texto_inicial = sincronizar_analise_cesta(texto_inicial, texto_auto)
        texto.insert("1.0", texto_inicial)''',
    )
    e.trocar(
        "Aviso obrigatório na exportação do relatório",
        '            conteudo = texto.get("1.0", "end-1c")\n            if not conteudo.strip():',
        '''            conteudo = texto.get("1.0", "end-1c")
            if conteudo.strip() and not avisos_cesta_presentes(conteudo, texto_auto):
                conteudo = sincronizar_analise_cesta(conteudo, texto_auto)
                texto.delete("1.0", "end")
                texto.insert("1.0", conteudo)
            if not conteudo.strip():''',
    )
    e.trocar(
        "Base do relatório atualizado",
        '        base = [salvo.get("base", texto_auto)]',
        '        base = [texto_auto]',
    )


def atualizar_exportacoes(e):
    e.trocar(
        "Cabeçalho do Excel",
        "    ws['K8'], ws['L8'], ws['M8'] = *titulos, 'MÉDIA'",
        "    ws['K8'], ws['L8'], ws['M8'] = titulos[0], 'Art. 88, II / Cesta', 'MÉDIA'",
    )
    e.trocar(
        "Planilha auxiliar — colunas",
        '    fontes.append(["Item", "Fornecedor", "Unitário"])',
        '''    fontes.append(["Item", "Fornecedor / Fonte", "Unitário", "Tipo",
                   "Participa da cesta?", "Parcela da cesta (fórmula)"])
    fontes.freeze_panes = "C2"
    for coluna, largura in (("A", 12), ("B", 65), ("C", 16), ("D", 16),
                            ("E", 22), ("F", 28)):
        fontes.column_dimensions[coluna].width = largura''',
    )
    e.intervalo(
        "Excel — fontes, propostas e intervalos das fórmulas",
        "        for j in range(2):\n            ws.merge_cells(start_row=r, start_column=11+j",
        "        args = ','.join(argumentos)",
        '''        for coluna in (11, 12):
            ws.merge_cells(start_row=r, start_column=coluna, end_row=r+2, end_column=coluna)
        ws.cell(r, 11, valores_pesquisa(item)[0])
        publicos = precos_publicos_item(item)
        inclui = propostas_na_cesta(item)
        resumo = f"{len(publicos)} preço(s) público(s)"
        if not inclui:
            resumo += "\\nPropostas na cesta: NÃO"
        ws.cell(r, 12, resumo)
        inicio = linha_fonte

        def registrar(nome, unitario, tipo, participa):
            nonlocal linha_fonte
            fontes.append([str(item["numero_item"]), nome, unitario, tipo,
                           "Sim" if participa else "Não",
                           f'=IF(E{linha_fonte}="Sim",C{linha_fonte},"")'])
            fontes.cell(linha_fonte, 2).data_type = "s"
            for coluna in (3, 6):
                fontes.cell(linha_fonte, coluna).number_format = '#,##0.00##'
            linha_fonte += 1

        for proposta in item["propostas"]:
            registrar(proposta["fornecedor"], proposta["unitario"], "Proposta", inclui)
        for i, registro in enumerate(publicos, 1):
            registrar(f"Preço Público {i} — {registro['descricao']}",
                      registro["unitario"], "Preço público", True)
        argumentos = [f'K{r}']
        if linha_fonte > inicio:
            argumentos.insert(0, f"'Valores classificados'!F{inicio}:F{linha_fonte-1}")
'''.replace('resumo += "\nPropostas', 'resumo += "\\nPropostas'),
    )
    e.trocar(
        "Excel paginado — preservar textos e dimensões",
        "                            nova = destino.cell(celula.row, celula.column, valor)\n"
        "                            nova.font = copy(celula.font)",
        "                            nova = destino.cell(celula.row, celula.column, valor)\n"
        "                            if celula.data_type == 's' and isinstance(valor, str):\n"
        "                                nova.data_type = 's'\n"
        "                            nova.font = copy(celula.font)",
    )
    e.trocar(
        "Excel paginado — congelamento do cabeçalho",
        "                    destino.print_area = original.print_area",
        "                    destino.print_area = original.print_area\n"
        "                    destino.freeze_panes = original.freeze_panes",
    )
    e.trocar(
        "Cabeçalho do mapa PDF",
        '    linhas[0] += [Paragraph(escape(titulo), estilo_cab_tabela) for titulo in titulos_pesquisa]',
        '    linhas[0] += [Paragraph(escape(titulos_pesquisa[0]), estilo_cab_tabela),\n'
        '                  Paragraph("Art. 88, II / Cesta", estilo_cab_tabela)]',
    )
    e.trocar(
        "Mapa PDF — resumo por item",
        '        pesquisas = valores_pesquisa(item)\n'
        '        ref = item.get("referencias", {})\n'
        '        linha1 += [Paragraph(formatar_pesquisa(v), estilo_cel_normal) for v in pesquisas]',
        '''        ref = item.get("referencias", {})
        qtd = len(precos_publicos_item(item))
        resumo_publicos = f"{qtd} preço(s) público(s)"
        if not propostas_na_cesta(item):
            resumo_publicos += "<br/>Propostas na cesta: NÃO"
        linha1 += [Paragraph(formatar_pesquisa(valores_pesquisa(item)[0]), estilo_cel_normal),
                   Paragraph(resumo_publicos, estilo_cel_normal)]''',
    )
    e.trocar(
        "Mapa PDF — detalhamento e aviso",
        '    story.append(Paragraph(escape(texto_pesquisa).replace("\\n", "<br/>"), estilo_pesquisa))',
        '''    if any(precos_publicos_item(it) or not propostas_na_cesta(it) for it in mapa_itens):
        story.append(Paragraph("CESTA DE PREÇOS — DETALHAMENTO POR ITEM", estilo_mapa_titulo))
        story.append(Spacer(1, 4))
        for item in mapa_itens:
            publicos = precos_publicos_item(item)
            if not publicos and propostas_na_cesta(item):
                continue
            numero = formatar_numero_inteiro(item["numero_item"])
            story.append(Paragraph(f"Item {escape(str(numero))} — Art. 88, II", estilo_desc))
            for i, registro in enumerate(publicos, 1):
                descricao = escape(registro["descricao"])
                preco = escape(texto_unitario_edicao(registro["unitario"]))
                story.append(Paragraph(f"Preço Público {i} — {descricao}: R$ {preco}",
                                       estilo_pesquisa))
            if not propostas_na_cesta(item):
                story.append(Paragraph(escape(PERGUNTA_CESTA + " " + AVISO_CESTA_SEM_PROPOSTAS),
                                       estilo_pesquisa))
            story.append(Spacer(1, 5))
        story.append(Spacer(1, 5))

    story.append(Paragraph(escape(texto_pesquisa).replace("\\\\n", "<br/>"), estilo_pesquisa))''',
    )


def conferir_regras(texto, caminho):
    """Testa as funções puras sem iniciar o CustomTkinter nem importar o projeto."""
    import statistics
    from decimal import Decimal

    arvore = ast.parse(texto, filename=str(caminho))
    nomes = {
        "valores_pesquisa", "precos_publicos_item", "fontes_pesquisa_item",
        "propostas_na_cesta", "propostas_para_calculo", "valores_cesta",
        "recalcular_referencias", "texto_unitario_edicao",
        "sincronizar_analise_cesta", "avisos_cesta_presentes",
    }
    funcoes = [n for n in arvore.body if isinstance(n, ast.FunctionDef) and n.name in nomes]
    if len(funcoes) != len(nomes):
        raise ErroAtualizacao("Não foi possível localizar todas as funções para o autoteste.")
    ns = dict(
        TITULOS_PESQUISA_PADRAO=("Média¹ Mapa GDF", "Art. 88, II"),
        mean=statistics.mean, median=statistics.median, Decimal=Decimal,
        _METODOLOGIA_ANTIGA="metodologia antiga", _METODOLOGIA_CESTA="metodologia atual",
        AVISO_CESTA_SEM_PROPOSTAS="Aviso obrigatório do item.",
    )
    exec(compile(ast.Module(body=funcoes, type_ignores=[]), str(caminho), "exec"), ns)

    def exigir(condicao, caso):
        if not condicao:
            raise ErroAtualizacao(f"Autoteste falhou: {caso}.")

    propostas = [{"unitario": 90}]
    item = {
        "pesquisas": [100, 110],
        "titulos_pesquisa": ["Mapa GDF", "Mediana² Painel Federal"],
        "propostas": propostas,
    }
    exigir(ns["precos_publicos_item"](item) == [{"descricao": "PNCP", "unitario": 110}],
           "migração da segunda pesquisa")
    item["precos_publicos"] = ns["precos_publicos_item"](item) + [
        {"descricao": "Outra fonte", "unitario": 150},
    ]
    recalcular = ns["recalcular_referencias"]
    recalcular(item)
    exigir(item["referencias"]["media"] == 112.5 and item["referencias"]["mediana"] == 105,
           "opção Sim com duas fontes públicas e sem duplicação do valor antigo")
    item["propostas_na_cesta"] = False
    recalcular(item)
    exigir(item["referencias"]["media"] == 120 and item["referencias"]["mediana"] == 110
           and item["referencias"]["minimo"] == 110 and item["propostas"] is propostas,
           "opção Não sem alterar propostas")
    item["pesquisas"] = [None, 110]
    item["precos_publicos"] = []
    recalcular(item)
    exigir(all(v is None for v in item["referencias"].values()),
           "cesta vazia e ausência de reaparecimento de preço excluído")
    auto = ("3. ANÁLISE POR ITEM\nITEM 1 — A\nAviso obrigatório do item.\n\n"
            "4. PESQUISA DE PREÇOS E JUSTIFICATIVA\nTexto automático")
    salvo = auto.replace("Aviso obrigatório do item.\n", "").replace(
        "Texto automático", "Justificativa personalizada")
    exigir(not ns["avisos_cesta_presentes"](salvo, auto), "detecção do aviso ausente")
    novo = ns["sincronizar_analise_cesta"](salvo, auto)
    exigir(ns["avisos_cesta_presentes"](novo, auto)
           and "Justificativa personalizada" in novo,
           "atualização do aviso sem sobrescrever a justificativa")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "arquivo", nargs="?", type=Path,
        default=Path(__file__).resolve().with_name("AdjudicacaoOrdem.py"),
        help="Caminho do AdjudicacaoOrdem.py a atualizar.",
    )
    parser.add_argument("--verificar", action="store_true", help="Valida sem gravar arquivos.")
    args = parser.parse_args()
    caminho = args.arquivo.expanduser().resolve()
    print(f"Arquivo-alvo: {caminho}")
    temporario = None
    backup = None

    try:
        if caminho.name.casefold() != "adjudicacaoordem.py":
            raise ErroAtualizacao("O arquivo-alvo deve se chamar AdjudicacaoOrdem.py.")
        original = caminho.read_bytes()
        encoding, _ = tokenize.detect_encoding(io.BytesIO(original).readline)
        texto = original.decode(encoding)
        quebra = "\r\n" if b"\r\n" in original else "\n"
        texto = texto.replace("\r\n", "\n")

        if MARCADOR in texto:
            print("O atualizador já foi aplicado; nenhum arquivo foi alterado.")
            return 0

        compile(texto, str(caminho), "exec")
        edicao = Edicao(texto)
        atualizar_modelo(edicao)
        atualizar_tela(edicao)
        atualizar_relatorio(edicao)
        atualizar_exportacoes(edicao)
        compile(edicao.texto, str(caminho), "exec")
        conferir_regras(edicao.texto, caminho)

        if args.verificar:
            print("Trechos encontrados, sintaxe válida e autotestes aprovados. Nada foi gravado.")
            return 0

        convertido = edicao.texto.replace("\n", quebra).encode(encoding)
        if caminho.read_bytes() != original:
            raise ErroAtualizacao("O arquivo mudou durante a verificação. Execute novamente.")

        backup = caminho.with_name(
            f"{caminho.name}.{datetime.now():%Y%m%d-%H%M%S-%f}.bak"
        )
        with backup.open("xb") as f:
            f.write(original)
        shutil.copystat(caminho, backup)
        print(f"Cópia de segurança: {backup}")

        with tempfile.NamedTemporaryFile(
            mode="wb", dir=caminho.parent, prefix=".adjudicacao-", delete=False
        ) as f:
            temporario = Path(f.name)
            f.write(convertido)
            f.flush()
            os.fsync(f.fileno())

        os.chmod(temporario, stat.S_IMODE(caminho.stat().st_mode))
        if caminho.read_bytes() != original:
            raise ErroAtualizacao("O arquivo mudou antes da substituição. Execute novamente.")
        os.replace(temporario, caminho)
        temporario = None
        print("Atualização aplicada. Sintaxe válida e autotestes aprovados.")
        return 0

    except (ErroAtualizacao, OSError, SyntaxError, UnicodeError) as erro:
        print(f"Atualização interrompida: {erro}", file=sys.stderr)
        print("O arquivo-alvo não foi substituído.", file=sys.stderr)
        return 1
    finally:
        if temporario is not None:
            try:
                temporario.unlink(missing_ok=True)
            except OSError as erro:
                print(f"Não foi possível remover o temporário {temporario}: {erro}",
                      file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
