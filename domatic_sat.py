#!/usr/bin/env python3
"""Domatic Number pomocí SAT solveru Glucose 4.2."""

import argparse
import os
import subprocess
import sys
import tempfile


def parse_instance(filepath, k_override=None):
    """Formát: řádek 'n m k', pak hrany 'u v' (vrcholy 1..n), '#' je komentář."""
    rows = []
    with open(filepath, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                rows.append(line.split())

    if not rows:
        raise ValueError("Vstupní soubor neobsahuje hlavičku 'n m k'.")
    n, m, k = map(int, rows[0][:3])
    if n < 0 or m < 0 or k < 1:
        raise ValueError("Neplatná hlavička 'n m k'.")

    adj = {v: set() for v in range(1, n + 1)}
    for row in rows[1:]:
        u, v = map(int, row[:2])
        if not (1 <= u <= n and 1 <= v <= n):
            raise ValueError(f"Neplatná hrana {u} {v}.")
        if u != v:
            adj[u].add(v)
            adj[v].add(u)

    if k_override is not None:
        if k_override < 1:
            raise ValueError("Parametr k musí být alespoň 1.")
        k = k_override

    return n, adj, k


def var_id(v, c, k):
    # x_{v,c}: vrchol v je v množině D_c
    return (v - 1) * k + c


def encode_domatic_to_cnf(n, adj, k, symmetry_breaking=True):
    num_vars = n * k
    clauses = []

    if n == 0:
        clauses.append([])
        return num_vars, clauses

    # každý vrchol je aspoň v jedné množině...
    for v in range(1, n + 1):
        clauses.append([var_id(v, c, k) for c in range(1, k + 1)])

    # ...a nejvýš v jedné
    for v in range(1, n + 1):
        for c1 in range(1, k + 1):
            for c2 in range(c1 + 1, k + 1):
                clauses.append([-var_id(v, c1, k), -var_id(v, c2, k)])

    # v N[v] musí být z každé množiny aspoň jeden vrchol
    for v in range(1, n + 1):
        closed_neighborhood = sorted(adj[v] | {v})
        for c in range(1, k + 1):
            clauses.append([var_id(u, c, k) for u in closed_neighborhood])

    # symetrie: barvy číslujeme podle prvního výskytu v N[v*] (v* má nejmenší stupeň),
    # takže i-tý vrchol N[v*] může mít jen barvy 1..i
    if symmetry_breaking:
        v_star = min(range(1, n + 1), key=lambda v: len(adj[v]))
        neighborhood_order = [v_star] + sorted(adj[v_star])
        for idx, u in enumerate(neighborhood_order, start=1):
            if idx >= k:
                break
            for forbidden_c in range(idx + 1, k + 1):
                clauses.append([-var_id(u, forbidden_c, k)])

    return num_vars, clauses


def format_dimacs(num_vars, clauses):
    lines = [f"p cnf {num_vars} {len(clauses)}"]
    for clause in clauses:
        lines.append(" ".join(map(str, clause)) + " 0")
    return "\n".join(lines) + "\n"


def run_glucose(dimacs_str, solver_path, timeout=None):
    """Vrací (is_sat, model, stdout solveru)."""
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tmp:
        tmp.write(dimacs_str)
        cnf_path = tmp.name

    try:
        proc = subprocess.run([solver_path, "-model", cnf_path],
                              capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        print(f"SAT solver '{solver_path}' nebyl nalezen. Zadejte správnou cestu přes --solver.",
              file=sys.stderr)
        sys.exit(1)
    finally:
        os.remove(cnf_path)

    is_sat = None
    model = []
    for line in proc.stdout.splitlines():
        if line.startswith("s "):
            if "UNSATISFIABLE" in line:
                is_sat = False
            elif "SATISFIABLE" in line:
                is_sat = True
        elif line.startswith("v "):
            for token in line[2:].split():
                lit = int(token)
                if lit != 0:
                    model.append(lit)

    # Glucose končí s kódem 10 = SAT, 20 = UNSAT
    if is_sat is None:
        if proc.returncode == 10:
            is_sat = True
        elif proc.returncode == 20:
            is_sat = False

    return is_sat, model, proc.stdout


def decode_model(n, k, model):
    true_vars = {lit for lit in model if lit > 0}
    sets = [[] for _ in range(k)]

    for v in range(1, n + 1):
        for c in range(1, k + 1):
            if var_id(v, c, k) in true_vars:
                sets[c - 1].append(v)
    return sets


def verify_solution(n, adj, k, sets):
    if len(sets) != k:
        return False

    seen = set()
    for s in sets:
        s_set = set(s)
        if not s_set:
            return False
        if seen & s_set:
            return False
        seen |= s_set

        dominated = set(s_set)
        for u in s_set:
            dominated |= adj[u]
        if len(dominated) != n:
            return False

    return len(seen) == n


def main():
    parser = argparse.ArgumentParser(description="Domatic Number pomocí SAT solveru Glucose 4.2")
    parser.add_argument("input_file", help="soubor s instancí grafu")
    parser.add_argument("-k", "--k-value", type=int, help="přepíše k ze vstupního souboru")
    parser.add_argument("--solver", default="./glucose", help="cesta k binárce Glucose")
    parser.add_argument("--no-symbreak", action="store_true", help="vypne rozbití symetrie")
    parser.add_argument("-c", "--print-cnf", action="store_true", help="vypíše formuli v DIMACS CNF")
    parser.add_argument("-s", "--stats", action="store_true", help="vypíše výstup Glucose bez modelu")
    parser.add_argument("--timeout", type=float, help="časový limit solveru v sekundách")
    args = parser.parse_args()

    n, adj, k = parse_instance(args.input_file, args.k_value)
    num_vars, clauses = encode_domatic_to_cnf(n, adj, k, symmetry_breaking=not args.no_symbreak)
    dimacs_str = format_dimacs(num_vars, clauses)

    if args.print_cnf:
        print(dimacs_str, end="")

    try:
        is_sat, model, raw_stdout = run_glucose(dimacs_str, args.solver, args.timeout)
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT: SAT solver nedokončil výpočet v limitu {args.timeout} s.")
        sys.exit(2)

    if args.stats:
        for line in raw_stdout.splitlines():
            if not line.startswith("v "):
                print(line)

    if is_sat is True:
        sets = decode_model(n, k, model)
        valid = verify_solution(n, adj, k, sets)
        print(f"SATISFIABLE: Graf má domatický rozklad velikosti k = {k}.")
        for idx, s in enumerate(sets, start=1):
            print(f"  D_{idx} (velikost {len(s)}): {s}")
        if not valid:
            print("VAROVÁNÍ: Dekódované řešení neprošlo kontrolou!", file=sys.stderr)
            sys.exit(1)
    elif is_sat is False:
        print(f"UNSATISFIABLE: Graf nemá domatický rozklad velikosti k = {k}.")
    else:
        print("UNKNOWN: Nepodařilo se určit splnitelnost.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
