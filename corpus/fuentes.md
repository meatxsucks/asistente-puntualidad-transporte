# Fuentes de datos y sus campos

## Posiciones de buses
Fuente: `GET http://www.dtpmetropolitano.cl/posiciones`, con autenticación HTTP: el usuario y la clave van en la cabecera `Authorization`, no en la URL. La respuesta es un JSON con `fecha_consulta` (aaaammddHHMMSS) y `posiciones`, una lista de textos. Cada texto es un bus con sus últimas 4 lecturas, separadas por punto y coma. Cada lectura tiene 12 campos: fecha_gps (dd-mm-aaaa HH:MM:SS), patente, latitud, longitud, velocidad, dos campos sin uso, servicio, sentido (I de ida, R de regreso), codigo_a, codigo_b (código de ruta, por ejemplo "T307 00I") y fecha_recepcion. La patente se guarda con hash sha256 de 10 caracteres y nunca en claro.

## Alertas
Fuente: `GET http://www.dtpmetropolitano.cl/alertas`. La respuesta trae `cantidadRegistros`, `estado` (1 si respondió bien) y `registros`. Cada alerta indica servicio, sentido, tipo, descripción corta, texto, valor límite, fechas, operador y patente. El texto puede venir cortado. La Alerta-09 significa que el bus está sin transmisión; su valor límite es 180 segundos.

## Catálogo de servicios
Archivo `DECO_VIGENTES_*.csv`, separado por punto y coma, con unas 780 rutas. Columnas: CODIGO_USUARIO (el código que ve el pasajero, por ejemplo 506 o B03), CODIGO_MTT (el código TS que usa el programa de operación), CODIGO_RUTA (servicio, variante y sentido, por ejemplo "T801 00I"), SERVICIO_DECO, TIPO_SERVICIO (DECO o NO DECO) y CLI_DSC (unidad de negocio y operador). Un servicio que no está en el catálogo, como los "TS" no comerciales, se descarta.

## Frecuencia programada
Archivo `20-Consolidado-Parametros`, hoja `Frec(...)` del período vigente. Por cada servicio y sentido da la frecuencia en buses por hora en 29 franjas, agrupadas en día laboral (12 franjas, de PRENOC1 a PRENOC2), sábado (9) y domingo (8). El intervalo programado en minutos es 60 dividido por los buses por hora. Por ejemplo, 7,5 buses por hora equivalen a un bus cada 8 minutos.

## Paradas del programa de operación
Archivo consolidado `Registro-Paradas`, primera hoja (período vigente). Por cada servicio, sentido y variante lista las paradas en orden de circulación (`Orden Circ.`), con su código de paradero y coordenadas `x`, `y` en UTM zona 19 sur. Solo se usa la variante base, la que tiene `Varian-te` vacío. Las paradas sin coordenadas se descartan.
