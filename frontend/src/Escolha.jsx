import React from "react";

const formas = [["Pix","Pix"], ["Cartão","Cartão"], ["Dinheiro","Dinheiro"]];

export function Escolha({titulo, nome, opcoes = formas, valor, aoMudar}) {
  return <fieldset className="escolha">
    <legend>{titulo}</legend>
    <div>{opcoes.map(([id, rotulo]) => <label key={id}>
      <input type="radio" name={nome} value={id} required
        checked={valor === undefined ? undefined : valor === id}
        onChange={aoMudar && (() => aoMudar(id))}/>
      <span>{rotulo}</span>
    </label>)}</div>
  </fieldset>;
}
