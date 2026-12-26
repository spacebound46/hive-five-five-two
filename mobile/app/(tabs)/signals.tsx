import { ScrollView, StyleSheet, Text, View } from "react-native";

import { ScreenContainer } from "@/components/screen-container";
import { C, Card, Eyebrow, Meter, SectionTitle, Sparkline, StatusBadge, RuleRow, styles as ui } from "@/components/hive-ui";
import { demoSnapshot } from "@/lib/hive-data";

export default function SignalsScreen() {
  const snapshot = demoSnapshot;
  return (
    <ScreenContainer containerClassName="bg-[#0B1220]" safeAreaClassName="bg-[#0B1220]">
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={styles.header}><View><Eyebrow>Decision map</Eyebrow><Text style={styles.title}>Signal stack</Text><Text style={styles.subtitle}>How the Hive reached this paper bias</Text></View><StatusBadge label="72% aligned" tone="mint" /></View>

        <Card>
          <View style={styles.consensusTop}><View><Text style={styles.consensusLabel}>Weighted agreement</Text><Text style={styles.consensusValue}>72%</Text></View><View style={styles.consensusSide}><Text style={ui.metricDetail}>Threshold</Text><Text style={styles.threshold}>60%</Text><Text style={styles.thresholdHint}>for entry</Text></View></View>
          <Meter value={72} />
          <View style={styles.scale}><Text style={ui.metricDetail}>0 · blocked</Text><Text style={ui.metricDetail}>60 · entry</Text><Text style={ui.metricDetail}>100 · aligned</Text></View>
        </Card>

        <Card>
          <SectionTitle title="Active voters" action="3 / 3" />
          {snapshot.indicators.slice(0, 3).map((indicator) => <RuleRow key={indicator.label} label={indicator.label} value={indicator.value} detail={indicator.detail} tone="mint" />)}
        </Card>

        <Card>
          <SectionTitle title="Indicator board" action="BTC/USD · 1H" />
          {snapshot.indicators.slice(3).map((indicator) => <RuleRow key={indicator.label} label={indicator.label} value={indicator.value} detail={indicator.detail} tone="amber" />)}
          <View style={styles.infoStrip}><Text style={styles.infoIcon}>i</Text><Text style={styles.infoText}>New indicators stay at weight 0 until validation, test, or walk-forward evidence supports a proposal.</Text></View>
        </Card>

        <Card>
          <SectionTitle title="Price / equity" action="20 bars" />
          <Text style={styles.chartCaption}>Market price</Text><Sparkline points={snapshot.priceSeries} color={C.blue} height={52} />
          <View style={styles.chartDivider} />
          <Text style={styles.chartCaption}>Paper equity curve</Text><Sparkline points={snapshot.equitySeries} color={C.mint} height={52} />
          <View style={styles.legend}><View style={styles.legendItem}><View style={[styles.legendDot, { backgroundColor: C.blue }]} /><Text style={ui.metricDetail}>BTC/USD</Text></View><View style={styles.legendItem}><View style={[styles.legendDot, { backgroundColor: C.mint }]} /><Text style={ui.metricDetail}>paper equity</Text></View></View>
        </Card>

        <View style={styles.quote}><Text style={styles.quoteMark}>“</Text><Text style={styles.quoteText}>The desk is constructive, not aggressive. One position, hard risk gates, no pyramiding.</Text></View>
      </ScrollView>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  content: { paddingHorizontal: 18, paddingTop: 18, paddingBottom: 32, gap: 14 },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start" },
  title: { color: C.text, fontSize: 30, fontWeight: "900", letterSpacing: -1, marginTop: 6 },
  subtitle: { color: C.muted, fontSize: 12, marginTop: 4 },
  consensusTop: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-end", marginBottom: 16 },
  consensusLabel: { color: C.muted, fontSize: 11, fontWeight: "800", letterSpacing: 1, textTransform: "uppercase" },
  consensusValue: { color: C.mint, fontSize: 48, fontWeight: "900", letterSpacing: -2, marginTop: 5 },
  consensusSide: { alignItems: "flex-end" },
  threshold: { color: C.amber, fontSize: 22, fontWeight: "900", marginTop: 4 },
  thresholdHint: { color: C.muted, fontSize: 10, marginTop: 2 },
  scale: { flexDirection: "row", justifyContent: "space-between", marginTop: 9 },
  infoStrip: { flexDirection: "row", alignItems: "flex-start", gap: 9, backgroundColor: `${C.amber}0D`, borderColor: `${C.amber}33`, borderWidth: 1, borderRadius: 12, padding: 11, marginTop: 14 },
  infoIcon: { width: 16, height: 16, borderRadius: 8, backgroundColor: `${C.amber}22`, color: C.amber, textAlign: "center", fontWeight: "900", fontSize: 11 },
  infoText: { color: C.muted, flex: 1, fontSize: 11, lineHeight: 16 },
  chartCaption: { color: C.muted, fontSize: 10, fontWeight: "800", letterSpacing: 1, textTransform: "uppercase", marginBottom: 8 },
  chartDivider: { height: 1, backgroundColor: C.line, marginVertical: 16 },
  legend: { flexDirection: "row", gap: 16, marginTop: 13 },
  legendItem: { flexDirection: "row", alignItems: "center", gap: 6 },
  legendDot: { width: 7, height: 7, borderRadius: 4 },
  quote: { borderLeftColor: C.mint, borderLeftWidth: 2, paddingLeft: 14, paddingVertical: 3 },
  quoteMark: { color: C.mint, fontSize: 24, lineHeight: 20 },
  quoteText: { color: C.muted, fontSize: 13, lineHeight: 20, marginTop: 3 },
});
