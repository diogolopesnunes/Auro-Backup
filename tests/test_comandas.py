"""Testes de integração. Use TEST_DATABASE_URL apontando para um PostgreSQL de teste."""
import os
import re
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import psycopg2
from psycopg2.extensions import make_dsn


@unittest.skipUnless(os.environ.get("TEST_DATABASE_URL"), "Defina TEST_DATABASE_URL para testar no PostgreSQL")
class AtendimentoTest(unittest.TestCase):
    def setUp(self):
        base = os.environ["TEST_DATABASE_URL"]
        schema = "teste_" + uuid4().hex
        admin = psycopg2.connect(base)
        admin.autocommit = True
        self.addCleanup(admin.close)
        with admin.cursor() as cur:
            cur.execute(f"CREATE SCHEMA {schema}")

        def limpar():
            with admin.cursor() as cur:
                cur.execute(f"DROP SCHEMA {schema} CASCADE")

        self.addCleanup(limpar)
        ambiente = patch.dict(os.environ, DATABASE_URL=make_dsn(base, options=f"-c search_path={schema}"),
                              SECRET_KEY="chave-de-teste")
        ambiente.start()
        self.addCleanup(ambiente.stop)
        from main import app, banco
        self.app = app
        with banco() as cur:
            cur.execute((Path(__file__).resolve().parents[1] / "database/cervejaria.sql").read_text())
            cur.execute((Path(__file__).resolve().parents[1] / "database/migrations/002_nome_e_credito.sql").read_text())
            cur.execute("""INSERT INTO usuario(nome,email,cpf,senha,data_nascimento,tipo)
                           VALUES('Equipe','teste@example.test','00000000001','teste','1990-01-01',1)
                           RETURNING id_usuario""")
            self.operador = cur.fetchone()["id_usuario"]
            cur.execute("INSERT INTO produto(nome,preco) VALUES ('Heineken',18.90) RETURNING id_produto")
            self.produto = cur.fetchone()["id_produto"]
        self.equipe = self.sessao()
        self.publico = app.test_client()

    def sessao(self):
        cliente = self.app.test_client()
        with cliente.session_transaction() as sessao:
            sessao.update(funcionario=self.operador, csrf="teste")
        return cliente

    def abrir(self, nome=None):
        resposta = self.equipe.post("/equipe", data={"csrf": "teste", "cliente": nome or str(uuid4()), "operacao": str(uuid4())})
        self.assertEqual(resposta.status_code, 302)
        resposta = self.equipe.get(resposta.location + "/qr", headers={"Accept":"application/json"})
        return resposta.json["dados"]["codigo"]

    def adicionar(self, cliente, operacao):
        return cliente.post("/equipe/comandas/1", data={
            "csrf": "teste", "acao": "adicionar", "produto": self.produto, "operacao": operacao,
        }).status_code

    def consultar(self, codigo):
        return self.publico.post("/consulta", data={"codigo": codigo})

    def test_concorrencia_reenvio_e_historico_de_preco(self):
        codigo = self.abrir()
        with ThreadPoolExecutor(2) as pool:
            estados = list(pool.map(self.adicionar, [self.sessao(), self.sessao()], [str(uuid4()), str(uuid4())]))
        self.assertEqual(estados, [302, 302])
        self.assertIn("R$ 37,80", self.consultar(codigo).text)
        self.equipe.post("/equipe/produtos", data={
            "csrf": "teste", "produto": self.produto, "nome": "Heineken", "preco": "20,00",
        })
        operacao = str(uuid4())
        self.assertEqual(self.adicionar(self.equipe, operacao), 302)
        self.assertEqual(self.adicionar(self.equipe, operacao), 409)
        self.assertIn("R$ 57,80", self.consultar(codigo).text)

    def test_isolamento_e_revogacao(self):
        primeiro, segundo = self.abrir(), self.abrir()
        self.adicionar(self.equipe, str(uuid4()))
        self.assertIn("Heineken", self.consultar(primeiro).text)
        self.assertNotIn("Heineken", self.consultar(segundo).text)
        for pagina in (self.publico.get("/"), self.consultar(primeiro)):
            self.assertNotIn("/equipe", pagina.text)
        self.assertEqual(self.adicionar(self.publico, str(uuid4())), 403)
        self.equipe.post("/equipe/comandas/1", data={"csrf": "teste", "acao": "codigo", "operacao": str(uuid4())})
        self.assertEqual(self.consultar(primeiro).status_code, 404)

    def test_nome_publico_e_duplicidade(self):
        self.abrir("João da Mesa")
        self.assertEqual(self.publico.post("/consulta", data={"nome":"joão  da mesa"}).status_code, 200)
        self.assertEqual(self.publico.post("/consulta", data={"nome":"João"}).status_code, 404)
        for nome, status in [(" JOÃO DA MESA ",409),("   ",400)]:
            self.assertEqual(self.equipe.post("/equipe", data={"cliente":nome,"csrf":"teste",
                             "operacao":str(uuid4())}).status_code,status)

    def test_credito_com_arredondamento_e_reenvio(self):
        def acao(**dados):
            return self.equipe.post("/equipe/credito", data={"csrf":"teste",**dados},
                                    headers={"Accept":"application/json"})
        acao(acao="movimento",natureza="Receita",valor="600",tomador="Teste",descricao="Receita mensal",
             fixa="on",data="2020-01-01",operacao=str(uuid4()))
        acao(acao="movimento",natureza="Despesa",valor="100",tomador="Teste",descricao="Despesa mensal",
             fixa="on",data="2020-01-01",operacao=str(uuid4()))
        acao(acao="taxa",taxa="0")
        dados = dict(tomador="Teste",principal="100",saldo="",quantidade="3")
        previa = acao(acao="simular",**dados).json["dados"]["previa"]
        self.assertEqual(previa["saldo"], "500.00")
        self.assertEqual((previa["parcela"],previa["ultima"]),("33.33","33.34"))
        contrato = dict(acao="contratar",id_taxa=previa["id_taxa"],operacao=str(uuid4()),**dados)
        for _ in range(2):
            self.assertEqual(acao(**contrato).status_code,302)
        acao(acao="receber",contrato="1",numero="1")
        parcelas = self.equipe.get("/equipe/credito",headers={"Accept":"application/json"}).json["dados"]["parcelas"]
        self.assertEqual(len(parcelas),3)
        self.assertTrue(parcelas[0]["pago_em"])
