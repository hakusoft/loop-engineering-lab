import type { WeatherResponse } from "./api";
import { ItemDescription } from "./ItemDescription";
import { formatTemperatureValue } from "./formatTemperatureValue";

// 日付（YYYY-MM-DD）を「M/D」の表記にする。
function formatMonthDay(date: string): string {
  const [, month, day] = date.split("-");
  return `${Number(month)}/${Number(day)}`;
}

// 最高・最低の差が大きい日が分かるようにしたいという声を受けて追加（Issue #726）。
export function formatTemperatureDiff(data: WeatherResponse): string {
  const { value: max, unit } = data.temperature_max;
  const { value: min } = data.temperature_min;
  return `差 ${formatTemperatureValue(max - min)}${unit}`;
}

export function TemperatureRange({ data }: { data: WeatherResponse }) {
  const { value: max, unit, date } = data.temperature_max;
  const { value: min } = data.temperature_min;

  return (
    <>
      <p style={{ color: "var(--text-secondary)", fontSize: 16, margin: "4px 0" }}>
        最高 {formatTemperatureValue(max)}
        {unit} ・ 最低{" "}
        {/* 寒い日は最低気温の方に注目したいという声を受け、最低側だけ太字にして
            目立たせる(Issue #726)。 */}
        <span style={{ fontWeight: 700 }}>
          {formatTemperatureValue(min)}
          {unit}
        </span>
        （{formatMonthDay(date)}） ・ {formatTemperatureDiff(data)}
      </p>
      <ItemDescription text="本日の気温の最高・最低（差は最高−最低）" />
    </>
  );
}
