import type { WeatherResponse } from "./api";

// 表示ロジックを純関数に切り出す。Humidity.tsx の formatHumidity と同様。
//
// 以前は風速・風向・本日の最大風速・瞬間風速・最大瞬間風速を1行に詰め込んでおり、
// パッと見て何の数字か分かりにくいという指摘があった（Issue #265）。
// 項目ごとに関数を分け、画面側もラベルつきで行を分けて表示する。

// 気象庁の「風の強さと吹き方」の目安（m/s基準）を参考にした言葉の目安。
// wind_speed_10m は km/h で来るため m/s に換算してから判定する。
export function windSpeedDescription(speedKmh: number): string {
  const speedMs = speedKmh / 3.6;
  if (speedMs >= 25) {
    return "猛烈な風";
  }
  if (speedMs >= 20) {
    return "非常に強い風";
  }
  if (speedMs >= 15) {
    return "強い風";
  }
  if (speedMs >= 10) {
    return "やや強い風";
  }
  return "穏やかな風";
}

// 主要項目が多くどれが大事か分かりにくいという声を受け、既にある風の強さの
// 目安（windSpeedDescription）が「穏やかな風」を超えるときだけ目立たせる
// （Issue #541）。新しい閾値は作らず、既存の分類をそのまま使う。
export function isWindSpeedNotable(data: WeatherResponse): boolean {
  return windSpeedDescription(data.wind_speed.value) !== "穏やかな風";
}

// km/h の方がピンとこない、m/s も見たいという声を受けて併記する（Issue #336）。
const KMH_TO_MS = 1 / 3.6;

// 方角の日本語表記（北北東など）は画面によっては長く、窮屈になるという声が
// あった（Issue #419）。ここは短い略号（NNE など）に置き換える。
// Math.round(value * 10) / 10 は丸めた結果がちょうど整数になったとき
// （例: 12.0）末尾の `.0` が落ちて `12` と表示され、同じ項目でも観測値に
// よって桁数が揃って見えない、という指摘があった。toFixed(1) で常に
// 小数第1位まで表示する。
export function formatWindSpeed(data: WeatherResponse): string {
  const { value, unit } = data.wind_speed;
  const rounded = value.toFixed(1);
  const roundedMs = (value * KMH_TO_MS).toFixed(1);
  return `風速 ${rounded}${unit}（${roundedMs}m/s）`;
}

// 風速の数字に対して方角の表示が小さく見づらいという声を受け、formatWindSpeed
// から分離する（Issue #670）。Wind コンポーネント側でこちらだけ大きめの
// フォントサイズで表示する。
export function formatWindDirectionLabel(data: WeatherResponse): string {
  const { abbreviation } = data.wind_direction;
  return `${abbreviation}・${windSpeedDescription(data.wind_speed.value)}`;
}

// 方位の略号だけだとどちらから吹いているかパッとイメージしにくいという
// 声を受け、矢印アイコンも添える（Issue #734）。wind_direction.value は
// 気象の慣例どおり「風が吹いてくる方向」の度数（0=北）。矢印は上向き（北）を
// 基準に、風が吹いていく方向（吹いてくる方向の180°反対側）を指すように
// 回転させる。
export function windDirectionArrowRotation(fromDegrees: number): number {
  return (fromDegrees + 180) % 360;
}

export function formatWindSpeedMax(data: WeatherResponse): string {
  const { value, unit } = data.wind_speed_max;
  return `本日の最大風速 ${value.toFixed(1)}${unit}`;
}

export function formatWindGusts(data: WeatherResponse): string {
  const { value, unit } = data.wind_gusts;
  const roundedMs = (value * KMH_TO_MS).toFixed(1);
  return `瞬間風速 ${value.toFixed(1)}${unit}（${roundedMs}m/s）`;
}

export function formatWindGustsMax(data: WeatherResponse): string {
  const { value, unit } = data.wind_gusts_max;
  return `最大瞬間風速 ${value.toFixed(1)}${unit}`;
}

export function formatWindDirectionDominant(data: WeatherResponse): string {
  const { compass } = data.wind_direction_dominant;
  return `本日の主風向 ${compass}`;
}

export function Wind({ data }: { data: WeatherResponse }) {
  const notable = isWindSpeedNotable(data);
  const rotation = windDirectionArrowRotation(data.wind_direction.value);
  return (
    <div style={{ margin: "0 0 8px" }}>
      <p
        style={{
          color: notable ? "#e8590c" : "var(--text-secondary)",
          fontSize: 16,
          fontWeight: notable ? 700 : 400,
          margin: "0 0 2px",
        }}
      >
        {formatWindSpeed(data)}
        {"　"}
        <span style={{ fontSize: 18 }}>
          <span
            aria-hidden="true"
            style={{ display: "inline-block", transform: `rotate(${rotation}deg)` }}
          >
            ↑
          </span>
          {"　"}（{formatWindDirectionLabel(data)}）
        </span>
      </p>
      <p style={{ color: "var(--text-tertiary)", fontSize: 13, margin: "0 0 2px" }}>
        {formatWindSpeedMax(data)}
      </p>
      <p style={{ color: "var(--text-tertiary)", fontSize: 13, margin: "0 0 2px" }}>
        {formatWindGusts(data)}
      </p>
      <p style={{ color: "var(--text-tertiary)", fontSize: 13, margin: "0 0 2px" }}>
        {formatWindGustsMax(data)}
      </p>
      <p style={{ color: "var(--text-tertiary)", fontSize: 13, margin: 0 }}>
        {formatWindDirectionDominant(data)}
      </p>
    </div>
  );
}
