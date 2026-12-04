import React, {useState} from "react";
import {Campo, Form, Oculto, dinheiro, estado} from "./ui";

function Formas() {
  return ["Pix","Cartão","Dinheiro"].map(f=><option key={f}>{f}</option>);
}

export function Balcao({produtos}) {
  const [qtd, atualizar]=useState({});
  const [busca, buscar]=useState("");
  const total=produtos.reduce((s,p)=>s+Math.round(Number(p.preco)*100)*(qtd[p.id_produto]||0),0)/100;
  return <><h1>Venda rápida no balcão</h1><Form className="painel campos">
    <Campo label="Buscar produto" type="search" value={busca} onChange={e=>buscar(e.target.value)}/>
    {produtos.filter(p=>qtd[p.id_produto] || p.nome.toLowerCase().includes(busca.toLowerCase())).map(p=>
      <Campo key={p.id_produto} label={p.nome+" · "+dinheiro(p.preco)} type="number" min="0" max="9999" placeholder="0"
        name={Number(qtd[p.id_produto])>0?"q_"+p.id_produto:undefined} value={qtd[p.id_produto]||""}
        onChange={e=>atualizar({...qtd,[p.id_produto]:e.target.value})}/>)}
    <strong>Total {dinheiro(total)}</strong><Oculto nome="total" valor={total.toFixed(2)}/>
    <label>Recebido em<select name="forma" required defaultValue=""><option value="">Selecione</option><Formas/></select></label>
    <button disabled={!total}>Concluir venda</button>
  </Form></>
}

export function Operacoes({c,itens,destinos,pagamentos}) {
  const [acao, escolher]=useState("");
  const rota="/equipe/comandas/"+c.id_comanda;
  return <>
    {c.situacao==="Aberta" && itens.length>0 && destinos.length>0 && <details className="painel">
      <summary>Transferir itens</summary><Form action={rota+"/transferir"} className="campos">
      <label>Item<select name="item">{itens.map(i=><option key={i.id_comanda_item} value={i.id_comanda_item}>{i.quantidade} × {i.nome} · {dinheiro(i.unitario)}</option>)}</select></label>
      <Campo name="quantidade" label="Quantidade para transferir" type="number" defaultValue="1" min="1" required/>
      <label>Comanda de destino<select name="destino" defaultValue="" required><option value="">Selecione</option>
      {destinos.map(d=><option key={d.id_comanda} value={d.id_comanda}>#{d.id_comanda} · {d.cliente}</option>)}</select></label>
      <button>Confirmar transferência</button></Form></details>}
    {estado.administrador && pagamentos.some(p=>Number(p.restante)>0 && p.forma_atual!=="Legado") &&
      <details className="painel"><summary>Corrigir pagamento ou registrar devolução</summary><Form action={rota+"/ajustar"} className="campos">
      <label>Pagamento<select name="pagamento">{pagamentos.filter(p=>Number(p.restante)>0 && p.forma_atual!=="Legado").map(p=>
      <option key={p.id_pagamento} value={p.id_pagamento}>#{p.id_pagamento} · {p.forma_atual} · {dinheiro(p.restante)}</option>)}</select></label>
      <label>Ação<select name="forma" required value={acao} onChange={e=>escolher(e.target.value)}><option value="">Selecione</option>
      <optgroup label="Corrigir forma no turno original"><Formas/></optgroup><option value="devolver">Registrar devolução</option></select></label>
      {acao==="devolver" && <><Campo name="valor" label="Valor devolvido" type="number" step=".01" min=".01" required/>
      <Campo name="confirmado" type="checkbox" label="Confirmo que o dinheiro já foi devolvido ao cliente" required/></>}
      <Campo name="motivo" label="Motivo" maxLength={200} required/><button>Confirmar ajuste</button></Form></details>}
  </>
}
