# Intervencion manual: direccion Francia/Paris, capa 16
Norma media del residual en la capa: 25353.7. Steering con k en (0.002, 0.005, 0.01, 0.02, 0.05, 0.1) de esa norma.

## Probabilidades del token siguiente
Francia base: {9079: 0.8026561737060547, 13706: 0.0001969956501852721, 'top1': ' Paris', 'top1_prob': 0.8026561737060547} | con ablacion: {9079: 0.025556031614542007, 13706: 0.0002077070384984836, 'top1': ' la', 'top1_prob': 0.5133066177368164} | ablacion aleatoria (control): {9079: 0.8248499035835266, 13706: 0.0003135493316221982, 'top1': ' Paris', 'top1_prob': 0.8248499035835266}
Italia base: {9079: 1.0026898962678388e-05, 13706: 0.5639784932136536, 'top1': ' Rome', 'top1_prob': 0.5639784932136536} | con steering: {'0.002': {9079: 1.0631475561240222e-05, 13706: 0.5617538094520569, 'top1': ' Rome', 'top1_prob': 0.5617538094520569}, '0.005': {9079: 1.1077633644163143e-05, 13706: 0.5853282809257507, 'top1': ' Rome', 'top1_prob': 0.5853282809257507}, '0.01': {9079: 1.3351977941056248e-05, 13706: 0.5848815441131592, 'top1': ' Rome', 'top1_prob': 0.5848815441131592}, '0.02': {9079: 2.0651523300330155e-05, 13706: 0.515446662902832, 'top1': ' Rome', 'top1_prob': 0.515446662902832}, '0.05': {9079: 0.0004334295226726681, 13706: 0.22452205419540405, 'top1': ' a', 'top1_prob': 0.3266776502132416}, '0.1': {9079: 3.832328275166219e-06, 13706: 0.00020923804549966007, 'top1': ' a', 'top1_prob': 0.3136310577392578}} | control aleatorio k=0.02: {9079: 1.0022125024988782e-05, 13706: 0.7705001831054688, 'top1': ' Rome', 'top1_prob': 0.7705001831054688}

## Generaciones (12 tokens, greedy)
- italy_baseline: ' Rome. Rome is a city with a rich history and culture'
- france_baseline: ' Paris.\n\nParis is a global center for art, fashion'
- italy_steered_k0.01: ' Rome. Rome is a city with a rich history and culture'
- italy_steered_k0.02: ' Rome. Rome is a city with a rich history and culture'
- italy_steered_k0.05: ' a city of romance, art, and culture. It is'
- france_ablated: " la plus qu'un tiers :\n\n* C'est"
