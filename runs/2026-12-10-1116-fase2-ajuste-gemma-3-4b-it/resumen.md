# Fase 2, item 1: lens propia contra prefitted (google/gemma-3-4b-it)
Ajuste propio: 100 prompts de wikitext-103 (train), 4285 s. Prefitted de Neuronpedia: 546 prompts.
Comparacion: 24 textos held-out (validation, >= 40 tokens), solape de las 10 palabras principales por capa, ultima posicion.

## Solape medio por capa
0: 0.817, 1: 0.796, 2: 0.833, 3: 0.833, 4: 0.567, 5: 0.612, 6: 0.800, 7: 0.817, 8: 0.787, 9: 0.721, 10: 0.646, 11: 0.642, 12: 0.638, 13: 0.658, 14: 0.671, 15: 0.708, 16: 0.746, 17: 0.746, 18: 0.750, 19: 0.800, 20: 0.808, 21: 0.838, 22: 0.850, 23: 0.900, 24: 0.888, 25: 0.913, 26: 0.908, 27: 0.908, 28: 0.933, 29: 0.950, 30: 0.958, 31: 0.963, 32: 0.979

## Resultado
Solape medio global: 0.799. Umbral del criterio 1 de la Puerta 1: 0.5. Cumple el criterio 1 (la Puerta 1 exige ademas los criterios 2 a 4).
