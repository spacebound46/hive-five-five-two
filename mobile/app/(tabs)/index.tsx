import { useState } from "react";
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from "react-native";

import { ScreenContainer } from "@/components/screen-container";
import { C, Card, Eyebrow, Meter, Metric, SectionTitle, Sparkline, StatusBadge, styles as ui } from "@/components/hive-ui";
import { demoSnapshot, money, percent } from "@/lib/hive-data";

export default function DeskScreen() {
  const [mode, setMode] = useState<"demo" | "live">("demo");
  const isLiveShell = mode === "live";
  const snapshot = demoSnapshot;

  return (
    <ScreenContainer containerClassName="bg-[#0B1220]" safeAreaClassName="bg-[#0B1220]">
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={styles.topline}>
          <View>
            <View style={styles.wordmarkRow}>
              <View style={styles.hiveMark}><View style={styles.markCell} /><View style={[styles.markCell, styles.markCellOffset]} /><View style={styles.markCell} /></View>
              <Text style={styles.wordmark}>HIVE <Text style={styles.slash}>/</Text> 552</Text>
            </View>
            <Text style={styles.subtitle}>PAPER RESEARCH DESK</Text>
          </View>
          <StatusBadge label={isLiveShell ? "API READY" : "DEMO DATA"} tone={isLiveShell ? "blue" : "mint"} />
        </View>

        <View style={styles.modeSwitch}>
          <TouchableOpacity style={[styles.modeButton, !isLiveShell && styles.modeButtonActive]} onPress={() => setMode("demo")}>
            <Text style={[styles.modeText, !isLiveShell && styles.modeTextActive]}>Demo ledger</Text>
          </TouchableOpacity>
          <TouchableOpacity style={[styles.modeButton, isLiveShell && styles.modeButtonActiveBlue]} onPress={() => setMode("live")}>
            <Text style={[styles.modeText, isLiveShell && styles.modeTextActiveBlue]}>Read-only API</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.heroRow}>
          <View style={{ flex: 1 }}>
            <Eyebrow>{snapshot.symbol} · {snapshot.timeframe}</Eyebrow>
            <Text style={styles.heroPrice}>{money(snapshot.price)}</Text>
            <Text style={styles.heroChange}>{percent(snapshot.change)} <Text style={styles.muted}>since last close</Text></Text>
          </View>
          <View style={styles.engineBlock}>
            <Text style={styles.engineLabel}>ENGINE</Text>
            <View style={styles.engineLine}><View style={styles.engineDot} /><Text style={styles.engineText}>{snapshot.engine.toUpperCase()}</Text></View>
            <Text style={styles.updated}>UPDATED {snapshot.updated}</Text>
          </View>
        </View>

        <Card style={styles.consensusCard}>
          <View style={styles.cardHeaderRow}>
            <View><Eyebrow>Decision state</Eyebrow><Text style={styles.cardTitle}>Consensus is constructive</Text></View>
            <Text style={styles.bigScore}>{snapshot.consensus}<Text style={styles.scoreUnit}>%</Text></Text>
          </View>
          <Meter value={snapshot.consensus} />
          <View style={styles.voteRow}><Text style={ui.metricDetail}>3 weighted voters aligned</Text><Text style={styles.mintText}>LONG BIAS</Text></View>
        </Card>

        <View style={styles.twoUp}>
          <Card style={styles.halfCard}>
            <Metric label="Paper equity" value={money(snapshot.equity)} detail={`${percent(snapshot.equityChange)} today`} tone="mint" />
            <Sparkline points={snapshot.equitySeries} color={C.mint} height={34} />
          </Card>
          <Card style={styles.halfCard}>
            <Metric label="Exposure" value={`${snapshot.exposure}%`} detail={`${snapshot.riskBudget}% max budget`} tone="amber" />
            <Meter value={(snapshot.exposure / snapshot.riskBudget) * 100} color={C.amber} />
          </Card>
        </View>

        <Card>
          <SectionTitle title="Market movement" action="1H" />
          <Sparkline points={snapshot.priceSeries} color={C.blue} height={82} />
          <View style={styles.chartLabels}><Text style={ui.metricDetail}>$85.2k</Text><Text style={ui.metricDetail}>$87.4k</Text></View>
        </Card>

        <Card>
          <SectionTitle title="Open paper position" action="Ledger" />
          <View style={styles.positionHeader}><View><Text style={styles.positionSymbol}>{snapshot.position.symbol}</Text><Text style={ui.metricDetail}>{snapshot.position.side} · {snapshot.position.size}</Text></View><Text style={styles.positionPnl}>+{snapshot.position.pnl.toFixed(2)}%</Text></View>
          <View style={styles.positionFooter}><Text style={ui.metricDetail}>Entry {money(snapshot.position.entry)}</Text><StatusBadge label="PAPER ONLY" tone="amber" /></View>
        </Card>

        <View style={styles.footerNote}><Text style={styles.footerMark}>●</Text><Text style={styles.footerText}>{isLiveShell ? "Read-only API shell · demo snapshot remains visible until connected" : "No live orders · no exchange keys · paper ledger only"}</Text></View>
      </ScrollView>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  content: { paddingHorizontal: 18, paddingTop: 18, paddingBottom: 32, gap: 14 },
  topline: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start" },
  wordmarkRow: { flexDirection: "row", alignItems: "center", gap: 9 },
  hiveMark: { width: 27, height: 22, flexDirection: "row", alignItems: "center", gap: 2 },
  markCell: { width: 7, height: 12, borderRadius: 3, backgroundColor: C.mint, transform: [{ rotate: "30deg" }] },
  markCellOffset: { height: 17, marginTop: -5 },
  wordmark: { color: C.text, fontSize: 22, fontWeight: "900", letterSpacing: 1.3 },
  slash: { color: C.mint },
  subtitle: { color: C.muted, fontSize: 9, fontWeight: "800", letterSpacing: 2, marginTop: 6 },
  modeSwitch: { backgroundColor: C.panel, borderColor: C.line, borderWidth: 1, borderRadius: 12, padding: 3, flexDirection: "row" },
  modeButton: { flex: 1, paddingVertical: 10, alignItems: "center", borderRadius: 9 },
  modeButtonActive: { backgroundColor: `${C.mint}18` },
  modeButtonActiveBlue: { backgroundColor: `${C.blue}18` },
  modeText: { color: C.muted, fontSize: 12, fontWeight: "700" },
  modeTextActive: { color: C.mint },
  modeTextActiveBlue: { color: C.blue },
  heroRow: { flexDirection: "row", alignItems: "flex-end", paddingTop: 4 },
  heroPrice: { color: C.text, fontSize: 36, fontWeight: "900", letterSpacing: -1.6, marginTop: 6 },
  heroChange: { color: C.mint, fontSize: 13, fontWeight: "800", marginTop: 4 },
  muted: { color: C.muted, fontWeight: "500" },
  engineBlock: { alignItems: "flex-end", paddingBottom: 3 },
  engineLabel: { color: C.muted, fontSize: 9, fontWeight: "800", letterSpacing: 1.6 },
  engineLine: { flexDirection: "row", alignItems: "center", gap: 5, marginTop: 6 },
  engineDot: { backgroundColor: C.mint, width: 6, height: 6, borderRadius: 3 },
  engineText: { color: C.mint, fontSize: 11, fontWeight: "900", letterSpacing: 1 },
  updated: { color: C.muted, fontSize: 9, marginTop: 5 },
  consensusCard: { paddingBottom: 14 },
  cardHeaderRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-end", marginBottom: 14 },
  cardTitle: { color: C.text, fontSize: 16, fontWeight: "800", marginTop: 6 },
  bigScore: { color: C.mint, fontSize: 33, fontWeight: "900", letterSpacing: -1 },
  scoreUnit: { color: C.mint, fontSize: 15 },
  voteRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginTop: 9 },
  mintText: { color: C.mint, fontSize: 10, fontWeight: "900", letterSpacing: 1 },
  twoUp: { flexDirection: "row", gap: 12 },
  halfCard: { flex: 1, minHeight: 128, justifyContent: "space-between" },
  chartLabels: { flexDirection: "row", justifyContent: "space-between", marginTop: 8 },
  positionHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  positionSymbol: { color: C.text, fontSize: 17, fontWeight: "900" },
  positionPnl: { color: C.mint, fontSize: 18, fontWeight: "900" },
  positionFooter: { borderTopColor: C.line, borderTopWidth: 1, marginTop: 13, paddingTop: 12, flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  footerNote: { flexDirection: "row", gap: 8, alignItems: "center", paddingHorizontal: 2, paddingTop: 2 },
  footerMark: { color: C.amber, fontSize: 14 },
  footerText: { flex: 1, color: C.muted, fontSize: 11, lineHeight: 16 },
});
