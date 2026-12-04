import re
from decimal import Decimal
from flask import abort, g, redirect, request


def moeda(texto):
    if not re.fullmatch(r"[0-9]{1,16}([.,][0-9]{1,2})?", texto):
        abort(400, "Informe um valor com até duas casas decimais.")
    return Decimal(texto.replace(",", "."))


def recebido(cur, numero):
    cur.execute("SELECT coalesce(sum(valor),0) AS soma FROM pagamento WHERE id_comanda=%s", (numero,))
    return cur.fetchone()["soma"]


def receber(cur, numero, saldo):
    forma = request.form.get("forma")
    valor = moeda(request.form.get("valor", ""))
    if forma not in ("Pix", "Cartão", "Dinheiro") or not 0 < valor <= saldo:
        abort(400, "Confira a forma de pagamento, o valor e o saldo.")
    cur.execute("SELECT id_turno FROM turno WHERE fechamento IS NULL FOR SHARE")
    turno = cur.fetchone()
    if not turno:
        abort(409, "Abra um turno em Caixa antes de receber.")
    cur.execute("INSERT INTO pagamento(id_turno,id_comanda,forma,valor) VALUES (%s,%s,%s,%s)",
                (turno["id_turno"], numero, forma, valor))
    return f"Recebeu R$ {valor:.2f} em {forma}"


def registrar_caixa(app, equipe, tela):
    @app.route("/equipe/caixa", methods=["GET", "POST"])
    @equipe
    def caixa(cur):
        if request.method == "POST":
            usuario = g.funcionario["id_usuario"]
            if request.form.get("acao") == "abrir":
                cur.execute("INSERT INTO turno(aberto_por) VALUES (%s) ON CONFLICT DO NOTHING", (usuario,))
            elif request.form.get("acao") == "fechar":
                valores = [moeda(request.form.get(k,"")) for k in ("pix","cartao","dinheiro")]
                cur.execute("""SELECT id_turno FROM turno WHERE id_turno=%s AND fechamento IS NULL FOR UPDATE""",
                            (request.form.get("turno",type=int),))
                turno = cur.fetchone()
                if not turno:
                    abort(409, "Esse turno já foi encerrado.")
                cur.execute("SELECT count(*) AS n FROM pagamento WHERE id_turno=%s",(turno["id_turno"],))
                if cur.fetchone()["n"] != request.form.get("quantidade", type=int):
                    abort(409, "Entrou outro pagamento. Atualize e confira os totais.")
                cur.execute("""UPDATE turno SET fechamento=clock_timestamp(), fechado_por=%s,
                            pix=%s,cartao=%s,dinheiro=%s WHERE id_turno=%s""",(usuario,*valores,turno["id_turno"]))
            else:
                abort(400)
            return redirect(request.path)
        cur.execute("""SELECT t.*, count(p.id_pagamento) AS quantidade,
                    coalesce(sum(valor) FILTER(WHERE forma='Pix'),0) AS esperado_pix,
                    coalesce(sum(valor) FILTER(WHERE forma='Cartão'),0) AS esperado_cartao,
                    coalesce(sum(valor) FILTER(WHERE forma='Dinheiro'),0) AS esperado_dinheiro
                    FROM turno t LEFT JOIN pagamento p USING(id_turno)
                    GROUP BY t.id_turno ORDER BY t.id_turno DESC LIMIT 31""")
        return tela("caixa", turnos=cur.fetchall())
