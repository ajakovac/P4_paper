"""Regenerate the historical 35-episode table offline, also from Spyder."""
import argparse
import json
from envelope_ui import interactive_shell
from runner.results_archive import ArchiveError, PAPER, build_paper


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='verify sources and tables without changing them')
    parser.add_argument('--pdf', action='store_true', help='also compile the LaTeX table using installed pdflatex')
    args = parser.parse_args(argv)
    try:
        counts = build_paper(check=args.check, pdf=args.pdf)
    except (OSError, ValueError) as exc:
        print('Paper results could not be built:', exc)
        return 2
    print('Historical paper records: ' + ('CHECKED' if args.check else 'GENERATED'))
    print(json.dumps(counts, indent=2))
    print('Table:', (PAPER/'PAPER35_RESULTS.md').resolve())
    print('Appendix LaTeX:', (PAPER/'PAPER35_APPENDIX.tex').resolve())
    print('No model call. Historical outcomes and metadata were not replaced.')
    return 0


if __name__ == '__main__':
    EXIT_CODE = main([] if interactive_shell() else None)
    if not interactive_shell():
        raise SystemExit(EXIT_CODE)
