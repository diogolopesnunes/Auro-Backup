BEGIN;
ALTER TABLE credito_taxa ADD COLUMN descricao varchar(150) NOT NULL DEFAULT '', ADD COLUMN encerrada_em timestamptz;
ALTER TABLE credito_movimentacao ADD COLUMN estornada_em timestamptz, ADD COLUMN estornada_por bigint REFERENCES usuario;
UPDATE credito_taxa antiga SET encerrada_em=(SELECT min(inicio) FROM credito_taxa seguinte WHERE seguinte.id_taxa>antiga.id_taxa) WHERE antiga.encerrada_em IS NULL;
CREATE VIEW credito_extrato AS
 SELECT tomador,descricao,data,natureza,valor,fixa FROM credito_movimentacao WHERE estornada_em IS NULL
 UNION ALL SELECT tomador,'Empréstimo #'||id_contrato,criado,'Receita',principal,false FROM credito_contrato
 UNION ALL SELECT c.tomador,'Parcela '||p.numero||' do contrato #'||c.id_contrato,p.vencimento,'Despesa',p.valor,false
 FROM credito_parcela p JOIN credito_contrato c USING(id_contrato);
COMMIT;
