"""Generate a reproducible backtest artifact for the web dashboard."""
import json

from tow_and_order import config as C
from tow_and_order.evaluation.backtest import run_backtest

if __name__ == "__main__":
    result = run_backtest()
    output = C.PROCESSED / "ranking_backtest.json"
    output.write_text(json.dumps(result, indent=2))
    print(f"Wrote {output}: {result['folds']} weekly folds")
    for row in result["summary"]:
        print(row)
