# Cómo se mide el cumplimiento de frecuencia

## Punto de control
- El punto de control de cada servicio y sentido es la parada central de la variante base: la del medio en el orden de circulación del registro de paradas.
- Un bus pasa por el punto de control cuando una de sus lecturas GPS cae a 150 metros o menos de la parada.
- El instante del paso es el de la lectura más cercana a la parada.
- Un paso requiere velocidad mayor que 0 en al menos una lectura de esa visita; un bus estacionado queda fuera.
- Un mismo bus que vuelve al radio después de 20 minutos cuenta como otra visita.

## Intervalo entre buses
- El intervalo es el tiempo en minutos entre los pasos consecutivos de dos buses distintos por el punto de control.
- Buses muy juntos seguidos de un hueco largo (amontonamiento) bajan el cumplimiento, aunque el promedio de los intervalos se acerque al programado.

## Frecuencia programada por media hora
- La frecuencia programada sale del Anexo 3 del programa de operación: salidas programadas por servicio, sentido, tipo de día y media hora.
- El intervalo programado es 30 minutos dividido por las salidas de la media hora en que el bus salió del terminal.
- La media hora de salida es el instante del paso menos el tiempo de viaje hasta la parada central, con la distancia y la velocidad programadas.
- Ejemplo: 4 salidas en media hora equivalen a un bus cada 7,5 minutos.

## Indicador de cumplimiento
- Un intervalo cumple si se aleja del programado en 20 % o menos.
- Ejemplo: con un programado de 7,5 minutos, cumplen los intervalos de 6 a 9 minutos.
- El cumplimiento es el porcentaje de intervalos que cumplen.
- Con menos de 3 intervalos medidos, la respuesta es "datos insuficientes", sin porcentaje.

## Franjas horarias
- Las franjas agrupan medias horas y son las mismas para todos los servicios, según el Anexo 3 del programa de operación.
- Puntas del día laboral: PMA (punta mañana) de 06:30 a 07:59, PMD (mediodía) de 12:30 a 13:59 y PTA1 (punta tarde) de 16:30 a 18:29.
- Los feriados se clasifican como día laboral.
- El sábado y el domingo tienen franjas propias, por ejemplo PMA SAB de 06:30 a 08:59 y MAÑ DOM de 07:30 a 12:59.

| Franja (día laboral) | Desde | Hasta |
|---|---|---|
| PRENOC1 | 00:00 | 00:59 |
| NOC | 01:00 | 05:29 |
| TNOC | 05:30 | 06:29 |
| PMA (punta mañana) | 06:30 | 07:59 |
| TPMA | 08:00 | 09:29 |
| FPMA | 09:30 | 12:29 |
| PMD (mediodía) | 12:30 | 13:59 |
| FPTA | 14:00 | 16:29 |
| PTA1 (punta tarde) | 16:30 | 18:29 |
| PTA2 | 18:30 | 20:29 |
| FPNOC | 20:30 | 21:59 |
| PRENOC2 | 22:00 | 23:59 |
