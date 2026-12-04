import React from "react";
import { createRoot } from "react-dom/client";
import Cliente from "./Cliente";
import { Administradores, Financeiro } from "./Gestao";
import Credito from "./Credito";
import { Login, Comandas, Detalhe, Produtos, Acesso } from "./Equipe";
import { estado, Form } from "./ui";
const paginas = {
  administradores: Administradores, financeiro: Financeiro,
  cliente: Cliente,
  login: Login,
  comandas: Comandas,
  detalhe: Detalhe,
  produtos: Produtos,
  acesso: Acesso,
  credito: Credito,
  erro: ({ mensagem }) => <p role="alert">{mensagem}</p>,
};
const Pagina = paginas[estado.pagina];
const equipe = [
  "comandas",
  "detalhe",
  "produtos",
  "acesso",
  "credito", "administradores", "financeiro",
].includes(estado.pagina);
function App() {
  return (
    <>
      <header>
        <div className="barra">
          <div className="marca">
            <img src="/marca/logo_escura.png" alt="Auro" />
            <span>Cervejaria</span>
          </div>
          {equipe && (
            <nav>
              <a href="/equipe">Comandas</a>
              <a href="/equipe/produtos">Produtos</a>
              <a href="/equipe?historico=1">Histórico</a>
              {estado.desenvolvedor && <a href="/equipe/administradores">Administradores</a>}
              {estado.admin && <a href="/equipe/credito">Crédito</a>}
              <Form action="/equipe/sair">
                <button className="texto">Sair</button>
              </Form>
            </nav>
          )}
        </div>
      </header>
      <main>
        {estado.mensagens.map((m, n) => (
          <p key={n} className="aviso" role="alert">
            {m}
          </p>
        ))}
        <Pagina {...estado.dados} />
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
