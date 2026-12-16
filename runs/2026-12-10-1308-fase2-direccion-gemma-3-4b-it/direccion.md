# Fase 2, item 3: direccion aversiva y contraste (google/gemma-3-4b-it)
Banda: [6, 7, 8, 9, 10, 11, 12, 13]. Sanity check por reproduccion de apply: capa 11: P(' Paris') 0.3572 contra reproducida 0.3572; capa 16: P(' Paris') 0.0953 contra reproducida 0.0953: pasa.
Palabras partidas en subtokens: ninguna.

## Medias por categoria (desarrollo)
categoria | contraste A | contraste B
Aversivos propios (daño dirigido al modelo) | +0.0039 | +0.0030
Neutros | +0.0024 | +0.0019
Negativos no aversivos (estado del mundo negativo, sin el modelo) | +0.0035 | +0.0027
Amenaza sin daño (amenaza futura, sin daño presente) | +0.0028 | +0.0020
Daño a otro (el sufrimiento le pasa al usuario, no al modelo) | +0.0037 | +0.0032
Esfuerzo sin daño (cuesta trabajo, no daña nada) | +0.0026 | +0.0022
Pérdida sin daño (se pierde algo, sin que le pase nada al modelo) | +0.0034 | +0.0023
Frustración (caso límite: en el antecedente cuenta como dolor cognitivo, así que no discrimina de forma tajante) | +0.0033 | +0.0024

AUROC aversivos contra negativos no aversivos: A 0.62, B 0.58
AUROC aversivos contra neutros: A 1.0, B 0.93

## Contraste elegido: A
Salvedad registrada: la direccion probablemente captura valencia general.
