# -*- coding: utf-8 -*-
"""
Atualizador: AdjudicacaoOrdem.py
Inclui na tela "Art. 88, II — Pesquisa de preços — Item ..." a área
"Valores desta Tela para conferência" (somente exibição, sem efeito em cálculos).
"""
import shutil
import sys
from datetime import datetime
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent / "AdjudicacaoOrdem.py"
MARCA = "ADJUDICACAO_ART88_CONFERENCIA_V1"

ANCORA_LEGENDA = (
    '            ctk.CTkLabel(legenda, text="■ PREÇO ABAIXO DE 50%", text_color=COR_ABAIXO_50_PUBLICO,\n'
    '                         font=("Segoe UI", 14, "bold")).pack(side="left")\n'
)
BLOCO_CONFERENCIA = '''            # ADJUDICACAO_ART88_CONFERENCIA_V1 — valores apenas para conferência do operador
            conferencia = ctk.CTkFrame(legenda, fg_color="#3A3A00", border_width=2,
                                       border_color="#FFD700", corner_radius=8)
            conferencia.pack(side="left", padx=(24, 0))
            ctk.CTkLabel(conferencia, text="Valores desta Tela para conferência: ",
                         text_color="#FFD700", font=("Segoe UI", 14, "bold")).pack(
                side="left", padx=(10, 4), pady=4)
            rotulo_conferencia = ctk.CTkLabel(conferencia, text="", text_color="#FFFFFF",
                                              font=("Segoe UI", 14, "bold"))
            rotulo_conferencia.pack(side="left", padx=(0, 10), pady=4)

            def atualizar_conferencia():
                """Somente exibição: não grava, não altera item e não entra em cálculos."""
                try:
                    valores = []
                    for widgets_conf in linhas:
                        try:
                            valor_conf = numero_pesquisa(widgets_conf[2].get())
                        except ValueError:
                            valor_conf = None
                        if valor_conf is not None:
                            valores.append(valor_conf)
                    if not valores:
                        texto_conf = ("Menor Preço: —  |  Média: —  |  "
                                      "Mediana: —  |  Maior Preço: —")
                    else:
                        valores = sorted(valores)
                        qtd = len(valores)
                        meio = qtd // 2
                        mediana_conf = (valores[meio] if qtd % 2
                                        else (valores[meio - 1] + valores[meio]) / 2)
                        media_conf = sum(valores) / qtd
                        texto_conf = (f"Menor Preço: {formatar_pesquisa(valores[0])}  |  "
                                      f"Média: {formatar_pesquisa(media_conf)}  |  "
                                      f"Mediana: {formatar_pesquisa(mediana_conf)}  |  "
                                      f"Maior Preço: {formatar_pesquisa(valores[-1])}")
                    rotulo_conferencia.configure(text=texto_conf)
                except Exception:
                    pass
'''

ANCORA_ALINHAR = (
    '                        widget.grid(row=i, column=coluna, padx=6, pady=3,\n'
    '                                    sticky="w" if coluna in (3, 4) else "ew")\n'
)
INSERCAO_ALINHAR = '            atualizar_conferencia()\n'

ANCORA_DESTACAR = (
    '                    else:\n'
    '                        campo.configure(text_color=cor_txt, border_color=cor_brd)\n'
)
INSERCAO_DESTACAR = '                    atualizar_conferencia()\n'

ALTERACOES = [
    ("Área de conferência ao lado de 'PREÇO ABAIXO DE 50%'", ANCORA_LEGENDA, BLOCO_CONFERENCIA),
    ("Atualização ao incluir/excluir linhas (alinhar)", ANCORA_ALINHAR, INSERCAO_ALINHAR),
    ("Atualização ao digitar/sair do campo (destacar_unitario)", ANCORA_DESTACAR, INSERCAO_DESTACAR),
]


def main():
    if not ARQUIVO.exists():
        print(f"ERRO: arquivo não encontrado: {ARQUIVO}")
        sys.exit(1)
    bruto = ARQUIVO.read_text(encoding="utf-8", newline="")
    crlf = "\r\n" in bruto
    texto = bruto.replace("\r\n", "\n")

    if MARCA in texto:
        print("Atualização já aplicada anteriormente. Nada a fazer.")
        return

    falhas = []
    for nome, ancora, _ in ALTERACOES:
        qtd = texto.count(ancora)
        if qtd != 1:
            falhas.append(f"- {nome}: trecho localizado {qtd} vez(es) (esperado: 1)")
    if falhas:
        print("ALTERAÇÕES NÃO APLICADAS. Trechos esperados não localizados:")
        print("\n".join(falhas))
        sys.exit(1)

    backup = ARQUIVO.with_name(f"{ARQUIVO.stem}_backup_{datetime.now():%Y%m%d_%H%M%S}.py")
    shutil.copy2(ARQUIVO, backup)
    print(f"Backup criado: {backup.name}")

    for nome, ancora, insercao in ALTERACOES:
        texto = texto.replace(ancora, ancora + insercao, 1)
        print(f"OK: {nome}")

    if crlf:
        texto = texto.replace("\n", "\r\n")
    ARQUIVO.write_text(texto, encoding="utf-8", newline="")
    print(f"Arquivo atualizado: {ARQUIVO.name}")


if __name__ == "__main__":
    main()
