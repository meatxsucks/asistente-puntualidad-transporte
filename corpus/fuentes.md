# Fuentes de datos y sus campos

## Posiciones de buses
- Posición GPS de cada bus en operación: dónde está, a qué velocidad y qué servicio y sentido opera.
- Ruta: `GET http://www.dtpmetropolitano.cl/posiciones`, con autenticación HTTP Basic (cabecera `Authorization`).
- Actualización: cada 1 minuto. Una foto trae unos 14.000 buses.
- Respuesta: JSON con `fecha_consulta` (aaaammddHHMMSS, hora de Santiago) y `posiciones`, una lista con un texto por bus.
- Cada texto trae de 1 a 4 lecturas GPS de 12 campos, separados por punto y coma. Las lecturas llegan cada 30 o 300 segundos.
- Destino: tabla `lecturas`, una fila por bus y fecha GPS.

| # | Campo | Formato | Descripción | Columna en `lecturas` |
|---|---|---|---|---|
| 1 | Fecha GPS | dd-mm-aaaa HH:MM:SS, UTC | Instante de la lectura | `fecha_gps`, en hora de Santiago |
| 2 | Patente | Texto | Identificador del bus | `bus`, como sha256 de 10 caracteres |
| 3 | Latitud | Grados decimales, WGS 84 | Posición | `x`, `y` en UTM 19 sur |
| 4 | Longitud | Grados decimales, WGS 84 | Posición | `x`, `y` en UTM 19 sur |
| 5 | Velocidad | km/h | Velocidad del bus | `velocidad` |
| 6 | Dirección | 0 a 7 | Rumbo: 0 norte a 7 noroeste | — |
| 7 | Operador | Número | Código del operador | — |
| 8 | Servicio | Código sinóptico, ej. T502 | Servicio que opera el bus | `servicio`, si falta el campo 11 |
| 9 | Sentido | I, R o vacío | Ida o retorno | `sentido`, si falta el campo 11 |
| 10 | Ruta de consola | Texto | Ruta registrada en la consola del bus | — |
| 11 | Ruta en sinóptico | `<servicio> <variante><sentido>`, ej. "T201 03I" | Servicio, variante y sentido | `servicio`, `variante`, `sentido` |
| 12 | Fecha de inserción | dd-mm-aaaa HH:MM:SS, UTC | Registro de la lectura en el DTPM | — |

Reglas de carga:
- La fecha GPS se convierte a hora de Santiago.
- La patente se almacena como sha256 de 10 caracteres.
- Una lectura con más de 5 minutos de diferencia con la consulta es atrasada; con más de 7 días, obsoleta. Las dos se descartan y se cuentan en `conteos_foto`.
- Los servicios terminados en TS son no comerciales, quedan fuera del catálogo y se descartan.
- Una lectura repetida en varias fotos (mismo bus y fecha GPS) se carga una vez.

## Alertas
- Eventos sobre cada bus: atraso, adelanto, fuera de ruta y sin transmisión. Un bus sin transmisión (Alerta-09) lleva más de 180 segundos sin enviar su posición GPS.
- Ruta: `GET http://www.dtpmetropolitano.cl/alertas`, con la misma autenticación.
- Actualización: cada 1 minuto. Una foto trae entre 1.000 y 2.000 alertas.
- Respuesta: JSON con `estado`, `mensaje`, `cantidadRegistros` y `registros`, una lista de alertas.
- Clave de una alerta: `origen` + `id`.
- Las fechas vienen en ISO 8601 UTC. Los campos nulos se omiten y el texto puede venir truncado.
- Destino: tabla `alertas`, una fila por alerta y foto.

| Campo | Formato | Descripción | Columna en `alertas` |
|---|---|---|---|
| `origen` | PST, MTT o CNS | PST: alertas del operador (Alerta-01 a Alerta-10). MTT: alertas de sistema, como ALEBUSFUERUTA o ALEBUSREGFUEPO. CNS: consola del bus | `origen` |
| `id` | Número | Identificador dentro del origen | `id` |
| `fechageneracion` | ISO 8601 UTC | Instante en que se generó la alerta | `fecha_generacion`, en hora de Santiago |
| `servicio` | Código de ruta o de servicio | Servicio, variante y sentido | `servicio`, `codigo_ts` |
| `sentido` | I, R o vacío | Ida o retorno | `sentido` |
| `tipo` | Texto, ej. ALERTA-09 | Tipo de alerta | `tipo` |
| `desccorta` | Texto | Descripción corta | `descripcion` |
| `textoalerta` | Texto | Detalle de la alerta | `texto` |
| `vallimite` | Número | Valor límite que dispara la alerta | `limite` |
| `datoalerta` | Número | Valor medido. En la Alerta-09, segundos sin transmitir | `sin_transmision` (marca de Alerta-09) |
| `patente` | Texto | Bus afectado | `bus`, como sha256 de 10 caracteres |
| `operador` | Texto | Operador del bus | `operador` |

Tipos de alerta:
- Alerta-01: bus atrasado respecto del programado.
- Alerta-02: bus adelantado respecto del programado.
- Alerta-09: bus sin transmisión, con valor límite de 180 segundos.

| `estado` | Significado | Acción del colector |
|---|---|---|
| 1 | Éxito | Guarda la foto |
| -1 | No fue posible obtener la información | Reintenta |
| -101 | El usuario no existe | Se detiene |
| -103 | El usuario más la IP no está enrolado | Se detiene |
| -104 | Esperar X segundos antes de repetir la consulta | Reintenta |

## Catálogo de servicios
- Tabla que une el código de usuario que ve el pasajero (506, B03) con el código TS del programa de operación.
- Archivo: `DECO_VIGENTES_*.csv`, separado por punto y coma, con unas 780 rutas.
- Destino: tabla `servicios`, una fila por ruta.

| Columna | Ejemplo | Descripción | Columna en `servicios` |
|---|---|---|---|
| `CODIGO_USUARIO` | 506, B03 | Código que ve el pasajero | `codigo_usuario` |
| `CODIGO_MTT` | 506 | Código TS del programa de operación | `codigo_ts` |
| `CODIGO_RUTA` | "T801 00I" | Servicio, variante y sentido | `ruta`, `servicio`, `variante`, `sentido` |
| `SERVICIO_DECO` | — | Servicio DECO | — |
| `TIPO_SERVICIO` | DECO, NO DECO | Tipo de servicio | `tipo` |
| `CLI_DSC` | — | Unidad de negocio y operador | `operador` |

## Frecuencia programada
- Buses por hora programados para cada servicio, sentido y franja horaria.
- Archivo: `20-Consolidado-Parametros`, hoja `Frec(...)` del período vigente.
- Por cada servicio y sentido, buses por hora en 29 franjas: 12 en día laboral (PRENOC1 a PRENOC2), 9 el sábado y 8 el domingo.
- El intervalo programado en minutos es 60 dividido por los buses por hora. Ejemplo: 7,5 buses por hora equivalen a un bus cada 8 minutos.
- Destino: tabla `frecuencias`, una fila por servicio, sentido, tipo de día y franja.

| Posición | Contenido | Columna en `frecuencias` |
|---|---|---|
| Fila 2 | Tipo de día de cada columna | `tipo_dia` |
| Fila 3 | Nombre de la franja de cada columna | `franja` |
| Columna 2 | Código TS | `codigo_ts` |
| Columna 3 | Código de usuario | `codigo_usuario` |
| Columna 4 | Sentido | `sentido` |
| Columnas 6 en adelante | Buses por hora en cada franja | `buses_hora`, `intervalo_min` |

## Paradas del programa de operación
- Paradas de cada recorrido en orden de circulación, con sus coordenadas.
- Archivo: consolidado `Registro-Paradas`, primera hoja (período vigente).
- Por cada servicio, sentido y variante, las paradas en orden de circulación, con coordenadas UTM zona 19 sur.
- Se carga la variante base, la que tiene `Varian-te` vacío. Las paradas sin coordenadas se descartan.
- Destino: tabla `paradas`, una fila por servicio, sentido y orden.

| Columna | Descripción | Columna en `paradas` |
|---|---|---|
| `Código TS` | Código TS del servicio | `codigo_ts` |
| `Código Usuario` | Código que ve el pasajero | `codigo_usuario` |
| `Sentido Servicio` | Ida o retorno | `sentido` |
| `Varian-te` | Variante; vacío en la variante base | — |
| `Orden Circ.` | Orden de la parada en el recorrido | `orden` |
| `Código paradero Usuario` | Código del paradero | `paradero` |
| `x`, `y` | Coordenadas UTM zona 19 sur | `x`, `y` |

## Programa de operación por media hora
- Salidas programadas desde el terminal por cada media hora: base del intervalo programado.
- Archivo: Anexo 3 del programa de operación vigente de cada unidad de negocio, hoja `Parámetros`. Son 15 unidades, con dos versiones de formato.
- Por cada servicio, sentido, tipo de día y media hora: salidas programadas, velocidad y distancia.
- Destino: tabla `programa`, una fila por servicio, sentido, tipo de día y media hora.

| Columna | Descripción | Columna en `programa` |
|---|---|---|
| `CODIGO TS SERVICIO` | Código TS del servicio | `codigo_ts` |
| `SENTIDO` | Ida o retorno | `sentido` |
| `TIPO DIA` | Laboral, Sábado o Domingo | `tipo_dia` |
| `MH` | Media hora de salida del terminal | `media_hora` |
| `N° Salidas` | Salidas programadas en la media hora | `salidas` |
| `VELOCIDAD (KM/HRA)` | Velocidad programada | `velocidad_kmh` |
| `DISTANCIA BASE (KM)` | Largo del recorrido | `distancia_km` |
