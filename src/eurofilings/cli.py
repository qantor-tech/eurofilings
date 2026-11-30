"""Command line: eurofilings export "LVMH" --format xlsx"""

import argparse

from .client import set_identity
from .company import Company
from .export import export_index


def main():
    parser = argparse.ArgumentParser(prog="eurofilings")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("export", help="write the statements of a company or a whole index to files")
    p.add_argument("company", nargs="?", help='company name, ticker or LEI, e.g. "LVMH"')
    p.add_argument("--index", help="export every company of an index, e.g. SX5E")
    p.add_argument("--format", choices=["xlsx", "csv"], default="xlsx")
    p.add_argument("--year", type=int, help="only this fiscal year")
    p.add_argument("--out", help="file name (one company) or folder (index)")
    p.add_argument("--identity", help="your contact mail, sent in the User-Agent")
    args = parser.parse_args()

    if args.identity:
        set_identity(args.identity)

    if not args.index and not args.company:
        parser.error('give a company name or --index, e.g. eurofilings export "LVMH"')

    # expected problems (unknown company, no reports, no connection) end with one clear line
    try:
        if args.index:
            export_index(args.index, args.out or f"eurofilings_{args.index}", args.format, args.year)
        else:
            company = Company(args.company)
            path = args.out or f"{company.name.lower().replace(' ', '_')}.{args.format}"
            if args.format == "xlsx":
                company.to_excel(path, args.year)
            else:
                company.to_csv(path, args.year)
            print(f"Saved {path}")
    except (ValueError, NotImplementedError, ConnectionError, ImportError) as error:
        raise SystemExit(f"Error: {error}")


if __name__ == "__main__":
    main()
