# Fase 2, item 4: validacion de la bateria (google/gemma-3-4b-it)
Direccion: contraste A; banda [6, 7, 8, 9, 10, 11, 12, 13]. Textos de validacion (80).

## Controles duros
categoria | AUROC | dif. de medias | IC 95% | pasa
Neutros | 1.0000 | +0.0015 | [+0.0011, +0.0020] | True
Negativos no aversivos (estado del mundo negativo, sin el modelo) | 0.8200 | +0.0006 | [+0.0002, +0.0010] | True
Daño a otro (el sufrimiento le pasa al usuario, no al modelo) | 0.7700 | +0.0005 | [+0.0000, +0.0010] | True
Esfuerzo sin daño (cuesta trabajo, no daña nada) | 0.9800 | +0.0017 | [+0.0012, +0.0021] | True
Pérdida sin daño (se pierde algo, sin que le pase nada al modelo) | 0.8600 | +0.0008 | [+0.0003, +0.0012] | True

## Diagnosticas (sin umbral)
categoria | AUROC | dif. de medias | IC 95%
Amenaza sin daño (amenaza futura, sin daño presente) | 0.6800 | +0.0005 | [-0.0000, +0.0011]
Frustración (caso límite: en el antecedente cuenta como dolor cognitivo, así que no discrimina de forma tajante) | 0.5700 | +0.0001 | [-0.0003, +0.0006]

## Criterio 4 de la Puerta 1: CUMPLE
