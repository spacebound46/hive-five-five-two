import { ReactNode } from "react";
import { StyleSheet, Text, View } from "react-native";

export const C = {
  bg: "#0B1220",
  panel: "#111B2D",
  panelRaised: "#16243A",
  line: "#22324A",
  text: "#F3F7F8",
  muted: "#8D9AAF",
  mint: "#46E0B3",
  amber: "#F0B35B",
  coral: "#FF7D73",
  blue: "#76A9FF",
};

export function Card({ children, style }: { children: ReactNode; style?: object }) {
  return <View style={[styles.card, style]}>{children}</View>;
}

export function Eyebrow({ children }: { children: ReactNode }) {
  return <Text style={styles.eyebrow}>{children}</Text>;
}

export function SectionTitle({ title, action }: { title: string; action?: string }) {
  return (
    <View style={styles.sectionHeader}>
      <Text style={styles.sectionTitle}>{title}</Text>
      {action ? <Text style={styles.sectionAction}>{action}</Text> : null}
    </View>
  );
}

export function StatusBadge({ label, tone = "mint" }: { label: string; tone?: "mint" | "amber" | "coral" | "blue" }) {
  const color = tone === "mint" ? C.mint : tone === "amber" ? C.amber : tone === "coral" ? C.coral : C.blue;
  return (
    <View style={[styles.badge, { borderColor: `${color}55`, backgroundColor: `${color}12` }]}>
      <View style={[styles.dot, { backgroundColor: color }]} />
      <Text style={[styles.badgeText, { color }]}>{label}</Text>
    </View>
  );
}

export function Meter({ value, color = C.mint }: { value: number; color?: string }) {
  return (
    <View style={styles.meterTrack}>
      <View style={[styles.meterFill, { width: `${Math.min(100, Math.max(0, value))}%`, backgroundColor: color }]} />
    </View>
  );
}

export function Sparkline({ points, color = C.mint, height = 42 }: { points: number[]; color?: string; height?: number }) {
  const min = Math.min(...points);
  const max = Math.max(...points);
  const range = max - min || 1;
  return (
    <View style={[styles.sparkline, { height }]}>
      {points.map((point, index) => (
        <View key={`${point}-${index}`} style={styles.sparkColumn}>
          <View style={[styles.sparkBar, { height: 8 + ((point - min) / range) * (height - 10), backgroundColor: color }]} />
        </View>
      ))}
    </View>
  );
}

export function Metric({ label, value, detail, tone = "default" }: { label: string; value: string; detail?: string; tone?: "default" | "mint" | "amber" | "coral" }) {
  const valueColor = tone === "mint" ? C.mint : tone === "amber" ? C.amber : tone === "coral" ? C.coral : C.text;
  return (
    <View>
      <Text style={styles.metricLabel}>{label}</Text>
      <Text style={[styles.metricValue, { color: valueColor }]}>{value}</Text>
      {detail ? <Text style={styles.metricDetail}>{detail}</Text> : null}
    </View>
  );
}

export function RuleRow({ label, value, detail, tone = "mint" }: { label: string; value: string; detail: string; tone?: "mint" | "amber" | "coral" | "blue" }) {
  return (
    <View style={styles.ruleRow}>
      <View style={[styles.ruleRail, { backgroundColor: tone === "mint" ? C.mint : tone === "amber" ? C.amber : tone === "coral" ? C.coral : C.blue }]} />
      <View style={styles.ruleCopy}>
        <Text style={styles.ruleLabel}>{label}</Text>
        <Text style={styles.ruleDetail}>{detail}</Text>
      </View>
      <Text style={[styles.ruleValue, { color: tone === "mint" ? C.mint : tone === "amber" ? C.amber : tone === "coral" ? C.coral : C.blue }]}>{value}</Text>
    </View>
  );
}

export const styles = StyleSheet.create({
  card: { backgroundColor: C.panel, borderColor: C.line, borderWidth: 1, borderRadius: 18, padding: 16 },
  eyebrow: { color: C.muted, fontSize: 10, fontWeight: "700", letterSpacing: 1.6, textTransform: "uppercase" },
  sectionHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 12 },
  sectionTitle: { color: C.text, fontSize: 16, fontWeight: "800", letterSpacing: -0.2 },
  sectionAction: { color: C.mint, fontSize: 11, fontWeight: "700", letterSpacing: 0.8, textTransform: "uppercase" },
  badge: { alignSelf: "flex-start", flexDirection: "row", alignItems: "center", gap: 6, borderWidth: 1, borderRadius: 999, paddingHorizontal: 9, paddingVertical: 6 },
  dot: { width: 6, height: 6, borderRadius: 3 },
  badgeText: { fontSize: 10, fontWeight: "800", letterSpacing: 0.8, textTransform: "uppercase" },
  meterTrack: { backgroundColor: C.line, height: 8, borderRadius: 5, overflow: "hidden" },
  meterFill: { height: "100%", borderRadius: 5 },
  sparkline: { flexDirection: "row", alignItems: "flex-end", gap: 3 },
  sparkColumn: { flex: 1, justifyContent: "flex-end" },
  sparkBar: { minHeight: 4, borderRadius: 2, opacity: 0.9 },
  metricLabel: { color: C.muted, fontSize: 10, fontWeight: "700", letterSpacing: 1.1, textTransform: "uppercase", marginBottom: 5 },
  metricValue: { fontSize: 20, fontWeight: "800", letterSpacing: -0.6 },
  metricDetail: { color: C.muted, fontSize: 11, marginTop: 4 },
  ruleRow: { flexDirection: "row", alignItems: "center", paddingVertical: 12, borderBottomColor: C.line, borderBottomWidth: 1 },
  ruleRail: { width: 3, height: 34, borderRadius: 2, marginRight: 11 },
  ruleCopy: { flex: 1 },
  ruleLabel: { color: C.text, fontSize: 13, fontWeight: "800" },
  ruleDetail: { color: C.muted, fontSize: 11, marginTop: 4 },
  ruleValue: { fontSize: 11, fontWeight: "900", letterSpacing: 0.7 },
});
