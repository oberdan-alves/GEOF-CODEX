# -*- coding: utf-8 -*-
"""Integra a referência pública manual à tela e aos relatórios da adjudicação."""

import argparse
from datetime import datetime
import io
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import tokenize


ARQUIVO_ALVO = "AdjudicacaoOrdem.py"
MARCADOR = "# ADJUDICACAO_REFERENCIA_PUBLICA_MANUAL_V1"
MARCADOR_RELATORIOS = "# ADJUDICACAO_REFERENCIA_PUBLICA_RELATORIOS_V2"


class ErroAtualizacao(Exception):
    pass


def trocar(fonte, descricao, antigo, novo):
    """Exige um único trecho, aceitando LF e CRLF sem reformatar o arquivo."""
    padrao = r"\r?\n".join(re.escape(linha) for linha in antigo.split("\n"))
    achados = list(re.finditer(padrao, fonte))
    if len(achados) != 1:
        raise ErroAtualizacao(
            f"{descricao}: esperado 1 trecho exato; encontrados {len(achados)}."
        )
    trecho = achados[0]
    quebra = "\r\n" if "\r\n" in trecho.group() else "\n"
    return fonte[:trecho.start()] + novo.replace("\n", quebra) + fonte[trecho.end():]


ESTADO_TELA = '''        aplicado = [None]

        # ADJUDICACAO_REFERENCIA_PUBLICA_MANUAL_V1
        rotulos_ref_publica = (
            ("media", "Média"), ("mediana", "Mediana"), ("minimo", "Referência")
        )
        modo_ref_publica = tk.BooleanVar(master=janela, value=False)
        campos_ref_publica = {
            chave: tk.StringVar(master=janela) for chave, _ in rotulos_ref_publica
        }
        resumo_aviso_ref = None

        def atuais():'''


FUNCOES_TELA = '''        def ler_referencia_publica():
            """Valida os três valores antes de salvar a referência pública do item."""
            valores = {}
            for chave, rotulo in rotulos_ref_publica:
                try:
                    valor = numero_pesquisa(campos_ref_publica[chave].get())
                except ValueError:
                    valor = None
                if valor is None:
                    return None, rotulo
                valores[chave] = valor
            return valores, None

        def carregar_referencia_publica(item):
            salvo = item.get("referencia_publica_manual") or {}
            valores = salvo.get("valores") or {}
            modo_ref_publica.set(salvo.get("ativo") is True)
            for chave, campo in campos_ref_publica.items():
                campo.set(texto_unitario_edicao(valores.get(chave)))

        def exibir_referencia_publica(painel):
            # Só redesenha o resumo. Não recria a classificação nem as retiradas.
            for widget in painel.winfo_children():
                widget.destroy()
            ref = atuais()["referencias"]
            manual = modo_ref_publica.get()

            def mostrar_valor(parent, chave, rotulo, eh_referencia=False):
                fonte_valor = ("Segoe UI", 20, "bold") if eh_referencia else destaque
                opcoes_texto = {"text_color": "#FFFFFF"} if eh_referencia else {}
                if not manual:
                    valor = formatar_pesquisa(ref.get(chave)) or "—"
                    ctk.CTkLabel(
                        parent, text=f"{rotulo}: {valor}", font=fonte_valor,
                        **opcoes_texto,
                    ).pack(side="left", padx=8, pady=4)
                    return
                ctk.CTkLabel(
                    parent, text=f"{rotulo}:", font=fonte_valor, **opcoes_texto
                ).pack(side="left", padx=(8, 4), pady=4)
                ctk.CTkEntry(
                    parent, textvariable=campos_ref_publica[chave],
                    font=fonte, width=112, height=32, justify="right",
                ).pack(side="left", padx=(0, 8), pady=4)

            for chave, rotulo in rotulos_ref_publica[:2]:
                mostrar_valor(painel, chave, rotulo)
            cartao = ctk.CTkFrame(
                painel, fg_color="#174D3B", border_width=2, border_color="#65E6AC"
            )
            cartao.pack(side="left", padx=(8, 12))
            mostrar_valor(cartao, "minimo", "REFERÊNCIA", eh_referencia=True)
            ctk.CTkCheckBox(
                painel, text="PREÇO REFERENCIA PÚBLICO",
                font=("Segoe UI", 14, "bold"), variable=modo_ref_publica,
                onvalue=True, offvalue=False,
                command=lambda: alternar_referencia_publica(painel),
            ).pack(side="left", padx=(0, 4))

        def alternar_referencia_publica(painel):
            if modo_ref_publica.get() and not any(
                campo.get().strip() for campo in campos_ref_publica.values()
            ):
                # Primeira ativação: usa o cálculo atual apenas como ponto de partida.
                ref = atuais()["referencias"]
                for chave, campo in campos_ref_publica.items():
                    campo.set(texto_unitario_edicao(ref.get(chave)))
            exibir_referencia_publica(painel)

        def atualizar_revisao():'''


RESUMO_ANTIGO = '''            ref = item["referencias"]
            texto = "   |   ".join(f"{nome}: {formatar_pesquisa(ref[chave]) or '—'}" for nome, chave in
                [("Média", "media"), ("Mediana", "mediana")])
            linha_resumo = ctk.CTkFrame(revisao, fg_color="transparent")
            linha_resumo.pack(fill="x", pady=6)
            resumo_frame = ctk.CTkFrame(linha_resumo, fg_color="transparent")
            resumo_frame.pack(anchor="center")
            ctk.CTkLabel(resumo_frame, text=texto, font=destaque).pack(side="left", padx=12)
            referencia_card = ctk.CTkFrame(resumo_frame, fg_color="#174D3B", border_width=2, border_color="#65E6AC")
            referencia_card.pack(side="left", padx=16)
            ctk.CTkLabel(referencia_card, text=f"REFERÊNCIA: {formatar_pesquisa(ref['minimo']) or '—'}",
                         font=("Segoe UI", 23, "bold"), text_color="#FFFFFF").pack(padx=12, pady=6)'''

RESUMO_NOVO = '''            ref = item["referencias"]
            linha_resumo = ctk.CTkFrame(revisao, fg_color="transparent")
            linha_resumo.pack(fill="x", pady=6)
            resumo_frame = ctk.CTkFrame(linha_resumo, fg_color="transparent")
            resumo_frame.pack(anchor="center")
            exibir_referencia_publica(resumo_frame)'''

SALVAR_ANTIGO = '''        def salvar_atual():
            precos = ler()
            if precos is None:
                return False
            item = atuais()
            item["pesquisas"] = precos'''

SALVAR_NOVO = '''        def salvar_atual():
            precos = ler()
            if precos is None:
                return False
            item = atuais()
            ativo_manual = modo_ref_publica.get()
            valores_manuais, campo_invalido = ler_referencia_publica()
            if ativo_manual and campo_invalido:
                messagebox.showwarning(
                    "Preço de referência público",
                    f"Informe um valor positivo em {campo_invalido}. "
                    "Preencha Média, Mediana e Referência para salvar no modo manual.",
                    parent=janela,
                )
                return False
            anterior = item.get("referencia_publica_manual") or {}
            item["referencia_publica_manual"] = {
                "ativo": ativo_manual,
                "valores": valores_manuais if valores_manuais is not None
                           else anterior.get("valores", {}),
            }
            item["pesquisas"] = precos'''


def preparar(fonte):
    alteracoes = (
        (
            "Estado da janela de pesquisa",
            "        aplicado = [None]\n\n        def atuais():",
            ESTADO_TELA,
        ),
        (
            "Funções do modo manual na janela de pesquisa",
            "        def atualizar_revisao():",
            FUNCOES_TELA,
        ),
        ("Resumo de Média, Mediana e Referência", RESUMO_ANTIGO, RESUMO_NOVO),
        (
            "Carregamento do estado ao exibir cada item",
            '        def mostrar_item():\n            item = atuais()\n'
            '            descricao = " ".join(item["descricao"].split())',
            '        def mostrar_item():\n            item = atuais()\n'
            '            carregar_referencia_publica(item)\n'
            '            descricao = " ".join(item["descricao"].split())',
        ),
        (
            "Leitura da decisão salva no JSON",
            '                          "precos_publicos", "propostas_na_cesta"):\n'
            '                if campo in decisao:\n'
            '                    item[campo] = decisao[campo]',
            '                          "precos_publicos", "propostas_na_cesta",\n'
            '                          "referencia_publica_manual"):\n'
            '                if campo in decisao:\n'
            '                    item[campo] = decisao[campo]',
        ),
        (
            "Lista de campos gravados pela tela",
            '                           "precos_publicos", "propostas_na_cesta")\n\n'
            '        def salvar_atual():',
            '                           "precos_publicos", "propostas_na_cesta",\n'
            '                           "referencia_publica_manual")\n\n'
            '        def salvar_atual():',
        ),
        ("Validação e gravação dos três valores", SALVAR_ANTIGO, SALVAR_NOVO),
        (
            "Limpar dados da pesquisa",
            '        def limpar():\n'
            '            item = atuais()\n'
            '            item["propostas"] = list(item["propostas_originais"])',
            '        def limpar():\n'
            '            item = atuais()\n'
            '            item["referencia_publica_manual"] = {"ativo": False, "valores": {}}\n'
            '            item["propostas"] = list(item["propostas_originais"])',
        ),
        (
            "Gravação definitiva da adjudicação no JSON",
            '                "referencias": item.get("referencias", {}),\n'
            '            }\n            for item in mapa_itens',
            '                "referencias": item.get("referencias", {}),\n'
            '                "referencia_publica_manual": '
            'item.get("referencia_publica_manual") or {},\n'
            '            }\n            for item in mapa_itens',
        ),
    )
    for descricao, antigo, novo in alteracoes:
        fonte = trocar(fonte, descricao, antigo, novo)
    return fonte


FUNCOES_RELATORIOS = '''# ADJUDICACAO_REFERENCIA_PUBLICA_RELATORIOS_V2
def referencia_publica_ativa(item):
    """Retorna o trio válido salvo por item, sem alterar a cesta original."""
    registro = item.get("referencia_publica_manual")
    if item.get("cancelado") or not isinstance(registro, dict) or registro.get("ativo") is not True:
        return None
    valores = registro.get("valores")
    chaves = ("media", "mediana", "minimo")
    if not isinstance(valores, dict):
        return None
    for chave in chaves:
        valor = valores.get(chave)
        if type(valor) not in (int, float) or not isfinite(valor) or valor <= 0:
            return None
    return {chave: valores[chave] for chave in chaves}


def referencias_para_documentos(item):
    manual = referencia_publica_ativa(item)
    if manual is None:
        return item.get("referencias") or {}
    referencia = manual["minimo"]
    return dict(manual, inferior=referencia * 0.5, superior=referencia * 1.5)


def criterio_referencia(item):
    if referencia_publica_ativa(item) is not None:
        return "PREÇO DE REFERÊNCIA PÚBLICO"'''


EXCEL_ANTIGO = '''        ws.cell(r, 13, f'=IF(COUNT({args})=0,"",AVERAGE({args}))')
        ws.cell(r+1, 13, 'MEDIANA')
        ws.cell(r+2, 13, f'=IF(COUNT({args})=0,"",MEDIAN({args}))')
        ws.cell(r+3, 13, f'=IF(COUNT(M{r},M{r+2})=0,"",MIN(M{r},M{r+2}))')'''

EXCEL_NOVO = '''        manual = referencia_publica_ativa(item)
        ws.cell(r+1, 13, 'MEDIANA')
        if manual is None:
            ws.cell(r, 13, f'=IF(COUNT({args})=0,"",AVERAGE({args}))')
            ws.cell(r+2, 13, f'=IF(COUNT({args})=0,"",MEDIAN({args}))')
            ws.cell(r+3, 13, f'=IF(COUNT(M{r},M{r+2})=0,"",MIN(M{r},M{r+2}))')
        else:
            ws.cell(r, 13, manual["media"])
            ws.cell(r+2, 13, manual["mediana"])
            ws.cell(r+3, 13, manual["minimo"])'''

EXCEL_ROTULO_ANTIGO = '''        ws.cell(r+3, 11, f'=IF(COUNT(M{r},M{r+2})=0,"Preço de referência","Preço de referência — "&'
                        f'IF(M{r}<M{r+2},"MÉDIA",IF(M{r}>M{r+2},"MEDIANA","MÉDIA = MEDIANA")))')'''

EXCEL_ROTULO_NOVO = '''        if manual is not None:
            ws.cell(r+3, 11, "Preço de referência público")
        else:
    ''' + EXCEL_ROTULO_ANTIGO.replace("\n", "\n    ")

METODO_AUTO = "O sistema adota como referência o menor resultado entre média e mediana."
METODO_NOVO = (
    "Nos itens em modo automático, a referência é o menor resultado entre média e mediana. "
    "Nos itens com preço de referência público, são apresentados os valores informados "
    "para média, mediana e referência."
)
RETIRADA_AUTO = (
    "Após uma retirada, as medidas são recalculadas. "
    "Os limites finais podem diferir daqueles observados no momento da retirada."
)
RETIRADA_NOVA = (
    "No modo automático, as medidas são recalculadas após uma retirada. "
    "No modo manual, os valores informados são mantidos."
)

RELATORIO_MANUAL = '''        manual = referencia_publica_ativa(item)
        if manual is not None:
            ref = referencias_para_documentos(item)
            linhas += [
                "Origem dos valores finais: preço de referência público (informado manualmente).",
                f"Média informada: {moeda(ref['media'])}.",
                f"Mediana informada: {moeda(ref['mediana'])}.",
                f"REFERÊNCIA FINAL INFORMADA: {moeda(ref['minimo'])}.",
                f"Limites finais de revisão: inferior = {moeda(ref['inferior'])}; "
                f"superior = {moeda(ref['superior'])}.",
            ]
        elif not valores:'''

JUSTIFICATIVA_MAPA = '''    texto = TEXTO_PESQUISA_PADRAO
    if any(referencia_publica_ativa(item) is not None for item in mapa_itens):
        antes, separador, depois = texto.partition("\\n5 - O preço de referência foi fixado")
        if separador:
            regra, quebra, restante = (separador[1:] + depois).partition("\\n")
            texto = (
                antes + "\\n5 - Para os itens em modo automático: " + regra[4:]
                + "\\nNos itens identificados com preço de referência público, "
                  "a média, a mediana e a referência apresentadas são as registradas manualmente. "
                  "A documentação da fonte e a justificativa da adoção devem instruir o processo."
                + quebra + restante
            )
    return texto + ("\\n\\n" + "\\n".join(observacoes) if observacoes else "")'''

VALIDACAO_RELATORIO = '''    def resultados_manuais(conteudo):
        if inicio not in conteudo.splitlines() or fim not in conteudo.splitlines():
            return {}
        trecho = conteudo.splitlines()
        a = trecho.index(inicio)
        b = trecho.index(fim, a + 1) if fim in trecho[a + 1:] else a + 1
        resultados = {}
        item = None
        manual = False
        for linha in trecho[a + 1:b]:
            if linha.startswith("ITEM "):
                item = linha
                manual = False
            elif item and linha.startswith("Origem dos valores finais: preço de referência público"):
                manual = True
                resultados.setdefault(item, []).append(linha)
            elif manual and linha.startswith((
                "Média informada:", "Mediana informada:", "REFERÊNCIA FINAL",
                "Limites finais de revisão:",
            )):
                resultados[item].append(linha)
        return resultados

    return (
        itens_com_aviso(texto_auto) <= itens_com_aviso(texto)
        and resultados_manuais(texto) == resultados_manuais(texto_auto)
    )'''


def preparar_relatorios(fonte):
    alteracoes = (
        ("Fonte dos valores usados nos documentos",
         "def criterio_referencia(item):", FUNCOES_RELATORIOS),
        ("Mapa comparativo em PDF e JPG",
         '        ref = item.get("referencias", {})\n        qtd = len(precos_publicos_item(item))',
         '        ref = referencias_para_documentos(item)\n        qtd = len(precos_publicos_item(item))'),
        ("Células de média, mediana e referência no Excel", EXCEL_ANTIGO, EXCEL_NOVO),
        ("Identificação da referência pública no Excel", EXCEL_ROTULO_ANTIGO, EXCEL_ROTULO_NOVO),
        ("Valores finais no Relatório da Pesquisa",
         '        if not valores:\n            linhas.append("Não há valores para calcular média, mediana ou referência.")',
         RELATORIO_MANUAL + '\n            linhas.append("Não há valores para calcular média, mediana ou referência.")'),
        ("Metodologia do relatório", METODO_AUTO, METODO_NOVO),
        ("Descrição das retiradas no relatório", '"' + RETIRADA_AUTO + '"',
         '"' + RETIRADA_NOVA + '"'),
        ("Metodologia em relatórios já salvos",
         '    destino = texto.replace(_METODOLOGIA_ANTIGA, _METODOLOGIA_CESTA).splitlines()',
         '    destino = (texto.replace(_METODOLOGIA_ANTIGA, _METODOLOGIA_CESTA)\n'
         f'               .replace({METODO_AUTO!r}, {METODO_NOVO!r})\n'
         f'               .replace({RETIRADA_AUTO!r}, {RETIRADA_NOVA!r}).splitlines())'),
        ("Validação dos valores na edição do relatório",
         '    return itens_com_aviso(texto_auto) <= itens_com_aviso(texto)',
         VALIDACAO_RELATORIO),
        ("Justificativa automática do Mapa Comparativo",
         '    return TEXTO_PESQUISA_PADRAO + ("\\n\\n" + "\\n".join(observacoes) if observacoes else "")',
         JUSTIFICATIVA_MAPA),
    )
    for descricao, antigo, novo in alteracoes:
        fonte = trocar(fonte, descricao, antigo, novo)
    return fonte


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "arquivo", nargs="?", type=Path,
        default=Path(__file__).resolve().with_name(ARQUIVO_ALVO),
        help="Caminho do AdjudicacaoOrdem.py. Padrão: pasta deste atualizador.",
    )
    parser.add_argument(
        "--verificar", action="store_true",
        help="Confere os trechos e a sintaxe sem gravar nem criar backup.",
    )
    args = parser.parse_args()
    temporario = None

    try:
        alvo = args.arquivo.expanduser().resolve()
        print(f"Arquivo-alvo: {alvo}")
        if alvo.name.casefold() != ARQUIVO_ALVO.casefold():
            raise ErroAtualizacao(f"O arquivo-alvo deve se chamar {ARQUIVO_ALVO}.")

        dados = alvo.read_bytes()
        codificacao, _ = tokenize.detect_encoding(io.BytesIO(dados).readline)
        fonte = dados.decode(codificacao)
        compile(fonte, str(alvo), "exec")
        if MARCADOR_RELATORIOS in fonte:
            print("Integração com os relatórios já identificada. Nada foi alterado.")
            return 0

        atualizado = fonte if MARCADOR in fonte else preparar(fonte)
        atualizado = preparar_relatorios(atualizado)
        compile(atualizado, str(alvo), "exec")
        novos_dados = atualizado.encode(codificacao)

        if args.verificar:
            print("Trechos localizados e sintaxe validada. Nenhum arquivo foi gravado.")
            return 0
        if alvo.read_bytes() != dados:
            raise ErroAtualizacao("O arquivo mudou durante a verificação. Execute novamente.")

        data = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup = alvo.with_name(f"{alvo.name}.{data}.bak")
        with backup.open("xb") as arquivo:
            arquivo.write(dados)
        print(f"Cópia de segurança: {backup}")

        with tempfile.NamedTemporaryFile(
            mode="wb", dir=alvo.parent, prefix=".referencia-publica-", delete=False
        ) as arquivo:
            temporario = Path(arquivo.name)
            arquivo.write(novos_dados)
            arquivo.flush()
            os.fsync(arquivo.fileno())

        shutil.copymode(alvo, temporario)
        if alvo.read_bytes() != dados:
            raise ErroAtualizacao("O arquivo mudou antes da substituição. Execute novamente.")
        os.replace(temporario, alvo)
        temporario = None
        print("Atualização aplicada. Abra a aplicação para conferir a tela.")
        return 0

    except (ErroAtualizacao, OSError, SyntaxError, UnicodeError) as erro:
        print(f"Atualização interrompida: {erro}", file=sys.stderr)
        print("O atualizador não substituiu o arquivo-alvo.", file=sys.stderr)
        return 1

    finally:
        if temporario is not None:
            try:
                temporario.unlink()
            except FileNotFoundError:
                pass
            except OSError as erro:
                print(f"Não foi possível limpar o temporário: {erro}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
