import React, { useRef, useState } from "react";

import { lerProduto } from "./Varejo";
export default function Leitor({ produtos, adicionar, varejo = false }) {
  const campo = useRef(null);
  const fila = useRef(Promise.resolve());
  const [mensagem, informar] = useState("");

  const [desconhecido, indicar] = useState("");
  function ler() {
    const codigo = campo.current.value.trim();
    campo.current.value = "";
    campo.current.focus();
    if (!codigo) return;
    const leitura = varejo ? lerProduto(produtos, codigo) : null;
    const produto =
      leitura?.produto || produtos.find((p) => p.codigo_barras === codigo);
    fila.current = fila.current
      .then(async () => {
        indicar(produto ? "" : codigo);
        if (!produto) {
          informar("Código não cadastrado entre os produtos ativos: " + codigo);
          return;
        }
        const confirmado = await adicionar(produto, leitura?.unidades || 1);
        informar(
          confirmado
            ? produto.nome + " adicionado."
            : "Confira o lançamento antes de ler novamente.",
        );
      })
      .catch(() => informar("Falha ao registrar a leitura. Confira os itens."));
  }
  return (
    <form
      className="campos"
      onSubmit={(e) => {
        e.preventDefault();
        ler();
      }}
    >
      <label>
        Ler código de barras
        <input
          ref={campo}
          name="leitura"
          type="text"
          inputMode="numeric"
          autoComplete="off"
          placeholder="Leia o código com o leitor"
          onKeyDown={(e) => {
            if (
              e.key === "Enter" ||
              (e.key === "Tab" && !e.shiftKey && campo.current.value.trim())
            ) {
              e.preventDefault();
              ler();
            }
          }}
        />
      </label>
      <button className="secundario">Adicionar pelo código</button>
      {varejo && desconhecido && (
        <a href={"/equipe/estoque?codigo=" + encodeURIComponent(desconhecido)}>
          Cadastrar produto ou vincular código
        </a>
      )}
      <p role="status">{mensagem}</p>
    </form>
  );
}
