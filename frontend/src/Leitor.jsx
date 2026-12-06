import React, {useRef, useState} from "react";

export default function Leitor({produtos, adicionar}) {
  const campo = useRef(null);
  const fila = useRef(Promise.resolve());
  const [mensagem, informar] = useState("");

  function ler() {
    const codigo = campo.current.value.trim();
    campo.current.value = "";
    campo.current.focus();
    if (!codigo) return;
    const produto = produtos.find(p => p.codigo_barras === codigo);
    fila.current = fila.current.then(async () => {
      if (!produto) {
        informar("Código não cadastrado entre os produtos ativos: " + codigo);
        return;
      }
      const confirmado = await adicionar(produto);
      informar(confirmado ? produto.nome + " adicionado." : "Confira o lançamento antes de ler novamente.");
    }).catch(() => informar("Falha ao registrar a leitura. Confira os itens."));
  }
  return <form className="campos" onSubmit={e => {e.preventDefault(); ler();}}>
    <label>Ler código de barras<input ref={campo} name="leitura" type="text" inputMode="numeric"
      autoComplete="off" placeholder="Leia o código com o leitor" onKeyDown={e => {
        if (e.key === "Enter" || (e.key === "Tab" && !e.shiftKey && campo.current.value.trim())) {
          e.preventDefault();
          ler();
        }
      }}/></label>
    <button className="secundario">Adicionar pelo código</button>
    <p role="status">{mensagem}</p>
  </form>;
}
