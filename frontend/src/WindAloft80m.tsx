import type { WeatherResponse } from "./api";

// 表示ロジックを純関数に切り出す。Temperature80m.tsx の formatTemperature80m と
// 同様。/weather では既に上空(80m)の風速・風向きが今の値として見られる
// （Issue #768）一方、画面にはまだ出ていないという声を受けて追加する
// （Issue #782）。wind_speed_80m / wind_direction_80m は実 API での応答が
// 未確認の項目のため、null をそのまま扱う。
export function formatWindAloft80m(data: WeatherResponse): string {
  const { value: speed, unit } = data.wind_speed_80m;
  const { abbreviation } = data.wind_direction_80m;
  if (speed === null || abbreviation === null) {
    return "上空(80m)の風 現在取得できません";
  }
  return `上空(80m)の風 ${speed.toFixed(1)}${unit}（${abbreviation}）`;
}

export function WindAloft80m({ data }: { data: WeatherResponse }) {
  return (
    <p style={{ color: "var(--text-secondary)", fontSize: 14, margin: "4px 0" }}>
      {formatWindAloft80m(data)}
    </p>
  );
}
