import { ScrollView, StyleSheet, Text, View } from "react-native";

import { ScreenContainer } from "@/components/screen-container";
import { C, Card, Eyebrow, Meter, Metric, SectionTitle, StatusBadge, styles as ui } from "@/components/hive-ui";
import { demoSnapshot, percent } from "@/lib/hive-data";

export default function RiskScreen() {
  const snapshot = demoSnapshot;
  const budgetUsed = (snapshot.exposure / snapshot.riskBudget) * 100;
  const lossUsed = (snapshot.dailyLoss / snapshot.dailyHalt) * 100;
  return (
    <ScreenContainer containerClassName="bg-[#0B1220]" safeAreaClassName="bg-[#0B1220]">
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={styles.header}><View><Eyebrow>Guard rails</Eyebrow><Text style={styles.title}>Risk shield</Text><Text style={styles.subtitle}>Paper controls before paper entries</Text></View><StatusBadge label="Within limits" tone="mint" /></View>

        <Card style={styles.heroCard}>
          <View style={styles.heroTop}><View><Text style={styles.heroLabel}>Current exposure</Text><Text style={styles.heroValue}>{snapshot.exposure}%</Text></View><View style={styles.heroRight}><Text style={ui.metricDetail}>Budget used</Text><Text style={styles.heroRatio}>{Math.round(budgetUsed)}%</Text></View></View>
          <Meter value={budgetUsed} color={C.amber} />
          <View style={styles.scale}><Text style={ui.metricDetail}>0% flat</Text><Text style={ui.metricDetail}>{snapshot.riskBudget}% max exposure</Text></View>
        </Card>

        <View style={styles.twoUp}>
          <Card style={styles.halfCard}><Metric label="Daily loss" value={percent(-snapshot.dailyLoss)} detail={`halt at -${snapshot.dailyHalt.toFixed(1)}%`} tone="amber" /><Meter value={lossUsed} color={C.amber} /></Card>
          <Card style={styles.halfCard}><Metric label="Stop risk" value="0.5%" detail="equity at stop" tone="mint" /><Text style={styles.safeCopy}>baseline</Text></Card>
        </View>

        <Card>
          <SectionTitle title="Safety state" action="Live guard" />
          <View style={styles.stateRow}><View style={[styles.stateIcon, { backgroundColor: `${C.mint}16` }]}><Text style={{ color: C.mint, fontWeight: "900" }}>✓</Text></View><View style={styles.stateCopy}><Text style={styles.stateTitle}>Daily loss halt clear</Text><Text style={styles.stateDetail}>New paper entries are allowed under the 3% daily limit.</Text></View><StatusBadge label="CLEAR" tone="mint" /></View>
          <View style={styles.stateRow}><View style={[styles.stateIcon, { backgroundColor: `${C.mint}16` }]}><Text style={{ color: C.mint, fontWeight: "900" }}>✓</Text></View><View style={styles.stateCopy}><Text style={styles.stateTitle}>Manual killswitch</Text><Text style={styles.stateDetail}>Exits can run; no manual pause is active.</Text></View><StatusBadge label={snapshot.killswitch ? "ON" : "OFF"} tone={snapshot.killswitch ? "coral" : "mint"} /></View>
          <View style={styles.stateRow}><View style={[styles.stateIcon, { backgroundColor: `${C.blue}16` }]}><Text style={{ color: C.blue, fontWeight: "900" }}>i</Text></View><View style={styles.stateCopy}><Text style={styles.stateTitle}>One position only</Text><Text style={styles.stateDetail}>No pyramiding. Stop ratchets from the high since entry.</Text></View><StatusBadge label="RULE" tone="blue" /></View>
        </Card>

        <Card>
          <SectionTitle title="Risk policy" action="Baseline" />
          <View style={styles.policyRow}><Text style={styles.policyNumber}>01</Text><Text style={styles.policyText}>Risk 0.5% of equity at the stop; configurable up to 1%.</Text></View>
          <View style={styles.policyRow}><Text style={styles.policyNumber}>02</Text><Text style={styles.policyText}>Daily loss halt at 3% of that UTC day’s starting equity.</Text></View>
          <View style={styles.policyRow}><Text style={styles.policyNumber}>03</Text><Text style={styles.policyText}>Base costs model 3 bps commission and 2 bps slippage.</Text></View>
        </Card>

        <View style={styles.warning}><Text style={styles.warningTitle}>PAPER-ONLY SAFETY</Text><Text style={styles.warningText}>Hive does not read exchange API keys or place live orders. Risk alerts are for the paper ledger and read-only market context.</Text></View>
      </ScrollView>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  content: { paddingHorizontal: 18, paddingTop: 18, paddingBottom: 32, gap: 14 },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start" },
  title: { color: C.text, fontSize: 30, fontWeight: "900", letterSpacing: -1, marginTop: 6 },
  subtitle: { color: C.muted, fontSize: 12, marginTop: 4 },
  heroCard: { backgroundColor: C.panelRaised },
  heroTop: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-end", marginBottom: 14 },
  heroLabel: { color: C.muted, fontSize: 11, fontWeight: "800", letterSpacing: 1, textTransform: "uppercase" },
  heroValue: { color: C.amber, fontSize: 46, fontWeight: "900", letterSpacing: -2, marginTop: 5 },
  heroRight: { alignItems: "flex-end" },
  heroRatio: { color: C.amber, fontSize: 24, fontWeight: "900", marginTop: 4 },
  scale: { flexDirection: "row", justifyContent: "space-between", marginTop: 9 },
  twoUp: { flexDirection: "row", gap: 12 },
  halfCard: { flex: 1, minHeight: 126, justifyContent: "space-between" },
  safeCopy: { color: C.mint, fontSize: 10, fontWeight: "800", letterSpacing: 1, textTransform: "uppercase" },
  stateRow: { flexDirection: "row", alignItems: "center", paddingVertical: 12, borderBottomColor: C.line, borderBottomWidth: 1, gap: 10 },
  stateIcon: { width: 28, height: 28, borderRadius: 14, justifyContent: "center", alignItems: "center" },
  stateCopy: { flex: 1 },
  stateTitle: { color: C.text, fontSize: 13, fontWeight: "800" },
  stateDetail: { color: C.muted, fontSize: 11, lineHeight: 16, marginTop: 4 },
  policyRow: { flexDirection: "row", gap: 12, paddingVertical: 11, borderBottomColor: C.line, borderBottomWidth: 1 },
  policyNumber: { color: C.amber, fontSize: 11, fontWeight: "900", letterSpacing: 1 },
  policyText: { color: C.muted, fontSize: 12, flex: 1, lineHeight: 18 },
  warning: { borderColor: `${C.coral}44`, backgroundColor: `${C.coral}0D`, borderWidth: 1, borderRadius: 16, padding: 14 },
  warningTitle: { color: C.coral, fontSize: 10, fontWeight: "900", letterSpacing: 1.4 },
  warningText: { color: C.muted, fontSize: 12, lineHeight: 18, marginTop: 6 },
});
