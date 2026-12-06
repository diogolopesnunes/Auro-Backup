import re
from uuid import UUID
from decimal import Decimal
from flask import abort, g, redirect, request


def moeda(texto):
    if not re.fullmatch(r"[0-9]{1,16}([.,][0-9]{1,2})?", texto):
        abort(400, "Informe um valor com até duas casas decimais.")
    return Decimal(texto.replace(",", "."))


def recebido(cur, numero):
    cur.execute("SELECT coalesce(sum(valor),0) AS soma FROM lancamento_caixa WHERE id_comanda=%s", (numero,))
    return cur.fetchone()["soma"]


def receber(cur, numero, saldo):
    forma = request.form.get("forma")
    valor = moeda(request.form.get("valor", ""))
    if forma not in ("Pix", "Cartão", "Dinheiro") or not 0 < valor <= saldo:
        abort(400, "Confira a forma de pagamento, o valor e o saldo.")
    turno = turno_aberto(cur)
    cur.execute("INSERT INTO pagamento(id_turno,id_comanda,forma,valor) VALUES (%s,%s,%s,%s)",
                (turno, numero, forma, valor))
    return f"Recebeu R$ {valor:.2f} em {forma}"


def turno_aberto(cur):
    while True:
        cur.execute("SELECT id_turno FROM turno WHERE fechamento IS NULL FOR SHARE")
        aberto = cur.fetchone()
        if aberto:
            return aberto["id_turno"]
        # O índice único de caixa aberto arbitra dois primeiros recebimentos simultâneos.
        cur.execute("""INSERT INTO turno(aberto_por,fundo) VALUES (%s,0)
                       ON CONFLICT DO NOTHING RETURNING id_turno""", (g.funcionario["id_usuario"],))
        novo = cur.fetchone()
        if novo:
            return novo["id_turno"]



def registrar_caixa(app, equipe, tela):
    @app.route("/equipe/caixa", methods=["GET", "POST"])
    @equipe
    def caixa(cur):
        if request.method == "POST":
            usuario = g.funcionario["id_usuario"]
            if request.form.get("acao") == "abrir":
                cur.execute("INSERT INTO turno(aberto_por,fundo) VALUES (%s,%s) ON CONFLICT DO NOTHING", (usuario,moeda(request.form.get("fundo","0"))))
                if not cur.rowcount:
                    abort(409, "O caixa já está aberto. Confira o fundo e registre o troco como reforço, se necessário.")
            elif request.form.get("acao") in ("reforco","retirada"):
                turno=turno_aberto(cur)
                valor=moeda(request.form.get("valor",""))
                motivo=request.form.get("motivo","").strip()
                if turno!=request.form.get("turno",type=int) or not valor or not 1<=len(motivo)<=200:
                    abort(400,"Atualize o caixa e confira o motivo e o valor.")
                try:
                    chave=str(UUID(request.form.get("operacao","")))
                except ValueError:
                    abort(400,"Operação inválida.")
                cur.execute("""INSERT INTO movimento_gaveta(id_turno,operador,motivo,valor,operacao)
                            VALUES(%s,%s,%s,%s,%s) ON CONFLICT(operacao) DO NOTHING""",
                            (turno,usuario,motivo,valor if request.form["acao"]=="reforco" else -valor,chave))
            elif request.form.get("acao") == "fechar":
                valores = [moeda(request.form.get(k,"")) for k in ("pix","cartao","dinheiro")]
                cur.execute("""SELECT id_turno FROM turno WHERE id_turno=%s AND fechamento IS NULL FOR UPDATE""",
                            (request.form.get("turno",type=int),))
                turno = cur.fetchone()
                if not turno:
                    abort(409, "Esse caixa já foi fechado.")
                cur.execute("SELECT (SELECT count(*) FROM lancamento_caixa WHERE id_turno=%s)+(SELECT count(*) FROM movimento_gaveta WHERE id_turno=%s) AS n",(turno["id_turno"],turno["id_turno"]))
                if cur.fetchone()["n"] != request.form.get("quantidade", type=int):
                    abort(409, "Entrou outro pagamento. Atualize e confira os totais.")
                cur.execute("""UPDATE turno SET fechamento=clock_timestamp(), fechado_por=%s,
                            pix=%s,cartao=%s,dinheiro=%s WHERE id_turno=%s""",(usuario,*valores,turno["id_turno"]))
            else:
                abort(400)
            return redirect(request.path)
        cur.execute("""SELECT t.*, count(p.valor)+(SELECT count(*) FROM movimento_gaveta m WHERE m.id_turno=t.id_turno) AS quantidade,
                    coalesce(sum(valor) FILTER(WHERE forma='Pix'),0) AS esperado_pix,
                    coalesce(sum(valor) FILTER(WHERE forma='Cartão'),0) AS esperado_cartao,
                    coalesce(sum(valor) FILTER(WHERE forma='Dinheiro'),0) + t.fundo + coalesce((SELECT sum(m.valor) FROM movimento_gaveta m WHERE m.id_turno=t.id_turno),0) AS esperado_dinheiro
                    FROM turno t LEFT JOIN lancamento_caixa p USING(id_turno)
                    GROUP BY t.id_turno ORDER BY t.id_turno DESC LIMIT 31""")
        turnos=cur.fetchall()
        cur.execute("""SELECT m.id_turno,m.valor,m.motivo,m.data,u.nome FROM movimento_gaveta m
                    JOIN usuario u ON u.id_usuario=m.operador WHERE id_turno=ANY(%s::bigint[]) ORDER BY m.id_movimento DESC""",
                    ([t["id_turno"] for t in turnos],))
        return tela("caixa", turnos=turnos, movimentos=cur.fetchall())
