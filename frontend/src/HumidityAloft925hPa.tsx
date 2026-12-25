import type { WeatherResponse } from "./api";

// 850hPaの湿度(HumidityDiffGroundAloft.tsx)は「今の値」として見られる一方、
// 925hPaは時系列(TemperatureChart.tsx)でしか見られないという声を受けて
// 追加する（Issue #766）。
//
// value は null になり得る（api.ts のコメント参照）。実 API での応答が
// 未確認の項目のため、取れないときは NaN 表示にせず null をそのまま扱う
// （formatHumidityAloft と同じ方針）。
export function formatHumidityAloft925hPa(data: WeatherResponse): string {
  const { value, unit } = data.humidity_aloft_925hpa;
  if (value === null) {
    return "上空(925hPa)の湿度 現在取得できません";
  }
  return `上空(925hPa)の湿度 ${Math.round(value * 10) / 10}${unit}`;
}

export function HumidityAloft925hPa({ data }: { data: WeatherResponse }) {
  return (
    <p style={{ color: "var(--text-secondary)", fontSize: 14, margin: "4px 0" }}>
      {formatHumidityAloft925hPa(data)}
    </p>
  );
}
