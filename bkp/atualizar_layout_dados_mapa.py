# -*- coding: utf-8 -*-
"""
Atualizador do arquivo AdjudicacaoOrdem.py
Tela "Dados do Mapa Comparativo" (_perguntar_dados_finalizacao):
- Publicação no Diário Oficial: título e texto editável na mesma linha;
- Objeto da cotação: campo com uma única linha;
- Observações: ocupa o espaço restante da tela, com rolagem própria;
- Tela sem rolagem geral (evita conflito da roda do mouse); botão fixo no rodapé.
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py")
MARCA = "ADJUDICACAO_LAYOUT_DADOS_MAPA_V1"

ALTERACOES = [
    ("Container sem rolagem e rodapé fixo",
     '''        conteudo = ctk.CTkScrollableFrame(janela)
        conteudo.pack(fill="both", expand=True, padx=16, pady=10)
''',
     '''        # ADJUDICACAO_LAYOUT_DADOS_MAPA_V1 — tela fixa; cada campo rola sozinho.
        rodape_dados = ctk.CTkFrame(janela, fg_color="transparent")
        rodape_dados.pack(side="bottom", fill="x")
        conteudo = ctk.CTkFrame(janela)
        conteudo.pack(fill="both", expand=True, padx=16, pady=10)
'''),
    ("Publicação: título e texto na mesma linha",
     '''        ctk.CTkLabel(conteudo, text="Publicação no Diário Oficial — texto do rodapé (editável):",
                     font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=16, pady=(12, 4))
        entry_publicacao = ctk.CTkTextbox(conteudo, height=80, font=("Segoe UI", 18))
        entry_publicacao.pack(fill="x", padx=16)
''',
     '''        linha_publicacao = ctk.CTkFrame(conteudo, fg_color="transparent")
        linha_publicacao.pack(fill="x", padx=16, pady=(12, 4))
        ctk.CTkLabel(linha_publicacao, text="Publicação no Diário Oficial — texto do rodapé (editável):",
                     font=("Segoe UI", 20, "bold")).pack(side="left", padx=(0, 10))
        entry_publicacao = ctk.CTkTextbox(linha_publicacao, height=40, font=("Segoe UI", 18), wrap="none")
        entry_publicacao.pack(side="left", fill="x", expand=True)
'''),
    ("Objeto: campo de uma linha",
     '''        entry_objeto = ctk.CTkTextbox(conteudo, height=100, font=("Segoe UI", 18))
        entry_objeto.pack(fill="x", padx=16)
''',
     '''        entry_objeto = ctk.CTkTextbox(conteudo, height=40, font=("Segoe UI", 18), wrap="none")
        entry_objeto.pack(fill="x", padx=16)
'''),
    ("Observações: espaço restante da tela",
     '''        entry_obs = ctk.CTkTextbox(conteudo, height=180, font=("Segoe UI", 18))
        entry_obs.pack(fill="x", padx=16)
''',
     '''        entry_obs = ctk.CTkTextbox(conteudo, height=180, font=("Segoe UI", 18))
        entry_obs.pack(fill="both", expand=True, padx=16, pady=(0, 12))
'''),
    ("Botão no rodapé fixo",
     '''        ctk.CTkButton(janela, text="Gerar Mapa Comparativo", font=("Segoe UI", 20, "bold"), height=46,
                      fg_color=COR_DESTAQUE, command=confirmar).pack(pady=18)
''',
     '''        ctk.CTkButton(rodape_dados, text="Gerar Mapa Comparativo", font=("Segoe UI", 20, "bold"), height=46,
                      fg_color=COR_DESTAQUE, command=confirmar).pack(pady=(4, 14))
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
