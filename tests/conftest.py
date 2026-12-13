import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


def pytest_terminal_summary(terminalreporter):
    from test_turkish import corpus_accuracy

    r = corpus_accuracy()
    tr = terminalreporter
    tr.section("accentfix accuracy, tr (ASCII input -> Turkish, on tests/corpus_tr.py)")
    tr.write_line(
        f"words:     {r['right_words']}/{r['words']} = {r['right_words'] / r['words']:.1%}"
    )
    tr.write_line(
        f"sentences: {r['right_sentences']}/{r['sentences']} = "
        f"{r['right_sentences'] / r['sentences']:.1%} exactly right"
    )
    for expected, got in r["errors"]:
        tr.write_line(f"  wrong: {got!r} (should be {expected!r})")
