import {tituloProduto} from "./Varejo";
import Leitor from "./Leitor";
import {Escolha} from "./Escolha";
import React, {useRef, useState, useEffect} from "react";
import {Campo, Form, Oculto, dinheiro, estado} from "./ui";

export function Balcao({produtos,operador}) {
  const chave="erisia-pdv-"+operador;
  for (const sufixo of ["", "-guardada"]) {
    const anterior = localStorage.getItem("auro-pdv-" + operador + sufixo);
    if (anterior && !localStorage.getItem(chave + sufixo)) localStorage.setItem(chave + sufixo, anterior);
    if (anterior) localStorage.removeItem("auro-pdv-" + operador + sufixo);
  }
  const [inicial]=useState(()=>JSON.parse(localStorage.getItem(chave)||"null") || {id:crypto.randomUUID(),q:{}});
  const [operacao,novaOperacao]=useState(inicial.id);
  const [quantidades, setQuantidades] = useState(inicial.q);
  const [guardada, guardar]=useState(()=>JSON.parse(localStorage.getItem(chave+"-guardada")||"null"));
  const [forma, pagar]=useState("Dinheiro");
  const [entregue, entregar]=useState("");
  useEffect(()=>{localStorage.setItem(chave,JSON.stringify({id:operacao,q:quantidades}));},[chave,operacao,quantidades]);
  function alternarCarrinho(){
    const atual=Object.values(quantidades).some(q=>q>0)?{id:operacao,q:quantidades}:null;
    if(atual)localStorage.setItem(chave+"-guardada",JSON.stringify(atual));else localStorage.removeItem(chave+"-guardada");
    guardar(atual);novaOperacao(guardada?.id || crypto.randomUUID());setQuantidades(guardada?.q || {});entregar("");
  }
  const [busca, setBusca] = useState("");
  const catalogo = useRef(null);
  const itens = produtos.filter(p => quantidades[p.id_produto] > 0);
  const encontrados = produtos.filter(p => tituloProduto(p).toLowerCase().includes(busca.trim().toLowerCase()));
  const subtotal = p => Math.round(Number(p.preco) * 100) * quantidades[p.id_produto];
  const total = itens.reduce((soma, p) => soma + subtotal(p), 0) / 100;

  function ajustar(id, delta) {
    setQuantidades(atuais => ({...atuais, [id]: Math.min(9999, Math.max(0, (atuais[id] || 0) + delta))}));
  }

  return <><h1>Ponto de venda</h1>
    <section className="painel itens">
      <h2>Itens da venda</h2>
      <Leitor varejo produtos={produtos} adicionar={(p,unidades)=>{
        if ((quantidades[p.id_produto]||0)+unidades>9999) return false;
        ajustar(p.id_produto,unidades);
        return true;
      }}/>
      {itens.length === 0 && <p>Nenhum produto adicionado.</p>}
      {itens.map(p => <article className="item" key={p.id_produto}>
        <div><strong>{tituloProduto(p)}</strong><small>{dinheiro(p.preco)} por unidade</small></div>
        <b>{dinheiro(subtotal(p) / 100)}</b>
        <div className="controle">
          <button aria-label={"Diminuir " + p.nome} onClick={() => ajustar(p.id_produto, -1)}>−</button>
          {quantidades[p.id_produto]} un.
          <button aria-label={"Aumentar " + p.nome} disabled={quantidades[p.id_produto] >= 9999}
            onClick={() => ajustar(p.id_produto, 1)}>+</button>
        </div>
        {quantidades[p.id_produto] > 1 && <button className="texto"
          onClick={() => setQuantidades(atuais => ({...atuais, [p.id_produto]: 0}))}>Remover item</button>}
      </article>)}
      <button onClick={() => {setBusca(""); catalogo.current.showModal();}}>Adicionar produto</button>
    </section>
    <dialog ref={catalogo} aria-labelledby="titulo-produtos">
      <div className="linha"><h2 id="titulo-produtos">Adicionar produto</h2>
        <button onClick={() => catalogo.current.close()}>Voltar à venda</button></div>
      <Campo label="Buscar produto" type="search" value={busca} onChange={e => setBusca(e.target.value)}/>
      {encontrados.length === 0 && <p>Nenhum produto encontrado.</p>}
      {encontrados.map(p => <div className="lancamento" key={p.id_produto}>
        <div><b>{tituloProduto(p)}</b><small>{dinheiro(p.preco)} · {quantidades[p.id_produto] || 0} na venda</small></div>
        <button aria-label={"Adicionar " + p.nome} disabled={quantidades[p.id_produto] >= 9999}
          onClick={() => ajustar(p.id_produto, 1)}>+ 1</button>
      </div>)}
    </dialog>
    <button type="button" disabled={!itens.length && !guardada} onClick={alternarCarrinho}>{guardada?"Retomar venda guardada":"Guardar venda"}</button>
    <Form operacao={operacao} className="painel campos">
      {itens.map(p => <Oculto key={p.id_produto} nome={"q_" + p.id_produto} valor={quantidades[p.id_produto]}/>)}
      <strong>Total {dinheiro(total)}</strong><Oculto nome="total" valor={total.toFixed(2)}/>
      <Escolha titulo="Recebido em" nome="forma" valor={forma} aoMudar={pagar}/>
      {forma==="Dinheiro" && <><Campo label="Dinheiro entregue (R$)" name="entregue" type="number" step=".01" min={total} value={entregue} onChange={e=>entregar(e.target.value)}/>
      <strong>Troco {dinheiro(Math.max(0,Number(entregue)-total))}</strong></>}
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
    {pagamentos.some(p=>Number(p.restante)>0 && p.forma_atual!=="Legado") &&
      <details className="painel"><summary>Corrigir pagamento ou registrar devolução</summary><Form action={rota+"/ajustar"} className="campos">
      <label>Pagamento<select name="pagamento">{pagamentos.filter(p=>Number(p.restante)>0 && p.forma_atual!=="Legado").map(p=>
      <option key={p.id_pagamento} value={p.id_pagamento}>#{p.id_pagamento} · {p.forma_atual} · {dinheiro(p.restante)}</option>)}</select></label>
      <label>Ação<select required name="acao_ajuste" value={acao} onChange={e=>escolher(e.target.value)}>
        <option value="">Selecione</option><option value="corrigir">Corrigir forma antes do fechamento</option>
        <option value="devolver">Registrar devolução</option></select></label>
      {acao==="corrigir" && <Escolha titulo="Forma correta" nome="forma"/>}
      {acao==="devolver" && <Oculto nome="forma" valor="devolver"/>}
      {acao==="devolver" && <><Campo name="valor" label="Valor devolvido" type="number" step=".01" min=".01" required/>
      <Campo name="confirmado" type="checkbox" label="Confirmo que o dinheiro já foi devolvido ao cliente" required/></>}
      <Campo name="motivo" label="Motivo" maxLength={200} required/><button>Confirmar ajuste</button></Form></details>}
  </>
}
