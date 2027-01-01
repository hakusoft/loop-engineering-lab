import type { WeatherResponse } from "./api";
import { ItemDescription } from "./ItemDescription";

// 表示ロジックを純関数に切り出す。ObservedAt.tsx の formatObservedAt と同様。
// /weather の timezone（Issue #772）はデータには既にあったが画面にはまだ
// 出ていないという声を受けて追加する（Issue #790）。
export function formatUtcOffset(utcOffsetSeconds: number): string {
  const sign = utcOffsetSeconds < 0 ? "-" : "+";
  const totalMinutes = Math.abs(utcOffsetSeconds) / 60;
  const hours = Math.floor(totalMinutes / 60);
  const minutes = Math.round(totalMinutes % 60);
  const minutesPart = minutes === 0 ? "" : `:${String(minutes).padStart(2, "0")}`;
  return `UTC${sign}${hours}${minutesPart}`;
}

export function formatTimezoneInfo(data: WeatherResponse): string {
  const { name, utc_offset_seconds } = data.timezone;
  return `${name}（${formatUtcOffset(utc_offset_seconds)}）`;
}

export function TimezoneInfo({ data }: { data: WeatherResponse }) {
  return (
    <>
      <p style={{ color: "var(--text-secondary)", fontSize: 14, margin: "4px 0" }}>
        {formatTimezoneInfo(data)}
      </p>
      <ItemDescription text="地点のタイムゾーンと、UTC（協定世界時）との差" />
    </>
  );
}
