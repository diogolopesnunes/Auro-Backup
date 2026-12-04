import {Balcao} from "./Balcao";
import {Caixa} from "./Caixa";
import React from "react";
import { createRoot } from "react-dom/client";
import Cliente from "./Cliente";
import { Pessoas, Ganhos } from "./Gestao";
import { Login, Comandas, Detalhe, Produtos, Acesso } from "./Equipe";
import { estado, Form } from "./ui";
const paginas = {
  administradores: Pessoas, ganhos: Ganhos,
  balcao: Balcao, caixa: Caixa, cliente: Cliente,
  login: Login,
  comandas: Comandas,
  detalhe: Detalhe,
  produtos: Produtos,
  acesso: Acesso,
  erro: ({ mensagem }) => <p role="alert">{mensagem}</p>,
};
const Pagina = paginas[estado.pagina];
const equipe = [
  "comandas",
  "detalhe",
  "produtos",
  "acesso",
  "administradores", "ganhos", "caixa", "balcao",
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
              <a href="/equipe/balcao">Venda rápida</a>
              <a href="/equipe/caixa">Caixa</a>
              <a href="/equipe/produtos">Produtos</a>
              <a href="/equipe?historico=1">Histórico</a>
              {estado.administrador && <a href="/equipe/pessoas">Equipe</a>}
              {estado.administrador && <a href="/equipe/ganhos">Ganhos</a>}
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
