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
            cur.execute((Path(__file__).resolve().parents[1] / "database/definitivo.sql").read_text())
            cur.execute("""INSERT INTO usuario(nome,email,cpf,senha,tipo,atendimento)
                           VALUES('Equipe','teste@example.test','00000000001','teste',1,true)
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
        return resposta.location

    def adicionar(self, cliente, operacao):
        return cliente.post("/equipe/comandas/1", data={
            "csrf": "teste", "acao": "adicionar", "produto": self.produto, "operacao": operacao,
        }).status_code

    def consultar(self, rota):
        return self.equipe.get(rota,headers={"Accept":"application/json"}).json["dados"]

    def test_concorrencia_reenvio_e_historico_de_preco(self):
        codigo = self.abrir()
        with ThreadPoolExecutor(2) as pool:
            estados = list(pool.map(self.adicionar, [self.sessao(), self.sessao()], [str(uuid4()), str(uuid4())]))
        self.assertEqual(estados, [302, 302])
        self.assertEqual(self.consultar(codigo)["total"], "37.80")
        self.equipe.post("/equipe/produtos", data={
            "csrf": "teste", "produto": self.produto, "nome": "Heineken", "preco": "20,00",
        })
        operacao = str(uuid4())
        self.assertEqual(self.adicionar(self.equipe, operacao), 302)
        self.assertEqual(self.adicionar(self.equipe, operacao), 409)
        self.assertEqual(self.consultar(codigo)["total"], "57.80")

    def test_recarregar_e_acesso(self):
        rota = self.abrir()
        outra = self.sessao()
        url = rota
        headers = {"Accept":"application/json"}
        self.adicionar(self.equipe,str(uuid4()))
        self.assertEqual(outra.get(url,headers=headers).json["dados"]["total"],"18.90")
        self.assertEqual(self.publico.get(url).status_code,302)
        self.assertEqual(self.publico.get("/").location,"/equipe/login")
        self.assertEqual(self.publico.post("/consulta",data={"nome":"Teste"}).status_code,404)
        self.assertEqual(self.equipe.get(rota+"/qr").status_code,404)

    def test_nome_e_duplicidade(self):
        self.abrir("João da Mesa")
        for nome, status in [(" JOÃO DA MESA ",409),("   ",400)]:
            self.assertEqual(self.equipe.post("/equipe", data={"cliente":nome,"csrf":"teste",
                             "operacao":str(uuid4())}).status_code,status)

    def test_abertura_automatica_antes_e_depois_do_fechamento(self):
        self.abrir()
        self.adicionar(self.equipe, str(uuid4()))
        def postar(rota, **dados):
            return self.equipe.post(rota, data=dict(csrf="teste",operacao=str(uuid4()),**dados)).status_code
        rota = "/equipe/comandas/1"
        self.assertEqual(postar(rota,acao="receber",saldo="18.90",valor="10",forma="Pix"),302)
        self.assertEqual(postar(rota,acao="cancelar",motivo="Teste"),409)
        self.assertEqual(postar("/equipe/caixa",acao="fechar",turno=1,quantidade=1,
                               pix="10",cartao="0",dinheiro="0"),302)
        self.assertEqual(postar(rota,acao="receber",saldo="8.90",valor="8.90",forma="Dinheiro",encerrar="on"),302)
        turnos = self.equipe.get("/equipe/caixa",headers={"Accept":"application/json"}).json["dados"]["turnos"]
        self.assertEqual(turnos[0]["esperado_dinheiro"],"8.90")
        self.assertEqual(turnos[1]["esperado_pix"],"10.00")

    def test_balcao_gaveta_e_devolucao(self):
        from main import banco
        def postar(rota, **dados):
            return self.equipe.post(rota, data={"csrf":"teste","operacao":str(uuid4()),**dados})
        postar("/equipe/caixa",acao="abrir",fundo="50")
        postar("/equipe/caixa",acao="retirada",turno=1,valor="5",motivo="Cofre")
        venda=postar("/equipe/balcao",q_1=2,total="37.80",forma="Dinheiro")
        self.assertEqual(venda.status_code,302)
        rota=venda.location+"/ajustar"
        self.assertEqual(postar(rota,pagamento=1,forma="Pix",motivo="Correção").status_code,302)
        self.assertEqual(postar(rota,pagamento=1,forma="devolver",valor="10",confirmado="on",motivo="Devolução parcial").status_code,302)
        turno=self.equipe.get("/equipe/caixa",headers={"Accept":"application/json"}).json["dados"]["turnos"][0]
        self.assertEqual(turno["esperado_dinheiro"],"45.00")
        self.assertEqual(turno["esperado_pix"],"27.80")

    def test_transferir_sem_duplicar_consumo(self):
        self.abrir()
        self.abrir()
        self.adicionar(self.equipe,str(uuid4()))
        rota="/equipe/comandas/1/transferir"
        dados=dict(csrf="teste",operacao=str(uuid4()),item=1,quantidade=1,destino=2)
        self.assertEqual(self.equipe.post(rota,data=dados).status_code,302)
        self.assertEqual(self.equipe.post(rota,data=dados).status_code,409)
        destino=self.equipe.get("/equipe/comandas/2",headers={"Accept":"application/json"}).json["dados"]
        self.assertEqual(destino["total"],"18.90")

    def test_lancamento_retorna_consumo_sem_redirecionar(self):
        rota = self.abrir()
        resposta = self.equipe.post(rota, data={
            "csrf": "teste", "operacao": str(uuid4()), "acao": "adicionar", "produto": self.produto,
        }, headers={"Accept":"application/json", "X-Consumo":"parcial"})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json["dados"]["total"], "18.90")
        self.assertEqual(resposta.json["dados"]["itens"][0]["quantidade"], 1)

    def test_ciclo_varejo_local(self):
        def enviar(rota, **dados):
            resposta=self.equipe.post(rota,data={"csrf":"teste","operacao":str(uuid4()),**dados})
            self.assertEqual(resposta.status_code,302,resposta.get_data(as_text=True))
            return resposta.location

        enviar("/equipe/estoque",acao="codigo",produto=1,codigo="CAIXA12",unidades=12)
        enviar("/equipe/compras",acao="pedir",produto=1,quantidade=14,custo="8",fornecedor="Distribuidora")
        enviar("/equipe/compras",acao="receber",pedido=1,quantidade=12,vencimento="2026-12-30")
        self.assertEqual(self.consultar("/equipe/compras")["pedidos"][0]["recebido"],12)
        operacao=str(uuid4())
        for _ in range(2):
            venda=enviar("/equipe/balcao",operacao=operacao,q_1=2,total="37.80",forma="Cartão")
        produto=self.consultar("/equipe/estoque")["produtos"][0]
        self.assertEqual(produto["codigos"]["CAIXA12"],12)
        self.assertEqual(produto["saldo"],10)
        enviar(venda+"/troca",item=1,quantidade=1,motivo="Embalagem intacta",destino="estoque")
        self.assertEqual(self.consultar("/equipe/estoque")["produtos"][0]["saldo"],11)
        financeiro=self.consultar("/equipe/financeiro")
        self.assertEqual(len(financeiro["pendentes"]),3)
        self.assertTrue(self.consultar("/equipe/estatisticas")["linhas"])
        enviar("/equipe/estoque",acao="inventario",contado_1=0,base_1=11)
        self.assertEqual(self.consultar("/equipe/estoque")["produtos"][0]["saldo"],0)
        self.assertIn(b"<svg",self.equipe.get("/equipe/etiqueta/1").data)

    def test_parcelas_transferencia_e_troca(self):
        def enviar(rota,**dados):
            resp=self.equipe.post(rota,data=dict(csrf="teste",operacao=str(uuid4()),**dados))
            self.assertEqual(resp.status_code,302,resp.data)
            return resp.location
        enviar("/equipe/financeiro",acao="receber",valor="10.01",parcelas=3,conta="Banco",
               vencimento="2026-01-31",descricao="Parcelamento")
        titulos=self.consultar("/equipe/financeiro")["pendentes"]
        self.assertEqual([x["valor"] for x in titulos],["3.34","3.34","3.33"])
        enviar("/equipe/financeiro",acao="baixar",titulo=titulos[0]["id_titulo"],taxa="0.04")
        enviar("/equipe/financeiro",acao="transferir",conta="Banco",valor="5",descricao="Troco")
        enviar("/equipe/balcao",q_1=1,total="18.90",forma="Dinheiro")
        enviar("/equipe/comandas/1/troca",item=1,quantidade=1,produto=1,unidades=2,total_novo="37.80",
               destino="avaria",motivo="Substituição",forma="Pix")
        caixa=self.consultar("/equipe/caixa")["turnos"][0]
        self.assertEqual(caixa["esperado_dinheiro"],"23.90")
        self.assertEqual(caixa["esperado_pix"],"18.90")
