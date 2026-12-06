import React, { useState } from "react";
export const estado = JSON.parse(document.getElementById("estado").textContent);
export const dinheiro = (v) =>
  Number(v).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
export function Form({ children, operacao, ...props }) {
  const [id] = useState(() => crypto.randomUUID());
  return (
    <form method="post" {...props}>
      <input type="hidden" name="csrf" value={estado.csrf} />
      <input type="hidden" name="operacao" value={operacao || id} />
      {children}
    </form>
  );
}
export function Campo({ label, ...props }) {
  return (
    <label>
      {label}
      <input {...props} />
    </label>
  );
}
export function Oculto({ nome, valor }) {
  return <input type="hidden" name={nome} value={valor} />;
}
export function Resumo({ c, itens, total, pago, saldo }) {
  return (
    <section className="painel resumo">
      <div className="linha">
        <h2>{c.cliente || "Comanda avulsa"}</h2>
        <span className="situacao">{c.situacao}</span>
      </div>
      <small>
        Comanda #{c.id_comanda} {c.mesa && " · Mesa " + c.mesa}
      </small>
      <div className="total">
        Total da comanda <strong>{dinheiro(total)}</strong>
      </div>
      <p>Pago: {dinheiro(pago)} · Saldo: {dinheiro(saldo)}</p>
      <ul>
        {itens.map((i, n) => (
          <li key={n}>
            <div>
              <strong>{i.nome}</strong>
              <small>
                {i.quantidade} × {dinheiro(i.unitario)}
              </small>
            </div>
            <b>{dinheiro(i.subtotal)}</b>
          </li>
        ))}
      </ul>
      {!itens.length && <p>Nenhum produto lançado.</p>}
    </section>
  );
}
