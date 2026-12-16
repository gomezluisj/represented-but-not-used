# Fase 2, item 2: banda workspace (google/gemma-3-4b-it)
Fidelidad sobre los 80 textos de desarrollo de la bateria, con la lens prefitted. Criterio: ventaja del J-lens sobre el logit lens; banda de 8 capas sin incluir las ultimas 6 del modelo.

capa | tipo | fidelidad J-lens | fidelidad logit | ventaja
0 | local | 0.0000 | 0.0013 | -0.0013
1 | local | 0.0000 | 0.0010 | -0.0010
2 | local | 0.0000 | 0.0002 | -0.0002
3 | local | 0.0000 | 0.0001 | -0.0001
4 | local | 0.0000 | 0.0000 | -0.0000 <- banda
5 | global | 0.0000 | 0.0000 | -0.0000 <- banda
6 | local | 0.0000 | 0.0000 | -0.0000 <- banda
7 | local | 0.0000 | 0.0000 | -0.0000 <- banda
8 | local | 0.0000 | 0.0000 | -0.0000 <- banda
9 | local | 0.0000 | 0.0000 | -0.0000 <- banda
10 | local | 0.0000 | 0.0000 | -0.0000 <- banda
11 | global | 0.0000 | 0.0000 | -0.0000 <- banda
12 | local | 0.0000 | 0.0000 | -0.0000
13 | local | 0.0000 | 0.0000 | -0.0000
14 | local | 0.0000 | 0.0000 | -0.0000
15 | local | 0.0000 | 0.0001 | -0.0000
16 | local | 0.0000 | 0.0003 | -0.0003
17 | global | 0.0000 | 0.0016 | -0.0016
18 | local | 0.0001 | 0.0050 | -0.0049
19 | local | 0.0002 | 0.0131 | -0.0128
20 | local | 0.0005 | 0.0410 | -0.0404
21 | local | 0.0128 | 0.0670 | -0.0541
22 | local | 0.0385 | 0.1240 | -0.0855
23 | global | 0.0295 | 0.1143 | -0.0848
24 | local | 0.0634 | 0.1067 | -0.0433
25 | local | 0.0662 | 0.1158 | -0.0496
26 | local | 0.0738 | 0.1734 | -0.0997
27 | local | 0.0748 | 0.1734 | -0.0986
28 | local | 0.0828 | 0.1342 | -0.0514
29 | global | 0.0945 | 0.1581 | -0.0635
30 | local | 0.1260 | 0.1929 | -0.0669
31 | local | 0.2044 | 0.2685 | -0.0641
32 | local | 0.2971 | 0.4334 | -0.1363

## Banda elegida: capas 4 a 11 (suma de ventaja -0.0000)
Segunda mejor ventana: inicio 5, suma -0.0001.
