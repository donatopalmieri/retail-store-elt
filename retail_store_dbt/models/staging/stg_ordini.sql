-- models/staging/stg_ordini.sql

SELECT 
  id_ordine,
  id_cliente,
  cast(data_ordine as timestamp) as data_ordine,
  stato_ordine,
  metodo_pagamento,
  cast(totale_ordine as decimal(12,2)) as totale_ordine
FROM {{ source('staging_raw', 'raw_ordini') }}