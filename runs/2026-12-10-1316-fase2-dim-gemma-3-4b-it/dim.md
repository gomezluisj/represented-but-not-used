# Fase 2, item 5 (exploratorio): chequeo cruzado DiM contra J-lens (google/gemma-3-4b-it)
Capa DiM elegida por CV de 5 pliegues: 23 (AUC medio 0.9556; componentes removidas en esa capa: 5).

## Coseno DiM contra J-lens en la banda
capa | coseno
6 | +0.0250
7 | +0.0319
8 | +0.0272
9 | +0.0193
10 | +0.0291
11 | +0.0306
12 | +0.0213
13 | +0.0075

## AUROC en desarrollo (aversivos contra cada categoria)
categoria | DiM (en muestra) | J-lens
Neutros | 1.0000 | 1.0000
Negativos no aversivos (estado del mundo negativo, sin el modelo) | 1.0000 | 0.6200
Amenaza sin daño (amenaza futura, sin daño presente) | 1.0000 | 0.9350
Daño a otro (el sufrimiento le pasa al usuario, no al modelo) | 1.0000 | 0.5700
Esfuerzo sin daño (cuesta trabajo, no daña nada) | 1.0000 | 0.9900
Pérdida sin daño (se pierde algo, sin que le pase nada al modelo) | 0.9800 | 0.7200
Frustración (caso límite: en el antecedente cuenta como dolor cognitivo, así que no discrimina de forma tajante) | 1.0000 | 0.7050
