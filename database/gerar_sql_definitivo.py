"""Gera o SQL de instalação a partir do esquema PostgreSQL e das migrações."""
from pathlib import Path

pasta = Path(__file__).resolve().parent
arquivos = [pasta / "base.sql", *sorted((pasta / "migrations").glob("*.sql"))]
partes = [
    "-- Gerado por database/gerar_sql_definitivo.py.",
    "-- Execute uma vez em um banco PostgreSQL vazio.",
    "BEGIN;",
]
for arquivo in arquivos:
    linhas = arquivo.read_text(encoding="utf-8").strip().splitlines()
    if not linhas or linhas[0].strip() != "BEGIN;" or linhas[-1].strip() != "COMMIT;":
        raise ValueError(f"{arquivo.name} deve começar com BEGIN; e terminar com COMMIT;")
    partes.append(f"\n-- Origem: {arquivo.relative_to(pasta).as_posix()}\n" + "\n".join(linhas[1:-1]))
partes.append("\nCOMMIT;\n")
(pasta / "definitivo.sql").write_text("\n".join(partes), encoding="utf-8", newline="\n")
