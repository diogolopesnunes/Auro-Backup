"""Operações de varejo da equipe. Cada requisição usa a transação do decorador equipe."""

import calendar
import csv
import io
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import barcode
from barcode.writer import SVGWriter
from flask import Response, abort, g, redirect, request, url_for
from psycopg2.errors import UniqueViolation

from caixa import moeda, turno_aberto
from gestao import data_valida


def inteiro(nome, minimo=1, maximo=999999):
    valor = request.form.get(nome, type=int)
    if valor is None or not minimo <= valor <= maximo:
        abort(400, f"Confira o campo {nome}.")
    return valor


def iniciar_operacao(cur):
    try:
        chave = str(UUID(request.form.get("operacao", "")))
    except ValueError:
        abort(400, "Reabra o formulário.")
    cur.execute(
        """INSERT INTO operacao_loja(operacao,operador) VALUES(%s,%s)
                   ON CONFLICT DO NOTHING""",
        (chave, g.funcionario["id_usuario"]),
    )
    if not cur.rowcount:
        cur.execute(
            "SELECT destino FROM operacao_loja WHERE operacao=%s AND operador=%s",
            (chave, g.funcionario["id_usuario"]),
        )
        anterior = cur.fetchone()
        if anterior and anterior["destino"]:
            return redirect(anterior["destino"])
        abort(409, "Operação já registrada.")
    return None


def concluir(cur, destino):
    cur.execute(
        "UPDATE operacao_loja SET destino=%s WHERE operacao=%s",
        (destino, request.form["operacao"]),
    )
    return redirect(destino)


def catalogo(cur):
    cur.execute("""SELECT p.id_produto,p.nome,p.preco,p.sku,p.modelo,p.variacao,p.minimo,p.custo,p.codigo_barras,
                   e.saldo,coalesce((SELECT json_object_agg(c.codigo,c.unidades) FROM codigo_produto c
                   WHERE c.id_produto=p.id_produto),'{}') AS codigos
                   FROM produto p JOIN estoque_produto_atual e USING(id_produto) WHERE p.ativo ORDER BY p.nome,p.variacao""")
    return cur.fetchall()


def mover(cur, produto, quantidade, motivo, venda=None):
    cur.execute(
        """INSERT INTO movimento_estoque(id_produto,quantidade,motivo,operador,id_comanda)
                   VALUES(%s,%s,%s,%s,%s)""",
        (produto, quantidade, motivo, g.funcionario["id_usuario"], venda),
    )


def produto_ativo(cur):
    cur.execute(
        "SELECT * FROM produto WHERE id_produto=%s AND ativo FOR UPDATE",
        (inteiro("produto"),),
    )
    produto = cur.fetchone()
    if not produto:
        abort(409, "Produto indisponível.")
    return produto


def movimento_gaveta(cur, valor, motivo):
    cur.execute(
        """INSERT INTO movimento_gaveta(id_turno,operador,motivo,valor,operacao)
                   VALUES(%s,%s,%s,%s,%s)""",
        (turno_aberto(cur), g.funcionario["id_usuario"], motivo, valor, str(uuid4())),
    )


def registrar_varejo(app, equipe, tela, campo, fuso):
    @app.route("/equipe/estoque", methods=["GET", "POST"])
    @equipe
    def estoque(cur):
        if request.method == "POST":
            repetida = iniciar_operacao(cur)
            if repetida:
                return repetida
            acao = request.form.get("acao")
            try:
                if acao == "inventario":
                    campos = sorted(k for k in request.form if k.startswith("contado_"))
                    if not campos:
                        abort(400, "Leia pelo menos um produto.")
                    for chave in campos:
                        id_texto = chave.removeprefix("contado_")
                        if not id_texto.isdecimal():
                            abort(400)
                        cur.execute(
                            "SELECT id_produto FROM produto WHERE id_produto=%s AND ativo FOR UPDATE",
                            (int(id_texto),),
                        )
                        if not cur.fetchone():
                            abort(409, "Produto indisponível.")
                        cur.execute(
                            "SELECT saldo FROM estoque_produto_atual WHERE id_produto=%s",
                            (int(id_texto),),
                        )
                        saldo = cur.fetchone()["saldo"]
                        if saldo != request.form.get("base_" + id_texto, type=int):
                            abort(
                                409,
                                "O estoque mudou durante a contagem. Atualize e reconte.",
                            )
                        mover(
                            cur,
                            int(id_texto),
                            inteiro(chave, 0) - saldo,
                            "Inventário parcial",
                        )
                elif acao == "importar":
                    arquivo = request.files.get("arquivo")
                    if not arquivo:
                        abort(400, "Selecione um CSV.")
                    try:
                        linhas = csv.DictReader(
                            io.StringIO(arquivo.read().decode("utf-8-sig")),
                            delimiter=";",
                        )
                        if not {"nome", "preco", "sku"}.issubset(
                            linhas.fieldnames or []
                        ):
                            abort(400, "Use o cabeçalho nome;preco;sku.")
                        for n, linha in enumerate(linhas, 2):
                            nome, sku = (
                                str(linha.get(k) or "").strip() for k in ("nome", "sku")
                            )
                            if not 0 < len(nome) <= 120 or not 0 < len(sku) <= 64:
                                abort(400, f"Nome ou SKU inválido na linha {n}.")
                            cur.execute(
                                "INSERT INTO produto(nome,preco,sku) VALUES(%s,%s,%s)",
                                (nome, moeda(linha.get("preco") or ""), sku),
                            )
                    except UnicodeError:
                        abort(400, "Salve o CSV em UTF-8.")
                else:
                    if acao == "criar":
                        cur.execute(
                            "INSERT INTO produto(nome,preco) VALUES(%s,%s) RETURNING *",
                            (
                                campo("nome", 120, True),
                                moeda(request.form.get("preco", "")),
                            ),
                        )
                        p = cur.fetchone()
                    else:
                        p = produto_ativo(cur)
                    ident = p["id_produto"]
                    if acao in ("criar", "ficha"):
                        cur.execute(
                            """UPDATE produto SET sku=%s,modelo=%s,variacao=%s,custo=%s,minimo=%s WHERE id_produto=%s""",
                            (
                                campo("sku", 64) or None,
                                campo("modelo", 120),
                                campo("variacao", 80),
                                moeda(request.form["custo"])
                                if request.form.get("custo")
                                else None,
                                inteiro("minimo", 0),
                                ident,
                            ),
                        )
                    if acao == "codigo" or (
                        acao == "criar" and request.form.get("codigo")
                    ):
                        if (
                            not campo("codigo", 80, True).isascii()
                            or not campo("codigo", 80, True).isprintable()
                            or campo("codigo", 80, True).startswith("@")
                        ):
                            abort(400, "Use um código ASCII imprimível sem @ inicial.")
                        cur.execute(
                            "INSERT INTO codigo_produto(codigo,id_produto,unidades) VALUES(%s,%s,%s)",
                            (
                                campo("codigo", 80, True),
                                ident,
                                inteiro("unidades", 1, 9999),
                            ),
                        )
                    elif acao in ("contar", "entrada", "perda"):
                        qtd = inteiro("quantidade", 0 if acao == "contar" else 1)
                        if acao == "contar":
                            cur.execute(
                                "SELECT saldo FROM estoque_produto_atual WHERE id_produto=%s",
                                (ident,),
                            )
                            qtd -= cur.fetchone()["saldo"]
                        mover(
                            cur,
                            ident,
                            -qtd if acao == "perda" else qtd,
                            acao + " · " + campo("motivo", 150, True),
                        )
                    elif acao not in ("criar", "ficha"):
                        abort(400)
            except UniqueViolation:
                abort(409, "Código ou SKU já utilizado. A operação foi desfeita.")
            return concluir(cur, request.path)
        produtos = catalogo(cur)
        cur.execute("""SELECT m.*,p.nome,u.nome AS responsavel FROM movimento_estoque m JOIN produto p USING(id_produto)
                       JOIN usuario u ON u.id_usuario=m.operador ORDER BY id_movimento DESC LIMIT 200""")
        return tela(
            "estoque",
            produtos=produtos,
            movimentos=cur.fetchall(),
            codigo=request.args.get("codigo", "")[:80],
        )

    @app.get("/equipe/etiqueta/<int:produto>")
    @equipe
    def etiqueta(cur, produto):
        cur.execute("SELECT id_produto FROM produto WHERE id_produto=%s", (produto,))
        if not cur.fetchone():
            abort(404)
        cur.execute(
            "SELECT codigo FROM codigo_produto WHERE id_produto=%s AND unidades=1 ORDER BY principal DESC,codigo LIMIT 1",
            (produto,),
        )
        linha = cur.fetchone()
        if linha:
            codigo = linha["codigo"]
        else:
            # A etiqueta interna também é reconhecida pelo PDV sem gravar num GET.
            codigo = "@" + str(produto)
        return Response(
            barcode.get("code128", codigo, writer=SVGWriter()).render(),
            mimetype="image/svg+xml",
        )

    @app.route("/equipe/compras", methods=["GET", "POST"])
    @equipe
    def compras(cur):
        if request.method == "POST":
            repetida = iniciar_operacao(cur)
            if repetida:
                return repetida
            qtd = inteiro("quantidade")
            if request.form.get("acao") == "pedir":
                p = produto_ativo(cur)
                cur.execute(
                    """INSERT INTO fornecedor(nome) VALUES(%s) ON CONFLICT(nome) DO UPDATE SET nome=excluded.nome RETURNING id_fornecedor""",
                    (campo("fornecedor", 120, True),),
                )
                fornecedor = cur.fetchone()["id_fornecedor"]
                cur.execute(
                    "INSERT INTO pedido_compra(id_fornecedor,id_produto,pedido,custo) VALUES(%s,%s,%s,%s)",
                    (
                        fornecedor,
                        p["id_produto"],
                        qtd,
                        moeda(request.form.get("custo", "")),
                    ),
                )
            elif request.form.get("acao") == "receber":
                cur.execute(
                    """UPDATE pedido_compra SET recebido=recebido+%s WHERE id_pedido=%s AND recebido+%s<=pedido RETURNING *""",
                    (qtd, inteiro("pedido"), qtd),
                )
                pedido = cur.fetchone()
                if not pedido:
                    abort(409, "Quantidade superior ao saldo do pedido.")
                cur.execute(
                    "UPDATE produto SET custo=%s WHERE id_produto=%s",
                    (pedido["custo"], pedido["id_produto"]),
                )
                descricao = "Recebimento do pedido #" + str(pedido["id_pedido"])
                mover(cur, pedido["id_produto"], qtd, descricao)
                if pedido["custo"]:
                    cur.execute(
                        "INSERT INTO titulo_loja(descricao,vencimento,valor,conta) VALUES(%s,%s,%s,'Banco')",
                        (
                            descricao,
                            data_valida(request.form.get("vencimento")),
                            -qtd * pedido["custo"],
                        ),
                    )
            else:
                abort(400)
            return concluir(cur, request.path)
        produtos = catalogo(cur)
        cur.execute("""SELECT c.*,f.nome AS fornecedor,p.nome FROM pedido_compra c JOIN fornecedor f USING(id_fornecedor)
                       JOIN produto p USING(id_produto) ORDER BY id_pedido DESC""")
        return tela("compras", produtos=produtos, pedidos=cur.fetchall())

    @app.route("/equipe/financeiro", methods=["GET", "POST"])
    @equipe
    def financeiro(cur):
        hoje = datetime.now(fuso).date()
        if request.method == "POST":
            repetida = iniciar_operacao(cur)
            if repetida:
                return repetida
            acao = request.form.get("acao")
            if acao == "baixar":
                taxa = moeda(request.form.get("taxa") or "0")
                cur.execute(
                    """UPDATE titulo_loja SET baixa=%s,taxa=%s WHERE id_titulo=%s AND baixa IS NULL
                               AND (%s=0 OR valor>=%s) RETURNING *""",
                    (hoje, taxa, inteiro("titulo"), taxa, taxa),
                )
                t = cur.fetchone()
                if not t:
                    abort(409, "Confira a taxa e se a conta está em aberto.")
                if t["conta"] == "Gaveta" and t["valor"] != taxa:
                    movimento_gaveta(cur, t["valor"] - taxa, t["descricao"])
            elif acao == "previsao":
                taxa = moeda(request.form.get("taxa") or "0")
                cur.execute(
                    """UPDATE titulo_loja SET vencimento=%s,taxa=%s WHERE id_titulo=%s AND baixa IS NULL
                               AND (%s=0 OR valor>=%s)""",
                    (
                        data_valida(request.form.get("vencimento")),
                        taxa,
                        inteiro("titulo"),
                        taxa,
                        taxa,
                    ),
                )
                if not cur.rowcount:
                    abort(409, "Confira a taxa e o vencimento da conta em aberto.")
            elif acao in ("pagar", "receber", "transferir"):
                valor = moeda(request.form.get("valor", ""))
                conta = request.form.get("conta")
                if not valor or conta not in ("Banco", "Gaveta"):
                    abort(400)
                desc = campo("descricao", 150, True)
                if acao == "transferir":
                    banco = valor if conta == "Gaveta" else -valor
                    movimento_gaveta(cur, -banco, "Transferência · " + desc)
                    cur.execute(
                        "INSERT INTO titulo_loja(descricao,vencimento,baixa,valor,conta) VALUES(%s,%s,%s,%s,'Banco')",
                        ("Transferência · " + desc, hoje, hoje, banco),
                    )
                else:
                    dia = data_valida(request.form.get("vencimento"))
                    parcelas = inteiro("parcelas", 1, 120)
                    centavos = int(valor * 100)
                    if centavos < parcelas:
                        abort(
                            400, "Total insuficiente para essa quantidade de parcelas."
                        )
                    for i in range(parcelas):
                        ano, mes = divmod(dia.year * 12 + dia.month - 1 + i, 12)
                        venc = date(
                            ano,
                            mes + 1,
                            min(dia.day, calendar.monthrange(ano, mes + 1)[1]),
                        )
                        parte = (
                            Decimal(centavos // parcelas + (i < centavos % parcelas))
                            / 100
                        )
                        cur.execute(
                            "INSERT INTO titulo_loja(descricao,vencimento,valor,conta) VALUES(%s,%s,%s,%s)",
                            (
                                f"{desc} ({i + 1}/{parcelas})",
                                venc,
                                -parte if acao == "pagar" else parte,
                                conta,
                            ),
                        )
            else:
                abort(400)
            return concluir(cur, request.path)
        inicio = data_valida(
            request.args.get("inicio", hoje.replace(day=1).isoformat())
        )
        fim = data_valida(
            request.args.get(
                "fim",
                hoje.replace(
                    day=calendar.monthrange(hoje.year, hoje.month)[1]
                ).isoformat(),
            )
        )
        if inicio > fim:
            abort(400, "Confira o período.")
        cur.execute(
            "SELECT * FROM titulo_loja WHERE baixa IS NULL ORDER BY vencimento,id_titulo"
        )
        pendentes = cur.fetchall()
        cur.execute(
            "SELECT * FROM fluxo_loja WHERE dia BETWEEN %s AND %s ORDER BY dia,descricao",
            (inicio, fim),
        )
        return tela(
            "financeiro",
            pendentes=pendentes,
            fluxo=cur.fetchall(),
            inicio=inicio.isoformat(),
            fim=fim.isoformat(),
        )

    @app.post("/equipe/comandas/<int:numero>/troca")
    @equipe
    def troca(cur, numero):
        repetida = iniciar_operacao(cur)
        if repetida:
            return repetida
        cur.execute(
            "SELECT id_comanda FROM comanda WHERE id_comanda=%s AND situacao='Fechada' FOR UPDATE",
            (numero,),
        )
        if not cur.fetchone():
            abort(409, "Selecione uma venda fechada.")
        cur.execute(
            """SELECT i.*,i.quantidade-coalesce((SELECT sum(d.quantidade) FROM devolucao d
                       WHERE d.id_comanda_item=i.id_comanda_item),0) AS disponivel
                       FROM comanda_item i WHERE i.id_comanda_item=%s AND i.id_comanda=%s""",
            (inteiro("item"), numero),
        )
        item = cur.fetchone()
        qtd = inteiro("quantidade")
        if not item or qtd > item["disponivel"]:
            abort(409, "Quantidade já devolvida ou indisponível.")
        motivo = campo("motivo", 150, True)
        revendivel = request.form.get("destino") == "estoque"
        if request.form.get("destino") not in ("estoque", "avaria"):
            abort(400)
        turno = turno_aberto(cur)
        valor = item["unitario"] * qtd
        restante = valor
        cur.execute(
            "SELECT * FROM pagamento_atual WHERE id_comanda=%s AND restante>0 ORDER BY id_pagamento",
            (numero,),
        )
        pagamentos = cur.fetchall()
        nova = None
        total_novo = Decimal(0)
        if request.form.get("produto"):
            p = produto_ativo(cur)
            unidades = inteiro("unidades", 1, 9999)
            total_novo = p["preco"] * unidades
            if total_novo != moeda(request.form.get("total_novo", "")):
                abort(409, "Preço alterado. Confira a diferença.")
            cur.execute(
                "INSERT INTO comanda(cliente,id_funcionario) VALUES(%s,%s) RETURNING id_comanda",
                (f"Troca da venda #{numero}", g.funcionario["id_usuario"]),
            )
            nova = cur.fetchone()["id_comanda"]
            cur.execute(
                "INSERT INTO comanda_item(id_comanda,id_produto,nome,unitario,quantidade) VALUES(%s,%s,%s,%s,%s)",
                (
                    nova,
                    p["id_produto"],
                    " · ".join(filter(None, (p["nome"], p["variacao"]))),
                    p["preco"],
                    unidades,
                ),
            )
        a_pagar = total_novo
        for pagamento in pagamentos:
            if restante <= 0:
                break
            forma = pagamento["forma_atual"]
            if forma == "Legado":
                abort(409, "Venda migrada sem forma de pagamento conhecida.")
            parte = min(restante, pagamento["restante"])
            cur.execute(
                """INSERT INTO ajuste_pagamento(id_pagamento,id_turno,operador,motivo,anterior,valor)
                           VALUES(%s,%s,%s,%s,%s,%s)""",
                (
                    pagamento["id_pagamento"],
                    turno,
                    g.funcionario["id_usuario"],
                    motivo,
                    forma,
                    parte,
                ),
            )
            restante -= parte
            credito = min(a_pagar, parte)
            if credito:
                cur.execute(
                    "INSERT INTO pagamento(id_turno,id_comanda,forma,valor) VALUES(%s,%s,%s,%s)",
                    (turno, nova, forma, credito),
                )
                a_pagar -= credito
        if restante:
            abort(409, "O valor disponível já foi estornado.")
        if a_pagar:
            forma = request.form.get("forma")
            if forma not in ("Dinheiro", "Pix", "Cartão"):
                abort(400)
            cur.execute(
                "INSERT INTO pagamento(id_turno,id_comanda,forma,valor) VALUES(%s,%s,%s,%s)",
                (turno, nova, forma, a_pagar),
            )
        if nova:
            cur.execute(
                "UPDATE comanda SET situacao='Fechada',fechamento=now(),pago=%s WHERE id_comanda=%s",
                (total_novo, nova),
            )
        cur.execute(
            "INSERT INTO devolucao(id_comanda_item,quantidade,revendivel,motivo,id_troca) VALUES(%s,%s,%s,%s,%s)",
            (item["id_comanda_item"], qtd, revendivel, motivo, nova),
        )
        if revendivel:
            cur.execute(
                "SELECT id_produto FROM produto WHERE id_produto=%s FOR UPDATE",
                (item["id_produto"],),
            )
            mover(cur, item["id_produto"], qtd, "Devolução · " + motivo, numero)
        cur.execute(
            """INSERT INTO comanda_evento(id_comanda,id_funcionario,descricao,operacao) VALUES(%s,%s,%s,%s)""",
            (
                numero,
                g.funcionario["id_usuario"],
                f"Devolução de {qtd} × {item['nome']} · {motivo}",
                request.form["operacao"],
            ),
        )
        return concluir(cur, url_for("detalhe", numero=nova or numero))

    @app.get("/equipe/estatisticas")
    @equipe
    def estatisticas(cur):
        hoje = datetime.now(fuso).date()
        inicio = data_valida(request.args.get("inicio", hoje.isoformat()))
        fim = data_valida(request.args.get("fim", hoje.isoformat()))
        if inicio > fim:
            abort(400, "Confira o período.")
        cur.execute(
            """WITH itens AS (
            SELECT i.id_comanda,i.nome,i.quantidade AS unidades,i.unitario,i.custo_venda,c.fechamento AS data,true AS venda
            FROM comanda_item i JOIN comanda c USING(id_comanda) WHERE c.situacao='Fechada'
            UNION ALL SELECT i.id_comanda,i.nome,-d.quantidade,i.unitario,i.custo_venda,d.data,false
            FROM devolucao d JOIN comanda_item i USING(id_comanda_item))
            SELECT id_comanda,nome,unidades,unitario*unidades AS valor,(unitario-custo_venda)*unidades AS margem,venda
            FROM itens WHERE data >= (%s::date::timestamp AT TIME ZONE %s)
            AND data < ((%s::date+1)::timestamp AT TIME ZONE %s) ORDER BY id_comanda DESC,nome""",
            (inicio, fuso.key, fim, fuso.key),
        )
        linhas = cur.fetchall()
        cur.execute(
            """SELECT forma,sum(valor) AS valor FROM lancamento_caixa WHERE
                       (recebido_em AT TIME ZONE %s)::date BETWEEN %s AND %s GROUP BY forma""",
            (fuso.key, inicio, fim),
        )
        return tela(
            "estatisticas",
            linhas=linhas,
            formas=cur.fetchall(),
            inicio=inicio.isoformat(),
            fim=fim.isoformat(),
        )
