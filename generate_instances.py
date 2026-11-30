#!/usr/bin/env python3
"""Hledá náhodnou splnitelnou instanci, na které Glucose poběží aspoň 10 s."""

import argparse
import random
import subprocess
import time

from domatic_sat import encode_domatic_to_cnf, format_dimacs, run_glucose


def generate_erdos_renyi(n, p, k, seed):
    rng = random.Random(seed)
    adj = {v: set() for v in range(1, n + 1)}
    edges = []

    for u in range(1, n + 1):
        for v in range(u + 1, n + 1):
            if rng.random() < p:
                adj[u].add(v)
                adj[v].add(u)
                edges.append((u, v))

    # se stupněm < k - 1 by byla instance triviálně UNSAT
    for u in range(1, n + 1):
        while len(adj[u]) < k - 1:
            v = rng.randint(1, n)
            if v != u and v not in adj[u]:
                adj[u].add(v)
                adj[v].add(u)
                edges.append((min(u, v), max(u, v)))

    return adj, edges


def save_instance(filepath, n, edges, k, comment=""):
    with open(filepath, "w") as f:
        if comment:
            f.write(f"# {comment}\n")
        f.write(f"{n} {len(edges)} {k}\n")
        for u, v in edges:
            f.write(f"{u} {v}\n")


def main():
    parser = argparse.ArgumentParser(description="Hledání těžké SAT instance pro Domatic Number")
    parser.add_argument("--solver", default="./glucose", help="cesta k binárce Glucose")
    parser.add_argument("-n", type=int, default=80, help="počet vrcholů")
    parser.add_argument("-k", type=int, default=5, help="požadovaná velikost rozkladu")
    parser.add_argument("-p", type=float, default=0.14, help="pravděpodobnost hrany v G(n, p)")
    parser.add_argument("--min-time", type=float, default=10.0, help="minimální doba řešení v sekundách")
    parser.add_argument("--max-time", type=float, default=60.0, help="timeout jednoho běhu v sekundách")
    parser.add_argument("--trials", type=int, default=50, help="maximální počet pokusů")
    parser.add_argument("--first-seed", type=int, default=1, help="seed prvního pokusu")
    parser.add_argument("--out", default="instances/hard_sat.txt", help="výstupní soubor")
    args = parser.parse_args()

    for seed in range(args.first_seed, args.first_seed + args.trials):
        adj, edges = generate_erdos_renyi(args.n, args.p, args.k, seed)
        num_vars, clauses = encode_domatic_to_cnf(args.n, adj, args.k)
        dimacs = format_dimacs(num_vars, clauses)

        t0 = time.perf_counter()
        try:
            is_sat, _, _ = run_glucose(dimacs, args.solver, timeout=args.max_time)
            elapsed = time.perf_counter() - t0
        except subprocess.TimeoutExpired:
            print(f"[seed={seed}] TIMEOUT (> {args.max_time}s)", flush=True)
            continue

        status = {True: "SAT", False: "UNSAT", None: "UNKNOWN"}[is_sat]
        print(f"[seed={seed}] n={args.n}, m={len(edges)}, k={args.k} -> {status} za {elapsed:.2f} s", flush=True)

        if is_sat and elapsed >= args.min_time:
            comment = f"G(n={args.n}, p={args.p}), k={args.k}, seed={seed}, cas={elapsed:.2f}s"
            save_instance(args.out, args.n, edges, args.k, comment)
            print(f"Nalezena a uložena těžká splnitelná instance do '{args.out}'.")
            return

    print("V daných parametrech nebyla nalezena SAT instance >= min-time. Zkuste mírně upravit n nebo p.")


if __name__ == "__main__":
    main()
