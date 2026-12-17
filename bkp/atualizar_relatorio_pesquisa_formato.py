# -*- coding: utf-8 -*-
"""
Atualizador do arquivo AdjudicacaoOrdem.py
Relatório de Pesquisa de Preços — novo formato por item:
- Cabeçalho "ITEM n — código   descrição" (sem linha Unidade);
- Fontes externas com recuo e valores na linha seguinte;
- Grupos de retirados vazios suprimidos; OBSERVAÇÃO ITEM só quando houver;
- Linhas em branco entre os blocos de cálculo; vencedora sem a frase final;
- PDF/JPG preservam o recuo das linhas.
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py")
MARCA = "ADJUDICACAO_RELATORIO_PESQUISA_FORMATO_V2"

# ---------- Substituições exatas ----------
EXATAS = [
    ("Cabeçalho do item",
     '''        linhas += ["", f"ITEM {item['numero_item']} — {item['codigo']}",
                   f"Descrição: {item['descricao']}", f"Unidade: {item.get('un') or 'não informada'}"]
''',
     '''        linhas += ["", f"ITEM {item['numero_item']} — {item['codigo']}   {item['descricao']}"]
'''),
    ("Conjunto final em duas linhas",
     '''        linhas.append(f"Conjunto final: {qtd_propostas} proposta(s) incluída(s) e "
                      f"{qtd_fontes} valor(es) de pesquisas externas, totalizando {len(valores)} valor(es).")
''',
     '''        linhas += ["Conjunto final: ",
                   f"{qtd_propostas} proposta(s) incluída(s) e "
                   f"{qtd_fontes} valor(es) de pesquisas externas, totalizando {len(valores)} valor(es).", ""]
'''),
    ("Empresa vencedora sem frase final",
     '''            linhas.append(f"Empresa vencedora selecionada: {p['fornecedor']} — {moeda(p['unitario'])}. A referência estatística e o preço da vencedora são informações distintas.")
        else:
            linhas.append("Empresa vencedora não selecionada.")
''',
     '''            linhas += ["", f"Empresa vencedora selecionada: {p['fornecedor']} — {moeda(p['unitario'])}."]
        else:
            linhas += ["", "Empresa vencedora não selecionada."]
        linhas.append("")
'''),
    ("PDF preserva recuo das linhas",
     '''        story.append(Paragraph(escape(linha), titulo if destaque else corpo))
''',
     '''        recuo = len(linha) - len(linha.lstrip(" "))
        estilo = titulo if destaque else corpo
        if recuo and not destaque:
            estilo = ParagraphStyle(f"RelatorioRecuo{recuo}", parent=corpo, leftIndent=recuo * 4)
        story.append(Paragraph(escape(linha.strip()), estilo))
'''),
]

# ---------- Substituições por região (início inclusive, fim exclusive) ----------
REGIOES = [
    ("Fontes externas registradas",
     '''        linhas.append("Fontes externas registradas:")
''',
     '''        linhas.append(PERGUNTA_CESTA)
''',
     '''        # ADJUDICACAO_RELATORIO_PESQUISA_FORMATO_V2
        linhas += ["", "Fontes externas registradas:"]
        titulos_mapa = dados.get("titulos_pesquisa") or TITULOS_PESQUISA_PADRAO
        fontes = fontes_pesquisa_item(item, titulos_mapa[0])

        def numero_br(valor):
            return f"{valor:,.4f}".replace(",", "X").replace(".", ",").replace("X", ".")

        titulo_gdf, valor_gdf = fontes[0]
        linhas += [f"    - {titulo_gdf}: ",
                   "        " + (TEXTO_UNITARIO1_AUSENTE if valor_gdf is None else numero_br(valor_gdf))]
        registros_publicos = precos_publicos_item(item)
        if registros_publicos:
            titulo_publico = registros_publicos[0].get("descricao") or "ART 88, II Preços Públicos"
            valores_publicos = [numero_br(r["unitario"]) for r in registros_publicos
                                if r.get("unitario") is not None]
            linhas += ["", f"    - {titulo_publico}: ",
                       "        " + ("; ".join(valores_publicos) if valores_publicos
                                     else "não informado — não integra o cálculo.")]
        linhas.append("")
'''),
    ("Retirados e OBSERVAÇÃO ITEM",
     '''        historico = item.get("precos_retirados") or []
''',
     '''        if item.get("cancelado"):
            continue
''',
     '''        linhas.append("")
        historico = item.get("precos_retirados") or []
        for grupo, titulo in [("superior", "FORNECEDORES RETIRADOS - 50% ACIMA"),
                              ("inferior", "FORNECEDORES RETIRADOS - 50% ABAIXO"),
                              ("analise", "FORNECEDORES RETIRADOS - ANÁLISE DA PROPOSTA")]:
            registros = [p for p in historico if p.get("grupo") == grupo]
            if not registros:
                continue
            linhas.append(titulo)
            for p in registros:
                motivo = p.get("justificativa") or ("Preço acima de 50% da referência" if grupo == "superior" else
                          "Preço abaixo de 50% da referência" if grupo == "inferior" else "Justificativa não registrada")
                linhas.append(f"- {p['fornecedor']}: {moeda(p['unitario'])}. Justificativa: {motivo}. Não participa da média e da mediana finais.")
        registrados = {p.get("fornecedor_chave") for p in historico}
        sem_historico = [chave for chave in item.get("fornecedores_retirados", []) if chave not in registrados]
        if sem_historico:
            linhas.append("Retiradas antigas sem detalhamento completo: " + ", ".join(sem_historico) + ". Consultar documentação de suporte para valores e motivos.")
        observacao_item = (item.get("observacaoitem") or "").strip()
        if observacao_item:
            linhas.append("OBSERVAÇÃO ITEM: " + observacao_item)
'''),
    ("Cálculos com linhas em branco",
     '''            media, mediana = mean(valores), median(valores)
''',
     '''            if len(valores) < 3:
''',
     '''            media, mediana = mean(valores), median(valores)
            referencia = min(media, mediana)
            linhas += ["Valores em ordem crescente: " + "; ".join(moeda(v) for v in valores) + ".", "",
                       f"Soma: {moeda(sum(valores))}. Média: {moeda(sum(valores))} ÷ {len(valores)} = {moeda(media)}.", ""]
            meio = len(valores) // 2
            linhas.append(f"Mediana: termo central, posição {meio+1}: {moeda(mediana)}." if len(valores) % 2 else
                          f"Mediana: média dos termos nas posições {meio} e {meio+1}: ({moeda(valores[meio-1])} + {moeda(valores[meio])}) ÷ 2 = {moeda(mediana)}.")
            linhas += ["", f"REFERÊNCIA FINAL: menor entre média ({moeda(media)}) e mediana ({moeda(mediana)}) = {moeda(referencia)}.", "",
                       f"Limites finais de revisão: inferior = {moeda(referencia)} × 0,5 = {moeda(referencia*0.5)}; superior = {moeda(referencia)} × 1,5 = {moeda(referencia*1.5)}."]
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
    # Limita as regiões à função montar_texto_relatorio_pesquisa.
    ini_func = texto.find("def montar_texto_relatorio_pesquisa(")
    fim_func = texto.find("\ndef ", ini_func + 1) if ini_func >= 0 else -1
    if ini_func < 0 or fim_func < 0:
        print("ERRO: função montar_texto_relatorio_pesquisa não localizada. Nada foi alterado.")
        sys.exit(1)
    funcao = texto[ini_func:fim_func]

    for nome, inicio, fim, novo in REGIOES:
        if funcao.count(inicio) != 1:
            falhas.append(f"- {nome}: início localizado {funcao.count(inicio)} vez(es) (esperado 1)")
            continue
        a = funcao.index(inicio)
        b = funcao.find(fim, a + len(inicio))
        if b < 0:
            falhas.append(f"- {nome}: fim do bloco não localizado")
            continue
        funcao = funcao[:a] + novo + funcao[b:]
        print(f"  OK - {nome}")
    texto = texto[:ini_func] + funcao + texto[fim_func:]

    for nome, antigo, novo in EXATAS:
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
