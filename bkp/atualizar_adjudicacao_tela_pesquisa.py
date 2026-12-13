# -*- coding: utf-8 -*-
"""
Atualizador de AdjudicacaoOrdem.py
- Tela "Pesquisa de preços por item": COTAÇÃO, UN e QTD antes do ITEM;
  ITEM sem ".0" e em fonte amarela.
- Subtela "Art. 88, II": destaque do UNITÁRIO acima/abaixo dos limites de 50%;
  descrição padrão "ART 88, II Preços Públicos".
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py")
MARCADOR = "ADJUDICACAO_TELA_PESQUISA_CAB_V1"

ALTERACOES = [
    # 1) Rótulos de COTAÇÃO/UN/QTD e ITEM (amarelo) antes do título
    (
        "Cabeçalho: rótulos COTAÇÃO/UN/QTD e ITEM",
        '''        titulo_item = ctk.CTkLabel(linha_item, text="", font=destaque, wraplength=0, anchor="w", width=1)
        titulo_item.pack(side="left", fill="x", expand=True)
''',
        '''        # ADJUDICACAO_TELA_PESQUISA_CAB_V1 — COTAÇÃO, UN e QTD antes do ITEM (em amarelo)
        info_item = ctk.CTkLabel(linha_item, text="", font=destaque, anchor="w")
        info_item.pack(side="left", padx=(0, 8))
        rotulo_numero_item = ctk.CTkLabel(linha_item, text="", font=destaque, anchor="w",
                                          text_color="#FFD700")
        rotulo_numero_item.pack(side="left", padx=(0, 8))
        titulo_item = ctk.CTkLabel(linha_item, text="", font=destaque, wraplength=0, anchor="w", width=1)
        titulo_item.pack(side="left", fill="x", expand=True)
''',
    ),
    # 2) Preenchimento dos rótulos em mostrar_item
    (
        "mostrar_item: COTAÇÃO/UN/QTD e ITEM sem .0",
        '''            titulo_item.configure(text=f"ITEM {item['numero_item']} — {item['codigo']} — {descricao}")
''',
        '''            quantidade_item = item.get("quantidade")
            base_qtd = item.get("propostas_originais") or item.get("propostas") or []
            if quantidade_item in (None, "") and base_qtd:
                quantidade_item = base_qtd[0].get("quantidade")
            try:
                texto_qtd = (formatar_quantidade_proposta(quantidade_item)
                             if quantidade_item not in (None, "") else "-")
            except Exception:
                texto_qtd = str(quantidade_item)
            info_item.configure(
                text=f"COTAÇÃO {self._codigo_cotacao_atual} — UN {item.get('un') or '-'} — QTD {texto_qtd} —")
            rotulo_numero_item.configure(text=f"ITEM {formatar_numero_inteiro(item['numero_item'])}")
            titulo_item.configure(text=f"— {item['codigo']} — {descricao}")
''',
    ),
    # 2b) Título da subtela sem .0
    (
        "Título da subtela Art. 88, II sem .0",
        '''            filha.title(f"Art. 88, II — Pesquisa de preços — Item {item['numero_item']}")
''',
        '''            filha.title(f"Art. 88, II — Pesquisa de preços — Item {formatar_numero_inteiro(item['numero_item'])}")
''',
    ),
    # 3a) Legenda de cores na subtela
    (
        "Subtela: legenda dos destaques",
        '''            acoes = ctk.CTkFrame(filha, fg_color="transparent")
''',
        '''            legenda = ctk.CTkFrame(filha, fg_color="transparent")
            legenda.pack(anchor="w", padx=16, pady=(0, 4))
            ctk.CTkLabel(legenda, text="■ PREÇO ACIMA DE 50%", text_color=COR_ACIMA_50_PUBLICO,
                         font=("Segoe UI", 14, "bold")).pack(side="left", padx=(0, 16))
            ctk.CTkLabel(legenda, text="■ PREÇO ABAIXO DE 50%", text_color=COR_ABAIXO_50_PUBLICO,
                         font=("Segoe UI", 14, "bold")).pack(side="left")
            acoes = ctk.CTkFrame(filha, fg_color="transparent")
''',
    ),
    # 3b) Função de classificação (mesmos limites de sugerir_motivo)
    (
        "Subtela: função classificar_unitario_publico",
        '''            def incluir(registro=None):
''',
        '''            def classificar_unitario_publico(texto):
                """Retorna 'superior', 'inferior' ou None pelos limites atuais do item."""
                ref = item.get("referencias") or {}
                try:
                    valor = numero_pesquisa(texto)
                except ValueError:
                    return None
                if valor is None:
                    return None
                if ref.get("superior") is not None and valor > ref["superior"]:
                    return "superior"
                if ref.get("inferior") is not None and valor < ref["inferior"]:
                    return "inferior"
                return None

            def incluir(registro=None):
''',
    ),
    # 3c) Destaque no campo UNITÁRIO
    (
        "Subtela: destaque do UNITÁRIO",
        '''                if registro:
                    unitario.insert(0, texto_unitario_edicao(registro["unitario"]))
                linhas.append(widgets)
''',
        '''                if registro:
                    unitario.insert(0, texto_unitario_edicao(registro["unitario"]))
                cor_texto_unit = unitario.cget("text_color")
                cor_borda_unit = unitario.cget("border_color")

                def destacar_unitario(event=None, campo=unitario,
                                      cor_txt=cor_texto_unit, cor_brd=cor_borda_unit):
                    situacao = classificar_unitario_publico(campo.get())
                    if situacao == "superior":
                        campo.configure(text_color=COR_ACIMA_50_PUBLICO, border_color=COR_ACIMA_50_PUBLICO)
                    elif situacao == "inferior":
                        campo.configure(text_color=COR_ABAIXO_50_PUBLICO, border_color=COR_ABAIXO_50_PUBLICO)
                    else:
                        campo.configure(text_color=cor_txt, border_color=cor_brd)

                unitario.bind("<KeyRelease>", destacar_unitario, add="+")
                unitario.bind("<FocusOut>", destacar_unitario, add="+")
                destacar_unitario()
                linhas.append(widgets)
''',
    ),
    # 4a) Descrição padrão ao incluir
    (
        "Descrição padrão ao incluir",
        '''                descricao.insert(0, registro["descricao"] if registro else "PNCP")
''',
        '''                descricao.insert(0, registro["descricao"] if registro else DESCRICAO_PADRAO_PUBLICO)
''',
    ),
    # 4b) Descrição padrão ao salvar
    (
        "Descrição padrão ao salvar",
        '''                    registro = dict(descricao=descricao.get().strip() or "PNCP", unitario=valor)
''',
        '''                    registro = dict(descricao=descricao.get().strip() or DESCRICAO_PADRAO_PUBLICO, unitario=valor)
''',
    ),
    # Constantes globais
    (
        "Constantes globais",
        '''TITULOS_PESQUISA_PADRAO = ("Média¹ Mapa GDF", "Art. 88, II")
''',
        '''TITULOS_PESQUISA_PADRAO = ("Média¹ Mapa GDF", "Art. 88, II")
DESCRICAO_PADRAO_PUBLICO = "ART 88, II Preços Públicos"
COR_ACIMA_50_PUBLICO = "#FF5555"
COR_ABAIXO_50_PUBLICO = "#FFA500"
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
        print("Atualização já aplicada anteriormente. Nada a fazer.")
        return

    crlf = "\r\n" in original
    texto = original.replace("\r\n", "\n")

    faltando = []
    for nome, antigo, novo in ALTERACOES:
        ocorrencias = texto.count(antigo)
        if ocorrencias == 0:
            faltando.append(f"{nome} (trecho não localizado)")
        elif ocorrencias > 1:
            faltando.append(f"{nome} (trecho encontrado {ocorrencias} vezes — ambíguo)")

    if faltando:
        print("ATENÇÃO: nenhuma alteração foi gravada. Problemas encontrados:")
        for item in faltando:
            print(f"  - {item}")
        sys.exit(2)

    for nome, antigo, novo in ALTERACOES:
        texto = texto.replace(antigo, novo, 1)
        print(f"OK: {nome}")

    backup = f"{ARQUIVO}.bak_{datetime.now():%Y%m%d_%H%M%S}"
    shutil.copy2(ARQUIVO, backup)
    print(f"Backup criado: {backup}")

    if crlf:
        texto = texto.replace("\n", "\r\n")
    with open(ARQUIVO, "w", encoding="utf-8", newline="") as f:
        f.write(texto)

    try:
        compile(texto, ARQUIVO, "exec")
        print("Sintaxe validada. Atualização concluída.")
    except SyntaxError as e:
        shutil.copy2(backup, ARQUIVO)
        print(f"ERRO de sintaxe ({e}). Arquivo original restaurado do backup.")
        sys.exit(3)


if __name__ == "__main__":
    main()
