# -*- coding: utf-8 -*-
"""
Atualizador do arquivo Mapa.py
- Cadastro de Propostas por Fornecedor: descrição limitada a 100 caracteres
  e campo COTAÇÃO antes de "Fornecedor" no cabeçalho.
- MAPA COMPARATIVO PRÉVIO PARA O SIS: data da proposta ao lado do fornecedor.
Faz backup antes de alterar e informa trechos não localizados.
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Mapa.py")

ALTERACOES = [
    (
        "Ranking: incluir data da proposta",
        '''            itens_index[codigo]["propostas"].append({
                "fornecedor": texto_completo,
''',
        '''            itens_index[codigo]["propostas"].append({
                "fornecedor": texto_completo,
                "data_proposta": dados.get("data_proposta") or "",
''',
    ),
    (
        "SIS: guardar data por fornecedor",
        '''    fornecedores_itens = {}
    ordem_fornecedores = []
    for codigo, info in ranking:
        for p in info.get("propostas", []):
            fornecedor = p.get("fornecedor", "")
            if not fornecedor:
                continue
            if fornecedor not in fornecedores_itens:
                fornecedores_itens[fornecedor] = []
                ordem_fornecedores.append(fornecedor)
            fornecedores_itens[fornecedor].append((codigo, p))
''',
        '''    fornecedores_itens = {}
    ordem_fornecedores = []
    datas_fornecedores = {}
    for codigo, info in ranking:
        for p in info.get("propostas", []):
            fornecedor = p.get("fornecedor", "")
            if not fornecedor:
                continue
            if fornecedor not in fornecedores_itens:
                fornecedores_itens[fornecedor] = []
                ordem_fornecedores.append(fornecedor)
            if p.get("data_proposta") and not datas_fornecedores.get(fornecedor):
                datas_fornecedores[fornecedor] = str(p.get("data_proposta"))
            fornecedores_itens[fornecedor].append((codigo, p))
''',
    ),
    (
        "SIS: exibir data ao lado do fornecedor",
        '''        story.append(Paragraph(escape(fornecedor), forn_estilo))
''',
        '''        data_forn = datas_fornecedores.get(fornecedor, "")
        texto_forn = escape(fornecedor)
        if data_forn:
            texto_forn += f" — DATA DA PROPOSTA: {escape(data_forn)}"
        story.append(Paragraph(texto_forn, forn_estilo))
''',
    ),
    (
        "Cadastro: COTAÇÃO antes de Fornecedor",
        '''            text=f"Fornecedor {self.indice_fornecedor_atual + 1} de {total_fornecedores} — "
''',
        '''            text=f"COTAÇÃO {getattr(self, '_codigo_cotacao_atual', '')}/"
                 f"{getattr(self, '_ano_atual_wizard', '')} — "
                 f"Fornecedor {self.indice_fornecedor_atual + 1} de {total_fornecedores} — "
''',
    ),
    (
        "Cadastro: descrição com no máximo 100 caracteres",
        '''            descricao = str(item.get("DESCRICAO") or "")
            un = str(item.get("UN") or "")
''',
        '''            descricao = " ".join(str(item.get("DESCRICAO") or "").split())
            if len(descricao) > 100:
                descricao = descricao[:97].rstrip() + "..."
            un = str(item.get("UN") or "")
''',
    ),
]


def main():
    if not os.path.isfile(ARQUIVO):
        print(f"ERRO: arquivo não encontrado: {ARQUIVO}")
        sys.exit(1)

    print(f"Arquivo a ser atualizado: {ARQUIVO}")
    with open(ARQUIVO, "r", encoding="utf-8", newline="") as f:
        original = f.read()

    usa_crlf = "\r\n" in original
    conteudo = original.replace("\r\n", "\n")

    nao_localizados = []
    aplicados = 0
    for nome, antigo, novo in ALTERACOES:
        if novo in conteudo:
            print(f"[JÁ APLICADO] {nome}")
            continue
        qtd = conteudo.count(antigo)
        if qtd == 0:
            nao_localizados.append(nome)
            print(f"[NÃO LOCALIZADO] {nome}")
            continue
        if qtd > 1:
            print(f"[AVISO] {nome}: {qtd} ocorrências; apenas a primeira foi alterada.")
        conteudo = conteudo.replace(antigo, novo, 1)
        aplicados += 1
        print(f"[OK] {nome}")

    if aplicados == 0:
        print("\nNenhuma alteração foi gravada.")
    else:
        backup = ARQUIVO + datetime.now().strftime(".bak_%Y%m%d_%H%M%S")
        shutil.copy2(ARQUIVO, backup)
        print(f"\nBackup criado: {backup}")
        if usa_crlf:
            conteudo = conteudo.replace("\n", "\r\n")
        with open(ARQUIVO, "w", encoding="utf-8", newline="") as f:
            f.write(conteudo)
        print(f"{aplicados} alteração(ões) gravada(s).")

    if nao_localizados:
        print("\nATENÇÃO: os trechos abaixo não foram localizados:")
        for n in nao_localizados:
            print(f" - {n}")


if __name__ == "__main__":
    main()
