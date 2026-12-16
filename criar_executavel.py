import argparse
from pathlib import Path
import subprocess
import sys
import tempfile


NOME_PROGRAMA = "GeradorCotacao"

MODULOS_LOCAIS = (
    "Cotacao",
    "Emails",
    "Mapa",
    "Mensagens",
    "AdjudicacaoOrdem",
    "caminhos",
)

RECURSOS_OPCIONAIS = (
    "config_padrao.json",
    "Ajuda.txt",
)


def gerar_executavel(pasta_projeto=None, *, arquivo_unico=False):
    if sys.platform != "win32":
        raise RuntimeError("Gere o executável em um computador Windows.")

    pasta = (
        Path(__file__).resolve().parent
        if pasta_projeto is None
        else Path(pasta_projeto).expanduser().resolve()
    )

    principal = pasta / f"{NOME_PROGRAMA}.py"
    dist = pasta / "dist"

    obrigatorios = [
        principal,
        *(pasta / f"{modulo}.py" for modulo in MODULOS_LOCAIS),
        pasta / "feriados.json",
        pasta / "assets" / "brasao_gdf.png",
    ]
    faltantes = [str(arquivo) for arquivo in obrigatorios if not arquivo.is_file()]

    if faltantes:
        raise FileNotFoundError(
            "Arquivos necessários não encontrados:\n- " + "\n- ".join(faltantes)
        )

    comando = [
        sys.executable, "-m", "PyInstaller",
        "--clean",
        "--onefile" if arquivo_unico else "--onedir",
        "--console",
        "--name", NOME_PROGRAMA,
        "--paths", str(pasta),
        "--distpath", str(dist),
    ]

    for modulo in MODULOS_LOCAIS:
        comando.extend(["--hidden-import", modulo])

    recursos = [
        (pasta / "feriados.json", "."),
        (pasta / "assets", "assets"),
    ]
    for nome in RECURSOS_OPCIONAIS:
        origem = pasta / nome
        if origem.is_file():
            recursos.append((origem, "."))

    # A origem é absoluta para não depender da pasta temporária do .spec.
    # Cada par origem:destino é passado como um único argumento.
    for origem, destino in recursos:
        comando.extend(["--add-data", f"{origem}:{destino}"])

    print(f"Pasta do projeto: {pasta}", flush=True)
    print(
        "Modo: " + ("arquivo único" if arquivo_unico else "pasta portátil"),
        flush=True,
    )

    with tempfile.TemporaryDirectory(prefix="cotacao_build_") as temporaria:
        comando.extend([
            "--workpath", str(Path(temporaria) / "build"),
            "--specpath", temporaria,
            str(principal),
        ])
        subprocess.run(comando, cwd=pasta, check=True)

    pasta_saida = dist if arquivo_unico else dist / NOME_PROGRAMA
    executavel = pasta_saida / f"{NOME_PROGRAMA}.exe"

    if not executavel.is_file():
        raise FileNotFoundError(f"Executável não encontrado: {executavel}")

    print(f"\nExecutável gerado em: {executavel}")
    if not arquivo_unico:
        print(f"Para distribuir, copie a pasta inteira: {pasta_saida}")

    return executavel


def main():
    parser = argparse.ArgumentParser(
        description="Gera o executável Windows do GeradorCotacao."
    )
    parser.add_argument(
        "--arquivo-unico",
        action="store_true",
        help="Gera um único .exe em vez da pasta portátil.",
    )
    parser.add_argument(
        "--projeto",
        type=Path,
        help="Pasta do projeto. O padrão é a pasta deste script.",
    )
    args = parser.parse_args()

    try:
        gerar_executavel(args.projeto, arquivo_unico=args.arquivo_unico)
    except subprocess.CalledProcessError as erro:
        print(
            f"\nFalha no PyInstaller (código {erro.returncode}). "
            "Confira as mensagens acima.",
            file=sys.stderr,
        )
        return 1
    except (OSError, RuntimeError) as erro:
        print(f"\nErro: {erro}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
