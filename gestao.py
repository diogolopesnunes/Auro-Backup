import re
from uuid import UUID
from caixa import moeda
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
            dados = (campo("nome",150,True), campo("cpf",11,True), campo("email",254,True))
            senha = request.form.get("senha","")
            if not re.fullmatch(r"[0-9]{11}", dados[1]) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", dados[2]):
                abort(400,"Confira CPF e e-mail.")
            if (senha or not editar) and (len(senha)<8 or len(senha.encode())>72):
                abort(400,"Use uma senha de pelo menos 8 caracteres e até 72 bytes.")
            segredo = generate_password_hash(senha).decode() if senha else None
            try:
                if editar:
                    cur.execute("""UPDATE usuario SET nome=%s,cpf=%s,email=%s,
                                senha=coalesce(%s,senha) WHERE id_usuario=%s AND tipo=1""",
                                (*dados,segredo,request.form.get("id",type=int)))
                    if not cur.rowcount:
                        abort(404)
                else:
                    cur.execute("""INSERT INTO usuario(nome,cpf,email,senha,tipo,atendimento)
                                VALUES(%s,%s,%s,%s,1,true)""",(*dados,segredo))
            except UniqueViolation:
                abort(409,"CPF ou e-mail já cadastrado.")
            return redirect(request.path)
        cur.execute("SELECT id_usuario,nome,cpf,email,tipo,situacao FROM usuario WHERE tipo IN (1,2) OR atendimento ORDER BY lower(nome),id_usuario")
        return tela("administradores", contas=cur.fetchall())

    @app.post("/equipe/despesas")
    @equipe
    def registrar_despesa(cur):
        if g.funcionario["tipo"] != 2:
            abort(403)
        dia = data_valida(request.form.get("data"))
        valor = moeda(request.form.get("valor", ""))
        if valor <= 0:
            abort(400, "Informe um valor maior que zero.")
        try:
            operacao = str(UUID(request.form.get("operacao", "")))
        except ValueError:
            abort(400, "Operação inválida.")
        cur.execute("""INSERT INTO despesa(data,descricao,categoria,valor,operador,operacao)
                    VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT(operacao) DO NOTHING""",
                    (dia,campo("descricao",150,True),campo("categoria",40,True),valor,g.funcionario["id_usuario"],operacao))
        return redirect("/equipe/ganhos?dia=" + dia.isoformat())

    @app.get("/equipe/ganhos")
    @equipe
    def ganhos(cur):
        if g.funcionario["tipo"] != 2:
            abort(403)
        dia = data_valida(request.args["dia"]) if "dia" in request.args else datetime.now(fuso).date()
        cur.execute("""SELECT count(*) FILTER(WHERE venda) AS quantidade, coalesce(sum(valor),0) AS recebido FROM lancamento_caixa
                       WHERE (recebido_em AT TIME ZONE %s)::date=%s""",(fuso.key,dia))
        resumo = cur.fetchone()
        cur.execute("SELECT descricao,categoria,valor FROM despesa WHERE data=%s ORDER BY id_despesa DESC",(dia,))
        despesas = cur.fetchall()
        saidas = sum(d["valor"] for d in despesas)
        resumo.update(despesas=despesas, saidas=saidas, saldo=resumo["recebido"]-saidas)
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
