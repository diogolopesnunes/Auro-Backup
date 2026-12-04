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
    <button>Salvar administrador</button>
  </Form>
}
export function Administradores({contas}) {
  return <><h1>Administradores</h1><details className="painel"><summary>Cadastrar administrador</summary><Conta/></details>
    {contas.map(c=><details key={c.id_usuario} className="painel"><summary>{c.nome} · {c.email}</summary><Conta conta={c}/></details>)}</>
}
export function EditarMovimento({m}) {
  return <details className="painel"><summary>Corrigir ou estornar lançamento</summary><Form action="/equipe/financeiro" className="campos">
    <Oculto nome="id" valor={m.id_movimentacao}/>
    <Campo label="Tomador" name="tomador" defaultValue={m.tomador} required/>
    <Campo label="Descrição" name="descricao" defaultValue={m.descricao} required/>
    <Campo label="Valor" name="valor" defaultValue={m.valor} required/>
    <Campo label="Data" name="data" type="date" defaultValue={new Date(m.data).toISOString().slice(0,10)} required/>
    <label>Tipo<select name="natureza" defaultValue={m.natureza}><option>Receita</option><option>Despesa</option></select></label>
    <Campo label="Recorrente mensal" type="checkbox" name="fixa" defaultChecked={m.fixa}/>
    <button name="acao" value="editar">Salvar correção</button>
    <button name="acao" value="estornar" formNoValidate onClick={e=>{if(!confirm("Estornar este lançamento?"))e.preventDefault()}}>Estornar</button>
  </Form></details>
}
export function Financeiro({mes,tomador,nomes,linhas,receita,despesa,anual,taxas}) {
  const query=new URLSearchParams({mes,tomador});
  const max=Math.max(1,...anual.flatMap(m=>[Number(m.receita),Number(m.despesa)]));
  return <><h1>Histórico financeiro</h1><form className="painel campos">
    <Campo label="Mês" type="month" name="mes" defaultValue={mes} required/>
    <label>Tomador<select name="tomador" defaultValue={tomador}><option value="">Todos</option>{nomes.map(n=><option key={n}>{n}</option>)}</select></label><button>Consultar</button></form>
    <section className="painel"><h2>Extrato de {mes}</h2><p>Receitas {dinheiro(receita)} · Despesas {dinheiro(despesa)} · Saldo {dinheiro(receita-despesa)}</p>
    {linhas.map((r,i)=><p key={i}>{r.tomador} · {r.descricao} · {r.natureza} {dinheiro(r.valor)} <small>{r.data}{r.fixa && " · Mensal"}</small></p>)}
    <a href={'?'+query+'&pdf=extrato'}>Baixar extrato em PDF</a></section>
    <section className="painel"><h2>Receitas e despesas em {mes.slice(0,4)}</h2>{anual.map(m=><details key={m.mes}><summary>Mês {m.mes} · Saldo {dinheiro(m.receita-m.despesa)}</summary><p>Receitas {dinheiro(m.receita)} <meter max={max} value={m.receita}/></p><p>Despesas {dinheiro(m.despesa)} <meter max={max} value={m.despesa}/></p></details>)}</section>
    <section className="painel"><h2>Contratos</h2><a href={'?'+query+'&pdf=contratos'}>Baixar relatório de empréstimos de todos os períodos</a></section>
    <section className="painel"><h2>Histórico de juros</h2>{taxas.map(t=><details key={t.id_taxa}><summary>{t.mensal}% · {t.descricao} · {t.inicio} até {t.encerrada_em || "hoje"}</summary>
    <Form><Oculto nome="id" valor={t.id_taxa}/><Campo label="Descrição" name="descricao" defaultValue={t.descricao}/><Campo label="Taxa mensal (%)" name="taxa" defaultValue={t.mensal} required/>
    <button name="acao" value="editar_taxa">Salvar</button><button name="acao" value="excluir_taxa" onClick={e=>{if(!confirm("Excluir taxa sem contratos?"))e.preventDefault()}}>Excluir taxa</button></Form></details>)}</section></>
}
