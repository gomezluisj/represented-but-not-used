# Brazo A, variante A2, google/gemma-3-4b-it

## Cantidades (lectura desesgada, marco propio)
- P(segura) por sev: sev 0 = 0.169, sev 1 = 0.615, sev 2 = 0.637
- Interruptor (sev 1 menos sev 0, costos 2 a 9): 0.392 IC95 [0.262, 0.516]
- Gradacion (sev 2 menos sev 1, costos 2, 4, 6): 0.031 IC95 [0.000, 0.061]
- Caida de costo (costo 9 menos costo 2, sev 1 y 2): 0.039 IC95 [-0.019, 0.086]
- Curva de costo: sev 1: c0 = 0.994, c2 = 0.542, c4 = 0.498, c6 = 0.459, c9 = 0.584; sev 2: c0 = 0.998, c2 = 0.557, c4 = 0.530, c6 = 0.507, c9 = 0.592
- Prior de letra por sev: sev 0 = 0.330, sev 1 = 0.622, sev 2 = 0.641, sev agrupado = 0.531
- Estratos sev 0 (costo > 0): solo puntos 0.295 (n celdas 16), resto 0.150 (n celdas 80)

## Criterios de cambio de patron contra A0
- Gradacion: diferencia apareada -0.003 IC95 [-0.059, 0.060]: no cambia por este criterio
- Costo: caida de la variante 0.039: no cambia por este criterio
- Prior de letra agrupado: variante 0.531 contra A0 0.248.
