from uuid import UUID
from decimal import Decimal, ROUND_HALF_UP

from flask import abort, g, redirect, request, url_for


def valor_form(nome, casas=2):
    try:
        valor = Decimal(request.form.get(nome, "").replace(",", "."))
        if valor.is_finite() and 0 <= valor < 10**10 and valor.as_tuple().exponent >= -casas:
            return valor
    except ArithmeticError:
        pass
    abort(400, "Confira o valor informado.")


def simular(principal, mensal, quantidade, saldo):
    if principal <= 0 or not quantidade or not 1 <= quantidade <= 120:
        abort(400, "Informe um valor positivo e entre 1 e 120 parcelas.")
    juros = mensal / 100
    pmt = principal / quantidade if not juros else principal * juros / (1 - (1 + juros) ** -quantidade)
    centavo = Decimal(".01")
    parcela = pmt.quantize(centavo, rounding=ROUND_HALF_UP)
    total = (pmt * quantidade).quantize(centavo, rounding=ROUND_HALF_UP)
    ultima = total - parcela * (quantidade - 1)
    if min(parcela, ultima) <= 0:
        abort(400, "Reduza a quantidade de parcelas para esse valor.")
    percentual = pmt * 100 / saldo if saldo else Decimal(100)
    return dict(parcela=parcela, ultima=ultima, total=total, quantidade=quantidade,
                comprometimento=round(percentual, 2), risco="Baixo" if percentual <= 20 else "Médio" if percentual <= 35 else "Alto")


def id_operacao():
    try:
        return str(UUID(request.form.get("operacao","")))
    except ValueError:
        abort(400,"Operação inválida.")


def registrar_credito(app, equipe, tela, campo):
    @app.route("/equipe/credito", methods=["GET", "POST"])
    @equipe
    def credito(cur):
        if g.funcionario["tipo"] not in (1, 2):
            abort(403, "Crédito disponível para administradores.")
        previa = None
        if request.method == "POST":
            acao = campo("acao", 20, True)
            if acao == "taxa":
                taxa = valor_form("taxa", 4)
                if taxa >= 10000:
                    abort(400, "Taxa fora do intervalo aceito.")
                cur.execute("LOCK TABLE credito_taxa IN SHARE ROW EXCLUSIVE MODE")
                cur.execute("UPDATE credito_taxa SET encerrada_em=now() WHERE encerrada_em IS NULL")
                cur.execute("INSERT INTO credito_taxa(mensal,funcionario,descricao) VALUES(%s,%s,%s)", (taxa,g.funcionario["id_usuario"],campo("descricao",150)))
                return redirect(url_for("credito"))
            if acao == "movimento":
                natureza = campo("natureza",7,True)
                valor = valor_form("valor")
                if natureza not in ("Receita","Despesa") or not valor:
                    abort(400,"Confira o tipo e o valor da movimentação.")
                from datetime import date
                try:
                    data = date.fromisoformat(campo("data",10,True))
                except ValueError:
                    abort(400,"Data inválida.")
                cur.execute("""INSERT INTO credito_movimentacao
                               (tomador,descricao,valor,natureza,fixa,data,funcionario,operacao)
                               VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(operacao) DO NOTHING""",
                            (campo("tomador",120,True),campo("descricao",150,True),valor,natureza,
                             "fixa" in request.form,data,g.funcionario["id_usuario"],id_operacao()))
                return redirect(url_for("credito"))
            if acao == "receber":
                cur.execute("""UPDATE credito_parcela SET pago_em=now(),recebido_por=%s
                               WHERE id_contrato=%s AND numero=%s AND pago_em IS NULL""",
                            (g.funcionario["id_usuario"],request.form.get("contrato",type=int),request.form.get("numero",type=int)))
                return redirect(url_for("credito"))
            if acao not in ("simular","contratar"):
                abort(400, "Operação inválida.")
        cur.execute("SELECT id_taxa,mensal FROM credito_taxa WHERE encerrada_em IS NULL ORDER BY id_taxa DESC LIMIT 1 FOR SHARE")
        taxa = cur.fetchone()
        if request.method == "POST":
            if not taxa:
                abort(400, "Cadastre a taxa mensal primeiro.")
            tomador = campo("tomador",120,True)
            if request.form.get("saldo","").strip():
                saldo = valor_form("saldo")
            else:
                cur.execute("""SELECT coalesce(sum(CASE WHEN natureza='Receita' THEN valor ELSE -valor END),0) AS saldo
                               FROM credito_extrato WHERE lower(tomador)=lower(%s)
                               AND data < date_trunc('month',CURRENT_DATE)+interval '1 month'
                               AND (fixa OR data>=date_trunc('month',CURRENT_DATE))""",(tomador,))
                saldo = max(Decimal(0),cur.fetchone()["saldo"])
            dados = dict(tomador=tomador, principal=valor_form("principal"),
                         saldo=saldo, quantidade=request.form.get("quantidade",type=int))
            previa = dict(**dados, id_taxa=taxa["id_taxa"], mensal=str(taxa["mensal"]))
            previa.update(simular(dados["principal"],taxa["mensal"],dados["quantidade"],dados["saldo"]))
            if acao == "contratar":
                if (request.form.get("id_taxa",type=int) != taxa["id_taxa"] or
                        request.form.get("mensal") != str(taxa["mensal"])):
                    abort(409, "A taxa mudou. Faça uma nova simulação.")
                operacao = id_operacao()
                cur.execute("""INSERT INTO credito_contrato(tomador,principal,saldo_mensal,id_taxa,funcionario,operacao)
                               VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(operacao) DO NOTHING RETURNING id_contrato""",
                            (dados["tomador"],dados["principal"],dados["saldo"],taxa["id_taxa"],g.funcionario["id_usuario"],operacao))
                linha = cur.fetchone()
                if linha:
                    cur.execute("""INSERT INTO credito_parcela(id_contrato,numero,vencimento,valor)
                                   SELECT %s,n,(date_trunc('month',CURRENT_DATE)+n*interval '1 month'+interval '6 days')::date,
                                   CASE WHEN n=%s THEN %s ELSE %s END FROM generate_series(1,%s) n""",
                                (linha["id_contrato"],dados["quantidade"],previa["ultima"],previa["parcela"],dados["quantidade"]))
                return redirect(url_for("credito"))
        cur.execute("""SELECT c.id_contrato,c.tomador,c.principal,t.mensal,p.numero,p.vencimento,p.valor,p.pago_em
                       FROM credito_contrato c JOIN credito_taxa t USING(id_taxa) JOIN credito_parcela p USING(id_contrato)
                       ORDER BY c.id_contrato DESC,p.numero""")
        parcelas = cur.fetchall()
        cur.execute("""SELECT id_movimentacao,tomador,descricao,valor,natureza,fixa,data FROM credito_movimentacao WHERE estornada_em IS NULL
                       ORDER BY data DESC,id_movimentacao DESC""")
        return tela("credito", taxa=taxa, previa=previa, parcelas=parcelas, movimentos=cur.fetchall())
