import type { WeatherResponse } from "./api";

// 今日の降水量だけでは多いか少ないか分かりにくいという声を受け、前日の実績と
// 比較できるようにする（Issue #716）。表示ロジックを純関数に切り出す。
// PrecipitationSum.tsx の formatPrecipitationSum と同様。
export function formatPrecipitationSumYesterday(data: WeatherResponse): string {
  const { value: yesterday, unit } = data.precipitation_sum_yesterday;
  const { value: today } = data.precipitation_sum;
  const roundedYesterday = Math.round(yesterday * 10) / 10;
  const roundedToday = Math.round(today * 10) / 10;
  return `前日の降水量 ${roundedYesterday}${unit}（本日は現在 ${roundedToday}${unit}）`;
}

export function PrecipitationSumYesterday({ data }: { data: WeatherResponse }) {
  return (
    <p style={{ color: "var(--text-secondary)", fontSize: 16, margin: "4px 0" }}>
      {formatPrecipitationSumYesterday(data)}
    </p>
  );
}
