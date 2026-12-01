import type { WeatherResponse } from "./api";

// %の数字だけだと意味がパッと分からないという声を受け、Visibility.tsx の
// visibilityDescription と同様に言葉の目安を添える（Issue #721）。
// 気象庁の雲量区分（0〜1/10を快晴、2〜8/10を晴れ、9〜10/10をくもりとする運用）を
// %換算して使う。
export function cloudCoverDescription(valuePercent: number): string {
  if (valuePercent <= 12.5) {
    return "快晴";
  }
  if (valuePercent <= 87.5) {
    return "晴れ";
  }
  return "くもり";
}

// 表示ロジックを純関数に切り出す。Humidity.tsx の formatHumidity と同様。
export function formatCloudCover(data: WeatherResponse): string {
  const { value, unit } = data.cloud_cover;
  const description = cloudCoverDescription(value);
  return `雲量 ${Math.round(value)}${unit}（${description}）`;
}

export function CloudCover({ data }: { data: WeatherResponse }) {
  return (
    <p style={{ color: "var(--text-secondary)", fontSize: 16, margin: "0 0 8px" }}>
      {formatCloudCover(data)}
    </p>
  );
}
