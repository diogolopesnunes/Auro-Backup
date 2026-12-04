import re
from datetime import date, datetime

from flask import abort, g, redirect, request
from flask_bcrypt import generate_password_hash
from psycopg2.errors import UniqueViolation



def data_valida(valor):
    try:
        return date.fromisoformat(valor)
    except (ValueError, TypeError):
        abort(400, "Data inválida.")


def registrar_gestao(app, equipe, tela, campo, fuso):
    @app.route("/equipe/pessoas", methods=["GET", "POST"])
    @app.route("/equipe/administradores", methods=["GET", "POST"])
    @equipe
    def administradores(cur):
        if g.funcionario["tipo"] != 2:
            abort(403)
        if request.method == "POST":
            editar = bool(request.form.get("id"))
            dados = (campo("nome",150,True), campo("cpf",11,True), campo("email",254,True),
                     data_valida(request.form.get("nascimento")))
            senha = request.form.get("senha","")
            if not re.fullmatch(r"[0-9]{11}", dados[1]) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", dados[2]):
                abort(400,"Confira CPF e e-mail.")
            if (senha or not editar) and (len(senha)<8 or len(senha.encode())>72):
                abort(400,"Use uma senha de pelo menos 8 caracteres e até 72 bytes.")
            segredo = generate_password_hash(senha).decode() if senha else None
            try:
                if editar:
                    cur.execute("""UPDATE usuario SET nome=%s,cpf=%s,email=%s,data_nascimento=%s,
                                senha=coalesce(%s,senha) WHERE id_usuario=%s AND tipo=1""",
                                (*dados,segredo,request.form.get("id",type=int)))
                    if not cur.rowcount:
                        abort(404)
                else:
                    cur.execute("""INSERT INTO usuario(nome,cpf,email,data_nascimento,senha,tipo,atendimento)
                                VALUES(%s,%s,%s,%s,%s,1,true)""",(*dados,segredo))
            except UniqueViolation:
                abort(409,"CPF ou e-mail já cadastrado.")
            return redirect(request.path)
        cur.execute("SELECT id_usuario,nome,cpf,email,data_nascimento::text FROM usuario WHERE tipo=1 ORDER BY nome")
        return tela("administradores", contas=cur.fetchall())

    @app.get("/equipe/ganhos")
    @equipe
    def ganhos(cur):
        if g.funcionario["tipo"] != 2:
            abort(403)
        dia = data_valida(request.args["dia"]) if "dia" in request.args else datetime.now(fuso).date()
        cur.execute("""SELECT count(*) FILTER(WHERE venda) AS quantidade, coalesce(sum(valor),0) AS recebido FROM lancamento_caixa
                       WHERE (recebido_em AT TIME ZONE %s)::date=%s""",(fuso.key,dia))
        resumo = cur.fetchone()
        inicio = data_valida(request.args.get("inicio", dia.isoformat()))
        fim = data_valida(request.args.get("fim", dia.isoformat()))
        if inicio > fim:
            abort(400,"Confira o período.")
        cur.execute("""SELECT p.nome,sum(i.quantidade) AS unidades,sum(i.quantidade*i.unitario) AS vendas
                       FROM comanda_item i JOIN comanda c USING(id_comanda) JOIN produto p USING(id_produto)
                       WHERE c.situacao='Fechada' AND (c.fechamento AT TIME ZONE %s)::date BETWEEN %s AND %s
                       GROUP BY p.id_produto ORDER BY unidades DESC,vendas DESC,p.nome""",(fuso.key,inicio,fim))
        return tela("ganhos", dia=dia.isoformat(), inicio=inicio.isoformat(), fim=fim.isoformat(),
                    produtos=cur.fetchall(), **resumo)
