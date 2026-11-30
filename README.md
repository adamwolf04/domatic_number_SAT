# Domatic Number - SAT projekt (NAIL062)

Projekt řeší rozhodovací variantu problému **Domatic Number**. Převede ji do DIMACS CNF a vyřeší SAT solverem Glucose 4.2.

## Problém

Vstup: neorientovaný jednoduchý graf $G = (V, E)$ s $V = \{1, \dots, n\}$ a celé číslo $k \ge 1$.

- **Uzavřené okolí** vrcholu $v$: $N[v] = \{v\} \cup \{u \in V \mid \{u, v\} \in E\}$.
- **Dominující množina** $D \subseteq V$: každý vrchol leží v $D$ nebo má v $D$ souseda, tj. $\forall v \in V : N[v] \cap D \neq \emptyset$.
- **Domatický rozklad** velikosti $k$: rozdělení $V$ na $k$ po dvou disjunktních neprázdných množin $D_1, \dots, D_k$ (dohromady pokrývají celé $V$), z nichž každá je dominující.
- **Domatické číslo** $d(G)$: největší $k$, pro které takový rozklad existuje.

**Řešená otázka:** Má $G$ domatický rozklad velikosti $k$, tj. platí $d(G) \ge k$? (Z většího rozkladu dostaneme menší tak, že dvě množiny sloučíme.)

**Horní mez:** $d(G) \le \delta(G) + 1$, kde $\delta(G)$ je minimální stupeň. Vrchol s nejmenším stupněm má v $N[v]$ jen $\delta(G) + 1$ vrcholů a každá z $k$ disjunktních dominujících množin tam potřebuje aspoň jednoho zástupce.

## Kódování do CNF

### Proměnné

$x_{v,c}$ pro vrchol $v \in \{1, \dots, n\}$ a barvu $c \in \{1, \dots, k\}$, význam $x_{v,c} = \text{True} \iff v \in D_c$.

V DIMACS má proměnná číslo `(v - 1) * k + c`, celkem je $n \cdot k$ proměnných. (Pro $n = 0$ vznikne prázdná klauzule, tedy UNSAT.)

### Klauzule

1. **Aspoň jedna barva** pro každý vrchol ($n$ klauzulí):
   $$\bigwedge_{v=1}^{n} \bigvee_{c=1}^{k} x_{v,c}$$
2. **Nejvýše jedna barva** pro každý vrchol ($n \binom{k}{2}$ klauzulí):
   $$\bigwedge_{v=1}^{n} \bigwedge_{1 \le c_1 < c_2 \le k} (\neg x_{v,c_1} \lor \neg x_{v,c_2})$$
3. **Dominování:** v $N[v]$ je každá barva ($n \cdot k$ klauzulí):
   $$\bigwedge_{v=1}^{n} \bigwedge_{c=1}^{k} \bigvee_{u \in N[v]} x_{u,c}$$
4. **Rozbití symetrie** (zapnuté ve výchozím stavu, vypíná se `--no-symbreak`):
   Na pořadí barev nezáleží. Vezmeme vrchol $v^*$ s nejmenším stupněm a jeho okolí seřadíme jako $(u_1, \dots, u_r)$: $u_1 = v^*$, pak sousedi vzestupně podle čísla. Barvy očíslujeme podle toho, kdy se v tomto pořadí poprvé objeví, takže $u_i$ smí mít jen barvu $\le i$:
   $$\bigwedge_{i=1}^{\min(r, k-1)} \bigwedge_{c=i+1}^{k} (\neg x_{u_i, c})$$
   Žádné řešení se tím neztratí (každé jde takto přebarvit) a odpadne spousta symetrických větví. Pro $k = \delta(G) + 1$ je $|N[v^*]| = k$, takže spolu s dominováním v $N[v^*]$ jsou barvy v celém $N[v^*]$ určené jednoznačně.

### Alternativy

- **Klauzule 1 by šly vynechat.** Vrchol bez barvy by se při dekódování dal do $D_1$, protože nadmnožina dominující množiny je taky dominující. Nechal jsem je, protože je jich jen $n$ a pomáhají propagaci.
- **Místo párových klauzulí v bodě 2** by se pro velké $k$ hodil sekvenční čítač (Sinzovo kódování: $O(k)$ pomocných proměnných i klauzulí na vrchol místo $O(k^2)$ klauzulí). Tady je ale $k \le \delta(G) + 1$ malé, takže párové klauzule jsou jednodušší a obejdou se bez pomocných proměnných.

## Použití

Skript `domatic_sat.py` potřebuje jen Python 3 (standardní knihovnu) a binárku [Glucose 4.2.1](https://github.com/audemard/glucose/releases/tag/4.2.1). Ta v repozitáři není; na Linuxu / WSL ji stačí stáhnout a přeložit přes `cmake -DCMAKE_POLICY_VERSION_MINIMUM=3.5 . && make` (na starším CMake stačí `cmake . && make`). Vznikne binárka `glucose-simp`, kterou lze předat přes `--solver ./glucose-simp` nebo přejmenovat na `./glucose`.

```bash
python3 domatic_sat.py instances/small_sat.txt --solver ./glucose
```

| přepínač | význam |
|---|---|
| `-k K`, `--k-value K` | přepíše hodnotu `k` ze souboru |
| `--solver PATH` | cesta k binárce Glucose (výchozí `./glucose`) |
| `--no-symbreak` | vypne rozbití symetrie |
| `-c`, `--print-cnf` | vypíše formuli v DIMACS CNF na stdout |
| `-s`, `--stats` | vypíše výstup a statistiky Glucose (bez řádků `v ...`) |
| `--timeout SEC` | časový limit solveru v sekundách |

### Vstupní formát

Textový soubor, prázdné řádky a řádky začínající `#` se ignorují.
- První neprázdný řádek: `n m k` (počet vrcholů, počet hran, hledané $k$).
- Každý další řádek: hrana `u v`, vrcholy jsou číslované `1..n` (smyčky `u == v` se přeskočí).

Příklad (`instances/small_sat.txt`):
```text
# Malá splnitelná instance: cyklus C_6 s k = 3
6 6 3
1 2
2 3
3 4
4 5
5 6
6 1
```

### Výstup

- **SAT:** `SATISFIABLE: Graf má domatický rozklad velikosti k = ...` a množiny `D_1` až `D_k`. Před výpisem se řešení nezávisle ověří funkcí `verify_solution` (pokrytí všech vrcholů, disjunktnost, neprázdnost, dominování).
- **UNSAT:** `UNSATISFIABLE: ...`
- **Timeout:** `TIMEOUT: ...`, návratový kód `2`.

```text
$ python3 domatic_sat.py instances/small_sat.txt --solver ./glucose
SATISFIABLE: Graf má domatický rozklad velikosti k = 3.
  D_1 (velikost 2): [1, 4]
  D_2 (velikost 2): [2, 5]
  D_3 (velikost 2): [3, 6]
```

## Přiložené instance

| soubor | graf | $k$ | proměnné / klauzule | výsledek |
|---|---|---|---|---|
| `instances/small_sat.txt` | cyklus $C_6$ | 3 | 18 / 45 | SAT |
| `instances/small_unsat.txt` | cyklus $C_5$ | 3 | 15 / 38 | UNSAT |
| `instances/hard_sat.txt` | náhodný $G(80, 0.14)$, `seed=10`, $m = 411$, $\delta = 5$ | 6 | 480 / 1775 | SAT |

- **$C_6$:** $\delta = 2$, takže $k = 3$ je maximum. Řešení je např. $\{1, 4\}, \{2, 5\}, \{3, 6\}$.
- **$C_5$:** sice $\delta + 1 = 3$, ale jeden vrchol pokryje jen 3 vrcholy (sebe a dva sousedy), takže každá dominující množina potřebuje aspoň 2 vrcholy. Tři takové se do 5 vrcholů nevejdou, $d(C_5) = 2$.
- **$G(80, 0.14)$:** vygenerováno skriptem `generate_instances.py` (v DIMACS má 1775 klauzulí; Glucose při `-s` hlásí 1760 po odstranění 15 jednotkových klauzulí ze symbreaku).

## Experimenty

Skripty `generate_instances.py` a `experiments.py` generují náhodné grafy $G(n, p)$. Vrcholům se stupněm menším než $k - 1$ doplní náhodné hrany, aby instance nebyla triviálně nesplnitelná.

Těžkou instanci jsem hledal takto (výchozí výstup přepíše `instances/hard_sat.txt`, případně lze zadat `--out`):
```bash
python3 generate_instances.py --solver ./glucose -n 80 -p 0.14 -k 6 --trials 50
```
Menší grafy nebo malé $k$ vzhledem k hustotě grafu řešil Glucose skoro okamžitě. Těžké instance vznikají u grafů na horní mezi $k = \delta(G) + 1$, když ani průměrný stupeň není o moc větší než $k$.

Škálovatelnost (3 náhodné grafy pro každé $n$):
```bash
python3 experiments.py --solver ./glucose -k 4 -d 10 --sizes 1000 2000 5000 10000 --timeout 30
python3 experiments.py --solver ./glucose -k 6 -d 11 --sizes 40 60 80 100 120 --timeout 30
```

Prostředí: AMD Ryzen 7 7800X3D, 32 GB RAM, Linux, Python 3.13, Glucose 4.2.1 (jedno vlákno). Čas zahrnuje zápis CNF do dočasného souboru a běh solveru.

### 1. Velké řídké grafy, malé $k$ ($k = 4$, průměrný stupeň 10)

| n | m (průměr) | proměnné | klauzule | časy jednotlivých běhů |
|---|---|---|---|---|
| 1000 | 5009 | 4000 | 11006 | 0.03 s SAT, 0.02 s SAT, 0.02 s SAT |
| 2000 | 9991 | 8000 | 22006 | 0.04 s SAT, 0.03 s SAT, 0.03 s SAT |
| 5000 | 24931 | 20000 | 55006 | 0.10 s SAT, 0.09 s SAT, 0.09 s SAT |
| 10000 | 50087 | 40000 | 110006 | 0.20 s SAT, 0.20 s SAT, 0.21 s SAT |

Generátor vynucuje jen stupeň aspoň $k - 1 = 3$ (všech 12 grafů má $\delta(G) = 3$), ale oproti průměrnému stupni 10 je $k = 4$ malé, takže většina vrcholů má v okolí dost možností. Čas pak roste zhruba lineárně s velikostí formule a i graf s 10 000 vrcholy (40 000 proměnných, 110 006 klauzulí) se vyřeší za 0,2 s.

### 2. Instance na horní mezi ($k = 6$, průměrný stupeň 11)

Generátor vynucuje stupeň aspoň $k - 1 = 5$, takže 14 z 15 grafů mělo $\delta(G) = 5$ a $k = 6$ leží přesně na mezi $\delta(G) + 1$.

| n | m (průměr) | proměnné | klauzule | časy jednotlivých běhů |
|---|---|---|---|---|
| 40 | 216 | 240 | 895 | 0.01 s SAT, 0.00 s SAT, 0.01 s SAT |
| 60 | 320 | 360 | 1335 | 0.01 s SAT, 0.05 s SAT, 0.03 s SAT |
| 80 | 425 | 480 | 1775 | 0.17 s SAT, 2.46 s SAT, 8.74 s SAT |
| 100 | 548 | 600 | 2215 | 0.15 s SAT, > 30 s, 0.85 s SAT |
| 120 | 667 | 720 | 2655 | 20.71 s SAT, 23.14 s SAT, 4.31 s SAT |

Formule mají jen stovky proměnných, ale čas roste prudce a u grafů stejné velikosti se liší klidně o dva řády ($n = 100$: od 0,15 s po více než 30 s). Kolem 100-120 vrcholů už tedy část náhodných instancí překračuje 30s limit.

### 3. Vliv rozbití symetrie

Na `instances/hard_sat.txt` ($n = 80$, $k = 6$):
```bash
python3 domatic_sat.py instances/hard_sat.txt --solver ./glucose -s
python3 domatic_sat.py instances/hard_sat.txt --solver ./glucose --no-symbreak -s
```

| varianta | čas |
|---|---|
| výchozí (se symbreakem) | 11.8 s |
| `--no-symbreak` | 73.9 s |

Výchozí varianta potřebovala 374 146 konfliktů (komentář `cas=17.66s` přímo v hlavičce souboru je z dřívějšího běhu při generování). Každé řešení má $6! = 720$ symetrických variant (přejmenování barev). Zafixování barev v $N[v^*]$ zkrátilo hledání na této instanci zhruba 6x.