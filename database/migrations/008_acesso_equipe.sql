BEGIN;
UPDATE usuario SET atendimento=true WHERE tipo IN (1,2) AND NOT atendimento;
COMMIT;
