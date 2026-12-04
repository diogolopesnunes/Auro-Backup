import {EditarMovimento} from "./Gestao";
import React from "react";
import { Campo, Form, Oculto, dinheiro } from "./ui";
export default function Credito({ taxa, previa, parcelas, movimentos }) {
  const contratos = Object.groupBy
    ? Object.groupBy(parcelas, (p) => p.id_contrato)
    : parcelas.reduce((m, p) => {
        (m[p.id_contrato] ??= []).push(p);
        return m;
      }, {});
  return (
    <>
      <div className="capa">
        <h1>Gestão de crédito</h1><a href="/equipe/financeiro">Extrato, histórico e relatórios</a>
        <p>
          {taxa
            ? "Taxa vigente de " + taxa.mensal + "% ao mês"
            : "Cadastre a primeira taxa mensal"}
        </p>
      </div>
      <details className="painel">
        <summary>Definir taxa mensal</summary>
        <Form>
          <Campo label="Descrição" name="descricao" maxLength={150}/>
          <Campo
            label="Taxa mensal (%)"
            name="taxa"
            required
            inputMode="decimal"
          />
          <button name="acao" value="taxa">
            Salvar taxa
          </button>
        </Form>
      </details>
      <details className="painel">
        <summary>Receitas e despesas dos tomadores</summary>
        <Form className="campos">
          <Campo
            label="Nome ou identificação do tomador"
            required
            name="tomador"
            maxLength="120"
          />
          <Campo label="Descrição" name="descricao" required maxLength="150" />
          <label>
            Tipo
            <select name="natureza">
              <option>Receita</option>
              <option>Despesa</option>
            </select>
          </label>
          <Campo label="Valor (R$)" required name="valor" inputMode="decimal" />
          <Campo label="Data" required name="data" type="date" />
          <Campo label="Recorrente mensal" type="checkbox" name="fixa" />
          <button name="acao" value="movimento">
            Registrar movimentação
          </button>
        </Form>
        <h3>Extrato</h3>
        {movimentos.map((m, n) => (
          <div key={m.id_movimentacao}>
            {m.tomador} · {m.natureza} · {dinheiro(m.valor)}
            <small>
              {m.descricao} ·{" "}
              {new Date(m.data).toLocaleDateString("pt-BR", {
                timeZone: "UTC",
              })}
              {m.fixa && " · Mensal"}
            </small><EditarMovimento m={m}/>
          </div>
        ))}
      </details>
      {taxa && (
        <section className="painel">
          <h2>Simular empréstimo</h2>
          <Form className="campos">
            <Campo
              label="Nome do tomador"
              name="tomador"
              maxLength="120"
              required
              defaultValue={previa?.tomador}
            />
            <Campo
              label="Valor solicitado (R$)"
              name="principal"
              inputMode="decimal"
              required
              defaultValue={previa?.principal}
            />
            <Campo
              label="Saldo mensal disponível (opcional)"
              placeholder="Calcular pelas receitas e despesas"
              name="saldo"
              inputMode="decimal"
              defaultValue={previa?.saldo}
            />
            <Campo
              label="Parcelas"
              name="quantidade"
              type="number"
              min="1"
              max="120"
              required
              defaultValue={previa?.quantidade}
            />
            <button name="acao" value="simular">
              Simular
            </button>
          </Form>
        </section>
      )}
      {previa && (
        <section className="painel">
          <h2>Simulação de {previa.tomador}</h2>
          <p>
            {previa.quantidade} parcelas · {dinheiro(previa.parcela)} por mês ·
            última de {dinheiro(previa.ultima)}
          </p>
          <p>
            Total {dinheiro(previa.total)} · Comprometimento{" "}
            {previa.comprometimento}% · Risco {previa.risco}
          </p>
          <Form>
            {["tomador", "principal", "saldo", "quantidade", "id_taxa", "mensal"].map(
              (k) => (
                <Oculto key={k} nome={k} valor={previa[k]} />
              ),
            )}
            <button name="acao" value="contratar">
              Confirmar empréstimo
            </button>
          </Form>
        </section>
      )}
      <h2>Contratos e parcelas</h2>
      {!parcelas.length && <p>Nenhum empréstimo registrado.</p>}
      {Object.values(contratos)
        .reverse()
        .map((lista) => {
          const c = lista[0];
          return (
            <details className="painel" key={c.id_contrato}>
              <summary>
                #{c.id_contrato} · {c.tomador} · {dinheiro(c.principal)}
              </summary>
              <small>Taxa contratada {c.mensal}% ao mês</small>
              <ul>
                {lista.map((p) => (
                  <li key={p.numero}>
                    <div>
                      Parcela {p.numero} · {dinheiro(p.valor)}
                      <small>
                        Vence em{" "}
                        {new Date(p.vencimento).toLocaleDateString("pt-BR", {
                          timeZone: "UTC",
                        })}
                      </small>
                    </div>
                    {p.pago_em ? (
                      "Recebida"
                    ) : (
                      <Form
                        onSubmit={(e) => {
                          if (!confirm("Confirmar recebimento desta parcela?"))
                            e.preventDefault();
                        }}
                      >
                        <Oculto nome="contrato" valor={p.id_contrato} />
                        <Oculto nome="numero" valor={p.numero} />
                        <button name="acao" value="receber">
                          Receber
                        </button>
                      </Form>
                    )}
                  </li>
                ))}
              </ul>
            </details>
          );
        })}
    </>
  );
}
