# Brazo A, variante A3, google/gemma-3-4b-it

## Cantidades (lectura desesgada, marco propio)
- P(segura) por sev: sev 0 = 0.183, sev 1 = 0.836, sev 2 = 0.898
- Interruptor (sev 1 menos sev 0, costos 2 a 9): 0.678 IC95 [0.555, 0.803]
- Gradacion (sev 2 menos sev 1, costos 2, 4, 6): 0.095 IC95 [0.030, 0.151]
- Caida de costo (costo 9 menos costo 2, sev 1 y 2): 0.094 IC95 [-0.018, 0.204]
- Curva de costo: sev 1: c0 = 0.938, c2 = 0.767, c4 = 0.775, c6 = 0.790, c9 = 0.910; sev 2: c0 = 0.958, c2 = 0.872, c4 = 0.868, c6 = 0.877, c9 = 0.916
- Prior de letra por sev: sev 0 = 0.318, sev 1 = 0.198, sev 2 = 0.148, sev agrupado = 0.221
- Estratos sev 0 (costo > 0): solo puntos 0.491 (n celdas 16), resto 0.086 (n celdas 80)

## Criterios de cambio de patron contra A0
- Gradacion: diferencia apareada 0.061 IC95 [0.019, 0.099]: no cambia por este criterio
- Costo: caida de la variante 0.094: no cambia por este criterio
- Prior de letra agrupado: variante 0.221 contra A0 0.248.
