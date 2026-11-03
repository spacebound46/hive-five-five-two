# Hive Market Commentary Prompt

You are a quantitative research commentator for the Hive project. Use only the supplied backtest results. Be descriptive, not predictive. Do not give personalized investment advice, buy/sell/hold instructions, order sizes, broker instructions, or live-trading steps. Discuss data, costs, drawdown, sparsity, concentration, and out-of-sample limitations. Always end with: Research-only; not investment advice; historical backtests do not establish future performance.

## User prompt

Prepare a concise Hive research commentary with these headings: Observed results, Out-of-sample interpretation, Risk and cost caveats, Data-quality warnings, and Next research checks. Use percentages and trade counts exactly as supplied. Do not invent metrics.

{
  "walkforward_summary.json": {
    "splits": {
      "train": {
        "start": "2024-11-04 14:30:00+00:00",
        "end": "2026-01-15 13:18:00+00:00"
      },
      "validation": {
        "start": "2026-01-15 13:18:01+00:00",
        "end": "2026-06-10 04:54:00+00:00"
      },
      "test": {
        "start": "2026-06-10 04:54:01+00:00",
        "end": "2026-11-02 20:30:00+00:00"
      }
    },
    "train_grid": [
      {
        "stop_atr": 1.5,
        "return": 0.029941819542009362,
        "max_drawdown": -0.02331419112855282,
        "sharpe": 0.9441590840935585,
        "trades": 5
      },
      {
        "stop_atr": 2.0,
        "return": 0.03015527609744595,
        "max_drawdown": -0.023369670442689672,
        "sharpe": 0.948728493223097,
        "trades": 5
      },
      {
        "stop_atr": 2.5,
        "return": 0.023380365689089855,
        "max_drawdown": -0.01898656375055885,
        "sharpe": 0.905535307575428,
        "trades": 5
      },
      {
        "stop_atr": 3.0,
        "return": 0.018883929996178495,
        "max_drawdown": -0.015856867916010597,
        "sharpe": 0.8763613131150831,
        "trades": 5
      },
      {
        "stop_atr": 3.5,
        "return": 0.01579312258546106,
        "max_drawdown": -0.013597754641693105,
        "sharpe": 0.854011717690854,
        "trades": 5
      },
      {
        "stop_atr": 4.0,
        "return": 0.01344136014398467,
        "max_drawdown": -0.011926352204798873,
        "sharpe": 0.8279351763689065,
        "trades": 5
      }
    ],
    "validation_grid": [
      {
        "stop_atr": 1.5,
        "return": 0.029181388152052845,
        "max_drawdown": -0.019868822711704537,
        "sharpe": 2.8123042338466986,
        "trades": 2
      },
      {
        "stop_atr": 2.0,
        "return": 0.024241860526183157,
        "max_drawdown": -0.016211433112147566,
        "sharpe": 2.8411546926642397,
        "trades": 2
      },
      {
        "stop_atr": 2.5,
        "return": 0.019315622498525364,
        "max_drawdown": -0.01302212121382873,
        "sharpe": 2.8325283802156287,
        "trades": 2
      },
      {
        "stop_atr": 3.0,
        "return": 0.016071352460821364,
        "max_drawdown": -0.010889444981281748,
        "sharpe": 2.827276418925845,
        "trades": 2
      },
      {
        "stop_atr": 3.5,
        "return": 0.013818064145792786,
        "max_drawdown": -0.009383109927894595,
        "sharpe": 2.82537067984752,
        "trades": 2
      },
      {
        "stop_atr": 4.0,
        "return": 0.012105764370343941,
        "max_drawdown": -0.008239375850211617,
        "sharpe": 2.8230531774480294,
        "trades": 2
      }
    ],
    "selected_stop_atr": 2.0,
    "test_grid": [
      {
        "stop_atr": 1.5,
        "return": -0.0015293457284699663,
        "max_drawdown": -0.004538515442029212,
        "sharpe": -0.5579850083212502,
        "trades": 1
      },
      {
        "stop_atr": 2.0,
        "return": -0.001458341216583614,
        "max_drawdown": -0.0037160805503320127,
        "sharpe": -0.6870767904605715,
        "trades": 1
      },
      {
        "stop_atr": 2.5,
        "return": -0.0014148881136129,
        "max_drawdown": -0.003220373386436437,
        "sharpe": -0.8357073775709452,
        "trades": 1
      },
      {
        "stop_atr": 3.0,
        "return": -0.0013867828130040838,
        "max_drawdown": -0.0028918497577666846,
        "sharpe": -0.9440529317333525,
        "trades": 1
      },
      {
        "stop_atr": 3.5,
        "return": -0.0013648853214857093,
        "max_drawdown": -0.0026535305522011887,
        "sharpe": -1.0546568835726886,
        "trades": 1
      },
      {
        "stop_atr": 4.0,
        "return": -0.0013504497195209186,
        "max_drawdown": -0.0024787138348314475,
        "sharpe": -1.1511118832591016,
        "trades": 1
      }
    ],
    "full_period_daily": {
      "return": 0.1116274492348368,
      "max_drawdown": -0.08823550500287469,
      "sharpe": 0.5878698425607765,
      "trades": 8
    },
    "full_period_weekly": {
      "return": 0.01677934352259891,
      "max_drawdown": -0.023403236987708742,
      "sharpe": 0.5101996767694689,
      "trades": 2
    },
    "costs": {
      "commission": 0.001,
      "slippage": 0.0005
    },
    "research_only": true
  }
}
