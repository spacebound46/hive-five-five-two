# Hive 552 Mobile Architecture

## Design movement
Signal Forge: a dark, high-contrast trading cockpit with electric mint signals, amber risk accents, and a calm research-desk hierarchy. It is precise and technical without resembling a casino trading app.

## Core principles
- Make paper-only status impossible to miss.
- Put decision context before raw numbers: consensus, risk, then detail.
- Use compact one-handed cards with strong label/value contrast.
- Treat risk states as calm, explicit, and actionable rather than alarming.

## Color philosophy
Near-black navy (`#0B1220`) is the desk surface; cool slate panels create depth without glossy gradients. Electric mint (`#46E0B3`) means signal agreement and healthy paper state. Amber (`#F0B35B`) reserves attention for risk and caution. Coral (`#FF7D73`) is reserved for halted or adverse states. Text is warm white and secondary blue-gray for legible dense data.

## Layout paradigm
A vertical instrument strip: a compact top bar establishes mode and connection state, followed by a single-column stack of cards. Horizontal scrollers and segmented controls support quick context changes while preserving one-handed portrait use.

## Signature elements
- The `HIVE / 552` wordmark with a small mint status dot.
- Thin telemetry rails and segmented bars for consensus/risk.
- Tiny amber/mint sparkline blocks that feel like a printed research instrument panel.

## Interaction philosophy
Tap targets are large and direct. Tabs are stable anchors. Demo/live is an explicit segmented switch; demo data never silently becomes live data. The killswitch is visually prominent but requires deliberate confirmation in a future connected flow.

## Animation
Use only restrained opacity/scale transitions if added later. Avoid pulsing price movement or celebratory trade effects; motion should communicate freshness and connection state, not urgency.

## Typography system
Use the platform sans with uppercase micro-labels, tight tracking, and tabular-looking values. Headlines are compact and confident; supporting copy is short and operational.

## Brand essence
A disciplined mobile paper-trading desk for research teams who need signal context and risk controls at a glance. Personality: precise, grounded, watchful.

## Brand voice
Headlines state the condition: “Consensus is constructive.” CTAs explain the next useful action: “Inspect the signal stack.” Avoid hype, profit promises, and live-trading language.

## Wordmark & logo
The wordmark is a compact `HIVE / 552` lockup with a six-cell honeycomb mark; the cells represent the weighted voters and the slash separates research from execution.

## Signature brand color
Electric mint `#46E0B3`.

## Architecture
- Expo Router with four fixed tabs under `app/(tabs)`.
- `lib/hive-data.ts` contains typed, clearly labeled demo snapshot data and formatting helpers.
- `components/hive-ui.tsx` contains reusable cards, badges, bars, sparklines, and rows.
- The current screens are UI-first and ready to swap from seeded data to the Hive read-only API through the existing server boundary. No exchange credentials or live order mutation is included.
- Expo Web is the first verification surface; native notifications/device behavior remains a device-check item.
