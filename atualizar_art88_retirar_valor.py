# -*- coding: utf-8 -*-
"""
Atualizador do arquivo AdjudicacaoOrdem.py
Alterações:
  1/2. Subtela "Art. 88, II": opção RETIRAR VALOR com motivo
       (PREÇOS ACIMA DE 50% / PREÇOS ABAIXO DE 50%), sugerido automaticamente.
  3/4. Subtela maior e fontes maiores.
  5.   Botões EXCLUIR com fundo vermelho.
  6.   Salva internamente a mediana e o CONJUNTO DE VALORES CAPTADOS (ordem crescente).
Uso: coloque este script na mesma pasta de AdjudicacaoOrdem.py e execute.
     Opcional: python atualizar_art88_retirar_valor.py "C:\\caminho\\AdjudicacaoOrdem.py"
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = (sys.argv[1] if len(sys.argv) > 1 else
           os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py"))
MARCA = "# ADJUDICACAO_ART88II_RETIRAR_VALOR_V1"
falhas = []


def substituir(txt, antigo, novo, nome, ultima=False):
    qtd = txt.count(antigo)
    if qtd == 0:
        falhas.append(nome)
        return txt
    if qtd > 1 and not ultima:
        falhas.append(f"{nome} (encontrado {qtd} vezes — não alterado)")
        return txt
    if ultima:
        i = txt.rfind(antigo)
        return txt[:i] + novo + txt[i + len(antigo):]
    return txt.replace(antigo, novo)


def substituir_bloco(txt, inicio, fim, novo, nome):
    a = txt.find(inicio)
    b = txt.find(fim, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        falhas.append(nome)
        return txt
    return txt[:a] + novo + txt[b + len(fim):]


# ----------------------------------------------------------------------
# 1) Cálculo da cesta ignora preços públicos retirados + conjunto captado
# ----------------------------------------------------------------------
R1_ANTIGO = '''def valores_cesta(item):
    return ([p["unitario"] for p in propostas_para_calculo(item)]
            + [valor for _, valor in fontes_pesquisa_item(item) if valor is not None])
'''
R1_NOVO = '''def valores_cesta(item):
    # ADJUDICACAO_ART88II_RETIRAR_VALOR_V1 — preço público retirado não entra no cálculo.
    gdf = valores_pesquisa(item)[0]
    return ([p["unitario"] for p in propostas_para_calculo(item)]
            + ([gdf] if gdf is not None else [])
            + [r["unitario"] for r in precos_publicos_item(item)
               if r.get("unitario") is not None and not r.get("retirado")])


MOTIVOS_RETIRADA_PUBLICO = {"superior": "PREÇOS ACIMA DE 50%", "inferior": "PREÇOS ABAIXO DE 50%"}


def conjunto_valores_captados(item):
    """Registra todos os valores captados, em ordem crescente, para relatórios futuros."""
    na_cesta = propostas_na_cesta(item)
    registros = [dict(origem="FORNECEDOR", descricao=p["fornecedor"],
                      unitario=p["unitario"], participa=na_cesta)
                 for p in item.get("propostas", [])]
    gdf = valores_pesquisa(item)[0]
    if gdf is not None:
        titulos = item.get("titulos_pesquisa") or []
        registros.append(dict(
            origem="PREÇO PÚBLICO 1 — MAPA DE PREÇOS GDF (ART. 88, I)",
            descricao=(titulos[0] if titulos else None) or TITULOS_PESQUISA_PADRAO[0],
            unitario=gdf, participa=True))
    for i, r in enumerate(precos_publicos_item(item), 1):
        if r.get("unitario") is None:
            continue
        registro = dict(origem="PREÇO PÚBLICO 2 — ART. 88, II",
                        descricao=f"Preço Público {i} — {r.get('descricao') or 'PNCP'}",
                        unitario=r["unitario"], participa=not r.get("retirado"))
        if r.get("retirado"):
            registro["motivo_retirada"] = MOTIVOS_RETIRADA_PUBLICO.get(
                r.get("motivo_retirada"), r.get("motivo_retirada") or "")
        registros.append(registro)
    registros.sort(key=lambda r: r["unitario"])
    valores = valores_cesta(item)
    return dict(mediana=median(valores) if valores else None,
                valores_ordenados=[r["unitario"] for r in registros],
                registros=registros)
'''

# ----------------------------------------------------------------------
# 2) recalcular_referencias grava o conjunto e a mediana
# ----------------------------------------------------------------------
R2_ANTIGO = '''                               inferior=referencia * 0.5 if valores else None)
'''
R2_NOVO = '''                               inferior=referencia * 0.5 if valores else None)
    item["conjunto_valores_captados"] = conjunto_valores_captados(item)
'''

# ----------------------------------------------------------------------
# 3) Subtela Art. 88, II — dimensões e subtítulo
# ----------------------------------------------------------------------
R3_ANTIGO = '''            filha.geometry("780x480")
            filha.minsize(650, 360)'''
R3_NOVO = '''            filha.geometry("1280x640")
            filha.minsize(1050, 480)'''

R4_ANTIGO = '''"Informe a descrição da fonte e o valor unitário de cada registro.",
                font=("Segoe UI", 14)'''
R4_NOVO = '''"Informe a descrição da fonte e o valor unitário de cada registro. "
                     "Marque RETIRAR VALOR e confirme o motivo para excluir o valor do cálculo.",
                font=("Segoe UI", 16)'''

# ----------------------------------------------------------------------
# 4) Subtela — grade, RETIRAR VALOR, motivo, EXCLUIR vermelho e gravação
# ----------------------------------------------------------------------
R5_INICIO = '''            for coluna, titulo in enumerate(("IDENTIFICAÇÃO", "DESCRIÇÃO", "UNITÁRIO")):'''
R5_FIM = '''                    registros.append(dict(descricao=descricao.get().strip() or "PNCP",
                                          unitario=valor))'''
R5_NOVO = '''            for coluna, titulo in enumerate(("IDENTIFICAÇÃO", "DESCRIÇÃO", "UNITÁRIO",
                                             "RETIRAR", "MOTIVO DA RETIRADA", "")):
                ctk.CTkLabel(grade, text=titulo, font=("Segoe UI", 15, "bold")).grid(
                    row=0, column=coluna, padx=8, pady=8, sticky="w"
                )
            linhas = []
            motivos_retirada = MOTIVOS_RETIRADA_PUBLICO
            chaves_motivo = {texto: chave for chave, texto in motivos_retirada.items()}

            def fechar_subtela():
                filha.destroy()
                janela.grab_set()

            def alinhar():
                for i, widgets in enumerate(linhas, 1):
                    widgets[0].configure(text=f"Preço Público {i}")
                    for coluna, widget in enumerate(widgets):
                        widget.grid(row=i, column=coluna, padx=8, pady=6,
                                    sticky="w" if coluna in (3, 4) else "ew")

            def excluir(widgets):
                linhas.remove(widgets)
                for widget in widgets:
                    widget.destroy()
                alinhar()

            def sugerir_motivo(texto):
                """Sugere o motivo pelos limites atuais da referência do item."""
                ref = item.get("referencias") or {}
                try:
                    valor = numero_pesquisa(texto)
                except ValueError:
                    valor = None
                if valor is not None:
                    if ref.get("inferior") is not None and valor < ref["inferior"]:
                        return "inferior"
                    if ref.get("superior") is not None and valor > ref["superior"]:
                        return "superior"
                    if ref.get("minimo") is not None and valor < ref["minimo"]:
                        return "inferior"
                return "superior"

            def incluir(registro=None):
                rotulo = ctk.CTkLabel(grade, font=("Segoe UI", 16), anchor="w")
                descricao = ctk.CTkEntry(grade, font=("Segoe UI", 16), height=36)
                unitario = ctk.CTkEntry(grade, font=("Segoe UI", 16), width=130, height=36)
                var_retirar = tk.BooleanVar(master=filha, value=bool(registro and registro.get("retirado")))
                var_motivo = tk.StringVar(
                    master=filha,
                    value=motivos_retirada.get((registro or {}).get("motivo_retirada"), ""))
                motivo = ctk.CTkSegmentedButton(
                    grade, values=list(motivos_retirada.values()), variable=var_motivo,
                    font=("Segoe UI", 14, "bold"), height=34,
                    selected_color="#B22222", selected_hover_color="#8B1A1A",
                )

                def destacar():
                    if var_retirar.get():
                        motivo.configure(state="normal")
                        if not var_motivo.get():
                            var_motivo.set(motivos_retirada[sugerir_motivo(unitario.get())])
                    else:
                        var_motivo.set("")
                        motivo.configure(state="disabled")

                check = ctk.CTkCheckBox(grade, text="RETIRAR VALOR", variable=var_retirar,
                                        font=("Segoe UI", 15), command=destacar)
                botao = ctk.CTkButton(grade, text="EXCLUIR", width=95, height=36,
                                      font=("Segoe UI", 15, "bold"),
                                      fg_color="#B22222", hover_color="#8B1A1A",
                                      command=lambda: excluir(widgets))
                check.var_retirar = var_retirar
                motivo.var_motivo = var_motivo
                widgets = (rotulo, descricao, unitario, check, motivo, botao)
                descricao.insert(0, registro["descricao"] if registro else "PNCP")
                if registro:
                    unitario.insert(0, texto_unitario_edicao(registro["unitario"]))
                linhas.append(widgets)
                alinhar()
                destacar()
                if registro is None:
                    unitario.focus_set()

            def gravar_subtela():
                registros = []
                for i, (_, descricao, unitario, check, motivo, _) in enumerate(linhas, 1):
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
                    registro = dict(descricao=descricao.get().strip() or "PNCP", unitario=valor)
                    if check.var_retirar.get():
                        chave_motivo = (chaves_motivo.get(motivo.var_motivo.get())
                                        or sugerir_motivo(unitario.get()))
                        registro.update(
                            retirado=True, motivo_retirada=chave_motivo,
                            justificativa=("Preço acima de 50% da referência" if chave_motivo == "superior"
                                           else "Preço abaixo de 50% da referência"))
                    registros.append(registro)'''

# Botões da subtela com fonte maior
R6 = [
    ('ctk.CTkButton(acoes, text="INCLUIR PREÇO", command=incluir)',
     'ctk.CTkButton(acoes, text="INCLUIR PREÇO", font=("Segoe UI", 15, "bold"), height=40, command=incluir)'),
    ('ctk.CTkButton(acoes, text="SALVAR PREÇOS", command=gravar_subtela)',
     'ctk.CTkButton(acoes, text="SALVAR PREÇOS", font=("Segoe UI", 15, "bold"), height=40, command=gravar_subtela)'),
    ('ctk.CTkButton(acoes, text="CANCELAR", command=fechar_subtela)',
     'ctk.CTkButton(acoes, text="CANCELAR", font=("Segoe UI", 15, "bold"), height=40, command=fechar_subtela)'),
]

# ----------------------------------------------------------------------
# 5) Excel: preço público retirado marcado como "Não" participa da cesta
# ----------------------------------------------------------------------
R7_ANTIGO = '''registro["unitario"], "Preço público", True)'''
R7_NOVO = '''registro["unitario"], "Preço público", not registro.get("retirado"))'''

# ----------------------------------------------------------------------
# 6) Persistência do conjunto captado
# ----------------------------------------------------------------------
R9_ANTIGO = '''                "referencia_publica_manual": item.get("referencia_publica_manual") or {},
'''
R9_NOVO = '''                "referencia_publica_manual": item.get("referencia_publica_manual") or {},
                "conjunto_valores_captados": conjunto_valores_captados(item),
'''


def main():
    if not os.path.isfile(ARQUIVO):
        print(f"ERRO: arquivo não encontrado: {ARQUIVO}")
        return
    with open(ARQUIVO, encoding="utf-8", newline="") as f:
        original = f.read()
    if MARCA in original:
        print("O arquivo já possui esta atualização. Nada foi alterado.")
        return
    crlf = "\r\n" in original
    txt = original.replace("\r\n", "\n")

    txt = substituir(txt, R1_ANTIGO, R1_NOVO, "valores_cesta")
    txt = substituir(txt, R2_ANTIGO, R2_NOVO, "recalcular_referencias")
    txt = substituir(txt, R3_ANTIGO, R3_NOVO, "dimensões da subtela")
    txt = substituir(txt, R4_ANTIGO, R4_NOVO, "subtítulo da subtela")
    txt = substituir_bloco(txt, R5_INICIO, R5_FIM, R5_NOVO, "grade/incluir/gravar da subtela")
    for antigo, novo in R6:
        txt = substituir(txt, antigo, novo, f"botão: {antigo[:40]}")
    txt = substituir(txt, R7_ANTIGO, R7_NOVO, "Excel — participação do preço público")

    # campos_pesquisa: acrescenta o novo campo salvo
    a = txt.find("campos_pesquisa = (")
    alvo = '"referencia_publica_manual")'
    b = txt.find(alvo, a) if a >= 0 else -1
    if a < 0 or b < 0:
        falhas.append("campos_pesquisa")
    else:
        txt = txt[:b] + '"referencia_publica_manual", "conjunto_valores_captados")' + txt[b + len(alvo):]

    txt = substituir(txt, R9_ANTIGO, R9_NOVO, "_salvar_decisoes_mapa", ultima=True)

    if falhas:
        print("ATENÇÃO — alterações NÃO localizadas (arquivo original preservado, nada gravado):")
        for nome in falhas:
            print(f"  - {nome}")
        return

    backup = ARQUIVO + f".bak_{datetime.now():%Y%m%d_%H%M%S}"
    shutil.copy2(ARQUIVO, backup)
    if crlf:
        txt = txt.replace("\n", "\r\n")
    with open(ARQUIVO, "w", encoding="utf-8", newline="") as f:
        f.write(txt)
    try:
        compile(txt, ARQUIVO, "exec")
        print("Sintaxe verificada: OK.")
    except SyntaxError as erro:
        shutil.copy2(backup, ARQUIVO)
        print(f"ERRO de sintaxe ({erro}). Original restaurado a partir do backup.")
        return
    print(f"Arquivo atualizado: {ARQUIVO}")
    print(f"Backup criado:      {backup}")


if __name__ == "__main__":
    main()
