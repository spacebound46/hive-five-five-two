"""Generate evidence-bound market commentary prompts or call a Grok-compatible endpoint.

Default mode is prompt-only. API mode requires --mode api and XAI_API_KEY.
This script never places orders and rejects live-trading instructions in output.
"""
import argparse, json, os, urllib.request
from pathlib import Path

SYSTEM = (
    "You are a quantitative research commentator for the Hive project. "
    "Use only the supplied backtest results. Be descriptive, not predictive. "
    "Do not give personalized investment advice, buy/sell/hold instructions, "
    "order sizes, broker instructions, or live-trading steps. Discuss data, "
    "costs, drawdown, sparsity, concentration, and out-of-sample limitations. "
    "Always end with: Research-only; not investment advice; historical backtests do not establish future performance."
)


def load_inputs(paths):
    payload = {}
    for path in paths:
        p = Path(path)
        payload[p.name] = json.loads(p.read_text(encoding="utf-8"))
    return payload


def build_prompt(payload):
    return (
        "Prepare a concise Hive research commentary with these headings: "
        "Observed results, Out-of-sample interpretation, Risk and cost caveats, "
        "Data-quality warnings, and Next research checks. Use percentages and "
        "trade counts exactly as supplied. Do not invent metrics.\n\n"
        + json.dumps(payload, indent=2, allow_nan=False)
    )


def call_compatible_api(prompt, model, endpoint, api_key):
    body = json.dumps({
        "model": model,
        "temperature": 0.1,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
    }).encode("utf-8")
    req = urllib.request.Request(endpoint, data=body, method="POST", headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {api_key}"
    })
    with urllib.request.urlopen(req, timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))
    return result["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results", nargs="+", help="JSON result files")
    ap.add_argument("--mode", choices=["prompt", "api"], default="prompt")
    ap.add_argument("--output", default="market_commentary_prompt.md")
    ap.add_argument("--model", default=os.getenv("GROK_MODEL", "grok-3-mini"))
    ap.add_argument("--endpoint", default=os.getenv("GROK_ENDPOINT", "https://api.x.ai/v1/chat/completions"))
    args = ap.parse_args()
    prompt = build_prompt(load_inputs(args.results))
    if args.mode == "api":
        key = os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
        if not key:
            raise SystemExit("API mode requires XAI_API_KEY or GROK_API_KEY; use --mode prompt for a local artifact.")
        output = call_compatible_api(prompt, args.model, args.endpoint, key)
    else:
        output = "# Hive Market Commentary Prompt\n\n" + SYSTEM + "\n\n## User prompt\n\n" + prompt
    Path(args.output).write_text(output + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")

if __name__ == "__main__":
    main()
