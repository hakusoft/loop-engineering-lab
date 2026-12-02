import { useEffect, useState } from "react";
import type { WeatherResponse } from "./api";
import { ItemDescription } from "./ItemDescription";
import { formatTemperatureValue } from "./formatTemperatureValue";

// スマホで見るとまだ小さく感じるという声を受け、狭い画面では一番上の気温の
// 文字サイズをさらに大きくする（Issue #724）。TemperatureChart.tsx の
// isNarrowViewport と同じ判定（画面の向きに関わらずスマホ相当を検出するため、
// innerWidth と innerHeight の小さい方＝短辺で判定。Issue #538と同じ理由）だが、
// このコンポーネント専用に閉じて持つ（PC幅の見た目は変えない）。
const NARROW_VIEWPORT_MAX_DIMENSION = 480;

function isNarrowViewport(): boolean {
  if (typeof window === "undefined") return false;
  return Math.min(window.innerWidth, window.innerHeight) <= NARROW_VIEWPORT_MAX_DIMENSION;
}

function useIsNarrowViewport(): boolean {
  const [isNarrow, setIsNarrow] = useState(isNarrowViewport);

  useEffect(() => {
    const onChange = () => setIsNarrow(isNarrowViewport());
    window.addEventListener("resize", onChange);
    window.addEventListener("orientationchange", onChange);
    return () => {
      window.removeEventListener("resize", onChange);
      window.removeEventListener("orientationchange", onChange);
    };
  }, []);

  return isNarrow;
}

// 表示ロジックを純関数に切り出す。値の丸め・単位の組み立てだけなのでテスト基盤は不要だが、
// コンポーネントから分離しておくと後から検証しやすい。
// Math.round(value * 10) / 10 だと値がちょうど整数のとき小数点以下が落ちて
// 桁数がばらつく(Issue #528)。toFixed(1) で常に小数点以下1桁に揃える。
export function formatTemperature(data: WeatherResponse): string {
  const { value, unit } = data.temperature;
  return `${formatTemperatureValue(value)}${unit}`;
}

// 摂氏だけでなく華氏でも見たいという声を受けて併記する（Issue #427）。
// Wind.tsx の formatWindSpeed が km/h と m/s を併記しているのと同じ方針で、
// メインの表示（摂氏）は変えずに小さく添える。
export function formatTemperatureFahrenheit(data: WeatherResponse): string {
  const { value } = data.temperature;
  const fahrenheit = (value * 9) / 5 + 32;
  return `${formatTemperatureValue(fahrenheit)}°F`;
}

export function CurrentTemperature({ data }: { data: WeatherResponse }) {
  // スマホで下までスクロールすると今の気温を見失うという声を受け、画面上部に
  // 固定表示されるようにする（Issue #337）。下にスクロールしてきた他の項目と
  // 重なっても読めるよう背景色を敷くが、`data.is_day` から直接決めると手動
  // ダークモード（Issue #294 の forceDark）と食い違う組み合わせで判読不能に
  // なるため、App.tsx が実効テーマから設定する `--surface-background` を
  // 参照する（レビュー指摘）。
  const isNarrow = useIsNarrowViewport();
  return (
    <>
      <p
        style={{
          position: "sticky",
          top: 0,
          zIndex: 1,
          background: "var(--surface-background)",
          fontSize: isNarrow ? 168 : 136,
          fontWeight: 700,
          margin: "8px 0",
          lineHeight: 1,
        }}
      >
        {/* 気温グラフの数字と見比べているときに、どちらが「今の値」か一瞬
            分からなくなるという声を受け、数字本体にラベルを添える（Issue #603）。 */}
        <span
          style={{
            display: "block",
            fontSize: 14,
            fontWeight: 400,
            color: "var(--text-secondary)",
            lineHeight: 1.4,
          }}
        >
          現在
        </span>
        {formatTemperature(data)}
        <span style={{ fontSize: 28, fontWeight: 400, color: "var(--text-secondary)", marginLeft: 8 }}>
          {formatTemperatureFahrenheit(data)}
        </span>
      </p>
      <ItemDescription text="現在の気温（右上の小さい数字は華氏換算）" />
    </>
  );
}
