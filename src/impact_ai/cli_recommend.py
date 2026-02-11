# -*- coding: utf-8 -*-
import argparse, sys
from impact_ai.recommend import suggest_for_module, suggest_for_files

def main():
    p = argparse.ArgumentParser(description="Recomendación de módulos afectados")
    sub = p.add_subparsers(dest="cmd")

    p1 = sub.add_parser("module", help="recomienda por nombre de módulo")
    p1.add_argument("name", help="nombre del módulo (ej: liquida)")
    p1.add_argument("--topk", type=int, default=20)

    p2 = sub.add_parser("files", help="recomienda a partir de rutas")
    p2.add_argument("paths", nargs="+", help="rutas (ej: sicom2/ABOCRE.prg)")
    p2.add_argument("--topk", type=int, default=20)

    args = p.parse_args()
    if args.cmd == "module":
        try:
            df = suggest_for_module(args.name, topk=args.topk)
        except ValueError as e:
            print(str(e)); sys.exit(1)
    elif args.cmd == "files":
        df = suggest_for_files(args.paths, topk=args.topk)
    else:
        p.print_help(); sys.exit(1)

    if df.empty:
        print("Sin candidatos.")
    else:
        for _,r in df.iterrows():
            print(f"{r['module']:24s} score={r['score']:.3f}  [{r['source']}]")

if __name__ == "__main__":
    main()
