# -*- coding: utf-8 -*-
"""
Atualizador do AdjudicacaoOrdem.py - Relatório de Pesquisa de Preços - Planilha (V4)
- Arts. 100 e 102 do Decreto Distrital nº 44.330/2023 (mediana inicial, expurgo 50%,
  menor entre média e mediana finais; propostas só quando na cesta).
- Valores sem "R$" e sem fontes/fornecedores, com até 4 casas decimais.
- Observações encerradas com "Fim das informações do Item XX."
Uso: salve na pasta de AdjudicacaoOrdem.py e execute (F5 no VSCode).
"""
import os
import re
import shutil
import sys
from datetime import datetime

ARQUIVO = (sys.argv[1] if len(sys.argv) > 1 else
           os.path.join(os.path.dirname(os.path.abspath(__file__)), "AdjudicacaoOrdem.py"))
MARCA_INICIO = "# RELATORIO_PESQUISA_PLANILHA_V1"
MARCA_V4 = "# RELATORIO_PLANILHA_V4"
ANCORA_FUNCAO = "def numero_pesquisa(texto):\n"

DEPENDENCIAS = ["precos_publicos_item", "valores_pesquisa", "propostas_na_cesta",
                "referencias_para_documentos", "texto_status_item",
                "gerar_pdf_relatorio_pesquisa"]

NOVA_FUNCAO = r'''# RELATORIO_PESQUISA_PLANILHA_V1
# RELATORIO_PLANILHA_V4
TEXTO_METODOLOGIA_PLANILHA = [
    ("p", 'A pesquisa de preços é o procedimento indispensável à contratação pública, utilizado para definir o valor de referência a ser adotado na aquisição de bens e contratação de serviços e tem por base o dispoto no Decreto nº 44.330, de 16 de março de 2023, do Distrito Federal, que regulamenta a Lei Federal nº 14.133/2021. A pesquisa de preços deve ser composta de, no mínimo, três valores válidos, além de contemplar todas as características do objeto.'),
    ("p", 'O art. 90 do referido decreto, torna obrigatória a apresentação de "no mínimo, um preço de cada parâmetro constante nos incisos I e II do artigo 88 para definição do valor de referência:'),
    ("i", 'I - relatório de pesquisa de preços de produtos com base nas informações da Nota Fiscal eletrônica – Nfe;'),
    ("i", 'II - preços públicos referentes a aquisições ou contratações similares realizadas pelo Distrito Federal e demais entes públicos;'),
    ("p", 'O § 1º do art. 90 prevê que, "o valor utilizado para cada item corresponderá ao valor médio das notas encontradas" e o § 2º informa que "não poderá ser utilizado mais de um registro por item na Planilha Comparativa de Preços".'),
    ("p", 'Considerando a necessidade da pesquisa de preços contemplar o maior número possível de amostras, disponíveis dentre as fontes elencadas no art. 93 (conforme art. 90), utilizar-se-á a pesquisa ampla e direta a fornecedores, mediante solicitação formal de propostas realizada por meio de e-mail a fornecedores que tenham por finalidade principal o suprimento de demandas da mesma natureza dos itens objeto que compõe o processo de aquisição referente à pesquisa de preços e que estejam previamente cadastrados no banco de fornedores desta GEOF.'),
    ("p", 'Uma vez reunidos os todos os valores captados possíveis, será realizado tratamento estatístico com o intuito de determinar valores que possam ser considerados inexequíveis ou exorbitantes em relação à mediana do conjunto inicial, tendo por base o determinado no art. 100 do decreto 44330, de 16 de março de 2023, e após este processo será determinado a média e mediana de cada item que compõe a pesquisa de preços para formação do respectivo valor de referência.'),
]


def gerar_pdf_relatorio_pesquisa_planilha(caminho, itens):
    """Versão planilha do relatório (arts. 100 e 102 do Decreto DF nº 44.330/2023)."""
    from statistics import mean as _mean, median as _median
    from xml.sax.saxutils import escape as _esc
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4 as _A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                    TableStyle, KeepTogether)

    largura = _A4[0] - 3 * cm
    cinza = colors.HexColor("#D9D9D9")
    verde = colors.HexColor("#007A33")
    vermelho = colors.HexColor("#E00000")
    st = getSampleStyleSheet()
    s_tit = ParagraphStyle("PlTit", parent=st["Normal"], fontName="Helvetica-Bold",
                           fontSize=15, leading=19, alignment=1, spaceAfter=14)
    s_sec = ParagraphStyle("PlSec", parent=st["Normal"], fontName="Helvetica-Bold",
                           fontSize=12, leading=15, spaceBefore=10, spaceAfter=8)
    s_corpo = ParagraphStyle("PlCorpo", parent=st["Normal"], fontSize=9, leading=11.5,
                             alignment=4, firstLineIndent=1 * cm)
    s_inc = ParagraphStyle("PlInc", parent=s_corpo, firstLineIndent=3 * cm)
    s_cab = ParagraphStyle("PlCab", parent=st["Normal"], fontName="Helvetica-Bold",
                           fontSize=9, leading=11, alignment=1)
    s_cel = ParagraphStyle("PlCel", parent=st["Normal"], fontSize=8.5, leading=10.5, alignment=1)
    s_rot = ParagraphStyle("PlRot", parent=s_cab, alignment=2)
    s_ref = ParagraphStyle("PlRef", parent=s_cab, textColor=verde)
    s_obs = ParagraphStyle("PlObs", parent=st["Normal"], fontSize=9, leading=11.5,
                           alignment=4, textColor=vermelho)

    def P(texto, estilo=s_cel):
        return Paragraph(_esc(str(texto)), estilo)

    def num(v):
        """Número no padrão brasileiro, sem R$, com até 4 casas decimais (mínimo 2)."""
        if v is None:
            return "—"
        inteiro, dec = f"{float(v):,.4f}".split(".")
        dec = dec.rstrip("0").ljust(2, "0")
        return inteiro.replace(",", ".") + "," + dec

    def lista(vals):
        return "; ".join(num(v) for v in vals) if vals else "Nenhum valor registrado."

    base = [("GRID", (0, 0), (-1, -1), 0.6, colors.black),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]

    story = [Paragraph("Relatório de Pesquisa de Preços - Planilha", s_tit),
             Paragraph("Metodologia", s_sec)]
    for tipo, texto in TEXTO_METODOLOGIA_PLANILHA:
        story.append(Paragraph(_esc(texto), s_inc if tipo == "i" else s_corpo))
    story += [Spacer(1, 18), Paragraph("Objetos da pesquisa", s_sec)]

    for item in itens:
        if item.get("cancelado"):
            continue
        originais = item.get("propostas_originais") or item.get("propostas") or []
        publicos = [r for r in precos_publicos_item(item) if r.get("unitario") is not None]
        gdf = valores_pesquisa(item)[0]
        com_propostas = propostas_na_cesta(item)
        quantidade = item.get("quantidade")
        if quantidade is None and originais:
            quantidade = originais[0].get("quantidade")
        try:
            numero = f"{int(item['numero_item']):02d}"
        except (TypeError, ValueError, KeyError):
            numero = str(item.get("numero_item", ""))

        # 1) Conjunto inicial: GDF + preços públicos + propostas (se na cesta).
        inicial = ([gdf] if gdf is not None else []) + [r["unitario"] for r in publicos]
        if com_propostas:
            inicial += [p["unitario"] for p in originais if p.get("unitario") is not None]
        inicial.sort()

        # 2) Mediana inicial e limites de 50% (art. 100).
        med_ini = _median(inicial) if inicial else None
        lim_inf = med_ini * 0.5 if med_ini is not None else None
        lim_sup = med_ini * 1.5 if med_ini is not None else None

        # 3) Expurgo (limites inclusivos) e cálculo final.
        if med_ini is not None:
            validos = [v for v in inicial if lim_inf <= v <= lim_sup]
            inexeq = [v for v in inicial if v < lim_inf]
            exorb = [v for v in inicial if v > lim_sup]
        else:
            validos, inexeq, exorb = [], [], []
        media_final = _mean(validos) if validos else None
        mediana_final = _median(validos) if validos else None

        # 4) Art. 102: menor entre média e mediana finais.
        referencia = (min(media_final, mediana_final)
                      if media_final is not None and mediana_final is not None else None)
        total = None
        try:
            if referencia is not None and quantidade not in (None, ""):
                q = quantidade if isinstance(quantidade, (int, float)) else \
                    float(str(quantidade).replace(".", "").replace(",", "."))
                total = referencia * q
        except ValueError:
            total = None

        alertas = []
        if inexeq:
            alertas.append("Valores inexequíveis expurgados (art. 100): " + lista(inexeq) + ".")
        if exorb:
            alertas.append("Valores exorbitantes expurgados (art. 100): " + lista(exorb) + ".")
        if len(validos) < 3:
            alertas.append(f"ATENÇÃO: apenas {len(validos)} valor(es) válido(s) após o tratamento "
                           "estatístico; o mínimo exigido é de três valores válidos.")
        try:
            ref_sis = referencias_para_documentos(item).get("minimo")
        except Exception:
            ref_sis = None
        if ref_sis is not None and referencia is not None and abs(ref_sis - referencia) > 0.00005:
            alertas.append("ATENÇÃO: o valor de referência do sistema (" + num(ref_sis)
                           + ") diverge do apurado conforme arts. 100 e 102 ("
                           + num(referencia) + ").")

        # Fontes: somente valores (sem PNCP/fornecedor e sem R$).
        txt_pub = lista([r["unitario"] for r in publicos]) if publicos \
            else "Nenhum preço público registrado."
        vals_for = [p.get("unitario") for p in originais if p.get("unitario") is not None]
        txt_for = lista(vals_for) if vals_for else "Nenhuma proposta registrada."
        if not com_propostas:
            aviso = globals().get("AVISO_CESTA_SEM_PROPOSTAS",
                                  "Propostas não consideradas no cálculo da cesta.")
            txt_for += " — " + aviso

        # Bloco 1 — identificação e fontes
        w1 = [largura * f for f in (0.36, 0.17, 0.12, 0.13, 0.13, 0.09)]
        d1 = [[P(f"Item {numero}", s_cab), "", P("Código", s_cab), P(item.get("codigo", "")),
               P("Quantidade", s_cab), P(quantidade if quantidade is not None else "—")]]
        for tit, cont in (
            ("Descrição resumida", " ".join(str(item.get("descricao", "")).split())),
            ("Média dos valores de notas fiscais para o item encontradas no mapa de preços do DF - art 88 inciso I", num(gdf)),
            ("Demais preços públicos - art 88 inciso II", txt_pub),
            ("Valores provenientes de pesquisa direta com fornecedores - art 88, inciso IV", txt_for),
        ):
            d1 += [[P(tit, s_cab), "", "", "", "", ""], [P(cont), "", "", "", "", ""]]
        e1 = list(base) + [("SPAN", (0, 0), (1, 0))]
        for ln in range(1, len(d1)):
            e1.append(("SPAN", (0, ln), (-1, ln)))
            if ln % 2:
                e1.append(("BACKGROUND", (0, ln), (-1, ln), cinza))
        for c in (0, 2, 4):
            e1.append(("BACKGROUND", (c, 0), (c, 0), cinza))
        t1 = Table(d1, colWidths=w1)
        t1.setStyle(TableStyle(e1))

        # Bloco 2 — conjunto inicial e limites
        w2 = [largura * f for f in (0.45, 0.17, 0.38)]
        d2 = [[P("Conjunto de valores captados, em ordem crescente", s_cab), "", ""],
              [P(lista(inicial)), "", ""],
              [P("Mediana inicial", s_rot), P(num(med_ini)), ""],
              [P("Limite inferior para determinação de valores inexequíveis", s_rot), P(num(lim_inf)), ""],
              [P("Limite superior para determinação de valores exorbitantes", s_rot), P(num(lim_sup)), ""]]
        t2 = Table(d2, colWidths=w2)
        t2.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, 1), 0.6, colors.black),
            ("INNERGRID", (0, 0), (-1, 1), 0.6, colors.black),
            ("GRID", (0, 2), (1, 4), 0.6, colors.black),
            ("SPAN", (0, 0), (-1, 0)), ("SPAN", (0, 1), (-1, 1)),
            ("BACKGROUND", (0, 0), (-1, 0), cinza), ("BACKGROUND", (0, 2), (0, 4), cinza),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))

        # Bloco 3 — rol válido
        t3 = Table([[P("Rol de valores válidos após tratamento estatístico", s_cab)],
                    [P(lista(validos))]], colWidths=[largura])
        t3.setStyle(TableStyle(base + [("BACKGROUND", (0, 0), (-1, 0), cinza)]))

        # Bloco 4 — resultados
        esq = Table([[P("Mediana Final", s_rot), P(num(mediana_final))],
                     [P("Média Final", s_rot), P(num(media_final))]],
                    colWidths=[largura * 0.2, largura * 0.15])
        esq.setStyle(TableStyle(base + [("BACKGROUND", (0, 0), (0, -1), cinza)]))
        dir_ = Table([[P("Valor de referência unitário", s_rot), P(num(referencia), s_ref)],
                      [P("Valor de referência total", s_rot), P(num(total), s_ref)]],
                     colWidths=[largura * 0.27, largura * 0.17])
        dir_.setStyle(TableStyle(base + [("BACKGROUND", (0, 0), (0, -1), cinza)]))
        t4 = Table([[esq, "", dir_]], colWidths=[largura * 0.35, largura * 0.21, largura * 0.44])
        t4.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))

        # Bloco 5 — observações (encerradas com a indicação do item)
        obs = (item.get("observacaoitem") or "").strip()
        status = texto_status_item(item)
        partes = ([f"Situação: {status}."] if status else []) + alertas + ([obs] if obs else [])
        texto_obs = " ".join(partes) or "Nenhuma observação registrada."
        texto_obs += f" Fim das informações do Item {numero}."
        t5 = Table([[P("Observações e justificativas", s_cab)],
                    [P(texto_obs, s_obs)]], colWidths=[largura])
        t5.setStyle(TableStyle(base + [("BACKGROUND", (0, 0), (-1, 0), cinza)]))

        for bloco, esp in ((t1, 14), (t2, 14), (t3, 14), (t4, 14), (t5, 26)):
            story += [KeepTogether([bloco]), Spacer(1, esp)]

    doc = SimpleDocTemplate(caminho, pagesize=_A4, rightMargin=1.5 * cm, leftMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                            title="Relatório de Pesquisa de Preços - Planilha", author="GEOF")

    def pagina(canvas, documento):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(_A4[0] - 1.5 * cm, cm, f"Página {documento.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=pagina, onLaterPages=pagina)


'''

CHAMADA_ANTIGA = "            gerar_pdf_relatorio_pesquisa(caminho_relatorio, texto_relatorio)\n"
CHAMADA_NOVA = CHAMADA_ANTIGA + '''            try:
                gerar_pdf_relatorio_pesquisa_planilha(
                    os.path.join(self._pasta_cotacao_atual, "RELATÓRIO DA PESQUISA - PLANILHA.PDF"),
                    mapa_itens)
            except Exception as erro_planilha:
                messagebox.showwarning(
                    "Relatório de Pesquisa de Preços - Planilha",
                    f"Os demais documentos foram gerados, mas não foi possível gerar a versão planilha: {erro_planilha}")
'''


def main():
    if not os.path.isfile(ARQUIVO):
        print(f"ERRO: arquivo não encontrado: {ARQUIVO}")
        return
    with open(ARQUIVO, encoding="utf-8", newline="") as f:
        original = f.read()
    if MARCA_V4 in original:
        print("Atualização V4 já aplicada. Nada foi alterado.")
        return
    crlf = "\r\n" in original
    txt = original.replace("\r\n", "\n")
    falhas = []

    faltando = [d for d in DEPENDENCIAS if not re.search(rf"^def {d}\(", txt, re.M)]
    if faltando:
        falhas.append("funções necessárias não encontradas: " + ", ".join(faltando))

    # Função: substitui versão anterior (V1/V3) ou insere nova
    if MARCA_INICIO in txt:
        a = txt.find(MARCA_INICIO)
        b = txt.find(ANCORA_FUNCAO, a)
        if b < 0:
            falhas.append("fim da versão anterior da função (âncora numero_pesquisa)")
        else:
            txt = txt[:a] + NOVA_FUNCAO + txt[b:]
            print("Versão anterior da função localizada e substituída.")
    elif txt.count(ANCORA_FUNCAO) != 1:
        falhas.append("âncora 'def numero_pesquisa(texto):'")
    else:
        txt = txt.replace(ANCORA_FUNCAO, NOVA_FUNCAO + ANCORA_FUNCAO)
        print("Função nova inserida.")

    # Chamada na geração do Mapa (insere só se ainda não existir)
    if "RELATÓRIO DA PESQUISA - PLANILHA.PDF" not in txt.replace(NOVA_FUNCAO, ""):
        if txt.count(CHAMADA_ANTIGA) != 1:
            falhas.append("chamada 'gerar_pdf_relatorio_pesquisa(caminho_relatorio, texto_relatorio)'")
        else:
            txt = txt.replace(CHAMADA_ANTIGA, CHAMADA_NOVA)
            print("Chamada do novo PDF inserida.")

    if falhas:
        print("ATENÇÃO — alterações NÃO localizadas (nada foi gravado):")
        for nome in falhas:
            print(f"  - {nome}")
        return
    try:
        compile(txt, ARQUIVO, "exec")
    except SyntaxError as erro:
        print(f"ERRO de sintaxe no resultado ({erro}). Nada foi gravado.")
        return

    backup = ARQUIVO + f".bak_{datetime.now():%Y%m%d_%H%M%S}"
    shutil.copy2(ARQUIVO, backup)
    if crlf:
        txt = txt.replace("\n", "\r\n")
    with open(ARQUIVO, "w", encoding="utf-8", newline="") as f:
        f.write(txt)
    print("Sintaxe verificada: OK.")
    print(f"Arquivo atualizado: {ARQUIVO}")
    print(f"Backup criado:      {backup}")


if __name__ == "__main__":
    main()
