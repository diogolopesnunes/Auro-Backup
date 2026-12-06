import React, {useEffect, useRef, useState} from "react";
import {Campo,Form,Oculto,dinheiro} from "./ui";

function Conta({conta={}}) {
  return <Form className="campos">
    <Oculto nome="id" valor={conta.id_usuario || ""}/>
    <Campo label="Nome" name="nome" defaultValue={conta.nome} required/>
    <Campo label="CPF" name="cpf" pattern="[0-9]{11}" inputMode="numeric" defaultValue={conta.cpf} required/>
    <Campo label="E-mail" name="email" type="email" defaultValue={conta.email} required/>
    <Campo label={conta.id_usuario?"Nova senha (opcional)":"Senha"} name="senha" type="password" autoComplete="new-password" minLength={8} required={!conta.id_usuario}/>
    <button>Salvar cadastro</button>
  </Form>
}
function perfilConta(tipo) {
  return tipo === 2 ? "Administrador" : tipo === 1 ? "Equipe" : "Atendente";
}

function normalizar(texto) {
  return texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
}

export function Pessoas({contas}) {
  const [busca, buscar] = useState("");
  const [perfil, filtrarPerfil] = useState("");
  const [situacao, filtrarSituacao] = useState("");
  const [conta, selecionar] = useState(null);
  const dialog = useRef(null);
  useEffect(() => {
    if (conta) dialog.current.showModal();
  }, [conta]);

  const termo = normalizar(busca);
  const cpf = /^[\d.\s-]+$/.test(termo) ? termo.replace(/\D/g, "") : "";
  const resultados = contas.filter(c =>
    (!perfil || perfilConta(c.tipo) === perfil) &&
    (!situacao || (c.situacao === 0 ? "Ativo" : "Inativo") === situacao) &&
    (!termo || normalizar(c.nome).includes(termo) || normalizar(c.email).includes(termo) || (cpf && c.cpf.includes(cpf)))
  );
  return <>
    <header className="linha painel"><h1>Equipe</h1>
      <button onClick={() => selecionar({})}>Cadastrar funcionário</button>
    </header>
    <section className="painel filtros-equipe" aria-label="Filtros de usuários">
      <Campo type="search" label="Buscar por nome, e-mail ou CPF" value={busca} onChange={e => buscar(e.target.value)}/>
      <label>Perfil<select value={perfil} onChange={e => filtrarPerfil(e.target.value)}>
        <option value="">Todos</option>{["Equipe","Administrador","Atendente"].map(p => <option key={p}>{p}</option>)}
      </select></label>
      <label>Situação<select value={situacao} onChange={e => filtrarSituacao(e.target.value)}>
        <option value="">Todas</option><option>Ativo</option><option>Inativo</option>
      </select></label>
      <button className="secundario" onClick={() => {buscar(""); filtrarPerfil(""); filtrarSituacao("");}}>Limpar filtros</button>
    </section>
    <section className="painel"><h2>Usuários</h2>
      <p role="status">{resultados.length} de {contas.length}</p>
      {resultados.length === 0 && <p>Nenhum usuário encontrado.</p>}
      <ul>{resultados.map(c => <li className="usuario-equipe" key={c.id_usuario}>
        <div><strong>{c.nome}</strong><small>{c.email}</small></div>
        <span>{perfilConta(c.tipo)}</span><span>{c.situacao === 0 ? "Ativo" : "Inativo"}</span>
        {c.tipo === 1 && <button className="secundario" aria-label={"Editar " + c.nome} onClick={() => selecionar(c)}>Editar</button>}
      </li>)}</ul>
    </section>
    <dialog ref={dialog} aria-labelledby="titulo-funcionario" onClose={() => selecionar(null)}>
      {conta && <><div className="linha"><h2 id="titulo-funcionario">{conta.id_usuario ? "Editar funcionário" : "Cadastrar funcionário"}</h2>
        <button className="texto" onClick={() => dialog.current.close()}>Fechar</button></div>
        <Conta conta={conta}/></>}
    </dialog>
  </>;
}
export function Ganhos({dia, recebido, quantidade, inicio, fim, produtos, despesas, saidas, saldo}) {
  return <><h1>Ganhos do dia</h1>
    <form method="get" className="painel campos">
      <Campo label="Dia do recebimento" type="date" name="dia" defaultValue={dia} required/>
      <button>Consultar</button>
    </form>
    <section className="painel"><h2>Total recebido</h2>
      <strong>{dinheiro(recebido)}</strong>
      <p>{quantidade} {quantidade === 1 ? "pagamento" : "pagamentos"}</p>
      <p>Despesas pagas: {dinheiro(saidas)}</p><strong>Saldo do dia: {dinheiro(saldo)}</strong>
    </section><section className="painel"><h2>Despesas do dia</h2>
      {despesas.map((d,i)=><p key={i}>{d.categoria} · {d.descricao} · {dinheiro(d.valor)}</p>)}
      {!despesas.length && <p>Nenhuma despesa registrada.</p>}
      <details><summary>Registrar despesa paga</summary><Form action="/equipe/despesas" className="campos">
        <Campo name="data" label="Data do pagamento" defaultValue={dia} type="date" required/>
        <Campo name="descricao" label="Descrição" maxLength={150} required/>
        <Campo name="categoria" label="Categoria" placeholder="Ex. Fornecedores" maxLength={40} required/>
        <Campo name="valor" label="Valor pago (R$)" type="number" min=".01" step=".01" required/>
        <button>Registrar despesa</button></Form></details>
    </section><section className="painel"><h2>Produtos mais vendidos</h2>
      <form className="campos"><input type="hidden" name="dia" value={dia}/>
      <Campo label="De" type="date" name="inicio" defaultValue={inicio} required/>
      <Campo label="Até" type="date" name="fim" defaultValue={fim} required/><button>Consultar vendas</button></form>
      {produtos.length ? <ol>{produtos.map((p,i)=><li key={i}>{p.nome} · {p.unidades} un. · {dinheiro(p.vendas)}</li>)}</ol> : <p>Sem vendas em comandas fechadas neste período.</p>}
    </section></>
}
