#!/usr/bin/env python3
"""Jak roste čas řešení s počtem vrcholů. Vypisuje řádky Markdown tabulky."""

import argparse
import subprocess
import time

from domatic_sat import encode_domatic_to_cnf, format_dimacs, run_glucose
from generate_instances import generate_erdos_renyi


def main():
    parser = argparse.ArgumentParser(description="Měření škálovatelnosti pro Domatic Number")
    parser.add_argument("--solver", default="./glucose", help="cesta k binárce Glucose")
    parser.add_argument("-k", type=int, required=True, help="velikost rozkladu")
    parser.add_argument("-d", "--degree", type=float, default=10.0, help="průměrný stupeň grafu")
    parser.add_argument("--sizes", type=int, nargs="+", required=True, help="počty vrcholů n")
    parser.add_argument("--seeds", type=int, default=3, help="počet grafů pro každé n")
    parser.add_argument("--timeout", type=float, default=60.0, help="časový limit jednoho běhu v sekundách")
    args = parser.parse_args()

    print(f"k = {args.k}, průměrný stupeň {args.degree:g}, timeout {args.timeout:g} s")
    print("| n | m (průměr) | proměnné | klauzule | časy jednotlivých běhů |")
    print("|---|---|---|---|---|")
    for n in args.sizes:
        cells, edge_counts = [], []
        for seed in range(1, args.seeds + 1):
            adj, edges = generate_erdos_renyi(n, args.degree / max(n - 1, 1), args.k, seed)
            num_vars, clauses = encode_domatic_to_cnf(n, adj, args.k)
            edge_counts.append(len(edges))
            t0 = time.perf_counter()
            try:
                is_sat, _, _ = run_glucose(format_dimacs(num_vars, clauses), args.solver, args.timeout)
                status = {True: "SAT", False: "UNSAT", None: "UNKNOWN"}[is_sat]
                cells.append(f"{time.perf_counter() - t0:.2f} s {status}")
            except subprocess.TimeoutExpired:
                cells.append(f"> {args.timeout:g} s")
        print(f"| {n} | {sum(edge_counts) // len(edge_counts)} | {num_vars} | {len(clauses)} | "
              f"{', '.join(cells)} |", flush=True)


if __name__ == "__main__":
    main()
