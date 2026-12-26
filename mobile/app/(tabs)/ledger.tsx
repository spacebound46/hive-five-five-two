import { ScrollView, StyleSheet, Text, View } from "react-native";

import { ScreenContainer } from "@/components/screen-container";
import { C, Card, Eyebrow, SectionTitle, StatusBadge, styles as ui } from "@/components/hive-ui";
import { demoSnapshot, money } from "@/lib/hive-data";

export default function LedgerScreen() {
  const snapshot = demoSnapshot;
  return (
    <ScreenContainer containerClassName="bg-[#0B1220]" safeAreaClassName="bg-[#0B1220]">
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={styles.header}><View><Eyebrow>Paper book</Eyebrow><Text style={styles.title}>Ledger</Text><Text style={styles.subtitle}>Every fill is simulated and reviewable</Text></View><StatusBadge label="SYNCED" tone="mint" /></View>

        <Card>
          <SectionTitle title="Open position" action="1 active" />
          <View style={styles.positionRow}><View><Text style={styles.symbol}>{snapshot.position.symbol}</Text><Text style={ui.metricDetail}>{snapshot.position.side} · {snapshot.position.size}</Text></View><View style={styles.right}><Text style={styles.pnl}>+{snapshot.position.pnl.toFixed(2)}%</Text><Text style={ui.metricDetail}>unrealized</Text></View></View>
          <View style={styles.detailGrid}><View><Text style={ui.metricLabel}>Entry</Text><Text style={styles.detailValue}>{money(snapshot.position.entry)}</Text></View><View><Text style={ui.metricLabel}>Risk at stop</Text><Text style={styles.detailValue}>0.50%</Text></View><View><Text style={ui.metricLabel}>Time exit</Text><Text style={styles.detailValue}>40 bars</Text></View></View>
          <View style={styles.tagRow}><StatusBadge label="LONG" tone="mint" /><StatusBadge label="PAPER ONLY" tone="amber" /></View>
        </Card>

        <Card>
          <SectionTitle title="Trade tape" action="Latest first" />
          {snapshot.trades.map((trade) => <View key={`${trade.time}-${trade.symbol}`} style={styles.tradeRow}><Text style={styles.tradeTime}>{trade.time}</Text><View style={styles.tradeMain}><Text style={styles.tradeSymbol}>{trade.symbol}</Text><Text style={ui.metricDetail}>{trade.side} · {trade.result}</Text></View><Text style={styles.tradePrice}>{trade.price}</Text></View>)}
        </Card>

        <Card>
          <SectionTitle title="Run history" action="Read-only" />
          {snapshot.runs.map((run) => <View key={run.label} style={styles.runRow}><View style={[styles.runDot, { backgroundColor: run.tone === "aligned" ? C.mint : C.amber }]} /><View style={styles.runMain}><Text style={styles.runLabel}>{run.label}</Text><Text style={ui.metricDetail}>{run.date}</Text></View><Text style={[styles.runResult, { color: run.tone === "aligned" ? C.mint : C.amber }]}>{run.result}</Text></View>)}
        </Card>

        <View style={styles.footer}><Text style={styles.footerTitle}>LEDGER INTEGRITY</Text><Text style={styles.footerText}>The ledger records signals, orders, trades, votes, equity, risk, and positions. It never authorizes a live exchange action.</Text></View>
      </ScrollView>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  content: { paddingHorizontal: 18, paddingTop: 18, paddingBottom: 32, gap: 14 },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start" },
  title: { color: C.text, fontSize: 30, fontWeight: "900", letterSpacing: -1, marginTop: 6 },
  subtitle: { color: C.muted, fontSize: 12, marginTop: 4 },
  positionRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  symbol: { color: C.text, fontSize: 20, fontWeight: "900" },
  right: { alignItems: "flex-end" },
  pnl: { color: C.mint, fontSize: 20, fontWeight: "900" },
  detailGrid: { flexDirection: "row", justifyContent: "space-between", borderTopColor: C.line, borderTopWidth: 1, marginTop: 16, paddingTop: 14 },
  detailValue: { color: C.text, fontSize: 14, fontWeight: "800", marginTop: 5 },
  tagRow: { flexDirection: "row", gap: 8, marginTop: 15 },
  tradeRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12, borderBottomColor: C.line, borderBottomWidth: 1 },
  tradeTime: { color: C.muted, fontSize: 11, width: 38 },
  tradeMain: { flex: 1 },
  tradeSymbol: { color: C.text, fontSize: 13, fontWeight: "800" },
  tradePrice: { color: C.text, fontSize: 12, fontWeight: "800" },
  runRow: { flexDirection: "row", alignItems: "center", gap: 10, paddingVertical: 12, borderBottomColor: C.line, borderBottomWidth: 1 },
  runDot: { width: 8, height: 8, borderRadius: 4 },
  runMain: { flex: 1 },
  runLabel: { color: C.text, fontSize: 13, fontWeight: "800" },
  runResult: { fontSize: 11, fontWeight: "800", maxWidth: 90, textAlign: "right" },
  footer: { padding: 14, borderColor: C.line, borderWidth: 1, borderRadius: 16 },
  footerTitle: { color: C.mint, fontSize: 10, fontWeight: "900", letterSpacing: 1.4 },
  footerText: { color: C.muted, fontSize: 12, lineHeight: 18, marginTop: 6 },
});
