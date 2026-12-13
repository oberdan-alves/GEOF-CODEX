# -*- coding: utf-8 -*-
"""
Atualizador: escurece mais um nível a paleta do "Tema Claro".
Arquivo atualizado: GeradorCotacao.py (mesma pasta deste script)
Cria backup: GeradorCotacao_backup_AAAAMMDD_HHMMSS.py
"""

import os
import re
import sys
import shutil
import datetime

PASTA = os.path.dirname(os.path.abspath(__file__))
ARQUIVO = os.path.join(PASTA, "GeradorCotacao.py")

REGEX_CLARO = re.compile(r"    TEMA_CLARO: \{\n.*?\n    \},\n", re.DOTALL)

NOVO_CLARO = '''    TEMA_CLARO: {
        "fundo": "#c8cdd5", "card": "#dadee4", "scroll": "#d0d5dc",
        "texto": "#1f2328", "texto_sec": "#4b5563", "destaque": "#2563eb",
        "botao_sec": "#aeb5bf", "botao_sec_hover": "#9aa2ad",
        "texto_botao_sec": "#1f2328",
        "cot_ativa_fg": "#f0dc8a", "cot_inativa_fg": "#eceef1",
        "tree_bg": "#e6e9ed", "tree_head": "#b8bfc8",
    },
'''


def main():
    if not os.path.isfile(ARQUIVO):
        print(f"[ERRO] Arquivo não encontrado: {ARQUIVO}")
        sys.exit(1)

    with open(ARQUIVO, "r", encoding="utf-8", newline="") as f:
        bruto = f.read()
    crlf = "\r\n" in bruto
    texto = bruto.replace("\r\n", "\n")

    if "PALETAS_TEMA" not in texto:
        print("[ERRO] PALETAS_TEMA não localizado. Execute antes o atualizar_tema_interface.py.")
        sys.exit(1)

    ocorrencias = REGEX_CLARO.findall(texto)
    if len(ocorrencias) != 1:
        print(f"[ERRO] Bloco TEMA_CLARO não localizado de forma única "
              f"(ocorrências: {len(ocorrencias)}). Arquivo NÃO modificado.")
        sys.exit(1)

    if ocorrencias[0] == NOVO_CLARO:
        print("[AVISO] A paleta do Tema Claro já está atualizada. Nada foi alterado.")
        return

    texto = REGEX_CLARO.sub(lambda m: NOVO_CLARO, texto, count=1)

    carimbo = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = os.path.join(PASTA, f"GeradorCotacao_backup_{carimbo}.py")
    shutil.copy2(ARQUIVO, backup)
    print(f"[BACKUP] {backup}")

    if crlf:
        texto = texto.replace("\n", "\r\n")
    with open(ARQUIVO, "w", encoding="utf-8", newline="") as f:
        f.write(texto)

    try:
        compile(texto, ARQUIVO, "exec")
    except SyntaxError as erro:
        shutil.copy2(backup, ARQUIVO)
        print(f"[ERRO] Sintaxe inválida ({erro}); original restaurado do backup.")
        sys.exit(1)

    print("[OK] Paleta do Tema Claro atualizada.")
    print(f"[CONCLUÍDO] Arquivo atualizado: {ARQUIVO}")


if __name__ == "__main__":
    main()
