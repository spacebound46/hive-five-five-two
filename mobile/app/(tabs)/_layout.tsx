import { Tabs } from "expo-router";
import { Platform } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { HapticTab } from "@/components/haptic-tab";
import { useColors } from "@/hooks/use-colors";

export default function TabLayout() {
  const colors = useColors("dark");
  const insets = useSafeAreaInsets();
  const bottomPadding = Platform.OS === "web" ? 12 : Math.max(insets.bottom, 8);
  const tabBarHeight = 56 + bottomPadding;

  return (
    <Tabs
      screenOptions={{
        tabBarActiveTintColor: colors.tint,
        tabBarInactiveTintColor: "#68788F",
        headerShown: false,
        tabBarButton: HapticTab,
        tabBarStyle: {
          paddingTop: 8,
          paddingBottom: bottomPadding,
          height: tabBarHeight,
          backgroundColor: "#0B1220",
          borderTopColor: "#22324A",
          borderTopWidth: 1,
        },
        tabBarLabelStyle: { fontSize: 10, fontWeight: "800", letterSpacing: 0.5 },
      }}
    >
      <Tabs.Screen name="index" options={{ title: "Desk", tabBarLabel: "Desk" }} />
      <Tabs.Screen name="signals" options={{ title: "Signals", tabBarLabel: "Signals" }} />
      <Tabs.Screen name="risk" options={{ title: "Risk", tabBarLabel: "Risk" }} />
      <Tabs.Screen name="ledger" options={{ title: "Ledger", tabBarLabel: "Ledger" }} />
    </Tabs>
  );
}
