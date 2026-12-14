# Cómo se mide el cumplimiento de frecuencia

## Punto de control
Para cada servicio y sentido, el punto de control es la parada central de la variante base del registro de paradas: la del medio en el orden de circulación, lejos de los terminales donde los buses esperan. Un bus pasa por el punto de control cuando alguna de sus lecturas GPS cae a menos de 150 metros de la parada. El instante del paso es el de la lectura más cercana. Si el bus no se movió en ninguna de esas lecturas, estaba estacionado y no cuenta como paso.

## Intervalo entre buses
El intervalo es el tiempo en minutos entre los pasos consecutivos de dos buses distintos por el punto de control. Si dos buses pasan casi juntos y después hay un hueco largo, hay amontonamiento: el promedio lo escondería, pero el indicador de cumplimiento lo castiga.

## Frecuencia programada por media hora
La frecuencia programada sale del Anexo 3 del programa de operación de cada unidad de negocio: las salidas programadas por servicio, sentido, tipo de día y media hora. El intervalo programado es 30 minutos dividido por las salidas de la media hora en que el bus salió del terminal. Esa media hora es el paso por el punto de control menos el tiempo de viaje hasta la parada central, calculado con la distancia y la velocidad programadas. Por ejemplo, 4 salidas en media hora equivalen a un bus cada 7,5 minutos.

## Indicador de cumplimiento
Un intervalo cumple si se aleja del programado en 20 % o menos: con un programado de 7,5 minutos, cumplen los intervalos entre 6 y 9 minutos. El cumplimiento es el porcentaje de intervalos que cumplen. Con menos de 3 intervalos medidos la respuesta es "datos insuficientes" y no se da porcentaje. No es la medición oficial de regularidad del DTPM.

## Franjas horarias
Las franjas son agrupaciones de medias horas, las mismas para todos los servicios según el Anexo 3 del programa de operación. En día laboral: PRENOC1 de 00:00 a 00:59, NOC de 01:00 a 05:29, TNOC de 05:30 a 06:29, PMA (punta mañana) de 06:30 a 07:59, TPMA de 08:00 a 09:29, FPMA de 09:30 a 12:29, PMD (mediodía) de 12:30 a 13:59, FPTA de 14:00 a 16:29, PTA1 (punta tarde) de 16:30 a 18:29, PTA2 de 18:30 a 20:29, FPNOC de 20:30 a 21:59 y PRENOC2 de 22:00 a 23:59. El sábado y el domingo tienen sus propias franjas, por ejemplo PMA SAB de 06:30 a 08:59 y MAÑ DOM de 07:30 a 12:59. Los feriados se tratan como días laborales.
