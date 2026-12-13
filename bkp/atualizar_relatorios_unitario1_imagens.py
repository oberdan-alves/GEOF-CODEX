# -*- coding: utf-8 -*-
"""
Atualizador de AdjudicacaoOrdem.py — Relatórios de Pesquisa de Preços (V1)
- UNITÁRIO 1 vazio: frase padrão no Relatório de Pesquisa de Preços e na versão Planilha.
- Gera JPG por página e JPG único (páginas juntas) dos dois relatórios.
Dependências: pip install pymupdf pillow
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py")
MARCADOR = "ADJUDICACAO_RELATORIOS_UNIT1_IMAGENS_V1"

ALTERACOES = [
    (
        "Constante da frase + função de imagens",
        '''def gerar_pdf_relatorio_pesquisa(caminho, texto):
''',
        '''# ADJUDICACAO_RELATORIOS_UNIT1_IMAGENS_V1
TEXTO_UNITARIO1_AUSENTE = ("Média não informada/localizada conforme imagem anexada ao processo "
                           "— não integra o cálculo.")


def gerar_imagens_relatorio_pdf(caminho_pdf, dpi=150):
    """Gera um JPG por página do PDF e um JPG único com as páginas empilhadas."""
    import glob
    import fitz  # PyMuPDF
    from PIL import Image

    base = os.path.splitext(caminho_pdf)[0]
    for antigo in glob.glob(glob.escape(base) + " - PÁGINA *.jpg"):
        try:
            os.remove(antigo)
        except OSError:
            pass
    paginas, arquivos = [], []
    with fitz.open(caminho_pdf) as documento:
        total = len(documento)
        for i, pagina in enumerate(documento, 1):
            pix = pagina.get_pixmap(dpi=dpi, alpha=False)
            imagem = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            destino = f"{base} - PÁGINA {i:02d} DE {total:02d}.jpg"
            imagem.save(destino, "JPEG", quality=90)
            paginas.append(imagem)
            arquivos.append(destino)
    if not paginas:
        return arquivos, None
    largura = max(img.width for img in paginas)
    altura = sum(img.height for img in paginas)
    combinado = Image.new("RGB", (largura, altura), "white")
    y = 0
    for img in paginas:
        combinado.paste(img, (0, y))
        y += img.height
    limite = 65000  # limite de dimensão do formato JPEG
    if altura > limite:
        fator = limite / altura
        combinado = combinado.resize((max(1, int(largura * fator)), limite), Image.LANCZOS)
    caminho_completo = f"{base} - COMPLETO.jpg"
    combinado.save(caminho_completo, "JPEG", quality=90)
    return arquivos, caminho_completo


def gerar_pdf_relatorio_pesquisa(caminho, texto):
''',
    ),
    (
        "Relatório de Pesquisa: frase do UNITÁRIO 1",
        '''        for titulo, valor in fontes:
            linhas.append(f"- {titulo}: {moeda(valor)}" + (" — não integra o cálculo." if valor is None else "."))
''',
        '''        for pos_fonte, (titulo, valor) in enumerate(fontes):
            if pos_fonte == 0 and valor is None:
                linhas.append(f"- {titulo}: {TEXTO_UNITARIO1_AUSENTE}")
                continue
            linhas.append(f"- {titulo}: {moeda(valor)}" + (" — não integra o cálculo." if valor is None else "."))
''',
    ),
    (
        "Planilha: frase do UNITÁRIO 1",
        '''            ("Média dos valores de notas fiscais para o item encontradas no mapa de preços do DF - art 88 inciso I", num(gdf)),
''',
        '''            ("Média dos valores de notas fiscais para o item encontradas no mapa de preços do DF - art 88 inciso I",
             num(gdf) if gdf is not None else TEXTO_UNITARIO1_AUSENTE),
''',
    ),
    (
        "Geração das imagens dos relatórios",
        '''            except Exception as erro_planilha:
                messagebox.showwarning(
                    "Relatório de Pesquisa de Preços - Planilha",
                    f"Os demais documentos foram gerados, mas não foi possível gerar a versão planilha: {erro_planilha}")
''',
        '''            except Exception as erro_planilha:
                messagebox.showwarning(
                    "Relatório de Pesquisa de Preços - Planilha",
                    f"Os demais documentos foram gerados, mas não foi possível gerar a versão planilha: {erro_planilha}")
            erros_imagem = []
            for pdf_relatorio in (caminho_relatorio, os.path.join(
                    self._pasta_cotacao_atual, "RELATÓRIO DA PESQUISA - PLANILHA.PDF")):
                if not os.path.isfile(pdf_relatorio):
                    continue
                try:
                    gerar_imagens_relatorio_pdf(pdf_relatorio)
                except Exception as erro_imagem:
                    erros_imagem.append(f"{os.path.basename(pdf_relatorio)}: {erro_imagem}")
            if erros_imagem:
                messagebox.showwarning(
                    "Imagens dos relatórios",
                    "Os PDFs foram gerados, mas não foi possível gerar as imagens:\\n" + "\\n".join(erros_imagem))
''',
    ),
]


def main():
    print(f"Arquivo a atualizar: {ARQUIVO}")
    if not os.path.isfile(ARQUIVO):
        print("ERRO: AdjudicacaoOrdem.py não encontrado na mesma pasta deste script.")
        sys.exit(1)
    with open(ARQUIVO, "r", encoding="utf-8", newline="") as f:
        original = f.read()
    if MARCADOR in original:
        print("Atualização já aplicada. Nada a fazer.")
        return

    crlf = "\r\n" in original
    texto = original.replace("\r\n", "\n")

    problemas = []
    for nome, antigo, _ in ALTERACOES:
        n = texto.count(antigo)
        if n == 0:
            problemas.append(f"{nome} (trecho não localizado)")
        elif n > 1:
            problemas.append(f"{nome} (trecho encontrado {n} vezes — ambíguo)")
    if problemas:
        print("ATENÇÃO: nenhuma alteração foi gravada. Problemas:")
        for p in problemas:
            print(f"  - {p}")
        sys.exit(2)

    for nome, antigo, novo in ALTERACOES:
        texto = texto.replace(antigo, novo, 1)
        print(f"OK: {nome}")

    try:
        compile(texto, ARQUIVO, "exec")
    except SyntaxError as e:
        print(f"ERRO de sintaxe no resultado ({e}). Nada foi gravado.")
        sys.exit(3)

    backup = f"{ARQUIVO}.bak_{datetime.now():%Y%m%d_%H%M%S}"
    shutil.copy2(ARQUIVO, backup)
    print(f"Backup criado: {backup}")
    with open(ARQUIVO, "w", encoding="utf-8", newline="") as f:
        f.write(texto.replace("\n", "\r\n") if crlf else texto)
    print("Atualização concluída.")

    try:
        import fitz  # noqa: F401
        import PIL  # noqa: F401
    except ImportError:
        print("AVISO: instale as dependências das imagens:  pip install pymupdf pillow")


if __name__ == "__main__":
    main()
