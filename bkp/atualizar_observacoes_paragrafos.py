# -*- coding: utf-8 -*-
"""
Atualizador do arquivo AdjudicacaoOrdem.py
Correção: no PDF do Mapa Comparativo, cada linha das Observações vira um
parágrafo próprio (antes só separava por linha em branco e embolava o texto).
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py")
MARCA = "ADJUDICACAO_OBS_PARAGRAFOS_V1"

ANTIGO = '''    if observacoes:
        for paragrafo in observacoes.split("\\n\\n"):
            paragrafo = paragrafo.strip()
            if paragrafo:
                story.append(Paragraph(paragrafo, estilo_corpo))
                story.append(Spacer(1, 4))
        story.append(Spacer(1, 2))
'''

NOVO = '''    if observacoes:
        # ADJUDICACAO_OBS_PARAGRAFOS_V1 — uma mensagem por parágrafo (cada linha)
        for paragrafo in observacoes.splitlines():
            paragrafo = paragrafo.strip()
            if paragrafo:
                story.append(Paragraph(paragrafo, estilo_corpo))
                story.append(Spacer(1, 4))
        story.append(Spacer(1, 2))
'''


def main():
    print(f"Arquivo a ser atualizado: {ARQUIVO}")
    if not os.path.isfile(ARQUIVO):
        print("ERRO: arquivo não encontrado. Coloque este script na pasta de AdjudicacaoOrdem.py.")
        sys.exit(1)
    with open(ARQUIVO, "rb") as f:
        bruto = f.read()
    crlf = b"\r\n" in bruto
    texto = bruto.decode("utf-8").replace("\r\n", "\n")

    if MARCA in texto:
        print("Atualização já aplicada. Nada foi alterado.")
        return

    qtd = texto.count(ANTIGO)
    if qtd != 1:
        print(f"ATENÇÃO: trecho das Observações do PDF localizado {qtd} vez(es) (esperado 1). "
              "Arquivo original preservado.")
        sys.exit(1)
    texto = texto.replace(ANTIGO, NOVO, 1)

    backup = f"{ARQUIVO}.bak_{datetime.now():%Y%m%d_%H%M%S}"
    shutil.copy2(ARQUIVO, backup)
    if crlf:
        texto = texto.replace("\n", "\r\n")
    with open(ARQUIVO, "wb") as f:
        f.write(texto.encode("utf-8"))
    print(f"Backup criado: {backup}")
    print("  OK - Observações do PDF: um parágrafo por linha")
    print("Atualização concluída.")


if __name__ == "__main__":
    main()
