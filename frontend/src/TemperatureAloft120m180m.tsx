import type { WeatherResponse } from "./api";
import { ItemDescription } from "./ItemDescription";

// 表示ロジックを純関数に切り出す。Temperature80m.tsx の formatTemperature80m と
// 同様。80mの気温は既に今の値として見られる一方、120m・180mはグラフでしか
// 見られないという声を受けて追加する（Issue #789）。temperature_120m /
// temperature_180m は実 API での応答が未確認の項目のため、null をそのまま扱う。
export function formatTemperatureAloft120m180m(data: WeatherResponse): string {
  const { value: value120, unit } = data.temperature_120m;
  const { value: value180 } = data.temperature_180m;
  const part120 =
    value120 === null ? "現在取得できません" : `${Math.round(value120 * 10) / 10}${unit}`;
  const part180 =
    value180 === null ? "現在取得できません" : `${Math.round(value180 * 10) / 10}${unit}`;
  return `上空(120m)の気温 ${part120} ・ 上空(180m)の気温 ${part180}`;
}

export function TemperatureAloft120m180m({ data }: { data: WeatherResponse }) {
  return (
    <>
      <p style={{ color: "var(--text-secondary)", fontSize: 16, margin: "0 0 8px" }}>
        {formatTemperatureAloft120m180m(data)}
      </p>
      <ItemDescription text="地上から120m・180m上空の気温。グラフでは気温の系列として既に見られる" />
    </>
  );
}
