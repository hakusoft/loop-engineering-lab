import { lazy, type ComponentType } from "react";
import type { WeatherResponse } from "./api";
import { ApparentTemperature } from "./ApparentTemperature";
import { CloudCover } from "./CloudCover";
import { Condition } from "./Condition";
import { CurrentTemperature } from "./CurrentTemperature";
import { Humidity } from "./Humidity";
import { ObservedAt } from "./ObservedAt";
import { Precipitation } from "./Precipitation";
import { PrecipitationProbability } from "./PrecipitationProbability";
import { Pressure } from "./Pressure";
import { SunTimes } from "./SunTimes";
import { TemperatureRange } from "./TemperatureRange";
import { UmbrellaAdvice } from "./UmbrellaAdvice";
import { Wind } from "./Wind";

// 表示項目の一覧。App.tsx はこれを読んで描くだけで、項目そのものは持たない。
//
// 以前は App.tsx が「画面の構造」と「表示する項目の一覧」の両方を持っていたため、
// 項目を足す変更も構造を変える変更も同じブロックを編集することになり、
// 項目追加の PR 同士が競合していた。分けたことで、項目の追加はこのファイルへの
// 1 行の挿入だけで済む。
//
// 並び順はこの配列の順。カテゴリの並びは CATEGORY_ORDER で決める。

export type DisplayCategory = "気温" | "風" | "降水・湿度" | "環境" | "日照・時刻";

// カテゴリ内での表示優先度。項目が増えて何が大事か分かりにくいという声を受け、
// primary はカテゴリを開いたときに常に表示し、more は「もっと見る」で展開する
// （Issue #274）。省略時は primary 扱い。
export type DisplayTier = "primary" | "more";

export type DisplayItem = {
  category: DisplayCategory;
  component: ComponentType<{ data: WeatherResponse }>;
  tier?: DisplayTier;
  // 「もっと見る」の中で項目を探しやすくするための見出し。tier: "more" の項目にのみ
  // 意味を持つ。隣接する項目同士で同じ文字列なら1つの見出しの下にまとまる
  // （Issue #732）。
  group?: string;
};

// tier: "more" の項目は、カテゴリを開いた直後は画面に出ないにもかかわらず、
// primary と同じ初回バンドルに含めると開いた瞬間の読み込みを重くする一因になる
// （Issue #513。#308 で TemperatureChart だけ別チャンクにした後、項目数が
// 数十件規模で増え、同じ問題が再発した）。実体は moreDisplayItems.ts に
// まとめ、ここでは同じ import("./moreDisplayItems") から React.lazy で
// 読み込む。呼び出しごとに別チャンクへ分割されるのではなく、同じ動的
// import 先はバンドラが1つのチャンクにまとめるため、「もっと見る」を
// 開いたときの追加リクエストは1回で済む。
type MoreItemName = keyof typeof import("./moreDisplayItems");

function lazyMoreItem(name: MoreItemName): ComponentType<{ data: WeatherResponse }> {
  return lazy(() =>
    import("./moreDisplayItems").then((mod) => ({
      default: mod[name] as ComponentType<{ data: WeatherResponse }>,
    })),
  );
}

// 画面に出るカテゴリの並び。
export const CATEGORY_ORDER: DisplayCategory[] = [
  "気温",
  "風",
  "降水・湿度",
  "環境",
  "日照・時刻",
];

export const DISPLAY_ITEMS: DisplayItem[] = [
  { category: "気温", component: Condition, tier: "primary" },
  { category: "気温", component: CurrentTemperature, tier: "primary" },
  // 気づいたら「もっと見る」の中に隠れていて気温と同じくらい最初から見える位置が
  // 良いという声を受け、primary に変える（Issue #700）。
  { category: "気温", component: ApparentTemperature, tier: "primary" },
  { category: "気温", component: lazyMoreItem("HeatStrokeRisk"), tier: "more", group: "注意・リスク" },
  { category: "気温", component: lazyMoreItem("FrostRisk"), tier: "more", group: "注意・リスク" },
  { category: "気温", component: lazyMoreItem("ApparentTemperatureRange"), tier: "more", group: "体感温度" },
  { category: "気温", component: lazyMoreItem("ApparentTemperatureMean"), tier: "more", group: "体感温度" },
  // 今日の分だけじゃなく明日の天気も見たいという声を受けて追加する（Issue #639）。
  { category: "気温", component: lazyMoreItem("TomorrowForecast"), tier: "more", group: "予報" },
  { category: "気温", component: TemperatureRange, tier: "primary" },
  { category: "気温", component: lazyMoreItem("TemperatureMean"), tier: "more", group: "気温の統計" },
  { category: "気温", component: lazyMoreItem("DewPoint"), tier: "more", group: "結露・湿り" },
  { category: "気温", component: lazyMoreItem("WetBulbTemperature"), tier: "more", group: "結露・湿り" },
  { category: "気温", component: lazyMoreItem("Temperature80m"), tier: "more", group: "高度別" },
  { category: "気温", component: lazyMoreItem("TemperatureAloft120m180m"), tier: "more", group: "高度別" },
  { category: "気温", component: lazyMoreItem("TemperatureDiffGroundAloft"), tier: "more", group: "高度別" },

  { category: "風", component: Wind, tier: "primary" },
  { category: "風", component: lazyMoreItem("WindAloft80m"), tier: "more", group: "高度別" },
  { category: "風", component: lazyMoreItem("WindAloft120m180m"), tier: "more", group: "高度別" },

  { category: "降水・湿度", component: Humidity, tier: "primary" },
  { category: "降水・湿度", component: lazyMoreItem("HumiditySparkline"), tier: "more", group: "湿度の統計" },
  { category: "降水・湿度", component: lazyMoreItem("HumidityRange"), tier: "more", group: "湿度の統計" },
  { category: "降水・湿度", component: lazyMoreItem("HumidityMean"), tier: "more", group: "湿度の統計" },
  { category: "降水・湿度", component: lazyMoreItem("HumidityDiffGroundAloft"), tier: "more", group: "湿度の統計" },
  { category: "降水・湿度", component: lazyMoreItem("HumidityAloft925hPa"), tier: "more", group: "湿度の統計" },
  { category: "降水・湿度", component: Precipitation, tier: "primary" },
  { category: "降水・湿度", component: lazyMoreItem("PrecipitationType"), tier: "more", group: "降水の種類" },
  { category: "降水・湿度", component: lazyMoreItem("Showers"), tier: "more", group: "降水の種類" },
  { category: "降水・湿度", component: PrecipitationProbability, tier: "primary" },
  { category: "降水・湿度", component: UmbrellaAdvice, tier: "primary" },
  { category: "降水・湿度", component: lazyMoreItem("PrecipitationProbabilityMean"), tier: "more", group: "降水確率の詳細" },
  { category: "降水・湿度", component: lazyMoreItem("PrecipitationProbabilityMin"), tier: "more", group: "降水確率の詳細" },
  { category: "降水・湿度", component: lazyMoreItem("PrecipitationHours"), tier: "more", group: "降水確率の詳細" },
  // カテゴリを開いた直後に主要項目が多く並び、知りたい数値を探すのに時間が
  // かかるという声を受け、「降水・湿度」(primary 件数が他カテゴリより多い)
  // から本日の降水量合計を「もっと見る」に移す（Issue #712）。即時の判断
  // (傘が必要か等)は UmbrellaAdvice が既にカバーしている。
  { category: "降水・湿度", component: lazyMoreItem("PrecipitationSum"), tier: "more", group: "降水量の集計" },
  // 今日の降水量だけだと多いか少ないか分かりにくいという声を受け、前日の
  // 実績と比較できる項目を追加する（Issue #716）。PrecipitationSum の隣に置く。
  { category: "降水・湿度", component: lazyMoreItem("PrecipitationSumYesterday"), tier: "more", group: "降水量の集計" },
  { category: "降水・湿度", component: lazyMoreItem("PrecipitationSumByType"), tier: "more", group: "降水量の集計" },
  { category: "降水・湿度", component: lazyMoreItem("SnowDepth"), tier: "more", group: "降水量の集計" },
  { category: "降水・湿度", component: lazyMoreItem("LaundryDryness"), tier: "more", group: "生活の目安" },
  { category: "降水・湿度", component: lazyMoreItem("SoilTemperature"), tier: "more", group: "土壌の温度" },
  { category: "降水・湿度", component: lazyMoreItem("SoilTemperatureDeep"), tier: "more", group: "土壌の温度" },
  { category: "降水・湿度", component: lazyMoreItem("SoilTemperatureDeeper"), tier: "more", group: "土壌の温度" },
  { category: "降水・湿度", component: lazyMoreItem("SoilTemperatureDeepest"), tier: "more", group: "土壌の温度" },
  { category: "降水・湿度", component: lazyMoreItem("SoilMoisture"), tier: "more", group: "土壌の水分" },
  { category: "降水・湿度", component: lazyMoreItem("SoilMoistureDeep"), tier: "more", group: "土壌の水分" },
  { category: "降水・湿度", component: lazyMoreItem("SoilMoistureDeeper"), tier: "more", group: "土壌の水分" },
  { category: "降水・湿度", component: lazyMoreItem("SoilMoistureDeepest"), tier: "more", group: "土壌の水分" },
  { category: "降水・湿度", component: lazyMoreItem("SoilMoistureBedrock"), tier: "more", group: "土壌の水分" },
  { category: "降水・湿度", component: lazyMoreItem("Evapotranspiration"), tier: "more", group: "蒸発散・飽差" },
  { category: "降水・湿度", component: lazyMoreItem("VaporPressureDeficit"), tier: "more", group: "蒸発散・飽差" },
  { category: "降水・湿度", component: lazyMoreItem("GardenWatering"), tier: "more", group: "生活の目安" },
  { category: "降水・湿度", component: lazyMoreItem("ActionGuidance"), tier: "more", group: "生活の目安" },

  { category: "環境", component: Pressure, tier: "primary" },
  { category: "環境", component: lazyMoreItem("SeaLevelPressure"), tier: "more", group: "気圧" },
  { category: "環境", component: CloudCover, tier: "primary" },
  { category: "環境", component: lazyMoreItem("CloudCoverLayers"), tier: "more", group: "雲・視界" },
  { category: "環境", component: lazyMoreItem("StargazingOutlook"), tier: "more", group: "雲・視界" },
  { category: "環境", component: lazyMoreItem("Visibility"), tier: "more", group: "雲・視界" },
  { category: "環境", component: lazyMoreItem("FreezingLevel"), tier: "more", group: "高度の指標" },
  { category: "環境", component: lazyMoreItem("SolarRadiation"), tier: "more", group: "日射量" },
  { category: "環境", component: lazyMoreItem("SolarRadiationDirect"), tier: "more", group: "日射量" },
  { category: "環境", component: lazyMoreItem("SolarRadiationDiffuse"), tier: "more", group: "日射量" },
  { category: "環境", component: lazyMoreItem("SolarRadiationDirectNormal"), tier: "more", group: "日射量" },
  { category: "環境", component: lazyMoreItem("SolarRadiationSum"), tier: "more", group: "日射量" },
  { category: "環境", component: lazyMoreItem("UvIndex"), tier: "more", group: "紫外線" },
  { category: "環境", component: lazyMoreItem("Elevation"), tier: "more", group: "地点情報" },

  { category: "日照・時刻", component: SunTimes, tier: "primary" },
  { category: "日照・時刻", component: lazyMoreItem("SunTimesRelative"), tier: "more", group: "日の出・日の入り" },
  { category: "日照・時刻", component: lazyMoreItem("DaylightDuration"), tier: "more", group: "日照時間" },
  { category: "日照・時刻", component: lazyMoreItem("SunshineDuration"), tier: "more", group: "日照時間" },
  { category: "日照・時刻", component: lazyMoreItem("TimezoneInfo"), tier: "more", group: "タイムゾーン" },
  { category: "日照・時刻", component: ObservedAt, tier: "primary" },
];
