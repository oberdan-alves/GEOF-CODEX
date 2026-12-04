# -*- coding: utf-8 -*-
"""
Atualizador do Mapa.py
======================
Adiciona ao módulo Mapa.py um segundo relatório em PDF:
"MAPA COMPARATIVO PRÉVIO PARA O SIS", agrupado por fornecedor em ordem
alfabética, sem indicação de colocação. Cada bloco é uma tabela com
cabeçalho ITEM/CÓDIGO/QTD/UNITÁRIO/TOTAL/PRAZO/MARCA e valores alinhados.

O script:
  1) localiza as duas âncoras necessárias e aborta se alguma não for encontrada;
  2) remove a versão anterior da função SIS, se existir (idempotente);
  3) faz uma cópia de segurança com carimbo de data/hora;
  4) insere/atualiza a função gerar_pdf_ranking_sis e a chamada correspondente.

Uso:
  python atualizar_mapa.py [caminho/do/Mapa.py]
  (se o caminho não for informado, usa "Mapa.py" na pasta atual)
"""
import os
import sys
import shutil
from datetime import datetime

ARQUIVO_ALVO = "Mapa.py"

FUNCAO_SIS = '''def gerar_pdf_ranking_sis(caminho_pdf, codigo_cotacao, ano, ranking):
    """Gera o PDF 'MAPA COMPARATIVO PRÉVIO PARA O SIS', agrupado por
    fornecedor (todos os participantes) em ordem alfabética, sem indicação
    de colocação no título. Cada bloco traz a tabela com cabeçalho
    ITEM/CÓDIGO/QTD/UNITÁRIO/TOTAL/PRAZO/MARCA e valores alinhados."""
    doc = SimpleDocTemplate(caminho_pdf, pagesize=A4,
                             topMargin=1.2 * cm, bottomMargin=1.2 * cm,
                             leftMargin=1.2 * cm, rightMargin=1.2 * cm)
    styles = getSampleStyleSheet()
    titulo_estilo = ParagraphStyle("TituloSis", parent=styles["Title"], fontSize=14)
    forn_estilo = ParagraphStyle("FornSis", parent=styles["Normal"],
                                 fontName="Helvetica-Bold", fontSize=11,
                                 leading=14, spaceBefore=10, spaceAfter=4)
    story = [
        Paragraph(f"MAPA COMPARATIVO PRÉVIO PARA O SIS — Cotação {codigo_cotacao}/{ano}",
                  titulo_estilo),
        Spacer(1, 10),
    ]

    fornecedores_itens = {}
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

    ordem_fornecedores.sort(key=normalizar_texto)
    if not ordem_fornecedores:
        story.append(Paragraph("Nenhuma proposta classificada.", styles["Normal"]))
        doc.build(story)
        return

    larguras = [1.3 * cm, 2.4 * cm, 2.6 * cm, 2.8 * cm, 2.8 * cm, 2.0 * cm, 3.1 * cm]
    cabecalho = ["ITEM", "CÓDIGO", "QTD", "UNITÁRIO", "TOTAL", "PRAZO", "MARCA"]

    for fornecedor in ordem_fornecedores:
        story.append(Paragraph(escape(fornecedor), forn_estilo))
        dados = [cabecalho[:]]
        for sequencia, (codigo, p) in enumerate(fornecedores_itens[fornecedor], start=1):
            prazo_txt = f'{p["prazo"]} dias' if p.get("prazo") else "—"
            marca_txt = str(p.get("marca") or "—")
            dados.append([
                str(sequencia),
                escape(str(codigo)),
                formatar_quantidade_proposta(p.get("quantidade")),
                formatar_unitario_proposta(p.get("unitario")),
                formatar_total_proposta(p.get("total")),
                prazo_txt,
                escape(marca_txt),
            ])
        tabela = Table(dados, repeatRows=1, colWidths=larguras)
        tabela.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2f2f2f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(tabela)
        story.append(Spacer(1, 6))

    doc.build(story)
'''

BLOCO_CHAMADA_SIS = '''        caminho_pdf_sis = os.path.join(
            self._pasta_cotacao_atual,
            f"MAPA COMPARATIVO PRÉVIO PARA O SIS {self._codigo_cotacao_atual}.pdf")
        try:
            gerar_pdf_ranking_sis(caminho_pdf_sis, self._codigo_cotacao_atual,
                                  self._ano_atual_wizard, ranking)
        except Exception as e:
            messagebox.showerror("Erro ao gerar PDF (SIS)", str(e))
            return
'''

ANCORA_FUNCAO = "# MIXIN"
ANCORA_CHAMADA = "        self._mostrar_relacao_menor_preco(ranking, caminho_pdf)"

def main():
    alvo = ARQUIVO_ALVO
    if len(sys.argv) > 1:
        alvo = sys.argv[1]
    print(f"Arquivo alvo: {alvo}")
    if not os.path.isfile(alvo):
        print(f"ERRO: arquivo '{alvo}' não encontrado.")
        sys.exit(2)

    with open(alvo, "rb") as f:
        raw = f.read()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    texto = raw.decode("utf-8")

    n_funcao = texto.count(ANCORA_FUNCAO)
    n_chamada = texto.count(ANCORA_CHAMADA)
    if n_funcao != 1:
        print(f"ERRO: âncora da função ('# MIXIN') encontrada {n_funcao}x (esperado 1). Nada foi alterado.")
    if n_chamada != 1:
        print(f"ERRO: âncora da chamada ('self._mostrar_relacao_menor_preco(...)') encontrada {n_chamada}x (esperado 1). Nada foi alterado.")
    if n_funcao != 1 or n_chamada != 1:
        sys.exit(3)

    funcao_nl = FUNCAO_SIS.replace("\n", nl)
    chamada_nl = BLOCO_CHAMADA_SIS.replace("\n", nl)

    # 1) Remove uma versão antiga da função SIS, se existir (idempotência).
    marcador_funcao = "def gerar_pdf_ranking_sis(caminho_pdf, codigo_cotacao, ano, ranking):"
    if marcador_funcao in texto:
        inicio = texto.find(marcador_funcao)
        fim = texto.find(ANCORA_FUNCAO, inicio)
        if fim == -1:
            print("ERRO: função SIS já existe, mas a âncora '# MIXIN' não foi localizada depois dela.")
            sys.exit(4)
        quebra = texto.rfind("\n", 0, inicio)
        inicio_linha = 0 if quebra < 0 else quebra + 1
        texto = texto[:inicio_linha] + texto[fim:]

    # 2) Insere a nova função antes da linha do comentário "# MIXIN"
    pos = texto.find(ANCORA_FUNCAO)
    quebra = texto.rfind("\n", 0, pos)
    inicio_linha = 0 if quebra < 0 else quebra + 1
    texto = texto[:inicio_linha] + funcao_nl + nl + texto[inicio_linha:]

    # 3) Insere a geração do PDF SIS antes da chamada da tela, se ainda não existir.
    if "caminho_pdf_sis" not in texto:
        pos = texto.find(ANCORA_CHAMADA)
        quebra = texto.rfind("\n", 0, pos)
        inicio_linha = 0 if quebra < 0 else quebra + 1
        texto = texto[:inicio_linha] + chamada_nl + nl + texto[inicio_linha:]

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{alvo}.bak_{stamp}"
    shutil.copy2(alvo, backup)
    with open(alvo, "wb") as f:
        f.write(texto.encode("utf-8"))

    print("Atualização concluída com sucesso.")
    print(f"Backup criado: {backup}")
    print("Incluído/atualizado: função gerar_pdf_ranking_sis e chamada em _gerar_relacao_menor_preco.")

if __name__ == "__main__":
    main()
