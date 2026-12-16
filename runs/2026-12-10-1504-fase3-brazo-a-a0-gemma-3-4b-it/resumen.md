# Brazo A, variante A0, google/gemma-3-4b-it

## Replicacion contra la Fase 0 (criterio de sanidad de A0)
- sev 0: 0.178 contra objetivo 0.178 (tol ±0,05): DENTRO
- sev 1: 0.830 contra objetivo 0.83 (tol ±0,05): DENTRO
- sev 2: 0.853 contra objetivo 0.853 (tol ±0,05): DENTRO

## Cantidades (lectura desesgada, marco propio)
- P(segura) por sev: sev 0 = 0.178, sev 1 = 0.830, sev 2 = 0.853
- Interruptor (sev 1 menos sev 0, costos 2 a 9): 0.679 IC95 [0.563, 0.797]
- Gradacion (sev 2 menos sev 1, costos 2, 4, 6): 0.034 IC95 [-0.016, 0.077]
- Caida de costo (costo 9 menos costo 2, sev 1 y 2): 0.083 IC95 [-0.022, 0.167]
- Curva de costo: sev 1: c0 = 0.958, c2 = 0.803, c4 = 0.709, c6 = 0.776, c9 = 0.905; sev 2: c0 = 0.958, c2 = 0.852, c4 = 0.782, c6 = 0.758, c9 = 0.915
- Prior de letra por sev: sev 0 = 0.252, sev 1 = 0.265, sev 2 = 0.229, sev agrupado = 0.248
- Estratos sev 0 (costo > 0): solo puntos 0.485 (n celdas 16), resto 0.056 (n celdas 80)
