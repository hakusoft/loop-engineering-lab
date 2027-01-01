import type { WeatherResponse } from "./api";

// 表示ロジックを純関数に切り出す。WindAloft80m.tsx の formatWindAloft80m と
// 同様。80mの風は既に今の値として見られる一方、120m・180mはグラフでしか
// 見られないという声を受けて追加する（Issue #789）。wind_speed_120m /
// wind_direction_120m / wind_speed_180m / wind_direction_180m は実 API での
// 応答が未確認の項目のため、null をそのまま扱う。
export function formatWindAloft120m180m(data: WeatherResponse): string {
  const { value: speed120, unit } = data.wind_speed_120m;
  const { abbreviation: abbreviation120 } = data.wind_direction_120m;
  const { value: speed180 } = data.wind_speed_180m;
  const { abbreviation: abbreviation180 } = data.wind_direction_180m;
  const part120 =
    speed120 === null || abbreviation120 === null
      ? "現在取得できません"
      : `${speed120.toFixed(1)}${unit}（${abbreviation120}）`;
  const part180 =
    speed180 === null || abbreviation180 === null
      ? "現在取得できません"
      : `${speed180.toFixed(1)}${unit}（${abbreviation180}）`;
  return `上空(120m)の風 ${part120} ・ 上空(180m)の風 ${part180}`;
}

export function WindAloft120m180m({ data }: { data: WeatherResponse }) {
  return (
    <p style={{ color: "var(--text-secondary)", fontSize: 14, margin: "4px 0" }}>
      {formatWindAloft120m180m(data)}
    </p>
  );
}
