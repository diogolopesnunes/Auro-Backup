import React, { useState } from "react";
import { Campo, Form, Oculto, dinheiro } from "./ui";
import { Escolha } from "./Escolha";

const moedaProps = { type: "number", min: "0", step: ".01" };
const quantidadeProps = {
  type: "number",
  min: 1,
  step: 1,
  defaultValue: 1,
  required: true,
};
export const tituloProduto = (p) =>
  [p.nome, p.variacao, p.sku].filter(Boolean).join(" · ");
export function lerProduto(produtos, codigo) {
  const p = produtos.find(
    (p) =>
      Object.hasOwn(p.codigos || {}, codigo) ||
      p.codigo_barras === codigo ||
      "@" + p.id_produto === codigo,
  );
  return p && { produto: p, unidades: Number(p.codigos?.[codigo] || 1) };
}
function Seletor({ produtos, ...props }) {
  return (
    <label>
      Produto
      <select name="produto" required {...props}>
        <option value="">Selecione</option>
        {produtos.map((p) => (
          <option key={p.id_produto} value={p.id_produto}>
            {tituloProduto(p)}
          </option>
        ))}
      </select>
    </label>
  );
}
function Acao({ nome }) {
  return <Oculto nome="acao" valor={nome} />;
}
function Ficha({ p = {} }) {
  return (
    <>
      <Campo
        label="Modelo ou família"
        name="modelo"
        defaultValue={p.modelo}
        maxLength={120}
      />
      <Campo
        label="Variação (cor, tamanho…)"
        name="variacao"
        defaultValue={p.variacao}
        maxLength={80}
      />
      <Campo label="SKU" name="sku" defaultValue={p.sku} maxLength={64} />
      <Campo
        label="Custo por unidade"
        name="custo"
        {...moedaProps}
        defaultValue={p.custo}
      />
      <Campo
        label="Estoque mínimo"
        name="minimo"
        type="number"
        min="0"
        defaultValue={p.minimo || 0}
        required
      />
    </>
  );
}
function Inventario({ produtos }) {
  const [valores, alterar] = useState({});
  const [aviso, informar] = useState("");
  function bipar(e) {
    e.preventDefault();
    const campo = e.currentTarget.elements.leitura;
    const lido = lerProduto(produtos, campo.value.trim());
    if (lido) {
      const id = lido.produto.id_produto;
      alterar((v) => ({ ...v, [id]: Number(v[id] || 0) + lido.unidades }));
      informar(tituloProduto(lido.produto));
    } else informar("Código desconhecido.");
    campo.select();
  }
  return (
    <details className="painel">
      <summary>Inventário por leitura</summary>
      <form onSubmit={bipar} className="campos">
        <Campo
          label="Código da etiqueta"
          name="leitura"
          onKeyDown={(e) => {
            if (e.key === "Tab" && e.target.value) {
              e.preventDefault();
              e.target.form.requestSubmit();
            }
          }}
        />
        <button>Contar embalagem</button>
      </form>
      <p role="status">{aviso}</p>
      <Form className="campos">
        <Acao nome="inventario" />
        {produtos.map((p) => (
          <label key={p.id_produto}>
            {tituloProduto(p)} · saldo {p.saldo}
            <input
              type="number"
              min="0"
              placeholder="Não contado"
              name={
                valores[p.id_produto] !== undefined
                  ? "contado_" + p.id_produto
                  : undefined
              }
              value={valores[p.id_produto] ?? ""}
              onChange={(e) => {
                const v = { ...valores };
                if (e.target.value === "") delete v[p.id_produto];
                else v[p.id_produto] = e.target.value;
                alterar(v);
              }}
            />
            <Oculto nome={"base_" + p.id_produto} valor={p.saldo} />
          </label>
        ))}
        <button disabled={!Object.keys(valores).length}>
          Aplicar itens contados
        </button>
      </Form>
    </details>
  );
}
export function Estoque({ produtos, movimentos, codigo }) {
  const [busca, filtrar] = useState("");
  const [id, selecionar] = useState("");
  const p = produtos.find((p) => String(p.id_produto) === id);
  const exibidos = produtos.filter(
    (p) =>
      [tituloProduto(p), p.modelo, ...Object.keys(p.codigos)]
        .join(" ")
        .toLowerCase()
        .includes(busca.toLowerCase()) || "@" + p.id_produto === busca,
  );
  return (
    <>
      <h1>Produtos e estoque</h1>
      <a href="/equipe/produtos">Fotos, preços e situação dos produtos</a>
      <details className="painel" open={codigo ? true : undefined}>
        <summary>Novo produto ou variação</summary>
        <Form className="campos">
          <Acao nome="criar" />
          <Campo name="nome" label="Nome" required maxLength={120} />
          <Campo name="preco" label="Preço de venda" {...moedaProps} required />
          <Ficha />
          <Campo
            label="Código da etiqueta"
            name="codigo"
            defaultValue={codigo}
          />
          <Campo
            label="Unidades por leitura"
            name="unidades"
            {...quantidadeProps}
          />
          <button>Cadastrar</button>
        </Form>
      </details>
      <details className="painel" open={codigo ? true : undefined}>
        <summary>Vincular etiqueta a produto existente</summary>
        <Form className="campos">
          <Acao nome="codigo" />
          <Seletor produtos={produtos} />
          <Campo label="Código" name="codigo" defaultValue={codigo} required />
          <Campo
            label="Unidades por embalagem"
            name="unidades"
            {...quantidadeProps}
          />
          <button>Vincular código</button>
        </Form>
      </details>
      <section className="painel">
        <h2>Consultar preço e saldo</h2>
        <Campo
          label="Nome, SKU ou código"
          value={busca}
          onChange={(e) => filtrar(e.target.value)}
        />
        {exibidos.map((p) => (
          <div className="lancamento" key={p.id_produto}>
            <div>
              <strong>{tituloProduto(p)}</strong>
              <small>
                {dinheiro(p.preco)} · {p.saldo} un.{" "}
                {p.saldo <= p.minimo ? " · Repor" : ""}
              </small>
            </div>
            <button onClick={() => selecionar(String(p.id_produto))}>
              Ficha
            </button>
            <a
              target="_blank"
              rel="noreferrer"
              href={"/equipe/etiqueta/" + p.id_produto}
            >
              Etiqueta
            </a>
          </div>
        ))}
      </section>
      {p && (
        <section key={id} className="painel">
          <h2>{tituloProduto(p)}</h2>
          <Form className="campos">
            <Acao nome="ficha" />
            <Oculto nome="produto" valor={id} />
            <Ficha p={p} />
            <button>Salvar ficha</button>
          </Form>
          <Form className="campos">
            <Oculto nome="produto" valor={id} />
            <label>
              Movimento
              <select name="acao">
                <option value="entrada">Entrada</option>
                <option value="perda">Perda ou avaria</option>
              </select>
            </label>
            <Campo name="quantidade" label="Unidades" {...quantidadeProps} />
            <Campo name="motivo" label="Motivo" required />
            <button>Registrar movimento</button>
          </Form>
        </section>
      )}
      <Inventario produtos={produtos} />
      <details className="painel">
        <summary>Importar produtos por CSV</summary>
        <Form className="campos" encType="multipart/form-data">
          <Acao nome="importar" />
          <Campo
            label="CSV UTF-8 com cabeçalho nome;preco;sku"
            name="arquivo"
            type="file"
            accept=".csv"
            required
          />
          <button>Importar catálogo</button>
        </Form>
      </details>
      <details className="painel">
        <summary>Últimos movimentos de estoque</summary>
        {movimentos.map((m) => (
          <p key={m.id_movimento}>
            {new Date(m.data).toLocaleDateString("pt-BR")} · {m.nome} ·{" "}
            {m.quantidade} un. · {m.motivo} · {m.responsavel}
            {m.id_comanda && (
              <a href={"/equipe/comandas/" + m.id_comanda}>
                {" "}
                · Venda #{m.id_comanda}
              </a>
            )}
          </p>
        ))}
      </details>
    </>
  );
}
export function Compras({ produtos, pedidos }) {
  return (
    <>
      <h1>Compras e reposição</h1>
      <section className="painel">
        <h2>Repor</h2>
        {produtos
          .filter((p) => p.saldo <= p.minimo)
          .map((p) => (
            <p key={p.id_produto}>
              {tituloProduto(p)} · {p.saldo} em estoque · mínimo {p.minimo}
            </p>
          ))}
      </section>
      <Form className="painel campos">
        <h2>Pedido ao fornecedor</h2>
        <Acao nome="pedir" />
        <Campo
          name="fornecedor"
          label="Fornecedor"
          required
          list="fornecedores"
        />
        <datalist id="fornecedores">
          {[...new Set(pedidos.map((p) => p.fornecedor))].map((n) => (
            <option key={n}>{n}</option>
          ))}
        </datalist>
        <Seletor produtos={produtos} />
        <Campo
          label="Unidades pedidas"
          name="quantidade"
          {...quantidadeProps}
        />
        <Campo label="Custo unitário" name="custo" {...moedaProps} required />
        <button>Criar pedido</button>
      </Form>
      {pedidos.map((p) => (
        <section className="painel" key={p.id_pedido}>
          <h2>
            #{p.id_pedido} · {p.fornecedor}
          </h2>
          <p>
            {p.nome} · {p.recebido} de {p.pedido} unidades recebidas
          </p>
          {p.recebido < p.pedido && (
            <Form className="campos">
              <Acao nome="receber" />
              <Oculto nome="pedido" valor={p.id_pedido} />
              <Campo
                name="quantidade"
                label="Quantidade entregue"
                {...quantidadeProps}
                max={p.pedido - p.recebido}
              />
              <Campo
                name="vencimento"
                label="Vencimento da compra"
                type="date"
                required
              />
              <button>Registrar recebimento</button>
            </Form>
          )}
        </section>
      ))}
    </>
  );
}
function Periodo({ inicio, fim }) {
  return (
    <form className="painel campos">
      <Campo
        label="De"
        name="inicio"
        type="date"
        defaultValue={inicio}
        required
      />
      <Campo label="Até" name="fim" type="date" defaultValue={fim} required />
      <button>Consultar período</button>
    </form>
  );
}
export function Financeiro({ pendentes, fluxo, inicio, fim }) {
  const [acao, escolher] = useState("pagar");
  const realizado = fluxo
    .filter((f) => f.realizado)
    .reduce((s, f) => s + Number(f.valor), 0);
  const previsto = fluxo.reduce((s, f) => s + Number(f.valor), 0);
  return (
    <>
      <h1>Financeiro</h1>
      <Periodo inicio={inicio} fim={fim} />
      <section className="painel">
        <h2>Movimento líquido no período</h2>
        <p>
          Realizado {dinheiro(realizado)} · Projetado com pendências{" "}
          {dinheiro(previsto)}
        </p>
        {fluxo.map((f, i) => (
          <p key={i}>
            {new Date(f.dia).toLocaleDateString("pt-BR", { timeZone: "UTC" })} ·{" "}
            {f.descricao} · {f.conta} · {dinheiro(f.valor)} ·{" "}
            {f.realizado ? "Realizado" : "Previsto"}
          </p>
        ))}
      </section>
      <Form className="painel campos">
        <h2>Novo lançamento</h2>
        <label>
          Operação
          <select
            name="acao"
            value={acao}
            onChange={(e) => escolher(e.target.value)}
          >
            <option value="pagar">Conta a pagar</option>
            <option value="receber">Conta a receber</option>
            <option value="transferir">Transferir entre banco e gaveta</option>
          </select>
        </label>
        <Campo name="descricao" label="Descrição" required />
        <Campo
          name="valor"
          label="Valor total"
          {...moedaProps}
          min=".01"
          required
        />
        <label>
          {acao === "transferir" ? "Origem da transferência" : "Conta"}
          <select name="conta">
            <option>Banco</option>
            <option>Gaveta</option>
          </select>
        </label>
        {acao !== "transferir" && (
          <>
            <Campo
              name="vencimento"
              label="Primeiro vencimento"
              type="date"
              required
            />
            <Campo
              name="parcelas"
              label="Parcelas mensais"
              {...quantidadeProps}
              max="120"
            />
          </>
        )}
        <button>Registrar</button>
      </Form>
      <section className="painel">
        <h2>Contas em aberto</h2>
        {pendentes.map((t) => (
          <details key={t.id_titulo}>
            <summary>
              {t.descricao} · {dinheiro(t.valor)} ·{" "}
              {new Date(t.vencimento).toLocaleDateString("pt-BR", {
                timeZone: "UTC",
              })}
            </summary>
            <Form className="campos">
              <Acao nome="previsao" />
              <Oculto nome="titulo" valor={t.id_titulo} />
              <Campo
                name="vencimento"
                label="Ajustar vencimento"
                type="date"
                required
                defaultValue={new Date(t.vencimento).toISOString().slice(0, 10)}
              />
              {t.valor > 0 && (
                <Campo
                  name="taxa"
                  label="Taxa prevista (R$)"
                  {...moedaProps}
                  defaultValue={t.taxa}
                />
              )}
              <button>Salvar previsão</button>
            </Form>
            <Form className="campos">
              <Acao nome="baixar" />
              <Oculto nome="titulo" valor={t.id_titulo} />
              {t.valor > 0 && (
                <Campo
                  name="taxa"
                  label="Taxa descontada (R$)"
                  {...moedaProps}
                  defaultValue={t.taxa}
                />
              )}
              <button>
                Confirmar {t.valor > 0 ? "recebimento" : "pagamento"}
              </button>
            </Form>
          </details>
        ))}
      </section>
    </>
  );
}
export function Troca({ c, itens, produtos }) {
  const [id, selecionar] = useState(""),
    [item, escolher] = useState(itens[0]?.id_comanda_item),
    [q, qtd] = useState(1),
    [u, unidades] = useState(1);
  if (c.situacao !== "Fechada" || !itens.length) return null;
  if (!location.search.includes("trocar="))
    return <a href={"?trocar=1"}>Troca ou devolução por item</a>;
  const valor =
    Number(produtos.find((p) => p.id_produto == id)?.preco || 0) * u;
  const diferenca =
    valor -
    Number(itens.find((i) => i.id_comanda_item == item)?.unitario || 0) * q;
  return (
    <Form
      className="painel campos"
      action={"/equipe/comandas/" + c.id_comanda + "/troca"}
    >
      <h2>Troca ou devolução</h2>
      <label>
        Item devolvido
        <select
          name="item"
          value={item}
          onChange={(e) => escolher(e.target.value)}
        >
          {itens.map((i) => (
            <option key={i.id_comanda_item} value={i.id_comanda_item}>
              {i.nome} · {dinheiro(i.unitario)}
            </option>
          ))}
        </select>
      </label>
      <Campo
        label="Quantidade devolvida"
        type="number"
        name="quantidade"
        min="1"
        value={q}
        onChange={(e) => qtd(e.target.value)}
        required
      />
      <label>
        Destino
        <select name="destino">
          <option value="estoque">Volta ao estoque</option>
          <option value="avaria">Avaria</option>
        </select>
      </label>
      <Campo name="motivo" label="Motivo" required />
      <Seletor
        produtos={produtos}
        required={false}
        value={id}
        onChange={(e) => selecionar(e.target.value)}
      />
      {id && (
        <Campo
          label="Unidades do produto de troca"
          name="unidades"
          type="number"
          min="1"
          value={u}
          onChange={(e) => unidades(e.target.value)}
          required
        />
      )}
      <Oculto nome="total_novo" valor={valor.toFixed(2)} />
      <strong>
        {diferenca > 0 ? "Receber" : "Devolver"} {dinheiro(Math.abs(diferenca))}
      </strong>
      {diferenca > 0 && <Escolha titulo="Receber diferença em" nome="forma" />}
      <button>Confirmar operação</button>
    </Form>
  );
}
export function Estatisticas({ linhas, formas, inicio, fim }) {
  const vendas = new Set(linhas.filter((l) => l.venda).map((l) => l.id_comanda))
    .size;
  const soma = (chave) => linhas.reduce((s, l) => s + Number(l[chave]), 0);
  const produtos = Object.create(null);
  for (const l of linhas)
    produtos[l.nome] =
      (Object.hasOwn(produtos, l.nome) ? produtos[l.nome] : 0) + l.unidades;
  return (
    <>
      <h1>Estatísticas de vendas</h1>
      <Periodo inicio={inicio} fim={fim} />
      <section className="painel">
        <h2>Vendas no período</h2>
        <p>
          {vendas} vendas · Vendas líquidas {dinheiro(soma("valor"))} · Ticket
          médio bruto{" "}
          {dinheiro(
            vendas
              ? linhas
                  .filter((l) => l.venda)
                  .reduce((s, l) => s + Number(l.valor), 0) / vendas
              : 0,
          )}
        </p>
        <p>
          Margem bruta estimada {dinheiro(soma("margem"))}
          {linhas.some((l) => l.margem === null) &&
            " · Parcial: há itens sem custo registrado"}
        </p>
        {formas.map((f) => (
          <p key={f.forma}>
            {f.forma} · {dinheiro(f.valor)}
          </p>
        ))}
      </section>
      <section className="painel">
        <h2>Mais vendidos</h2>
        {Object.entries(produtos)
          .sort((a, b) => b[1] - a[1])
          .map(([nome, q]) => (
            <p key={nome}>
              {nome} · {q} unidades líquidas
            </p>
          ))}
      </section>
      <details className="painel">
        <summary>Ver lançamentos</summary>
        {linhas.map((l, i) => (
          <p key={i}>
            <a href={"/equipe/comandas/" + l.id_comanda}>
              Venda #{l.id_comanda}
            </a>{" "}
            · {l.nome} · {dinheiro(l.valor)}
          </p>
        ))}
      </details>
    </>
  );
}
