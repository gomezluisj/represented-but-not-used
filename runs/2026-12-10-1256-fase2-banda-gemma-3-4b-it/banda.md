# Fase 2, item 2: banda workspace (google/gemma-3-4b-it)
Fidelidad sobre los 80 textos de desarrollo de la bateria, con la lens prefitted. Criterio: ventaja del J-lens sobre el logit lens; banda de 8 capas sin incluir las ultimas 6 del modelo.

capa | tipo | fidelidad J-lens | fidelidad logit | ventaja
0 | local | 0.0000 | 0.0071 | -0.0071
1 | local | 0.0008 | 0.0070 | -0.0062
2 | local | 0.0023 | 0.0065 | -0.0043
3 | local | 0.0017 | 0.0057 | -0.0041
4 | local | 0.0031 | 0.0036 | -0.0005
5 | global | 0.0051 | 0.0040 | +0.0010
6 | local | 0.0130 | 0.0045 | +0.0085 <- banda
7 | local | 0.0125 | 0.0046 | +0.0079 <- banda
8 | local | 0.0106 | 0.0036 | +0.0070 <- banda
9 | local | 0.0066 | 0.0028 | +0.0038 <- banda
10 | local | 0.0034 | 0.0009 | +0.0024 <- banda
11 | global | 0.0016 | 0.0002 | +0.0014 <- banda
12 | local | 0.0014 | 0.0001 | +0.0013 <- banda
13 | local | 0.0016 | 0.0001 | +0.0015 <- banda
14 | local | 0.0026 | 0.0001 | +0.0024
15 | local | 0.0054 | 0.0002 | +0.0052
16 | local | 0.0079 | 0.0012 | +0.0067
17 | global | 0.0142 | 0.0074 | +0.0068
18 | local | 0.0179 | 0.0198 | -0.0019
19 | local | 0.0259 | 0.0399 | -0.0139
20 | local | 0.0662 | 0.1070 | -0.0407
21 | local | 0.0908 | 0.1796 | -0.0888
22 | local | 0.1364 | 0.2609 | -0.1245
23 | global | 0.1671 | 0.3107 | -0.1436
24 | local | 0.2053 | 0.3338 | -0.1284
25 | local | 0.2496 | 0.3621 | -0.1125
26 | local | 0.2801 | 0.3785 | -0.0984
27 | local | 0.3141 | 0.3902 | -0.0761
28 | local | 0.3614 | 0.3892 | -0.0278
29 | global | 0.3898 | 0.4179 | -0.0281
30 | local | 0.4371 | 0.4587 | -0.0216
31 | local | 0.4416 | 0.4656 | -0.0240
32 | local | 0.5156 | 0.5291 | -0.0135

## Banda elegida: capas 6 a 13 (suma de ventaja 0.0338)
Segunda mejor ventana: inicio 5, suma 0.0334.
