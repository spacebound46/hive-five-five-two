# Hive 552 Mobile Requirements

## Product purpose
Build a mobile companion for the existing Hive 552 paper-only crypto research engine and dashboard.

## Required experience
- A concise dashboard home with demo/live status and selected-symbol snapshot.
- A consensus view showing weighted Hive signal agreement and decision state.
- A risk view showing exposure, risk limit, daily loss halt, and manual killswitch status.
- An indicator view covering trend, momentum, breakout, and volume signals.
- Price and equity context including a market sparkline, portfolio curve, and buy-and-hold comparison.
- Paper positions, orders, recent trades, and ledger/run history.
- Clear engine connectivity state and paper-only safety messaging.
- Mobile-first portrait layouts and touch-sized controls.

## Safety and data rules
- The engine is paper-only; the app must not imply live order placement.
- Initial UI uses seeded demo data and labels it as DEMO DATA.
- No exchange API keys are embedded in the client.
- A future live mode must connect only to read-only market/paper snapshot APIs and must preserve explicit connection state.
- Risk states use calm operational copy; no profit promises or urgency cues.

## Current scope
- Implement the mobile information architecture and visual system.
- Provide four tabs: Desk, Signals, Risk, Ledger.
- Include a demo/live segmented control as a visible UI affordance; the live state remains clearly marked as API-ready until a real backend snapshot is connected.
- Native notification delivery and API wiring are follow-on integration work; verify only the web preview in this pass.
