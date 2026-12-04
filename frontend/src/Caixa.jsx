import React, {useState} from "react";
import {Campo, Form, Oculto, dinheiro} from "./ui";

export function Receber({saldo, total}) {
  const [modo, escolher] = useState("inteiro");
  const [pessoas, dividir] = useState(2);
  const parcela = Math.ceil(Math.round(Number(saldo)*100)/Math.max(1,pessoas))/100;
  return <details className="painel"><summary>Receber pagamento · {dinheiro(saldo)} em aberto</summary>
    {Number(saldo) > 0 ? <Form className="campos">
      <Oculto nome="saldo" valor={Number(saldo).toFixed(2)}/>
      <label>Como receber<select value={modo} onChange={e=>escolher(e.target.value)}>
        <option value="inteiro">Saldo inteiro</option><option value="dividir">Dividir igualmente</option>
        <option value="livre">Informar valor</option></select></label>
      {modo==="dividir" && <Campo label="Quantas pessoas ainda vão pagar?" type="number" min="1" required value={pessoas} onChange={e=>dividir(e.target.value)}/>}
      <Campo key={modo+":"+saldo+":"+pessoas} label="Valor deste pagamento (R$)" name="valor" type="number" step=".01" min=".01" max={saldo} required
        readOnly={modo!=="livre"} defaultValue={modo==="livre"?"":Number(modo==="dividir"?parcela:saldo).toFixed(2)}/>
      <label>Forma de pagamento<select name="forma" required defaultValue=""><option value="">Selecione</option>
        {["Pix","Cartão","Dinheiro"].map(f=><option key={f}>{f}</option>)}</select></label>
      <Campo label="Fechar a comanda se quitar o saldo" name="encerrar" type="checkbox" defaultChecked/>
      <button name="acao" value="receber">Confirmar recebimento</button>
    </Form> : <Form><Oculto nome="total_exibido" valor={Number(total).toFixed(2)}/><button name="acao" value="fechar">Fechar comanda quitada</button></Form>}
  </details>
}

const formas = {pix:"Pix",cartao:"Cartão",dinheiro:"Dinheiro"};
export function Caixa({turnos,movimentos}) {
  const aberto = turnos.find(t=>!t.fechamento);
  return <><h1>Caixa por turno</h1>
    {!aberto && <Form className="campos"><Campo name="fundo" label="Fundo de troco inicial (R$)" type="number" min="0" step=".01" defaultValue="0" required/><button name="acao" value="abrir">Abrir turno</button></Form>}
    {turnos.map(t=><section className="painel" key={t.id_turno}>
      <h2>Turno {t.id_turno} · {t.fechamento?"Fechado":"Aberto"}</h2>
      <p>{new Date(t.abertura).toLocaleString("pt-BR",{timeZone:"America/Sao_Paulo"})}</p>
      {Object.entries(formas).map(([k,n])=><p key={k}>{n} · esperado {dinheiro(t["esperado_"+k])}
        {t.fechamento && <> · conferido {dinheiro(t[k])} · diferença {dinheiro(t[k]-t["esperado_"+k])}</>}</p>)}
      <p>Fundo de troco: {dinheiro(t.fundo)}</p>
      {movimentos.filter(m=>m.id_turno===t.id_turno).map((m,i)=><p key={i}>{dinheiro(m.valor)} · {m.motivo} · {m.nome}</p>)}
      {!t.fechamento && <details><summary>Entrada ou retirada da gaveta</summary><Form className="campos">
        <Oculto nome="turno" valor={t.id_turno}/><label>Movimento<select name="acao"><option value="reforco">Reforço</option><option value="retirada">Retirada</option></select></label>
        <Campo name="valor" label="Valor" type="number" step=".01" min=".01" required/>
        <Campo name="motivo" label="Motivo" maxLength={200} required/><button>Registrar movimento</button></Form></details>}
      {!t.fechamento && <details><summary>Conferir e fechar turno</summary><Form className="campos">
        <Oculto nome="turno" valor={t.id_turno}/><Oculto nome="quantidade" valor={t.quantidade}/>
        {Object.entries(formas).map(([k,n])=><Campo key={k} label={n+" conferido (R$)"} name={k} type="number" min="0" step=".01" required/>)}
        <button name="acao" value="fechar">Confirmar fechamento</button></Form></details>}
    </section>)}</>
}
