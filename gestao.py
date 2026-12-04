import re
from datetime import date
from decimal import Decimal

from flask import abort, g, redirect, request, Response
from flask_bcrypt import generate_password_hash
from fpdf import FPDF
from psycopg2.errors import UniqueViolation

from credito import valor_form


def data_valida(valor):
    try:
        return date.fromisoformat(valor)
    except (ValueError, TypeError):
        abort(400, "Data inválida.")


def pdf(titulo, linhas):
    doc = FPDF()
    doc.add_page()
    doc.set_font("Helvetica", "B", 16)
    doc.cell(0, 12, titulo, ln=1)
    doc.set_font("Helvetica", size=10)
    for linha in linhas:
        doc.multi_cell(0, 6, linha.encode("latin1", "replace").decode("latin1"))
    return Response(doc.output(dest="S").encode("latin1"), mimetype="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="relatorio-auro.pdf"'})


def registrar_gestao(app, equipe, tela, campo):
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

    @app.route("/equipe/financeiro", methods=["GET","POST"])
    @equipe
    def financeiro(cur):
        if g.funcionario["tipo"] not in (1,2):
            abort(403)
        if request.method == "POST":
            acao = request.form.get("acao")
            chave = request.form.get("id",type=int)
            if acao in ("editar_taxa","excluir_taxa"):
                cur.execute("SELECT id_taxa FROM credito_taxa WHERE id_taxa=%s FOR UPDATE",(chave,))
                if not cur.fetchone():
                    abort(404)
                cur.execute("SELECT 1 FROM credito_contrato WHERE id_taxa=%s LIMIT 1",(chave,))
                if cur.fetchone():
                    abort(409,"Taxa vinculada a contrato. Cadastre uma nova taxa.")
                if acao=="editar_taxa":
                    mensal=valor_form("taxa",4)
                    if mensal>=10000:
                        abort(400,"Taxa fora do intervalo.")
                    cur.execute("UPDATE credito_taxa SET mensal=%s,descricao=%s WHERE id_taxa=%s",
                                (mensal,campo("descricao",150),chave))
                else:
                    cur.execute("DELETE FROM credito_taxa WHERE id_taxa=%s",(chave,))
            elif acao=="estornar":
                cur.execute("""UPDATE credito_movimentacao SET estornada_em=now(),estornada_por=%s
                            WHERE id_movimentacao=%s AND estornada_em IS NULL""",(g.funcionario["id_usuario"],chave))
            elif acao=="editar":
                valor=valor_form("valor")
                natureza=request.form.get("natureza")
                if not valor or natureza not in ("Receita","Despesa"):
                    abort(400)
                cur.execute("""UPDATE credito_movimentacao SET tomador=%s,descricao=%s,data=%s,valor=%s,
                            natureza=%s,fixa=%s WHERE id_movimentacao=%s AND estornada_em IS NULL""",
                            (campo("tomador",120,True),campo("descricao",150,True),data_valida(request.form.get("data")),
                             valor,natureza,"fixa" in request.form,chave))
            else:
                abort(400)
            if not cur.rowcount:
                abort(404)
            return redirect(request.full_path)
        mes=request.args.get("mes") or date.today().strftime("%Y-%m")
        inicio=data_valida(mes+"-01")
        nome=request.args.get("tomador","").strip()
        cur.execute("""SELECT DISTINCT tomador FROM credito_extrato ORDER BY tomador""")
        nomes=[r["tomador"] for r in cur.fetchall()]
        cur.execute("""SELECT descricao,tomador,natureza,valor,fixa,data::text FROM credito_extrato
                    WHERE (%s='' OR lower(tomador)=lower(%s)) AND data < %s::date+interval '1 month'
                    AND (fixa OR data >= %s) ORDER BY data,tomador""",(nome,nome,inicio,inicio))
        linhas=cur.fetchall()
        receita=sum(r["valor"] for r in linhas if r["natureza"]=="Receita")
        despesa=sum(r["valor"] for r in linhas if r["natureza"]=="Despesa")
        if request.args.get("pdf")=="extrato":
            return pdf("Extrato "+mes,[f"{r['tomador']} | {r['data']} | {r['descricao']} | {r['natureza']} R$ {r['valor']}" for r in linhas]+[f"Receitas {receita:.2f} | Despesas {despesa:.2f} | Saldo {receita-despesa:.2f}"])
        if request.args.get("pdf")=="contratos":
            cur.execute("""SELECT c.tomador,c.id_contrato,c.criado,c.principal,count(*) AS quantidade,
                        sum(p.valor) AS total FROM credito_contrato c JOIN credito_parcela p USING(id_contrato)
                        WHERE (%s='' OR lower(c.tomador)=lower(%s)) GROUP BY c.id_contrato ORDER BY c.tomador,c.criado""",(nome,nome))
            return pdf("Emprestimos por tomador",[f"{r['tomador']} | #{r['id_contrato']} | {r['criado']} | Principal {r['principal']} | {r['quantidade']} parcelas | Total {r['total']}" for r in cur.fetchall()])
        cur.execute("""SELECT extract(month from m)::int AS mes,
                    coalesce(sum(valor) FILTER(WHERE natureza='Receita'),0) AS receita,
                    coalesce(sum(valor) FILTER(WHERE natureza='Despesa'),0) AS despesa
                    FROM generate_series(date_trunc('year',%s::date),date_trunc('year',%s::date)+interval '11 months',interval '1 month') m
                    LEFT JOIN credito_extrato e ON (fixa OR data>=m) AND data<m+interval '1 month'
                    AND (%s='' OR lower(tomador)=lower(%s)) GROUP BY m ORDER BY m""",(inicio,inicio,nome,nome))
        anual=cur.fetchall()
        cur.execute("SELECT id_taxa,descricao,mensal,inicio::date::text,encerrada_em::date::text FROM credito_taxa ORDER BY id_taxa DESC")
        return tela("financeiro",mes=mes,tomador=nome,nomes=nomes,linhas=linhas,receita=receita,despesa=despesa,anual=anual,taxas=cur.fetchall())
