import React from "react";
import {Campo,Form,Oculto,dinheiro} from "./ui";

function Conta({conta={}}) {
  return <Form className="campos">
    <Oculto nome="id" valor={conta.id_usuario || ""}/>
    <Campo label="Nome" name="nome" defaultValue={conta.nome} required/>
    <Campo label="CPF" name="cpf" pattern="[0-9]{11}" inputMode="numeric" defaultValue={conta.cpf} required/>
    <Campo label="E-mail" name="email" type="email" defaultValue={conta.email} required/>
    <Campo label="Nascimento" name="nascimento" type="date" defaultValue={conta.data_nascimento} required/>
    <Campo label={conta.id_usuario?"Nova senha (opcional)":"Senha"} name="senha" type="password" autoComplete="new-password" minLength={8} required={!conta.id_usuario}/>
    <button>Salvar cadastro</button>
  </Form>
}
export function Pessoas({contas}) {
  return <><h1>Equipe</h1><details className="painel"><summary>Cadastrar membro da equipe</summary><Conta/></details>
    {contas.map(c=><details key={c.id_usuario} className="painel"><summary>{c.nome} · {c.email}</summary><Conta conta={c}/></details>)}</>
}
export function Ganhos({dia, recebido, quantidade, inicio, fim, produtos}) {
  return <><h1>Ganhos do dia</h1>
    <form method="get" className="painel campos">
      <Campo label="Dia do recebimento" type="date" name="dia" defaultValue={dia} required/>
      <button>Consultar</button>
    </form>
    <section className="painel"><h2>Total recebido</h2>
      <strong>{dinheiro(recebido)}</strong>
      <p>{quantidade} {quantidade === 1 ? "pagamento" : "pagamentos"}</p>
    </section><section className="painel"><h2>Produtos mais vendidos</h2>
      <form className="campos"><input type="hidden" name="dia" value={dia}/>
      <Campo label="De" type="date" name="inicio" defaultValue={inicio} required/>
      <Campo label="Até" type="date" name="fim" defaultValue={fim} required/><button>Consultar vendas</button></form>
      {produtos.length ? <ol>{produtos.map((p,i)=><li key={i}>{p.nome} · {p.unidades} un. · {dinheiro(p.vendas)}</li>)}</ol> : <p>Sem vendas em comandas fechadas neste período.</p>}
    </section></>
}
