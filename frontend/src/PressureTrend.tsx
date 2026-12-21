import type { SeriesResponse } from "./api";
import { seriesTrend } from "./seriesTrend";

// 気温・湿度と同じく、今の気圧も1時間前と比べて上がったか下がったか分かると
// 助かるという声を受けて追加する（Issue #759）。TemperatureTrend.tsx /
// HumidityTrend.tsx と同じ考え方。
export function formatPressureTrend(
  data: SeriesResponse,
  now: Date = new Date(),
): string | null {
  const trend = seriesTrend(data, "気圧", now);
  if (!trend) return null;
  if (trend.direction === "same") {
    return "気圧は1時間前から変わっていません";
  }
  const arrow = trend.direction === "up" ? "上がって" : "下がって";
  return `気圧は1時間前から${trend.diff}hPa${arrow}います`;
}

export function PressureTrend({ data }: { data: SeriesResponse }) {
  const text = formatPressureTrend(data);
  if (text === null) return null;

  return (
    <p style={{ color: "var(--text-secondary)", fontSize: 14, margin: "4px 0" }}>{text}</p>
  );
}
