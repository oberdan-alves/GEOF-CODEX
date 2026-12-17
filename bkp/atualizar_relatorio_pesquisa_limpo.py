# -*- coding: utf-8 -*-
"""
Atualizador do arquivo AdjudicacaoOrdem.py
Relatório de Pesquisa de Preços (montar_texto_relatorio_pesquisa):
- Suprime os grupos "FORNECEDORES RETIRADOS - ..." sem registros;
- Reorganiza "Fontes externas registradas" (título em uma linha, valores na linha seguinte;
  preços públicos agrupados e separados por "; ").
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py")
MARCA = "ADJUDICACAO_RELATORIO_PESQUISA_LIMPO_V1"

ALTERACOES = [
    ("Fontes externas registradas - novo formato",
     '''        fontes = fontes_pesquisa_item(item, titulos_mapa[0])
        for pos_fonte, (titulo, valor) in enumerate(fontes):
            if pos_fonte == 0 and valor is None:
                linhas.append(f"- {titulo}: {TEXTO_UNITARIO1_AUSENTE}")
                continue
            linhas.append(f"- {titulo}: {moeda(valor)}" + (" — não integra o cálculo." if valor is None else "."))
''',
     '''        fontes = fontes_pesquisa_item(item, titulos_mapa[0])
        # ADJUDICACAO_RELATORIO_PESQUISA_LIMPO_V1 — título em uma linha, valores na seguinte.
        def numero_br(valor):
            return f"{valor:,.4f}".replace(",", "X").replace(".", ",").replace("X", ".")
        if fontes:
            titulo_gdf, valor_gdf = fontes[0]
            linhas.append(f"- {titulo_gdf}: ")
            linhas.append(TEXTO_UNITARIO1_AUSENTE if valor_gdf is None else f"{numero_br(valor_gdf)}")
        publicos = fontes[1:]
        if publicos:
            linhas.append(f"- {publicos[0][0]}: ")
            valores_publicos = [numero_br(v) for _, v in publicos if v is not None]
            linhas.append("; ".join(valores_publicos) if valores_publicos
                          else "não informado — não integra o cálculo.")
'''),
    ("Suprimir grupos de retirados sem registros",
     '''            linhas.append(titulo)
            registros = [p for p in historico if p.get("grupo") == grupo]
            for p in registros:
''',
     '''            registros = [p for p in historico if p.get("grupo") == grupo]
            if not registros:
                continue
            linhas.append(titulo)
            for p in registros:
'''),
    ("Remover 'Nenhum registro neste grupo.'",
     '''                linhas.append(f"- {p['fornecedor']}: {moeda(p['unitario'])}. Justificativa: {motivo}. Não participa da média e da mediana finais.")
            if not registros:
                linhas.append("Nenhum registro neste grupo.")
''',
     '''                linhas.append(f"- {p['fornecedor']}: {moeda(p['unitario'])}. Justificativa: {motivo}. Não participa da média e da mediana finais.")
'''),
]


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

    falhas = []
    for nome, antigo, novo in ALTERACOES:
        qtd = texto.count(antigo)
        if qtd != 1:
            falhas.append(f"- {nome}: trecho localizado {qtd} vez(es) (esperado 1)")
            continue
        texto = texto.replace(antigo, novo, 1)
        print(f"  OK - {nome}")

    if falhas:
        print("ATENÇÃO: alterações esperadas não localizadas. Arquivo original preservado:")
        print("\n".join(falhas))
        sys.exit(1)

    backup = f"{ARQUIVO}.bak_{datetime.now():%Y%m%d_%H%M%S}"
    shutil.copy2(ARQUIVO, backup)
    if crlf:
        texto = texto.replace("\n", "\r\n")
    with open(ARQUIVO, "wb") as f:
        f.write(texto.encode("utf-8"))
    print(f"Backup criado: {backup}")
    print("Atualização concluída.")


if __name__ == "__main__":
    main()
