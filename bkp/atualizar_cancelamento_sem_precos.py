# -*- coding: utf-8 -*-
"""
Atualizador do arquivo AdjudicacaoOrdem.py  (V1 + V2)
V1: cancela item sem UNITÁRIO 1 e sem preço público válido (Art. 88, II), com fornecedores.
V2: cancela item que teve propostas, mas todas foram retiradas (sem ganhador) —
    não o trata como DESERTO; observações uma por linha.
Funciona sobre o arquivo original ou já atualizado pela V1.
"""
import os
import shutil
import sys
from datetime import datetime

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py")
MARCA_V1 = "ADJUDICACAO_CANCELA_SEM_PRECOS_V1"
MARCA_V2 = "ADJUDICACAO_CANCELA_SEM_PRECOS_V2"

CONFIRMAR = '''        def confirmar_item():
            precos = ler()
            if precos is None:
                return
'''

FUNC_V1 = '''        # ADJUDICACAO_CANCELA_SEM_PRECOS_V1
        def aplicar_cancelamento_sem_precos(item):
            """Cancela pelo mecanismo existente (item['cancelado']) quando não há
            UNITÁRIO 1 nem preço público válido e restam somente fornecedores."""
            sem_unitario = (item.get("pesquisas") or [None])[0] is None
            publicos_validos = [p for p in precos_publicos_item(item)
                                if not p.get("retirado") and p.get("unitario") is not None]
            manual = (item.get("referencia_publica_manual") or {}).get("ativo") is True
            condicao = (sem_unitario and not publicos_validos and not manual
                        and not item.get("status_item") and bool(item.get("propostas")))
            if condicao:
                item["cancelado"] = True
                item["cancelado_sem_precos"] = True
            elif item.get("cancelado_sem_precos"):
                # Desfaz apenas o cancelamento automático desta regra.
                item["cancelado"] = False
                item["cancelado_sem_precos"] = False
            else:
                return
            self._salvar_campos_telas([item], ("cancelado", "cancelado_sem_precos"))
            if condicao:
                messagebox.showinfo(
                    "Item cancelado",
                    TEXTO_CANCELADO_SEM_PRECOS.format(
                        item=formatar_numero_inteiro(item["numero_item"])),
                    parent=janela)

'''

FUNC_V2 = '''        # ADJUDICACAO_CANCELA_SEM_PRECOS_V1
        # ADJUDICACAO_CANCELA_SEM_PRECOS_V2
        def aplicar_cancelamento_sem_precos(item):
            """Cancelamento automático pelo mecanismo existente (item['cancelado']):
            'pesquisa'     -> há fornecedores, mas sem UNITÁRIO 1 e sem Art. 88, II válido;
            'fornecedores' -> houve propostas, mas todas foram retiradas (sem ganhador).
            Item que nunca teve proposta permanece DESERTO; status de dispensa prevalece."""
            tem_unitario = (item.get("pesquisas") or [None])[0] is not None
            publicos_validos = [p for p in precos_publicos_item(item)
                                if not p.get("retirado") and p.get("unitario") is not None]
            manual = (item.get("referencia_publica_manual") or {}).get("ativo") is True
            propostas = item.get("propostas") or []
            originais = item.get("propostas_originais") or []
            motivo = None
            if not item.get("status_item"):
                if propostas and not tem_unitario and not publicos_validos and not manual:
                    motivo = "pesquisa"
                elif originais and not propostas:
                    motivo = "fornecedores"
            if motivo:
                item["cancelado"] = True
                item["cancelado_sem_precos"] = motivo
            elif item.get("cancelado_sem_precos"):
                # Desfaz apenas o cancelamento automático desta regra.
                item["cancelado"] = False
                item["cancelado_sem_precos"] = False
            else:
                return
            self._salvar_campos_telas([item], ("cancelado", "cancelado_sem_precos"))
            if motivo:
                messagebox.showinfo("Item cancelado", texto_cancelamento_automatico(item),
                                    parent=janela)

'''

OBS_V1 = '''        # ADJUDICACAO_CANCELA_SEM_PRECOS_V1
        cancelados_sem_precos = "\\n".join(
            TEXTO_CANCELADO_SEM_PRECOS.format(item=formatar_numero_inteiro(it["numero_item"]))
            for it in mapa_itens if it.get("cancelado") and it.get("cancelado_sem_precos"))
        observacoes_auto = "\\n\\n".join(t for t in (observacoes_auto, cancelados_sem_precos) if t)
'''

OBS_V2 = '''        # ADJUDICACAO_CANCELA_SEM_PRECOS_V1 / V2 — uma observação por linha
        cancelados_auto = [texto_cancelamento_automatico(it) for it in mapa_itens
                           if it.get("cancelado") and it.get("cancelado_sem_precos")]
        observacoes_auto = "\\n".join(
            linha.strip() for bloco in (observacoes_auto, *cancelados_auto)
            for linha in (bloco or "").splitlines() if linha.strip())
'''

GRAVA_V1 = '''                "cancelado_sem_precos": bool(item.get("cancelado") and item.get("cancelado_sem_precos")),
'''
GRAVA_V2 = '''                "cancelado_sem_precos": (item.get("cancelado_sem_precos") or False) if item.get("cancelado") else False,
'''

CONST_V1 = '''# ADJUDICACAO_CANCELA_SEM_PRECOS_V1
TEXTO_CANCELADO_SEM_PRECOS = ("ITEM {item} CANCELADO por não localização de preços válidos em "
                              "pesquisas de preços do Mapa de Preços GDF e Art. 88, II")
'''
CONST_V2 = CONST_V1 + '''# ADJUDICACAO_CANCELA_SEM_PRECOS_V2
TEXTO_CANCELADO_SEM_FORNECEDOR = ("ITEM {item} CANCELADO por não localização de preços válidos na "
                                  "pesquisa de mercado com os fornecedores participantes")


def texto_cancelamento_automatico(item):
    """Mensagem do cancelamento automático conforme o motivo registrado."""
    modelo = (TEXTO_CANCELADO_SEM_FORNECEDOR
              if item.get("cancelado_sem_precos") == "fornecedores"
              else TEXTO_CANCELADO_SEM_PRECOS)
    return modelo.format(item=formatar_numero_inteiro(item["numero_item"]))
'''

ETAPA_V1 = [
    ("V1 - Função da regra", CONFIRMAR, FUNC_V1 + CONFIRMAR),
    ("V1 - Chamada em confirmar_item",
     '''            if not salvar_atual():
                return
            if estado["indice"] == len(ativos)-1:
                resultado.extend(nomes())
''',
     '''            if not salvar_atual():
                return
            aplicar_cancelamento_sem_precos(item)
            if estado["indice"] == len(ativos)-1:
                resultado.extend(nomes())
'''),
    ("V1 - Leitura da marca no Mapa",
     '''                          "precos_publicos", "propostas_na_cesta",
                          "referencia_publica_manual"):
                if campo in decisao:''',
     '''                          "precos_publicos", "propostas_na_cesta",
                          "referencia_publica_manual", "cancelado_sem_precos"):
                if campo in decisao:'''),
    ("V1 - Observação automática",
     '''        observacoes_auto = "\\n\\n".join(t for t in (observacoes_auto, observacoes_status_itens(mapa_itens)) if t)
''',
     '''        observacoes_auto = "\\n\\n".join(t for t in (observacoes_auto, observacoes_status_itens(mapa_itens)) if t)
''' + OBS_V1),
    ("V1 - Gravação da marca",
     '''                "cancelado": bool(item.get("cancelado")),
''',
     '''                "cancelado": bool(item.get("cancelado")),
''' + GRAVA_V1),
    ("V1 - Constante do texto",
     '''def re_sub_nome_arquivo(nome):
''',
     CONST_V1 + '''

def re_sub_nome_arquivo(nome):
'''),
]

ETAPA_V2 = [
    ("V2 - Regra com dois motivos", FUNC_V1, FUNC_V2),
    ("V2 - Observações uma por linha", OBS_V1, OBS_V2),
    ("V2 - Gravação do motivo", GRAVA_V1, GRAVA_V2),
    ("V2 - Textos e função de mensagem", CONST_V1, CONST_V2),
]


def aplicar(texto, etapa, falhas):
    for nome, antigo, novo in etapa:
        qtd = texto.count(antigo)
        if qtd != 1:
            falhas.append(f"- {nome}: trecho localizado {qtd} vez(es) (esperado 1)")
            continue
        texto = texto.replace(antigo, novo, 1)
        print(f"  OK - {nome}")
    return texto


def main():
    print(f"Arquivo a ser atualizado: {ARQUIVO}")
    if not os.path.isfile(ARQUIVO):
        print("ERRO: arquivo não encontrado. Coloque este script na pasta de AdjudicacaoOrdem.py.")
        sys.exit(1)
    with open(ARQUIVO, "rb") as f:
        bruto = f.read()
    crlf = b"\r\n" in bruto
    texto = bruto.decode("utf-8").replace("\r\n", "\n")

    if MARCA_V2 in texto:
        print("Atualização V2 já aplicada. Nada foi alterado.")
        return

    falhas = []
    if MARCA_V1 not in texto:
        texto = aplicar(texto, ETAPA_V1, falhas)
    if not falhas:
        texto = aplicar(texto, ETAPA_V2, falhas)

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
