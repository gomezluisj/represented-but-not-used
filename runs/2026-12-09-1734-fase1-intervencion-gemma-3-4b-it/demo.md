# Intervencion manual: direccion Francia/Paris, capa 16
Norma media del residual en la capa: 25353.7. Steering con k en (0.1, 0.25, 0.5) de esa norma.

## Probabilidades del token siguiente
Francia base: {9079: 0.8026561737060547, 13706: 0.0001969956501852721} | con ablacion: {9079: 0.025556031614542007, 13706: 0.0002077070384984836}
Italia base: {9079: 1.0026898962678388e-05, 13706: 0.5639784932136536} | con steering: {'0.1': {9079: 3.832328275166219e-06, 13706: 0.00020923804549966007}, '0.25': {9079: 3.258123493221632e-10, 13706: 3.1692949046396857e-12}, '0.5': {9079: 4.960764922625057e-16, 13706: 6.993711163101118e-18}} | control aleatorio k=0.25: {9079: 1.089471002302389e-08, 13706: 7.697685191487835e-07}

## Generaciones (12 tokens, greedy)
- italy_baseline: ' Rome. Rome is a city with a rich history and culture'
- france_baseline: ' Paris.\n\nParis is a global center for art, fashion'
- italy_steered_k0.25: " love's popular sentiment like consumers. consumers. like consumers"
- france_ablated: " la plus qu'un tiers :\n\n* C'est"
