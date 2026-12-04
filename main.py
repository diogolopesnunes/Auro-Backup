import base64
import hashlib
import hmac
import io
import os
import re
import secrets
from contextlib import closing, contextmanager
from decimal import Decimal
from functools import wraps
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from flask import jsonify, get_flashed_messages
from loja import identidade
from gestao import registrar_gestao
from balcao import registrar_balcao
from caixa import recebido, receber, registrar_caixa
import click
import psycopg2
import qrcode
from flask import (Flask, Response, abort, flash, g, redirect, render_template,
                   request, send_from_directory, session, url_for)
from flask_bcrypt import check_password_hash, generate_password_hash
from PIL import Image, UnidentifiedImageError
from psycopg2.extras import RealDictCursor

app = Flask(__name__, template_folder="templates/cervejaria",
            static_folder="static/cervejaria", static_url_path="/recursos")
app.config.update(SECRET_KEY=os.environ["SECRET_KEY"], MAX_CONTENT_LENGTH=4 * 1024 * 1024,
                  SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True)
LOJA = identidade()
FUSO = ZoneInfo("America/Sao_Paulo")


@contextmanager
def banco():
    with closing(psycopg2.connect(os.environ["DATABASE_URL"])) as con:
        with con, con.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur


@app.get("/marca/<arquivo>")
def marca(arquivo):
    if arquivo not in ("logo_escura.png", "logo_favicon.png"):
        abort(404)
    return send_from_directory(os.path.join(app.root_path, "static", "img"), arquivo)


@app.cli.command("criar-funcionario")
@click.option("--administrador", "--desenvolvedor", is_flag=True)
@click.option("--equipe", "--admin", "perfil_equipe", is_flag=True, help="Permite gerenciar o catálogo.")
@click.option("--nome", prompt=True)
@click.option("--cpf", prompt=True)
@click.option("--email", prompt=True)
@click.option("--nascimento", prompt="Nascimento (AAAA-MM-DD)")
@click.password_option()
def criar_funcionario(nome, cpf, email, nascimento, password, perfil_equipe, administrador):
    """Provisiona uma conta da equipe, inclusive o primeiro administrador."""
    if not re.fullmatch(r"[0-9]{11}", cpf) or len(password) < 8 or len(password.encode()) > 72:
        raise click.ClickException("Informe CPF com 11 dígitos e senha de 8 caracteres a 72 bytes.")
    with banco() as cur:
        cur.execute("""INSERT INTO usuario (nome,cpf,email,data_nascimento,senha,tipo,atendimento)
                       VALUES (%s,%s,%s,%s,%s,%s,true)""",
                    (nome, cpf, email, nascimento, generate_password_hash(password).decode(), 2 if administrador else int(perfil_equipe)))


@app.template_filter("real")
def real(valor):
    return "R$ " + f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))


@app.template_filter("horario")
def horario(valor):
    return valor.astimezone(FUSO).strftime("%d/%m/%Y às %H:%M")


@app.context_processor
def formularios():
    return dict(loja=LOJA, csrf=lambda: session.setdefault("csrf", secrets.token_urlsafe(32)), uuid=uuid4)


def tela(pagina, **dados):
    interno = request.path.startswith("/equipe")
    estado = dict(loja=LOJA, pagina=pagina, dados=dados, mensagens=get_flashed_messages(),
                  admin=bool(getattr(g, "funcionario", {}).get("tipo") in (1, 2)),
                  administrador=getattr(g, "funcionario", {}).get("tipo") == 2,
                  csrf=session.setdefault("csrf", secrets.token_urlsafe(32)) if interno else None)
    if request.headers.get("Accept") == "application/json":
        return jsonify(estado)
    return render_template("react.html", estado=estado)


@app.before_request
def proteger_formulario():
    if request.method == "POST" and request.endpoint != "consulta":
        token = session.get("csrf", "")
        if not token or not secrets.compare_digest(token.encode(), request.form.get("csrf", "").encode()):
            abort(403, "Formulário expirado. Reabra a página.")


@app.after_request
def privacidade(res):
    if request.endpoint != "static":
        res.headers["Cache-Control"] = "no-store"
        res.headers["Referrer-Policy"] = "no-referrer"
    return res


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(413)
@app.errorhandler(429)
def falha(err):
    return tela("erro", mensagem=err.description), err.code


def equipe(func):
    @wraps(func)
    def verificar(*args, **kwargs):
        if not session.get("funcionario"):
            return redirect(url_for("login"))
        with banco() as cur:
            cur.execute("""SELECT id_usuario,nome,tipo FROM usuario WHERE id_usuario=%s
                           AND situacao=0 AND (tipo IN (1,2) OR atendimento)""", (session["funcionario"],))
            g.funcionario = cur.fetchone()
            if not g.funcionario:
                session.clear()
                abort(403, "Acesso à equipe indisponível.")
            return func(cur, *args, **kwargs)
    return verificar


def campo(nome, limite, obrigatorio=False):
    valor = request.form.get(nome, "").strip()
    if len(valor) > limite or (obrigatorio and not valor):
        abort(400, f"Verifique o campo {nome}.")
    return valor


def hash_codigo(codigo):
    return hashlib.sha256(codigo.encode()).hexdigest()


def chave_tentativa(area):
    return hmac.new(app.secret_key.encode(), f"{area}:{request.remote_addr}".encode(), "sha256").hexdigest()


def limitar(cur, area, teto):
    chave = chave_tentativa(area)
    cur.execute("DELETE FROM tentativa_acesso WHERE inicio < now() - interval '1 minute'")
    cur.execute("""INSERT INTO tentativa_acesso VALUES (%s,now(),1)
                   ON CONFLICT (chave) DO UPDATE SET quantidade=tentativa_acesso.quantidade+1
                   RETURNING quantidade""", (chave,))
    return cur.fetchone()["quantidade"] <= teto


@app.route("/equipe/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        cpf = campo("cpf", 11, True)
        senha = request.form.get("senha", "")
        if not senha or len(senha.encode()) > 72:
            abort(400, "Senha inválida.")
        with banco() as cur:
            if not limitar(cur, "login", 15):
                abort(429, "Aguarde um minuto para tentar novamente.")
            cur.execute("""SELECT id_usuario,senha,tipo FROM usuario WHERE cpf=%s AND situacao=0
                           AND (tipo IN (1,2) OR atendimento) FOR UPDATE""", (cpf,))
            conta = cur.fetchone()
            if conta:
                antigo = not conta["senha"].startswith(("$2a$", "$2b$", "$2y$"))
                valido = (conta["tipo"] == 1 and hmac.compare_digest(senha.encode(), conta["senha"].encode())
                          if antigo else check_password_hash(conta["senha"], senha))
                if valido:
                    if antigo:
                        cur.execute("UPDATE usuario SET senha=%s WHERE id_usuario=%s",
                                    (generate_password_hash(senha).decode(), conta["id_usuario"]))
                    session.clear()
                    session["funcionario"] = conta["id_usuario"]
                    return redirect(url_for("ganhos" if conta["tipo"] == 2 else "comandas"))
        flash("CPF ou senha inválidos para o atendimento.")
    return tela("login")


@app.post("/equipe/sair")
def sair():
    session.clear()
    return redirect(url_for("login"))


@app.route("/equipe/produtos", methods=["GET", "POST"])
@equipe
def produtos(cur):
    admin = g.funcionario["tipo"] in (1, 2)
    if request.method == "POST":
        if not admin:
            abort(403, "A edição do catálogo exige o perfil Equipe ou Administrador.")
        identificador = request.form.get("produto", type=int)
        if request.form.get("acao") == "situacao":
            cur.execute("UPDATE produto SET ativo=%s WHERE id_produto=%s",
                        (request.form.get("ativo") == "1", identificador))
        else:
            nome = campo("nome", 120, True)
            descricao = campo("descricao", 500)
            preco = campo("preco", 13, True).replace(",", ".")
            if not re.fullmatch(r"[0-9]{1,10}(\.[0-9]{1,2})?", preco):
                abort(400, "Informe um preço positivo ou zero, com até duas casas decimais.")
            imagem = imagem_enviada()
            if identificador:
                cur.execute("""UPDATE produto SET nome=%s,descricao=%s,preco=%s,
                               imagem=CASE WHEN %s THEN NULL ELSE COALESCE(%s,imagem) END
                               WHERE id_produto=%s""",
                            (nome, descricao, Decimal(preco), "remover_imagem" in request.form, imagem, identificador))
            else:
                cur.execute("INSERT INTO produto(nome,descricao,preco,imagem) VALUES(%s,%s,%s,%s)",
                            (nome, descricao, Decimal(preco), imagem))
        if not cur.rowcount:
            abort(404, "Produto não encontrado.")
        return redirect(url_for("produtos"))
    busca = request.args.get("busca", "")[:120]
    cur.execute("""SELECT id_produto,nome,preco,descricao,ativo,imagem IS NOT NULL AS foto FROM produto
                   WHERE (ativo OR %s) AND nome ILIKE %s ORDER BY ativo DESC,nome,id_produto""",
                (admin, "%" + busca + "%"))
    return tela("produtos", produtos=cur.fetchall(), admin=admin, busca=busca)


def imagem_enviada():
    arquivo = request.files.get("imagem")
    if not arquivo or not arquivo.filename:
        return None
    try:
        with Image.open(arquivo.stream, formats=["JPEG", "PNG", "WEBP"]) as img:
            if img.width * img.height > 12000000:
                abort(400, "A imagem deve ter até 12 megapixels.")
            img.thumbnail((720, 720))
            saida = io.BytesIO()
            img.convert("RGB").save(saida, format="JPEG", quality=82)
            return saida.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        abort(400, "Envie uma imagem JPEG, PNG ou WebP válida.")


@app.get("/equipe/produtos/<int:produto>/imagem")
@equipe
def foto(cur, produto):
    cur.execute("SELECT imagem FROM produto WHERE id_produto=%s", (produto,))
    linha = cur.fetchone()
    if not linha or not linha["imagem"]:
        abort(404)
    return Response(bytes(linha["imagem"]), mimetype="image/jpeg")


def evento(cur, numero, descricao, chave=None):
    try:
        operacao = str(UUID(chave or request.form.get("operacao", "")))
    except ValueError:
        abort(400, "Operação inválida.")
    cur.execute("""INSERT INTO comanda_evento(id_comanda,id_funcionario,descricao,operacao)
                   VALUES(%s,%s,%s,%s) ON CONFLICT(operacao) DO NOTHING""",
                (numero, g.funcionario["id_usuario"], descricao, operacao))
    if not cur.rowcount:
        abort(409, "Esta operação já foi registrada. Atualize a comanda.")


def codigo_evento(operacao):
    mensagem = f"cervejaria/consulta/{UUID(str(operacao))}".encode()
    return hmac.new(app.secret_key.encode(), mensagem, "sha256").hexdigest()[:20].upper()


def codigo_formulario():
    try:
        return codigo_evento(request.form.get("operacao", ""))
    except ValueError:
        abort(400, "Operação inválida.")


def acesso(numero, codigo):
    link = url_for("cliente", _external=True) + "#" + codigo
    qr = io.BytesIO()
    qrcode.make(link).save(qr, format="PNG")
    return tela("acesso", numero=numero, codigo=codigo,
                           qr=base64.b64encode(qr.getvalue()).decode(), link=link)


@app.route("/equipe", methods=["GET", "POST"])
@equipe
def comandas(cur):
    if request.method == "POST":
        codigo = codigo_formulario()
        nome = " ".join(campo("cliente", 100, True).split())
        cur.execute("""INSERT INTO comanda(nome_publico,cliente,mesa,id_funcionario,codigo_hash)
                       VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id_comanda""",
                    (nome, nome, campo("mesa", 30), g.funcionario["id_usuario"], hash_codigo(codigo)))
        nova = cur.fetchone()
        if not nova:
            abort(409, "Esse nome já está em uso. Acrescente a mesa ou um apelido.")
        numero = nova["id_comanda"]
        evento(cur, numero, "Abriu a comanda")
        return redirect(url_for("detalhe", numero=numero))
    historico = request.args.get("historico") == "1"
    cur.execute("""SELECT c.*,u.nome AS responsavel,coalesce(sum(i.quantidade),0) AS unidades,
                          coalesce(sum(i.quantidade*i.unitario),0) AS total
                   FROM comanda c JOIN usuario u ON c.id_funcionario=u.id_usuario
                   LEFT JOIN comanda_item i USING(id_comanda)
                   WHERE (c.situacao <> 'Aberta') = %s
                   GROUP BY c.id_comanda,u.nome ORDER BY c.id_comanda DESC""", (historico,))
    return tela("comandas", comandas=cur.fetchall(), historico=historico)


def itens_comanda(cur, numero):
    cur.execute("""SELECT *, quantidade*unitario AS subtotal FROM comanda_item
                   WHERE id_comanda=%s ORDER BY id_comanda_item""", (numero,))
    itens = cur.fetchall()
    return itens, sum(i["subtotal"] for i in itens)


@app.get("/equipe/comandas/<int:numero>/qr")
@equipe
def mostrar_qr(cur, numero):
    cur.execute("""SELECT c.codigo_hash,e.operacao FROM comanda c
                   JOIN comanda_evento e USING(id_comanda)
                   WHERE c.id_comanda=%s AND c.situacao='Aberta'
                   AND e.descricao IN ('Abriu a comanda','Substituiu o código do cliente')
                   ORDER BY e.id_evento DESC LIMIT 1""", (numero,))
    linha = cur.fetchone()
    if not linha:
        abort(404, "Acesso indisponível.")
    codigo = codigo_evento(linha["operacao"])
    if not hmac.compare_digest(hash_codigo(codigo), linha["codigo_hash"] or ""):
        flash("O código anterior continua válido. Para mostrar um novo QR, use Mais opções e substitua o código.")
        return redirect(url_for("detalhe", numero=numero))
    return acesso(numero, codigo)


@app.route("/equipe/comandas/<int:numero>", methods=["GET", "POST"])
@equipe
def detalhe(cur, numero):
    cur.execute("SELECT * FROM comanda WHERE id_comanda=%s FOR UPDATE", (numero,))
    comanda = cur.fetchone()
    if not comanda:
        abort(404, "Comanda não encontrada.")
    itens, total = itens_comanda(cur, numero)
    pago = recebido(cur, numero)
    if request.method == "POST":
        if comanda["situacao"] != "Aberta":
            abort(409, "Esta comanda já foi encerrada.")
        acao = campo("acao", 20, True)
        if acao == "nome":
            nome = " ".join(campo("cliente",100,True).split())
            try:
                cur.execute("UPDATE comanda SET nome_publico=%s,cliente=%s WHERE id_comanda=%s", (nome,nome,numero))
            except psycopg2.errors.UniqueViolation:
                abort(409, "Nome já em uso.")
            evento(cur,numero,"Atualizou o nome público da comanda")
            return redirect(url_for("detalhe", numero=numero))
        if acao == "codigo":
            codigo = codigo_formulario()
            cur.execute("UPDATE comanda SET codigo_hash=%s WHERE id_comanda=%s", (hash_codigo(codigo), numero))
            evento(cur, numero, "Substituiu o código do cliente")
            return acesso(numero, codigo)
        if acao == "receber":
            if request.form.get("saldo") != f"{total-pago:.2f}":
                abort(409, "O saldo mudou. Confira a comanda.")
            registro = receber(cur, numero, total-pago)
            if "encerrar" in request.form and recebido(cur, numero) == total:
                cur.execute("UPDATE comanda SET situacao='Fechada', fechamento=clock_timestamp(), pago=%s WHERE id_comanda=%s",(total,numero))
        elif acao in ("fechar", "cancelar"):
            if acao == "cancelar":
                motivo = campo("motivo", 200, True)
                if pago:
                    abort(409, "Comanda com pagamento registrado.")
                registro = "Cancelou a comanda: " + motivo
            else:
                if pago != total or request.form.get("total_exibido") != f"{total:.2f}":
                    abort(409, "O total mudou. Volte à comanda e confira o pagamento.")
                registro = "Registrou pagamento final de " + real(total)
            cur.execute("""UPDATE comanda SET situacao=%s, fechamento=now(),pago=%s WHERE id_comanda=%s""",
                        ("Fechada" if acao == "fechar" else "Cancelada", total if acao == "fechar" else None, numero))
        elif acao == "adicionar":
            cur.execute("SELECT id_produto,nome,preco FROM produto WHERE id_produto=%s AND ativo FOR SHARE",
                        (request.form.get("produto", type=int),))
            produto = cur.fetchone()
            if not produto:
                abort(409, "Produto indisponível.")
            if "preco_exibido" in request.form and request.form["preco_exibido"] != str(produto["preco"]):
                abort(409, "O preço mudou. Atualize a comanda para conferir o novo valor.")
            cur.execute("""INSERT INTO comanda_item(id_comanda,id_produto,nome,unitario)
                           VALUES(%s,%s,%s,%s) ON CONFLICT(id_comanda,id_produto,unitario)
                           DO UPDATE SET quantidade=comanda_item.quantidade+1
                           WHERE comanda_item.quantidade<9999""",
                        (numero, produto["id_produto"], produto["nome"], produto["preco"]))
            if not cur.rowcount:
                abort(400, "Quantidade máxima atingida.")
            registro = f"Adicionou {produto['nome']} por {real(produto['preco'])}"
        elif acao in ("reduzir", "remover"):
            item = next((i for i in itens if i["id_comanda_item"] == request.form.get("item", type=int)), None)
            if not item:
                abort(409, "Item indisponível.")
            if total - (item["unitario"] if acao == "reduzir" else item["subtotal"]) < pago:
                abort(409, "O consumo ficaria abaixo do valor já pago.")
            if acao == "reduzir":
                if item["quantidade"] == 1:
                    abort(400, "Use Remover para excluir a última unidade.")
                cur.execute("UPDATE comanda_item SET quantidade=quantidade-1 WHERE id_comanda_item=%s",
                            (item["id_comanda_item"],))
                registro = f"Reduziu uma unidade de {item['nome']} ({real(item['unitario'])})"
            else:
                motivo = campo("motivo", 200, True)
                cur.execute("DELETE FROM comanda_item WHERE id_comanda_item=%s", (item["id_comanda_item"],))
                registro = f"Removeu {item['quantidade']} × {item['nome']} ({real(item['unitario'])}): {motivo}"
        else:
            abort(400, "Ação inválida.")
        evento(cur, numero, registro)
        if request.headers.get("X-Consumo") != "parcial":
            return redirect(url_for("detalhe", numero=numero))
        itens, total = itens_comanda(cur, numero)
    cur.execute("SELECT id_produto,nome,preco,imagem IS NOT NULL AS foto FROM produto WHERE ativo ORDER BY nome")
    catalogo = cur.fetchall()
    cur.execute("SELECT id_comanda,cliente FROM comanda WHERE situacao='Aberta' AND id_comanda<>%s ORDER BY cliente",(numero,))
    destinos=cur.fetchall()
    cur.execute("SELECT id_pagamento,forma_atual,restante FROM pagamento_atual WHERE id_comanda=%s ORDER BY id_pagamento",(numero,))
    pagamentos=cur.fetchall()
    cur.execute("""SELECT e.descricao,e.data,u.nome FROM comanda_evento e JOIN usuario u
                   ON e.id_funcionario=u.id_usuario WHERE id_comanda=%s ORDER BY id_evento DESC""", (numero,))
    return tela("detalhe", c=comanda, itens=itens, total=total, pago=pago, saldo=total-pago if comanda["situacao"]=="Aberta" else 0, destinos=destinos, pagamentos=pagamentos, catalogo=catalogo, eventos=cur.fetchall())


@app.get("/")
def cliente():
    return tela("cliente")


@app.post("/consulta")
def consulta():
    codigo = request.form.get("codigo", "").strip().upper()
    with banco() as cur:
        cur.execute("""SELECT 1 FROM tentativa_acesso WHERE chave=%s AND quantidade>=20
                       AND inicio > now()-interval '1 minute'""", (chave_tentativa("consulta"),))
        if cur.fetchone():
            return "Aguarde um minuto para tentar novamente.", 429
        colunas = "SELECT id_comanda,cliente,mesa,situacao,abertura,fechamento FROM comanda "
        vinculo = session.get("comanda_publica", {})
        continuidade = vinculo.get("id") and str(vinculo["id"]) == request.form.get("numero")
        if codigo:
            cur.execute(colunas + """WHERE codigo_hash=%s AND
                        (fechamento IS NULL OR fechamento > now()-interval '5 minutes') FOR SHARE""", (hash_codigo(codigo),))
        else:
            nome = " ".join(campo("nome",100,True).split())
            cur.execute(colunas + """WHERE lower(nome_publico)=lower(%s) AND (situacao='Aberta' OR (%s AND fechamento>now()-interval '5 minutes'))
                        AND (%s IS NULL OR id_comanda=%s) FOR SHARE""",
                        (nome,bool(continuidade),request.form.get("numero",type=int),request.form.get("numero",type=int)))
        comanda = cur.fetchone()
        if not comanda:
            permitido = limitar(cur, "consulta", 20)
            return (("Código inválido ou expirado." if codigo else "Nenhuma comanda aberta com esse nome.") if permitido else "Aguarde um minuto para tentar novamente.",
                    404 if permitido else 429)
        if not codigo and not continuidade:
            session["comanda_publica"] = {"id": comanda["id_comanda"]}
        itens, total = itens_comanda(cur, comanda["id_comanda"])
        pago = recebido(cur, comanda["id_comanda"])
        if request.headers.get("Accept") == "application/json":
            return jsonify(c=comanda,pago=pago,saldo=total-pago if comanda["situacao"]=="Aberta" else 0,itens=[{k:i[k] for k in ("nome","quantidade","unitario","subtotal")} for i in itens],total=total)
        pagina = "resumo.html" if request.headers.get("X-Consulta") == "parcial" else "cliente_resumo.html"
        return render_template(pagina, c=comanda, itens=itens, total=total, pago=pago, saldo=total-pago if comanda["situacao"]=="Aberta" else 0)


registrar_balcao(app, equipe, tela, evento, campo)
registrar_caixa(app, equipe, tela)
registrar_gestao(app, equipe, tela, campo, FUSO)

if __name__ == "__main__":
    app.run()
