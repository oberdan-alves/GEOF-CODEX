# -*- coding: utf-8 -*-
"""Atualiza o Mapa Comparativo: referência por média/mediana e saldo após a adjudicação."""

import argparse
import ast
from datetime import datetime
import io
import os
from pathlib import Path
import shutil
import sys
import tempfile
import tokenize


ARQUIVO_ALVO = "AdjudicacaoOrdem.py"
MARCADOR_ANTERIOR = "# MAPA_COMPARATIVO_LAYOUT_COMPACTO_V1"
MARCADOR = "# MAPA_COMPARATIVO_LAYOUT_COMPACTO_V2"
ARQUIVO_MAPA = "Mapa.py"
MARCADOR_SALDO = "# MAPA_COMPARATIVO_SALDO_BD_V1"

CARREGADOR_SALDOS = r'''# MAPA_COMPARATIVO_SALDO_BD_V1
def normalizar_codigo_saldo_bd(codigo):
    """Iguala a representação inteira do Excel sem remover zeros à esquerda."""
    import re

    chave = normalizar_texto(codigo)
    inteiro_excel = re.fullmatch(r"([0-9]+)\.0+", chave)
    return inteiro_excel.group(1) if inteiro_excel else chave


def _converter_saldo_bd(valor):
    """Lê números do Excel e valores monetários textuais em português brasileiro."""
    from math import isfinite
    import re

    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, str):
        texto = re.sub(r"\s+", "", valor.strip().upper())
        agrupado_com_moeda = "R$" in texto
        texto = texto.replace("R$", "", 1)
        if "," in texto:
            if not re.fullmatch(r"[+-]?(?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+),[0-9]+", texto):
                return None
            texto = texto.replace(".", "").replace(",", ".")
        elif agrupado_com_moeda and re.fullmatch(r"[+-]?[0-9]{1,3}(?:\.[0-9]{3})+", texto):
            texto = texto.replace(".", "")
        valor = texto
    try:
        saldo = float(valor)
    except (TypeError, ValueError, OverflowError):
        return None
    return saldo if isfinite(saldo) else None


def carregar_saldos_bd(caminho_arquivo):
    """Lê código na coluna A e saldo na coluna C da aba BD, sem gravar a planilha."""
    wb = load_workbook(caminho_arquivo, data_only=True, read_only=True)
    try:
        if "BD" not in wb.sheetnames:
            raise ValueError("A aba 'BD' não foi encontrada na planilha.")
        saldos = {}
        ambiguos = set()
        for codigo, _, valor in wb["BD"].iter_rows(min_row=2, max_col=3, values_only=True):
            chave = normalizar_codigo_saldo_bd(codigo)
            if not chave or chave in ambiguos:
                continue
            saldo = _converter_saldo_bd(valor)
            anterior = saldos.get(chave)
            if anterior is None:
                saldos[chave] = saldo
            elif saldo is not None and anterior != saldo:
                # Não escolhe arbitrariamente entre dois saldos do mesmo código.
                saldos[chave] = None
                ambiguos.add(chave)
        return saldos
    finally:
        wb.close()
'''

EXCEL_EMPATE_ANTIGO = "f'IF({m}<{md},\"MÉDIA\",IF({m}>{md},\"MEDIANA\",\"MÉDIA = MEDIANA\")))'"
EXCEL_EMPATE_NOVO = "f'IF({m}<={md},\"MÉDIA\",\"MEDIANA\"))'"
EXCEL_ROTULO_MANUAL_ANTIGO = '            ws.cell(r+3, 9, "Referência\\nPÚBLICA")\n'
EXCEL_ROTULO_MANUAL_NOVO = '''            criterio = "MÉDIA" if manual["media"] <= manual["mediana"] else "MEDIANA"
            ws.cell(r+3, 9, f"Referência\\n{criterio}")
'''
PDF_CRITERIO_ANTIGO = '        criterio = "PÚBLICA" if manual is not None else criterio_referencia(item)\n'
PDF_CRITERIO_NOVO = '''        media = ref.get("media")
        mediana = ref.get("mediana")
        tem_media = isinstance(media, (int, float)) and media > 0
        tem_mediana = isinstance(mediana, (int, float)) and mediana > 0
        if tem_media and tem_mediana:
            criterio = "MÉDIA" if media <= mediana else "MEDIANA"
        elif tem_media:
            criterio = "MÉDIA"
        elif tem_mediana:
            criterio = "MEDIANA"
        else:
            criterio = ""
'''

TEXTO_MAPA = (
    "Em função do que se apresenta na planilha acima, das necessidades expostas no "
    "Termo de Referência e que o(s) produto(s) ofertado(s) atende(m) ao(s) requisito(s) "
    "de melhor proposta, prevista no edital referente à presente cotação, bem como "
    "considerando o exposto no § 4º do art. 105 do Decreto 4330, de 16 de março de "
    "2023, em relação à hipótese de dispensa de licitação com base nos incisos I e II "
    "do art. 75 da Lei nº 14.133, de 1º de abril de 2021, que versa sobre a possibilidade "
    "da estimativa de preços ser realizada concomitantemente à seleção da proposta "
    "economicamente mais vantajosa, solicitamos de V.Sª o respaldo administrativo para "
    "declarar vencedora, por terem apresentado o menor preço e/ou menor prazo de "
    "entrega, a(s) seguinte(s) empresa(s) para o(s) respectivo(s) item(ns):"
)

FUNCAO_MANUAL = '''def _referencia_manual_mapa_compacto(item):
    """Lê a referência manual já salva, sem alterar o item nem a pesquisa."""
    from math import isfinite

    registro = item.get("referencia_publica_manual")
    if item.get("cancelado") or not isinstance(registro, dict):
        return None
    if registro.get("ativo") is not True:
        return None
    valores = registro.get("valores")
    if not isinstance(valores, dict):
        return None
    for chave in ("media", "mediana", "minimo"):
        valor = valores.get(chave)
        if type(valor) not in (int, float) or not isfinite(valor) or valor <= 0:
            return None
    return valores
'''

EXCEL_DESCRICAO = '''        ws.merge_cells(start_row=r+3, start_column=5, end_row=r+3, end_column=8)
        ws.cell(r+3, 5, item['descricao'])
        publicos = precos_publicos_item(item)
        inclui = propostas_na_cesta(item)
'''

EXCEL_REFERENCIA = '''        # A memória de cálculo permanece na aba que já contém as fontes.
        linha_ref = indice + 2
        fontes.cell(linha_ref, 7, str(item["numero_item"]))
        fontes.cell(linha_ref, 8, valores_pesquisa(item)[0])
        argumentos = [f"H{linha_ref}"]
        if linha_fonte > inicio:
            argumentos.insert(0, f"F{inicio}:F{linha_fonte-1}")
        args = ",".join(argumentos)

        media = f"I{linha_ref}"
        mediana = f"J{linha_ref}"
        referencia = f"K{linha_ref}"
        manual = _referencia_manual_mapa_compacto(item)
        if manual is None:
            fontes[media] = f'=IF(COUNT({args})=0,"",AVERAGE({args}))'
            fontes[mediana] = f'=IF(COUNT({args})=0,"",MEDIAN({args}))'
            fontes[referencia] = (
                f'=IF(COUNT({media},{mediana})=0,"",MIN({media},{mediana}))'
            )
            m = f"'Valores classificados'!{media}"
            md = f"'Valores classificados'!{mediana}"
            ws.cell(r+3, 9, (
                f'=IF(COUNT({m},{md})=0,"Referência","Referência"&CHAR(10)&'
                f'IF({m}<={md},"MÉDIA","MEDIANA"))'
            ))
        else:
            fontes[media] = manual["media"]
            fontes[mediana] = manual["mediana"]
            fontes[referencia] = manual["minimo"]
            criterio = "MÉDIA" if manual["media"] <= manual["mediana"] else "MEDIANA"
            ws.cell(r+3, 9, f"Referência\\n{criterio}")

        fontes.cell(linha_ref, 12, f'=IF({referencia}="","",{referencia}*1.5)')
        fontes.cell(linha_ref, 13, f'=IF({referencia}="","",{referencia}*0.5)')
        for coluna in range(8, 14):
            fontes.cell(linha_ref, coluna).number_format = '#,##0.00##'

        valor = f"'Valores classificados'!{referencia}"
        ws.cell(r+3, 10, f'=IF({valor}="","",{valor})')
        ws.row_dimensions[r+3].height = 32
'''

PDF_REFERENCIA = '''        manual = _referencia_manual_mapa_compacto(item)
        ref = manual if manual is not None else (item.get("referencias") or {})
        media = ref.get("media")
        mediana = ref.get("mediana")
        tem_media = isinstance(media, (int, float)) and media > 0
        tem_mediana = isinstance(mediana, (int, float)) and mediana > 0
        if tem_media and tem_mediana:
            criterio = "MÉDIA" if media <= mediana else "MEDIANA"
        elif tem_media:
            criterio = "MÉDIA"
        elif tem_mediana:
            criterio = "MEDIANA"
        else:
            criterio = ""
        rotulo = "Referência" + (f"<br/>{escape(criterio)}" if criterio else "")
        valor = formatar_pesquisa(ref.get("minimo"))
        linha4 = [Paragraph("Saldo remanescente", estilo_cel_bold), "",
                  Paragraph(saldo_texto, estilo_cel_bold), "",
                  Paragraph(escape(descricao_1_linha), estilo_desc), "", "", "",
                  Paragraph(rotulo, estilo_cel_bold),
                  Paragraph(f"R$ {valor}" if valor else "", estilo_cel_bold)]
        estilos_extra.append(("BACKGROUND", (8, linha_idx), (9, linha_idx), cor_base))
'''


class ErroAtualizacao(Exception):
    pass


def trocar(texto, antigo, novo, descricao, quantidade=1):
    encontrados = texto.count(antigo)
    if encontrados != quantidade:
        raise ErroAtualizacao(
            f"{descricao}: esperado(s) {quantidade} trecho(s); "
            f"encontrado(s) {encontrados}. Confira a versão do arquivo."
        )
    return texto.replace(antigo, novo)


def trocar_entre(texto, inicio, fim, novo, descricao):
    """Substitui o trecho a partir de inicio, preservando a linha de fim."""
    if texto.count(inicio) != 1:
        raise ErroAtualizacao(f"{descricao}: início não localizado de forma única.")
    a = texto.index(inicio)
    b = texto.find(fim, a + len(inicio))
    if b < 0:
        raise ErroAtualizacao(f"{descricao}: fim não localizado.")
    return texto[:a] + novo + texto[b:]


def editar_excel(texto):
    texto = trocar(
        texto,
        '    """Exporta o modelo A:M; limites em N ficam fora da área de impressão."""',
        '    """Exporta o mapa em A:J e mantém a memória de cálculo na aba de fontes."""',
        "Descrição do exportador Excel",
    )
    texto = trocar(texto, "end_column=13)", "end_column=10)", "Mesclas do Excel", 3)
    texto = trocar(
        texto,
        "    titulos = dados.get('titulos_pesquisa', TITULOS_PESQUISA_PADRAO)\n",
        "",
        "Títulos antigos no Excel",
    )
    texto = trocar(
        texto,
        "    ws['K8'], ws['L8'], ws['M8'] = titulos[0], 'Art. 88, II / Cesta', 'MÉDIA'\n",
        "",
        "Últimos três cabeçalhos no Excel",
    )
    texto = trocar(
        texto,
        "    linha_fonte = 2\n",
        '''    for coluna, titulo in enumerate(
        ("Item (resumo)", "Preço GDF", "Média", "Mediana", "Referência",
         "Limite superior (+50%)", "Limite inferior (-50%)"), 7
    ):
        fontes.cell(1, coluna, titulo)
        fontes.column_dimensions[get_column_letter(coluna)].width = 24
    linha_fonte = 2
''',
        "Cabeçalhos da memória de cálculo no Excel",
    )
    texto = trocar_entre(
        texto,
        "        ws.merge_cells(start_row=r+3, start_column=5, end_row=r+3, end_column=10)\n",
        "        inicio = linha_fonte\n",
        EXCEL_DESCRICAO,
        "Descrição e antigas colunas de pesquisa no Excel",
    )
    texto = trocar_entre(
        texto,
        "        argumentos = [f'K{r}']\n",
        "    ws.merge_cells('A57:M57')\n",
        EXCEL_REFERENCIA,
        "Cálculo e posicionamento da referência no Excel",
    )
    texto = trocar_entre(
        texto,
        "    ws.merge_cells('A57:M57')\n",
        "    for r, (numeros, vencedor) in enumerate(",
        '''    ws.merge_cells('A57:J57')
    ws['A57'] = TEXTO_MAPA_COMPARATIVO_COMPACTO
    ws.row_dimensions[57].height = 120
''',
        "Parágrafo antes dos vencedores no Excel",
    )
    texto = trocar(texto, "if cell.column >= 11 or (cell.row", "if (cell.row",
                  "Formato numérico do Excel")
    texto = trocar(texto, "and cell.column <= 13:", "and cell.column <= 10:",
                  "Bordas da tabela no Excel")
    texto = trocar(
        texto,
        "                elif (cell.row - 9) % 4 == 3 and cell.column >= 11:",
        "                elif (cell.row - 9) % 4 == 3 and cell.column in (9, 10):",
        "Destaque da referência no Excel",
    )
    texto = trocar(
        texto,
        "    for r in (4, 7, 82):\n",
        '''    for indice in range(len(itens)):
        linha = 12 + indice * 4
        ws.cell(linha, 9).font = Font(size=8, bold=True)
        ws.cell(linha, 10).font = Font(size=8, bold=True)
        ws.cell(linha, 10).number_format = '"R$ "#,##0.00'
    for r in (4, 7, 82):
''',
        "Formatação das células de referência no Excel",
    )
    texto = trocar(
        texto,
        "ws['A57'].alignment = Alignment(wrap_text=True, vertical='top', horizontal='left')",
        "ws['A57'].alignment = Alignment(wrap_text=True, vertical='center', horizontal='justify')",
        "Alinhamento do parágrafo no Excel",
    )
    texto = trocar(
        texto,
        "    for c in range(1, 16):\n"
        "        ws.column_dimensions[get_column_letter(c)].width = 12 if c in (2, 5, 8, 11, 12, 13) else 9",
        "    for c in range(1, 11):\n"
        "        ws.column_dimensions[get_column_letter(c)].width = 12 if c in (2, 5, 8) else 9",
        "Larguras de A a J no Excel",
    )
    return trocar(texto, "ws.print_area = 'A1:M92'", "ws.print_area = 'A1:J92'",
                 "Área de impressão do Excel")


def editar_pdf(texto):
    texto = trocar(
        texto,
        '    estilo_pesquisa = ParagraphStyle("PesquisaMapa", parent=estilo_corpo, firstLineIndent=0)\n',
        "",
        "Estilo antigo da cesta no PDF",
    )
    texto = trocar_entre(
        texto,
        "    frac = ",
        "    linhas = [[\n",
        '''    frac = [0.05, 0.08, 0.08, 0.055, 0.08, 0.08, 0.055, 0.08, 0.08, 0.055]
    col_widths = [largura_util * f / sum(frac) for f in frac]

''',
        "Largura da tabela de dez colunas no PDF",
    )
    texto = trocar_entre(
        texto,
        "    linhas[0] += ",
        "    estilos_extra = [\n",
        "",
        "Últimos três cabeçalhos no PDF",
    )
    texto = trocar_entre(
        texto,
        '        qtd = len(precos_publicos_item(item))\n',
        "        linhas.append(linha1)\n",
        "",
        "Antigas colunas de pesquisa na primeira linha do item no PDF",
    )
    # Aceita tanto a versão anexada como a versão com o integrador anterior aplicado.
    for antigo in (
        '        ref = item.get("referencias", {})\n',
        '        ref = referencias_para_documentos(item)\n',
    ):
        if antigo in texto:
            texto = trocar(texto, antigo, "", "Leitura antiga da referência no PDF")
            break
    else:
        raise ErroAtualizacao("Leitura antiga da referência não localizada no PDF.")
    texto = trocar(
        texto,
        '        linha2 += ["", "", Paragraph("MEDIANA", estilo_cel_bold)]\n',
        "",
        "Antigo rótulo de mediana no PDF",
    )
    texto = trocar(
        texto,
        '        linha3 += ["", "", Paragraph(formatar_pesquisa(ref.get("mediana")), estilo_cel_normal)]\n',
        "",
        "Antigo valor de mediana no PDF",
    )
    texto = trocar_entre(
        texto,
        '        linha4 = [Paragraph("Saldo remanescente", estilo_cel_bold), "",\n',
        "        linhas.append(linha4)\n",
        PDF_REFERENCIA,
        "Preço de referência à direita do descritivo no PDF",
    )
    texto = trocar(
        texto,
        '("SPAN", (4, linha_idx), (9, linha_idx)),',
        '("SPAN", (4, linha_idx), (7, linha_idx)),',
        "Mescla do descritivo no PDF",
    )
    return trocar_entre(
        texto,
        "    if any(precos_publicos_item(it) or not propostas_na_cesta(it) for it in mapa_itens):\n",
        "    story.append(Spacer(1, 6))\n",
        "    story.append(Paragraph(escape(TEXTO_MAPA_COMPARATIVO_COMPACTO), estilo_corpo))\n",
        "Parágrafo antes dos vencedores no PDF",
    )


def atualizar_rotulo_excel(texto):
    texto = trocar(
        texto,
        EXCEL_EMPATE_ANTIGO,
        EXCEL_EMPATE_NOVO,
        "Critério automático da referência no Excel",
    )
    return trocar(
        texto,
        EXCEL_ROTULO_MANUAL_ANTIGO,
        EXCEL_ROTULO_MANUAL_NOVO,
        "Critério da referência manual no Excel",
    )


def atualizar_rotulo_pdf(texto):
    return trocar(
        texto,
        PDF_CRITERIO_ANTIGO,
        PDF_CRITERIO_NOVO,
        "Critério da referência no PDF",
    )


def preparar_mapa(fonte):
    if MARCADOR_SALDO in fonte.splitlines():
        return fonte
    compile(fonte, ARQUIVO_MAPA, "exec")
    arvore = ast.parse(fonte)
    definicoes = [
        no for no in arvore.body
        if isinstance(no, ast.FunctionDef) and no.name == "carregar_saldos_bd"
    ]
    if len(definicoes) != 1:
        raise ErroAtualizacao("Não foi possível localizar o carregador de saldos em Mapa.py.")
    if any(isinstance(no, ast.FunctionDef) and no.name in
           {"normalizar_codigo_saldo_bd", "_converter_saldo_bd"} for no in arvore.body):
        raise ErroAtualizacao("Mapa.py já possui um auxiliar de saldo sem o marcador esperado.")
    funcao = definicoes[0]
    linhas = fonte.splitlines(keepends=True)
    nova_linha = "\r\n" if linhas[funcao.lineno - 1].endswith("\r\n") else "\n"
    linhas[funcao.lineno - 1:funcao.end_lineno] = [
        CARREGADOR_SALDOS.replace("\n", nova_linha)
    ]
    atualizado = "".join(linhas)
    atualizado = trocar(
        atualizado,
        'self.saldos_bd_atual.get(normalizar_texto(reg["codigo"]))',
        'self.saldos_bd_atual.get(normalizar_codigo_saldo_bd(reg["codigo"]))',
        "Consulta do saldo no cadastro de propostas",
    )
    return trocar(
        atualizado,
        "        try:\n            self.saldos_bd_atual = carregar_saldos_bd(self._obter_caminho_arquivo())\n",
        "        self.saldos_bd_atual = {}\n"
        "        try:\n            self.saldos_bd_atual = carregar_saldos_bd(self._obter_caminho_arquivo())\n",
        "Limpeza do saldo anterior antes da leitura da BD",
    ) if nova_linha == "\n" else trocar(
        atualizado,
        "        try:\r\n            self.saldos_bd_atual = carregar_saldos_bd(self._obter_caminho_arquivo())\r\n",
        "        self.saldos_bd_atual = {}\r\n"
        "        try:\r\n            self.saldos_bd_atual = carregar_saldos_bd(self._obter_caminho_arquivo())\r\n",
        "Limpeza do saldo anterior antes da leitura da BD",
    )


def preparar_saldo_adjudicacao(fonte):
    if MARCADOR_SALDO in fonte.splitlines():
        return fonte
    nova_linha = "\r\n" if "\r\n" in fonte else "\n"
    fonte = trocar(
        fonte,
        '\n    resultado = []\n    for item in linhas_resultado:\n        codigo = str(item.get("CODIGO") or "")\n'.replace("\n", nova_linha),
        ('\n    from Mapa import normalizar_codigo_saldo_bd\n\n'
         '    resultado = []\n    for item in linhas_resultado:\n'
         '        codigo = str(item.get("CODIGO") or "")\n').replace("\n", nova_linha),
        "Importação do normalizador na montagem dos itens",
    )
    fonte = trocar(
        fonte,
        '"saldo": saldos_bd.get(normalizar_texto(codigo)),',
        '"saldo": saldos_bd.get(normalizar_codigo_saldo_bd(item.get("CODIGO"))),',
        "Consulta do saldo na montagem dos itens",
    )
    return trocar(
        fonte,
        "def montar_mapa_itens_completo(",
        MARCADOR_SALDO + nova_linha + "def montar_mapa_itens_completo(",
        "Marcador da correção de saldo",
    )


def preparar(fonte, arvore):
    if MARCADOR in fonte.splitlines():
        return fonte
    atualizacao_v1 = MARCADOR_ANTERIOR in fonte.splitlines()
    if atualizacao_v1:
        editores = {
            "gerar_excel_mapa_comparativo": atualizar_rotulo_excel,
            "gerar_pdf_mapa_comparativo": atualizar_rotulo_pdf,
        }
    else:
        editores = {
            "gerar_excel_mapa_comparativo": editar_excel,
            "gerar_pdf_mapa_comparativo": editar_pdf,
        }
    linhas = fonte.splitlines(keepends=True)
    edicoes = []
    for nome, editor in editores.items():
        funcoes = [
            no for no in arvore.body
            if isinstance(no, ast.FunctionDef) and no.name == nome
        ]
        if len(funcoes) != 1:
            raise ErroAtualizacao(f"Definição única não localizada: {nome}.")
        funcao = funcoes[0]
        inicio, fim = funcao.lineno - 1, funcao.end_lineno
        original = "".join(linhas[inicio:fim])
        newline = "\r\n" if "\r\n" in original else "\n"
        atualizado = editor(original.replace("\r\n", "\n"))
        if nome == "gerar_excel_mapa_comparativo" and not atualizacao_v1:
            atualizado = (
                f"{MARCADOR}\n"
                f"TEXTO_MAPA_COMPARATIVO_COMPACTO = {TEXTO_MAPA!r}\n\n\n"
                f"{FUNCAO_MANUAL}\n\n"
                f"{atualizado}"
            )
        edicoes.append((inicio, fim, atualizado.replace("\n", newline)))

    for inicio, fim, novo in sorted(edicoes, reverse=True):
        linhas[inicio:fim] = [novo]
    resultado = "".join(linhas)
    if atualizacao_v1:
        resultado = trocar(
            resultado, MARCADOR_ANTERIOR, MARCADOR, "Versão do layout compacto"
        )
    return resultado


def preparar_saldo_remanescente(fonte):
    """Muda apenas o saldo exibido nos dois formatos do Mapa Comparativo."""
    marcador = "# MAPA_COMPARATIVO_SALDO_REMANESCENTE_V1"
    if marcador in fonte.splitlines():
        return fonte

    nova_linha = "\r\n" if "\r\n" in fonte else "\n"
    auxiliar = '''# MAPA_COMPARATIVO_SALDO_REMANESCENTE_V1
def _saldo_remanescente_mapa(item):
    """Calcula o saldo disponível após deduzir o total da proposta vencedora."""
    from decimal import Decimal, ROUND_HALF_UP

    saldo = item.get("saldo")
    if saldo is None:
        return None

    remanescente = Decimal(str(saldo))
    propostas = item.get("propostas") or ()
    indice = item.get("vencedor_idx")
    if (
        not item.get("cancelado")
        and not texto_status_item(item)
        and type(indice) is int
        and 0 <= indice < len(propostas)
    ):
        remanescente -= Decimal(str(propostas[indice]["total"]))

    valor = remanescente.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return valor if valor else valor.copy_abs()


'''
    fonte = trocar(
        fonte,
        "def gerar_excel_mapa_comparativo(",
        auxiliar.replace("\n", nova_linha) + "def gerar_excel_mapa_comparativo(",
        "Função de cálculo do saldo após a adjudicação",
    )
    fonte = trocar(
        fonte,
        "        ws.cell(r+3, 4, item['saldo'])",
        "        ws.cell(r+3, 4, _saldo_remanescente_mapa(item))",
        "Saldo remanescente no Excel",
    )
    return trocar(
        fonte,
        '        saldo_texto = formatar_moeda(item["saldo"]) if item["saldo"] is not None else "-"',
        (
            '        saldo_remanescente = _saldo_remanescente_mapa(item)\n'
            '        saldo_texto = formatar_moeda(saldo_remanescente) if saldo_remanescente is not None else "-"'
        ).replace("\n", nova_linha),
        "Saldo remanescente no PDF",
    )


def salvar(alvo, original, atualizado):
    temporario = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=alvo.parent, prefix=".mapa-compacto-", delete=False
        ) as arquivo:
            temporario = Path(arquivo.name)
            arquivo.write(atualizado)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        shutil.copymode(alvo, temporario)
        if alvo.read_bytes() != original:
            raise ErroAtualizacao(f"{alvo.name} mudou antes da gravação. Execute novamente.")
        os.replace(temporario, alvo)
        temporario = None
    finally:
        if temporario is not None:
            try:
                temporario.unlink(missing_ok=True)
            except OSError as erro:
                print(f"Não foi possível remover o temporário: {erro}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--verificar", action="store_true", help="Valida sem gravar.")
    grupo.add_argument("--aplicar", action="store_true", help="Valida, faz backup e atualiza.")
    parser.add_argument(
        "arquivo", nargs="?", type=Path,
        default=Path(__file__).resolve().with_name(ARQUIVO_ALVO),
        help="Caminho do AdjudicacaoOrdem.py; por padrão, na pasta do atualizador.",
    )
    args = parser.parse_args()

    try:
        alvo = args.arquivo.expanduser().resolve()
        if alvo.name.casefold() != ARQUIVO_ALVO.casefold():
            raise ErroAtualizacao(f"O arquivo-alvo deve se chamar {ARQUIVO_ALVO}.")
        print(f"Arquivo-alvo: {alvo}")

        alteracoes = []
        for caminho in (alvo.with_name(ARQUIVO_MAPA), alvo):
            original = caminho.read_bytes()
            codificacao, _ = tokenize.detect_encoding(io.BytesIO(original).readline)
            fonte = original.decode(codificacao)
            compile(fonte, str(caminho), "exec")
            if caminho == alvo:
                arvore = ast.parse(fonte, filename=str(caminho))
                atualizado = preparar_saldo_remanescente(
                    preparar_saldo_adjudicacao(preparar(fonte, arvore))
                )
            else:
                atualizado = preparar_mapa(fonte)
            compile(atualizado, str(caminho), "exec")
            dados = atualizado.encode(codificacao)
            if original != dados:
                alteracoes.append((caminho, original, dados))
                print(f"Alteração validada: {caminho.name}")

        if not alteracoes:
            print("As correções de referência, leitura do saldo e saldo após a adjudicação já estão aplicadas.")
            return 0
        if args.verificar:
            print("Trechos localizados e sintaxe validada. Nenhum arquivo foi gravado.")
            return 0

        data = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        for caminho, original, _ in alteracoes:
            if caminho.read_bytes() != original:
                raise ErroAtualizacao(f"{caminho.name} mudou durante a verificação.")
            backup = caminho.with_name(f"{caminho.name}.{data}.bak")
            with backup.open("xb") as arquivo:
                arquivo.write(original)
            print(f"Cópia de segurança: {backup}")

        gravados = []
        try:
            for caminho, original, dados in alteracoes:
                salvar(caminho, original, dados)
                gravados.append((caminho, original, dados))
        except (ErroAtualizacao, OSError):
            for caminho, original, dados in reversed(gravados):
                try:
                    salvar(caminho, dados, original)
                    print(f"Alteração revertida: {caminho.name}", file=sys.stderr)
                except (ErroAtualizacao, OSError) as erro_reversao:
                    print(f"Não foi possível reverter {caminho.name}: {erro_reversao}. "
                          "Use a cópia de segurança indicada acima.", file=sys.stderr)
            raise

        print("Atualização concluída. Reabra a aplicação e gere novamente o Mapa Comparativo.")
        return 0

    except (ErroAtualizacao, OSError, SyntaxError, UnicodeError) as erro:
        print(f"Atualização interrompida: {erro}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
