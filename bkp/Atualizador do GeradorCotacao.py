from pathlib import Path
import ast
import shutil
from textwrap import dedent, indent


ARQUIVO = Path(__file__).resolve().with_name("GeradorCotacao.py")
VERSAO_ANTERIOR = "Versão: 1 de 25/11/2026"
VERSAO = "Versão: 2 de 25/11/2026"


def substituir_uma_vez(texto, original, novo):
    if texto.count(original) != 1:
        raise ValueError(f"Não foi encontrado um único ponto de alteração: {original}")
    return texto.replace(original, novo, 1)


def atualizar():
    bruto = ARQUIVO.read_bytes()
    quebra = "\r\n" if b"\r\n" in bruto else "\n"
    codificacao = "utf-8-sig" if bruto.startswith(b"\xef\xbb\xbf") else "utf-8"
    texto = bruto.decode(codificacao).replace("\r\n", "\n")

    if VERSAO in texto:
        print(f"A {VERSAO} já está aplicada. Nenhum arquivo foi alterado.")
        return

    titulo_anterior = f'text="CONTROLE DE COTAÇÕES  |  {VERSAO_ANTERIOR}",'
    ja_tem_v1 = titulo_anterior in texto
    texto = substituir_uma_vez(
        texto,
        titulo_anterior if ja_tem_v1 else 'text="CONTROLE DE COTAÇÕES",',
        f'text="CONTROLE DE COTAÇÕES  |  {VERSAO}",',
    )

    if not ja_tem_v1:
        # Preserva códigos em texto, inclusive com zeros à esquerda.
        texto = substituir_uma_vez(
            texto,
            '        linhas_encontradas.append({\n',
            '        valor_codigo = linha[idx["codigo"] - 1].value\n'
            '        if isinstance(valor_codigo, float) and valor_codigo.is_integer():\n'
            '            valor_codigo = int(valor_codigo)\n'
            '        linhas_encontradas.append({\n',
        )
        texto = substituir_uma_vez(
            texto,
            '"CODIGO": corrigir_acentuacao(linha[idx["codigo"] - 1].value),',
            '"CODIGO": corrigir_acentuacao(valor_codigo),',
        )

    # Mantém o bloco da V1 para localizar e substituir a instalação anterior.
    ajuste_tabela = dedent('''
        # Reaproveita na descrição o espaço das colunas mais curtas.
        colunas_compactas = {"TR", "ORIGEM", "ITEM", "CODIGO", "UN", "QTD"}
        colunas_alvo = colunas_compactas | {"DESCRICAO"}

        def ajustar_larguras(container):
            for widget in container.winfo_children():
                if isinstance(widget, ttk.Treeview):
                    colunas = {}
                    for coluna in widget["columns"]:
                        chave = normalizar_texto(coluna)
                        if chave not in colunas_alvo:
                            chave = normalizar_texto(widget.heading(coluna, "text"))
                        if chave in colunas_alvo:
                            colunas[chave] = coluna

                    if not colunas_alvo.issubset(colunas):
                        continue

                    ganho = 0
                    for nome in colunas_compactas:
                        coluna = colunas[nome]
                        largura_atual = int(widget.column(coluna, "width"))
                        largura_nova = max(1, largura_atual // 2)
                        largura_minima = int(widget.column(coluna, "minwidth"))
                        widget.column(
                            coluna,
                            width=largura_nova,
                            minwidth=min(largura_minima, largura_nova),
                            stretch=False,
                        )
                        ganho += largura_atual - largura_nova

                    descricao = colunas["DESCRICAO"]
                    largura_descricao = int(widget.column(descricao, "width"))
                    widget.column(descricao, width=largura_descricao + ganho, stretch=True)
                    return True

                if ajustar_larguras(widget):
                    return True
            return False

        ajustar_larguras(self)
    ''').strip("\n")

    ajuste_v2 = substituir_uma_vez(
        ajuste_tabela,
        "# Reaproveita na descrição o espaço das colunas mais curtas.",
        "# Dobra as larguras da V1 e reserva espaço para pelo menos 12 dígitos.",
    )
    ajuste_v2 = substituir_uma_vez(
        ajuste_v2,
        "            ganho = 0\n",
        "            from tkinter import font as tkfont\n"
        "            estilo = ttk.Style(widget)\n"
        '            nome_estilo = widget.cget("style") or "Treeview"\n'
        '            fonte_atual = estilo.lookup(nome_estilo, "font") or "TkDefaultFont"\n'
        "            fonte = tkfont.Font(root=widget, font=fonte_atual)\n"
        '            largura_12_digitos = max(fonte.measure(d * 12) for d in "0123456789") + 16\n'
        "            ganho = 0\n",
    )
    ajuste_v2 = substituir_uma_vez(
        ajuste_v2,
        '                largura_nova = max(1, largura_atual // 2)\n'
        '                largura_minima = int(widget.column(coluna, "minwidth"))\n',
        '                largura_v1 = max(1, largura_atual // 2)\n'
        '                largura_nova = max(2 * largura_v1, largura_12_digitos)\n',
    )
    ajuste_v2 = substituir_uma_vez(
        ajuste_v2,
        "                    minwidth=min(largura_minima, largura_nova),",
        "                    minwidth=largura_12_digitos,",
    )
    ajuste_v2 = substituir_uma_vez(
        ajuste_v2,
        "            widget.column(descricao, width=largura_descricao + ganho, stretch=True)",
        '            minimo_descricao = max(1, int(widget.column(descricao, "minwidth")))\n'
        "            widget.column(\n"
        "                descricao, width=max(minimo_descricao, largura_descricao + ganho), stretch=True\n"
        "            )",
    )

    ponto_tabela = "        self._montar_tabela(self)\n"
    bloco_v1 = ponto_tabela + "\n" + indent(ajuste_tabela, " " * 8) + "\n"
    bloco_v2 = ponto_tabela + "\n" + indent(ajuste_v2, " " * 8) + "\n"
    texto = substituir_uma_vez(
        texto, bloco_v1 if ja_tem_v1 else ponto_tabela, bloco_v2
    )

    # Valida a sintaxe antes de tocar no arquivo original.
    ast.parse(texto, filename=str(ARQUIVO))

    backup = ARQUIVO.with_name("GeradorCotacao.py.antes-v2.bak")
    if backup.exists():
        raise FileExistsError(f"Já existe uma cópia de segurança: {backup.name}")

    shutil.copy2(ARQUIVO, backup)
    temporario = ARQUIVO.with_name("GeradorCotacao.py.v2.tmp")
    try:
        with temporario.open("xb") as destino:
            destino.write(texto.replace("\n", quebra).encode(codificacao))
        temporario.replace(ARQUIVO)
    finally:
        if temporario.exists():
            temporario.unlink()

    print(f"{ARQUIVO.name} atualizado — {VERSAO}.")
    print(f"Cópia de segurança: {backup.name}")


if __name__ == "__main__":
    try:
        atualizar()
    except (OSError, ValueError, SyntaxError) as erro:
        raise SystemExit(f"Atualização cancelada: {erro}") from None
