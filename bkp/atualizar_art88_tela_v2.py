# -*- coding: utf-8 -*-
"""
Atualizador de AdjudicacaoOrdem.py — Subtela "Art. 88, II" (V2)
- Janela maior e centralizada.
- Linhas mais compactas (mais registros visíveis).
- Enter no UNITÁRIO: valida, formata e avança para o próximo UNITÁRIO
  (ou inclui novo Preço Público na última linha).
Pré-requisito: atualização ADJUDICACAO_TELA_PESQUISA_CAB_V1 já aplicada.
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py")
MARCADOR = "ADJUDICACAO_ART88_TELA_V2"
PRE_REQUISITO = "ADJUDICACAO_TELA_PESQUISA_CAB_V1"

ALTERACOES = [
    (
        "Janela maior e centralizada",
        '''            filha.geometry("1280x640")
            filha.minsize(1050, 480)
            filha.transient(janela)
            centralizar_janela(filha)
''',
        '''            # ADJUDICACAO_ART88_TELA_V2 — janela ampla e centralizada
            filha.update_idletasks()
            try:
                escala = filha._get_window_scaling()
            except Exception:
                escala = 1.0
            larg_tela = int(filha.winfo_screenwidth() / escala)
            alt_tela = int(filha.winfo_screenheight() / escala)
            larg_j = min(larg_tela, max(1050, int(larg_tela * 0.92)))
            alt_j = min(alt_tela - 60, max(560, int(alt_tela * 0.85)))
            pos_x = max(0, (larg_tela - larg_j) // 2)
            pos_y = max(0, (alt_tela - alt_j) // 2 - 20)
            geometria_art88 = f"{larg_j}x{alt_j}+{pos_x}+{pos_y}"
            filha.geometry(geometria_art88)
            filha.minsize(1050, 480)
            filha.transient(janela)
            filha.after(150, lambda: filha.winfo_exists() and filha.geometry(geometria_art88))
''',
    ),
    (
        "Distribuição das colunas",
        '''            grade.grid_columnconfigure(1, weight=1)
''',
        '''            grade.grid_columnconfigure(1, weight=3)
            grade.grid_columnconfigure(4, weight=1)
''',
    ),
    (
        "Linhas compactas",
        '''                        widget.grid(row=i, column=coluna, padx=8, pady=6,
                                    sticky="w" if coluna in (3, 4) else "ew")
''',
        '''                        widget.grid(row=i, column=coluna, padx=6, pady=3,
                                    sticky="w" if coluna in (3, 4) else "ew")
''',
    ),
    (
        "Campos DESCRIÇÃO/UNITÁRIO",
        '''                descricao = ctk.CTkEntry(grade, font=("Segoe UI", 16), height=36)
                unitario = ctk.CTkEntry(grade, font=("Segoe UI", 16), width=130, height=36)
''',
        '''                descricao = ctk.CTkEntry(grade, font=("Segoe UI", 16), height=32)
                unitario = ctk.CTkEntry(grade, font=("Segoe UI", 16), width=160, height=32)
''',
    ),
    (
        "Enter no UNITÁRIO",
        '''                destacar_unitario()
                linhas.append(widgets)
''',
        '''                destacar_unitario()

                def rolar_para(widget_alvo):
                    try:
                        filha.update_idletasks()
                        canvas = grade._parent_canvas
                        altura_total = max(1, grade.winfo_height())
                        canvas.yview_moveto(max(0.0, (widget_alvo.winfo_y() - 40) / altura_total))
                    except Exception:
                        pass

                def avancar_enter(event=None, campo=unitario, atual=widgets):
                    try:
                        valor_digitado = numero_pesquisa(campo.get())
                    except ValueError:
                        valor_digitado = None
                    if valor_digitado is None:
                        messagebox.showwarning(
                            "Preço inválido",
                            "Informe um valor unitário positivo, como 1.234,56.",
                            parent=filha)
                        campo.focus_set()
                        return "break"
                    campo.delete(0, "end")
                    campo.insert(0, texto_unitario_edicao(valor_digitado))
                    destacar_unitario()
                    posicao = linhas.index(atual) if atual in linhas else len(linhas) - 1
                    if posicao + 1 < len(linhas):
                        proximo = linhas[posicao + 1][2]
                        proximo.focus_set()
                        proximo.select_range(0, "end")
                        filha.after(30, lambda: rolar_para(proximo))
                    else:
                        incluir()
                        filha.after(30, lambda: rolar_para(linhas[-1][2]))
                    return "break"

                unitario.bind("<Return>", avancar_enter)
                unitario.bind("<KP_Enter>", avancar_enter)
                linhas.append(widgets)
''',
    ),
    (
        "Foco inicial no primeiro UNITÁRIO",
        '''            for registro in precos_publicos_item(item):
                incluir(registro)
''',
        '''            for registro in precos_publicos_item(item):
                incluir(registro)
            if not linhas:
                incluir()
            else:
                filha.after(200, lambda: linhas and linhas[0][2].winfo_exists()
                            and (linhas[0][2].focus_set(), linhas[0][2].select_range(0, "end")))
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
        print("Atualização V2 já aplicada. Nada a fazer.")
        return
    if PRE_REQUISITO not in original:
        print("ERRO: aplique antes o atualizador anterior (atualizar_adjudicacao_tela_pesquisa.py).")
        sys.exit(1)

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

    backup = f"{ARQUIVO}.bak_{datetime.now():%Y%m%d_%H%M%S}"
    shutil.copy2(ARQUIVO, backup)
    print(f"Backup criado: {backup}")

    saida = texto.replace("\n", "\r\n") if crlf else texto
    with open(ARQUIVO, "w", encoding="utf-8", newline="") as f:
        f.write(saida)

    try:
        compile(texto, ARQUIVO, "exec")
        print("Sintaxe validada. Atualização concluída.")
    except SyntaxError as e:
        shutil.copy2(backup, ARQUIVO)
        print(f"ERRO de sintaxe ({e}). Original restaurado do backup.")
        sys.exit(3)


if __name__ == "__main__":
    main()
