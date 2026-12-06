BEGIN;
CREATE INDEX comanda_fechada_data ON comanda(fechamento) WHERE situacao='Fechada';
CREATE INDEX ajuste_pagamento_data ON ajuste_pagamento(data);
COMMIT;
