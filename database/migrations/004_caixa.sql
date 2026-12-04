BEGIN;
CREATE TABLE turno (
    id_turno bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    abertura timestamptz NOT NULL DEFAULT clock_timestamp(),
    aberto_por bigint NOT NULL REFERENCES usuario,
    fechamento timestamptz, fechado_por bigint REFERENCES usuario,
    pix numeric(18,2), cartao numeric(18,2), dinheiro numeric(18,2)
);
CREATE UNIQUE INDEX turno_aberto ON turno ((true)) WHERE fechamento IS NULL;
CREATE TABLE pagamento (
    id_pagamento bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_turno bigint REFERENCES turno,
    id_comanda bigint NOT NULL REFERENCES comanda,
    recebido_em timestamptz NOT NULL DEFAULT clock_timestamp(),
    forma text NOT NULL CHECK (forma IN ('Pix','Cartão','Dinheiro','Legado')),
    valor numeric(18,2) NOT NULL CHECK (valor > 0)
);
CREATE INDEX pagamento_comanda ON pagamento(id_comanda);
CREATE INDEX pagamento_turno ON pagamento(id_turno);
CREATE INDEX pagamento_data ON pagamento(recebido_em);
INSERT INTO pagamento(id_comanda, recebido_em, forma, valor)
SELECT id_comanda, fechamento, 'Legado', pago FROM comanda WHERE situacao='Fechada' AND pago>0;
COMMIT;
