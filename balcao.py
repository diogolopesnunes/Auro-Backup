from uuid import uuid4
from varejo import catalogo, iniciar_operacao, concluir
from flask import abort, g, session, redirect, request, url_for
from caixa import moeda, recebido, turno_aberto

FORMAS = ("Pix","Cartão","Dinheiro")


def registrar_balcao(app, equipe, tela, evento, campo):
    @app.route("/equipe/balcao", methods=["GET","POST"])
    @equipe
    def balcao(cur):
        if request.method == "GET":
            return tela("balcao", produtos=catalogo(cur), operador=g.funcionario["id_usuario"])
        repetida=iniciar_operacao(cur)
        if repetida:
            session["pdv_confirmado"]=request.form["operacao"]
            return repetida
        turno = turno_aberto(cur)
        forma = campo("forma",10,True)
        if forma not in FORMAS:
            abort(400)
        cur.execute("INSERT INTO comanda(cliente,id_funcionario) VALUES ('Balcão',%s) RETURNING id_comanda",
                    (g.funcionario["id_usuario"],))
        numero = cur.fetchone()["id_comanda"]
        total = 0
        for chave in sorted(request.form):
            if not chave.startswith("q_"):
                continue
            qtd = request.form.get(chave,type=int)
            if qtd is None or not 1 <= qtd <= 9999 or not chave[2:].isdigit():
                abort(400,"Confira a quantidade.")
            cur.execute("""INSERT INTO comanda_item(id_comanda,id_produto,nome,unitario,quantidade)
                        SELECT %s,id_produto,concat_ws(' · ',nome,nullif(variacao,'')),preco,%s FROM produto WHERE id_produto=%s AND ativo
                        RETURNING quantidade*unitario AS subtotal""",(numero,qtd,chave[2:]))
            linha = cur.fetchone()
            if not linha:
                abort(409,"Produto indisponível.")
            total += linha["subtotal"]
        if total <= 0 or total != moeda(request.form.get("total","")):
            abort(409,"Confira os produtos e o preço atualizado.")
        if forma=="Dinheiro" and request.form.get("entregue") and moeda(request.form["entregue"])<total:
            abort(400,"O dinheiro entregue é insuficiente.")
        cur.execute("INSERT INTO pagamento(id_turno,id_comanda,forma,valor) VALUES (%s,%s,%s,%s)",(turno,numero,forma,total))
        cur.execute("UPDATE comanda SET situacao='Fechada',fechamento=clock_timestamp(),pago=%s WHERE id_comanda=%s",(total,numero))
        evento(cur,numero,"Venda no balcão · "+forma)
        session["pdv_confirmado"]=request.form["operacao"]
        return concluir(cur,url_for("detalhe",numero=numero))

    @app.post("/equipe/comandas/<int:numero>/transferir")
    @equipe
    def transferir(cur,numero):
        destino = request.form.get("destino",type=int)
        qtd = request.form.get("quantidade",type=int)
        if not destino or destino==numero or not qtd or qtd<1:
            abort(400,"Confira a quantidade e a comanda de destino.")
        cur.execute("""SELECT id_comanda FROM comanda WHERE id_comanda IN (%s,%s) AND situacao='Aberta'
                    ORDER BY id_comanda FOR UPDATE""",(numero,destino))
        if len(cur.fetchall())!=2:
            abort(409,"As duas comandas precisam estar abertas.")
        cur.execute("SELECT * FROM comanda_item WHERE id_comanda=%s AND id_comanda_item=%s",(numero,request.form.get("item",type=int)))
        i=cur.fetchone()
        if not i or qtd>i["quantidade"]:
            abort(409,"Quantidade indisponível.")
        cur.execute("SELECT sum(unitario*quantidade) AS total FROM comanda_item WHERE id_comanda=%s",(numero,))
        if cur.fetchone()["total"]-qtd*i["unitario"] < recebido(cur,numero):
            abort(409,"A transferência reduziria o consumo abaixo do valor pago.")
        cur.execute("""INSERT INTO comanda_item(id_comanda,id_produto,nome,unitario,quantidade) VALUES(%s,%s,%s,%s,%s)
                    ON CONFLICT(id_comanda,id_produto,unitario) DO UPDATE SET quantidade=comanda_item.quantidade+excluded.quantidade
                    WHERE comanda_item.quantidade+excluded.quantidade<=9999""",(destino,i["id_produto"],i["nome"],i["unitario"],qtd))
        if not cur.rowcount:
            abort(409,"Quantidade máxima no destino.")
        if qtd==i["quantidade"]:
            cur.execute("DELETE FROM comanda_item WHERE id_comanda_item=%s",(i["id_comanda_item"],))
        else:
            cur.execute("UPDATE comanda_item SET quantidade=quantidade-%s WHERE id_comanda_item=%s",(qtd,i["id_comanda_item"]))
        descricao=f"Transferiu {qtd} × {i['nome']} da comanda #{numero} para #{destino}"
        evento(cur,numero,descricao)
        evento(cur,destino,descricao,str(uuid4()))
        return redirect(url_for("detalhe",numero=numero))

    @app.post("/equipe/comandas/<int:numero>/ajustar")
    @equipe
    def ajustar(cur,numero):
        cur.execute("SELECT situacao FROM comanda WHERE id_comanda=%s FOR UPDATE",(numero,))
        if not cur.fetchone():
            abort(404)
        turno=turno_aberto(cur)
        cur.execute("SELECT * FROM pagamento_atual WHERE id_comanda=%s AND id_pagamento=%s",(numero,request.form.get("pagamento",type=int)))
        p=cur.fetchone()
        if not p or p["restante"]<=0 or p["forma_atual"] not in FORMAS:
            abort(409,"Pagamento indisponível para ajuste.")
        motivo=campo("motivo",200,True)
        nova=request.form.get("forma")
        if nova=="devolver":
            if not request.form.get("confirmado"):
                abort(400,"Confirme a devolução ao cliente.")
            valor=moeda(request.form.get("valor",""))
            if not 0<valor<=p["restante"]:
                abort(400,"Confira o valor a devolver.")
            nova=None
        else:
            if nova not in FORMAS or nova==p["forma_atual"] or turno!=p["id_turno"]:
                abort(409,"Escolha uma forma diferente antes de fechar o caixa do pagamento.")
            valor=p["restante"]
        cur.execute("""INSERT INTO ajuste_pagamento(id_pagamento,id_turno,operador,motivo,anterior,nova,valor)
                    VALUES(%s,%s,%s,%s,%s,%s,%s)""",(p["id_pagamento"],turno,g.funcionario["id_usuario"],motivo,p["forma_atual"],nova,valor))
        descricao = f"Corrigiu {p['forma_atual']} para {nova}" if nova else f"Registrou devolução em {p['forma_atual']}"
        evento(cur,numero,f"{descricao} · R$ {valor:.2f} · {motivo}")
        return redirect(url_for("detalhe",numero=numero))
