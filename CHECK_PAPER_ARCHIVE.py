"""Check the historical table and replay every available raw record offline."""
from envelope_ui import interactive_shell
from runner.results_archive import PAPER, build_paper, verify_sources
from REPLAY_RUN import replay


def main():
    try:
        counts = build_paper(check=True)
        results = replay(PAPER/'sources')
        if len(results) != counts['raw_records'] or not all(r['matches'] for r in results):
            print('Historical replay: MISMATCH')
            return 4
        for r in results:
            print(r['run_id'], r['recorded_decision'], '->', r['replayed_decision'], 'MATCH')
        print('Preserved source files checked:', verify_sources())
        print('Historical table:', counts['episodes'], 'episodes')
        print('Complete raw records replayed:', len(results))
        print('Summary-only records:', counts['summary_only_records'], '(not replayed)')
        print('No model call. Original responses, decisions and KS states are unchanged.')
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print('Archive check could not be completed:', exc)
        return 2


if __name__ == '__main__':
    EXIT_CODE = main()
    if not interactive_shell():
        raise SystemExit(EXIT_CODE)
