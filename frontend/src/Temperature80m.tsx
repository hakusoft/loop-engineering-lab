import type { WeatherResponse } from "./api";
import { ItemDescription } from "./ItemDescription";

// 表示ロジックを純関数に切り出す。TemperatureDiffGroundAloft.tsx の
// formatTemperatureAloft と同様。今の気温と並んで上空(80m)の気温も今の値として
// 見たいという声を受けて追加する（Issue #762）。temperature_80m は実 API での
// 応答が未確認の項目のため、null をそのまま扱う。
export function formatTemperature80m(data: WeatherResponse): string {
  const { value, unit } = data.temperature_80m;
  if (value === null) {
    return "上空(80m)の気温 現在取得できません";
  }
  return `上空(80m)の気温 ${Math.round(value * 10) / 10}${unit}`;
}

export function Temperature80m({ data }: { data: WeatherResponse }) {
  return (
    <>
      <p style={{ color: "var(--text-secondary)", fontSize: 16, margin: "0 0 8px" }}>
        {formatTemperature80m(data)}
      </p>
      <ItemDescription text="地上から80m上空の気温。グラフでは気温の系列として既に見られる" />
    </>
  );
}
