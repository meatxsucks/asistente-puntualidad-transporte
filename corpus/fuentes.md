# Fuentes de datos y sus campos

## Posiciones de buses
Fuente: `GET http://www.dtpmetropolitano.cl/posiciones`, con autenticación HTTP Basic: el usuario y la clave van en la cabecera `Authorization`, no en la URL. Los datos se actualizan cada 1 minuto, así que no tiene sentido consultar más seguido. La respuesta es un JSON con `fecha_consulta` (aaaammddHHMMSS, en hora de Santiago) y `posiciones`, una lista de textos. Cada texto es un bus con entre 1 y 4 lecturas, separadas por punto y coma. En la práctica llegan cada 30 s o cada 300 s.

Cada lectura tiene 12 campos: fecha y hora del GPS en UTC (dd-mm-aaaa HH:MM:SS), patente, latitud, longitud (WGS 84), velocidad en km/h, dirección (0 = norte a 7 = noroeste), número de operador, servicio en código sinóptico (por ejemplo T502), sentido (I de ida, R de retorno, o vacío), ruta de consola, ruta en sinóptico (por ejemplo "T201 03I") y fecha de inserción en UTC.

La hora del GPS se pasa a hora de Santiago antes de compararla con la consulta. La patente se guarda con hash sha256 de 10 caracteres y nunca en claro. Los servicios terminados en TS no son comerciales: no están en el catálogo y se descartan.

## Alertas
Fuente: `GET http://www.dtpmetropolitano.cl/alertas`, con la misma autenticación. La respuesta trae `estado` (1 = éxito), `mensaje`, `cantidadRegistros` y `registros`. Cada alerta se identifica por `origen` + `id`: el mismo id puede repetirse en orígenes distintos. Los orígenes son tres: PST (alertas del operador, Alerta-01 a Alerta-10), MTT (alertas de sistema, como ALEBUSFUERUTA o ALEBUSREGFUEPO) y CNS (consola del bus).

Las fechas vienen en ISO 8601 UTC. Los campos nulos no vienen en la respuesta. El texto puede venir cortado.

La Alerta-09 significa que el bus está sin transmisión. Su valor límite es 180 y el dato de la alerta, los segundos sin transmitir. La Alerta-01 marca un bus atrasado respecto del programado y la Alerta-02, uno adelantado.

Errores de la API: -101 el usuario no existe, -103 el usuario más la IP no está enrolado, -104 hay que esperar X segundos antes de repetir la consulta.

## Catálogo de servicios
Archivo `DECO_VIGENTES_*.csv`, separado por punto y coma, con unas 780 rutas. Columnas: CODIGO_USUARIO (el código que ve el pasajero, por ejemplo 506 o B03), CODIGO_MTT (el código TS que usa el programa de operación), CODIGO_RUTA (servicio, variante y sentido, por ejemplo "T801 00I"), SERVICIO_DECO, TIPO_SERVICIO (DECO o NO DECO) y CLI_DSC (unidad de negocio y operador). Un servicio que no está en el catálogo, como los "TS" no comerciales, se descarta.

## Frecuencia programada
Archivo `20-Consolidado-Parametros`, hoja `Frec(...)` del período vigente. Por cada servicio y sentido da la frecuencia en buses por hora en 29 franjas, agrupadas en día laboral (12 franjas, de PRENOC1 a PRENOC2), sábado (9) y domingo (8). El intervalo programado en minutos es 60 dividido por los buses por hora. Por ejemplo, 7,5 buses por hora equivalen a un bus cada 8 minutos.

## Paradas del programa de operación
Archivo consolidado `Registro-Paradas`, primera hoja (período vigente). Por cada servicio, sentido y variante lista las paradas en orden de circulación (`Orden Circ.`), con su código de paradero y coordenadas `x`, `y` en UTM zona 19 sur. Solo se usa la variante base, la que tiene `Varian-te` vacío. Las paradas sin coordenadas se descartan.
