"""Instalação local do caixa. Executar a partir da raiz do repositório."""

import argparse
import getpass
import json
import os
import secrets
import sys
import webbrowser
from contextlib import closing
from pathlib import Path

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import make_dsn

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
PASTA = (
    Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / "ErisiaCaixa"
)


def instalar(config):
    if config.exists():
        raise SystemExit("O caixa já está configurado neste perfil.")
    porta = int(input("Porta do PostgreSQL [5432]: ").strip() or "5432")
    admin = (
        input("Usuário de instalação do PostgreSQL [postgres]: ").strip() or "postgres"
    )
    senha_admin = getpass.getpass("Senha desse usuário: ")
    senha = secrets.token_urlsafe(36)
    nome = "erisia_caixa_" + secrets.token_hex(4)
    dados = dict(host="127.0.0.1", port=porta, dbname=nome, user=nome, password=senha)
    with closing(
        psycopg2.connect(
            host="127.0.0.1",
            port=porta,
            dbname="postgres",
            user=admin,
            password=senha_admin,
        )
    ) as con:
        con.autocommit = True
        with con.cursor() as cur:
            cur.execute(
                sql.SQL("CREATE ROLE {} LOGIN PASSWORD %s").format(
                    sql.Identifier(nome)
                ),
                (senha,),
            )
            cur.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(nome), sql.Identifier(nome)
                )
            )
    with closing(psycopg2.connect(**dados)) as con, con, con.cursor() as cur:
        cur.execute((RAIZ / "database/definitivo.sql").read_text(encoding="utf-8"))
    PASTA.mkdir(parents=True, exist_ok=True, mode=0o700)
    with config.open("x", encoding="utf-8") as arq:
        os.chmod(config, 0o600)
        json.dump(
            dict(DATABASE_URL=make_dsn(**dados), SECRET_KEY=secrets.token_hex(32)), arq
        )
    print("Banco local criado:", nome)
    print("Cadastre o primeiro funcionário.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("acao", choices=("instalar", "funcionario", "iniciar"))
    acao = parser.parse_args().acao
    config = PASTA / "config.json"
    anterior = PASTA.with_name("AuroCaixa") / "config.json"
    if not config.exists() and anterior.is_file():
        config = anterior
    if acao == "instalar":
        instalar(config)
    if not config.exists():
        raise SystemExit("Execute Instalar-Caixa.cmd primeiro.")
    os.environ.update(json.loads(config.read_text(encoding="utf-8")))
    os.environ["ERISIA_LOCAL"] = "1"
    from main import app

    if acao in ("instalar", "funcionario"):
        with app.app_context():
            app.cli.main(args=["criar-funcionario"], prog_name="Erisia")
    else:
        from waitress.server import create_server

        server = create_server(app, host="127.0.0.1", port=8765)
        endereco = "http://127.0.0.1:8765/equipe/balcao"
        print("Caixa disponível em", endereco, flush=True)
        webbrowser.open(endereco)
        server.run()


if __name__ == "__main__":
    main()
