import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { SeriesResponse } from "./api";
import { compassAbbreviation } from "./compassAbbreviation";

// series の中から気温・湿度・雨量・降雪量・降水確率・紫外線指数を取り出し、
// Recharts が食える {time, temperature, humidity, rain, snow, precipitationProbability, uvIndex}[] にする。
// 時刻は共通の timestamps を、値は該当系列の values を突き合わせる。
function toChartData(data: SeriesResponse) {
  const temperature = data.series.find((s) => s.label === "気温");
  const temperature80m = data.series.find((s) => s.label === "上空の気温(80m)");
  const temperature120m = data.series.find((s) => s.label === "上空の気温(120m)");
  const temperature180m = data.series.find((s) => s.label === "上空の気温(180m)");
  const temperature1000hPa = data.series.find((s) => s.label === "1000hPaの気温");
  const temperature925hPa = data.series.find((s) => s.label === "925hPaの気温");
  const temperature850hPa = data.series.find((s) => s.label === "850hPaの気温");
  const temperature700hPa = data.series.find((s) => s.label === "700hPaの気温");
  const temperature600hPa = data.series.find((s) => s.label === "600hPaの気温");
  const temperature500hPa = data.series.find((s) => s.label === "500hPaの気温");
  const temperature400hPa = data.series.find((s) => s.label === "400hPaの気温");
  const temperature300hPa = data.series.find((s) => s.label === "300hPaの気温");
  const temperature200hPa = data.series.find((s) => s.label === "200hPaの気温");
  const freezingLevel = data.series.find((s) => s.label === "凍結高度");
  const geopotentialHeight700hPa = data.series.find((s) => s.label === "700hPaの高度");
  const geopotentialHeight600hPa = data.series.find((s) => s.label === "600hPaの高度");
  const geopotentialHeight500hPa = data.series.find((s) => s.label === "500hPaの高度");
  const geopotentialHeight400hPa = data.series.find((s) => s.label === "400hPaの高度");
  const geopotentialHeight300hPa = data.series.find((s) => s.label === "300hPaの高度");
  const geopotentialHeight200hPa = data.series.find((s) => s.label === "200hPaの高度");
  const soilTemperature0cm = data.series.find((s) => s.label === "土の温度(地表)");
  const soilTemperature6cm = data.series.find((s) => s.label === "土の温度(6cm)");
  const soilTemperature18cm = data.series.find((s) => s.label === "土の温度(18cm)");
  const soilTemperature54cm = data.series.find((s) => s.label === "土の温度(54cm)");
  const soilMoisture = data.series.find((s) => s.label === "土の水分量(表層)");
  const apparentTemperature = data.series.find((s) => s.label === "体感温度");
  const dewPoint = data.series.find((s) => s.label === "露点温度");
  const wetBulbTemperature = data.series.find((s) => s.label === "湿球温度");
  const vaporPressureDeficit = data.series.find((s) => s.label === "飽差(VPD)");
  const humidity = data.series.find((s) => s.label === "湿度");
  const humidity700hPa = data.series.find((s) => s.label === "700hPaの湿度");
  const humidity600hPa = data.series.find((s) => s.label === "600hPaの湿度");
  const humidity500hPa = data.series.find((s) => s.label === "500hPaの湿度");
  const humidity400hPa = data.series.find((s) => s.label === "400hPaの湿度");
  const humidity300hPa = data.series.find((s) => s.label === "300hPaの湿度");
  const humidity850hPa = data.series.find((s) => s.label === "850hPaの湿度");
  const humidity925hPa = data.series.find((s) => s.label === "925hPaの湿度");
  const precipitableWater = data.series.find((s) => s.label === "可降水量");
  const rain = data.series.find((s) => s.label === "雨量");
  const showers = data.series.find((s) => s.label === "にわか雨量");
  const snow = data.series.find((s) => s.label === "降雪量");
  // 雨(mm)と雪(cm)で単位が違うとどちらが多いか比べにくいという声（Issue #411, #585）
  // を受け、グラフ上の表示だけ雪をmmに換算して揃える（PrecipitationType.tsx の
  // formatPrecipitationType と同様、API の値・単位自体は変えない）。
  const snowUnit = snow?.unit === "cm" ? "mm" : snow?.unit;
  const snowToMm = (value: number | null) =>
    value === null ? null : snow?.unit === "cm" ? value * 10 : value;
  // Y軸のdomain計算にも使う。snow.max は変換前(cm)の値なので、プロット値と単位を揃える。
  const snowMaxMm = snowToMm(snow?.max ?? null);
  const snowDepth = data.series.find((s) => s.label === "積雪の深さ");
  const precipitationProbability = data.series.find((s) => s.label === "降水確率");
  const evapotranspiration = data.series.find((s) => s.label === "蒸発散量");
  const pressure = data.series.find((s) => s.label === "気圧");
  const seaLevelPressure = data.series.find((s) => s.label === "海面気圧");
  const cloudCover = data.series.find((s) => s.label === "雲量");
  const cloudCoverLow = data.series.find((s) => s.label === "雲量(低層)");
  const cloudCoverMid = data.series.find((s) => s.label === "雲量(中層)");
  const cloudCoverHigh = data.series.find((s) => s.label === "雲量(高層)");
  const convectiveInhibition = data.series.find((s) => s.label === "対流抑制(CIN)");
  const liftedIndex = data.series.find((s) => s.label === "Lifted Index");
  const boundaryLayerHeight = data.series.find((s) => s.label === "境界層の高さ");
  const windSpeed = data.series.find((s) => s.label === "風速");
  const windDirection = data.series.find((s) => s.label === "風向き");
  const windGusts = data.series.find((s) => s.label === "瞬間風速");
  const windSpeed700hPa = data.series.find((s) => s.label === "700hPaの風速");
  const windDirection700hPa = data.series.find((s) => s.label === "700hPaの風向き");
  const windSpeed600hPa = data.series.find((s) => s.label === "600hPaの風速");
  const windDirection600hPa = data.series.find((s) => s.label === "600hPaの風向き");
  const windSpeed500hPa = data.series.find((s) => s.label === "500hPaの風速");
  const windDirection500hPa = data.series.find((s) => s.label === "500hPaの風向き");
  const windSpeed400hPa = data.series.find((s) => s.label === "400hPaの風速");
  const windDirection400hPa = data.series.find((s) => s.label === "400hPaの風向き");
  const windSpeed300hPa = data.series.find((s) => s.label === "300hPaの風速");
  const windDirection300hPa = data.series.find((s) => s.label === "300hPaの風向き");
  const windSpeed200hPa = data.series.find((s) => s.label === "200hPaの風速");
  const windDirection200hPa = data.series.find((s) => s.label === "200hPaの風向き");
  const upperWindSpeed = data.series.find((s) => s.label === "上空の風速");
  const upperWindDirection = data.series.find((s) => s.label === "上空の風向き");
  const upperWindSpeed80m = data.series.find((s) => s.label === "上空の風速(80m)");
  const upperWindDirection80m = data.series.find((s) => s.label === "上空の風向き(80m)");
  const upperWindSpeed120m = data.series.find((s) => s.label === "上空の風速(120m)");
  const upperWindDirection120m = data.series.find((s) => s.label === "上空の風向き(120m)");
  const upperWindSpeed180m = data.series.find((s) => s.label === "上空の風速(180m)");
  const upperWindDirection180m = data.series.find((s) => s.label === "上空の風向き(180m)");
  const windSpeed925hPa = data.series.find((s) => s.label === "925hPaの風速");
  const windDirection925hPa = data.series.find((s) => s.label === "925hPaの風向き");
  const uvIndex = data.series.find((s) => s.label === "紫外線指数");
  const shortwaveRadiation = data.series.find((s) => s.label === "日射量");
  const globalTiltedIrradiance = data.series.find((s) => s.label === "傾斜面日射量(発電目安)");
  const sunshineDuration = data.series.find((s) => s.label === "日照時間");
  const visibility = data.series.find((s) => s.label === "視程");
  if (!temperature) {
    return {
      rows: [],
      temperatureUnit: "°C",
      temperature80m: undefined,
      temperature120m: undefined,
      temperature180m: undefined,
      temperature1000hPa: undefined,
      temperature925hPa: undefined,
      temperature850hPa: undefined,
      temperature700hPa: undefined,
      temperature600hPa: undefined,
      temperature500hPa: undefined,
      temperature400hPa: undefined,
      temperature300hPa: undefined,
      temperature200hPa: undefined,
      freezingLevel: undefined,
      geopotentialHeight700hPa: undefined,
      geopotentialHeight600hPa: undefined,
      geopotentialHeight500hPa: undefined,
      geopotentialHeight400hPa: undefined,
      geopotentialHeight300hPa: undefined,
      geopotentialHeight200hPa: undefined,
      soilTemperature0cm: undefined,
      soilTemperature6cm: undefined,
      soilTemperature18cm: undefined,
      soilTemperature54cm: undefined,
      soilMoisture: undefined,
      apparentTemperature: undefined,
      dewPoint: undefined,
      wetBulbTemperature: undefined,
      vaporPressureDeficit: undefined,
      humidity: undefined,
      humidity700hPa: undefined,
      humidity600hPa: undefined,
      humidity500hPa: undefined,
      humidity400hPa: undefined,
      humidity300hPa: undefined,
      humidity850hPa: undefined,
      humidity925hPa: undefined,
      precipitableWater: undefined,
      rain: undefined,
      showers: undefined,
      snow: undefined,
      snowDepth: undefined,
      precipitationProbability: undefined,
      evapotranspiration: undefined,
      pressure: undefined,
      seaLevelPressure: undefined,
      cloudCover: undefined,
      cloudCoverLow: undefined,
      cloudCoverMid: undefined,
      cloudCoverHigh: undefined,
      convectiveInhibition: undefined,
      liftedIndex: undefined,
      boundaryLayerHeight: undefined,
      windSpeed: undefined,
      windDirection: undefined,
      windGusts: undefined,
      windSpeed700hPa: undefined,
      windDirection700hPa: undefined,
      windSpeed600hPa: undefined,
      windDirection600hPa: undefined,
      windSpeed500hPa: undefined,
      windDirection500hPa: undefined,
      windSpeed400hPa: undefined,
      windDirection400hPa: undefined,
      windSpeed300hPa: undefined,
      windDirection300hPa: undefined,
      windSpeed200hPa: undefined,
      windDirection200hPa: undefined,
      upperWindSpeed: undefined,
      upperWindDirection: undefined,
      upperWindSpeed80m: undefined,
      upperWindDirection80m: undefined,
      upperWindSpeed120m: undefined,
      upperWindDirection120m: undefined,
      upperWindSpeed180m: undefined,
      upperWindDirection180m: undefined,
      windSpeed925hPa: undefined,
      windDirection925hPa: undefined,
      uvIndex: undefined,
      shortwaveRadiation: undefined,
      globalTiltedIrradiance: undefined,
      sunshineDuration: undefined,
      visibility: undefined,
    };
  }

  const rows = data.timestamps.map((t, i) => ({
    // "2026-07-21T00:00" -> "21日 00:00" 程度の短い表示に。
    time: t.slice(8, 10) + "日 " + t.slice(11, 16),
    temperature: temperature.values[i],
    temperature80m: temperature80m?.values[i] ?? null,
    temperature120m: temperature120m?.values[i] ?? null,
    temperature180m: temperature180m?.values[i] ?? null,
    temperature1000hPa: temperature1000hPa?.values[i] ?? null,
    temperature925hPa: temperature925hPa?.values[i] ?? null,
    temperature850hPa: temperature850hPa?.values[i] ?? null,
    temperature700hPa: temperature700hPa?.values[i] ?? null,
    temperature600hPa: temperature600hPa?.values[i] ?? null,
    temperature500hPa: temperature500hPa?.values[i] ?? null,
    temperature400hPa: temperature400hPa?.values[i] ?? null,
    temperature300hPa: temperature300hPa?.values[i] ?? null,
    temperature200hPa: temperature200hPa?.values[i] ?? null,
    freezingLevel: freezingLevel?.values[i] ?? null,
    geopotentialHeight700hPa: geopotentialHeight700hPa?.values[i] ?? null,
    geopotentialHeight600hPa: geopotentialHeight600hPa?.values[i] ?? null,
    geopotentialHeight500hPa: geopotentialHeight500hPa?.values[i] ?? null,
    geopotentialHeight400hPa: geopotentialHeight400hPa?.values[i] ?? null,
    geopotentialHeight300hPa: geopotentialHeight300hPa?.values[i] ?? null,
    geopotentialHeight200hPa: geopotentialHeight200hPa?.values[i] ?? null,
    soilTemperature0cm: soilTemperature0cm?.values[i] ?? null,
    soilTemperature6cm: soilTemperature6cm?.values[i] ?? null,
    soilTemperature18cm: soilTemperature18cm?.values[i] ?? null,
    soilTemperature54cm: soilTemperature54cm?.values[i] ?? null,
    soilMoisture: soilMoisture?.values[i] ?? null,
    apparentTemperature: apparentTemperature?.values[i] ?? null,
    dewPoint: dewPoint?.values[i] ?? null,
    wetBulbTemperature: wetBulbTemperature?.values[i] ?? null,
    vaporPressureDeficit: vaporPressureDeficit?.values[i] ?? null,
    humidity: humidity?.values[i] ?? null,
    humidity700hPa: humidity700hPa?.values[i] ?? null,
    humidity600hPa: humidity600hPa?.values[i] ?? null,
    humidity500hPa: humidity500hPa?.values[i] ?? null,
    humidity400hPa: humidity400hPa?.values[i] ?? null,
    humidity300hPa: humidity300hPa?.values[i] ?? null,
    humidity850hPa: humidity850hPa?.values[i] ?? null,
    humidity925hPa: humidity925hPa?.values[i] ?? null,
    precipitableWater: precipitableWater?.values[i] ?? null,
    rain: rain?.values[i] ?? null,
    showers: showers?.values[i] ?? null,
    snow: snowToMm(snow?.values[i] ?? null),
    snowDepth: snowDepth?.values[i] ?? null,
    precipitationProbability: precipitationProbability?.values[i] ?? null,
    evapotranspiration: evapotranspiration?.values[i] ?? null,
    pressure: pressure?.values[i] ?? null,
    seaLevelPressure: seaLevelPressure?.values[i] ?? null,
    cloudCover: cloudCover?.values[i] ?? null,
    cloudCoverLow: cloudCoverLow?.values[i] ?? null,
    cloudCoverMid: cloudCoverMid?.values[i] ?? null,
    cloudCoverHigh: cloudCoverHigh?.values[i] ?? null,
    convectiveInhibition: convectiveInhibition?.values[i] ?? null,
    liftedIndex: liftedIndex?.values[i] ?? null,
    boundaryLayerHeight: boundaryLayerHeight?.values[i] ?? null,
    windSpeed: windSpeed?.values[i] ?? null,
    windDirection: windDirection?.values[i] ?? null,
    windGusts: windGusts?.values[i] ?? null,
    windSpeed700hPa: windSpeed700hPa?.values[i] ?? null,
    windDirection700hPa: windDirection700hPa?.values[i] ?? null,
    windSpeed600hPa: windSpeed600hPa?.values[i] ?? null,
    windDirection600hPa: windDirection600hPa?.values[i] ?? null,
    windSpeed500hPa: windSpeed500hPa?.values[i] ?? null,
    windDirection500hPa: windDirection500hPa?.values[i] ?? null,
    windSpeed400hPa: windSpeed400hPa?.values[i] ?? null,
    windDirection400hPa: windDirection400hPa?.values[i] ?? null,
    windSpeed300hPa: windSpeed300hPa?.values[i] ?? null,
    windDirection300hPa: windDirection300hPa?.values[i] ?? null,
    windSpeed200hPa: windSpeed200hPa?.values[i] ?? null,
    windDirection200hPa: windDirection200hPa?.values[i] ?? null,
    upperWindSpeed: upperWindSpeed?.values[i] ?? null,
    upperWindDirection: upperWindDirection?.values[i] ?? null,
    upperWindSpeed80m: upperWindSpeed80m?.values[i] ?? null,
    upperWindDirection80m: upperWindDirection80m?.values[i] ?? null,
    upperWindSpeed120m: upperWindSpeed120m?.values[i] ?? null,
    upperWindDirection120m: upperWindDirection120m?.values[i] ?? null,
    upperWindSpeed180m: upperWindSpeed180m?.values[i] ?? null,
    upperWindDirection180m: upperWindDirection180m?.values[i] ?? null,
    windSpeed925hPa: windSpeed925hPa?.values[i] ?? null,
    windDirection925hPa: windDirection925hPa?.values[i] ?? null,
    uvIndex: uvIndex?.values[i] ?? null,
    shortwaveRadiation: shortwaveRadiation?.values[i] ?? null,
    globalTiltedIrradiance: globalTiltedIrradiance?.values[i] ?? null,
    // 日照時間はグラフでは秒のままだと分かりにくいという声を受け、分単位に
    // 変換して表示する（Issue #623）。データ自体（/weather/series のAPI
    // レスポンス）は秒のままで変えない。
    sunshineDuration:
      sunshineDuration?.values[i] != null
        ? Math.round((sunshineDuration.values[i]! / 60) * 10) / 10
        : null,
    visibility: visibility?.values[i] ?? null,
  }));
  return {
    rows,
    temperatureUnit: temperature.unit,
    temperature80m,
    temperature120m,
    temperature180m,
    temperature1000hPa,
    temperature925hPa,
    temperature850hPa,
    temperature700hPa,
    temperature600hPa,
    temperature500hPa,
    temperature400hPa,
    temperature300hPa,
    temperature200hPa,
    freezingLevel,
    geopotentialHeight700hPa,
    geopotentialHeight600hPa,
    geopotentialHeight500hPa,
    geopotentialHeight400hPa,
    geopotentialHeight300hPa,
    geopotentialHeight200hPa,
    soilTemperature0cm,
    soilTemperature6cm,
    soilTemperature18cm,
    soilTemperature54cm,
    soilMoisture,
    apparentTemperature,
    dewPoint,
    wetBulbTemperature,
    vaporPressureDeficit,
    humidity,
    humidity700hPa,
    humidity600hPa,
    humidity500hPa,
    humidity400hPa,
    humidity300hPa,
    humidity850hPa,
    humidity925hPa,
    precipitableWater,
    rain,
    showers,
    snow,
    snowUnit,
    snowMaxMm,
    snowDepth,
    precipitationProbability,
    evapotranspiration,
    pressure,
    seaLevelPressure,
    cloudCover,
    cloudCoverLow,
    cloudCoverMid,
    cloudCoverHigh,
    convectiveInhibition,
    liftedIndex,
    boundaryLayerHeight,
    windSpeed,
    windDirection,
    windGusts,
    windSpeed700hPa,
    windDirection700hPa,
    windSpeed600hPa,
    windDirection600hPa,
    windSpeed500hPa,
    windDirection500hPa,
    windSpeed400hPa,
    windDirection400hPa,
    windSpeed300hPa,
    windDirection300hPa,
    windSpeed200hPa,
    windDirection200hPa,
    upperWindSpeed,
    upperWindDirection,
    upperWindSpeed80m,
    upperWindDirection80m,
    upperWindSpeed120m,
    upperWindDirection120m,
    upperWindSpeed180m,
    upperWindDirection180m,
    windSpeed925hPa,
    windDirection925hPa,
    uvIndex,
    shortwaveRadiation,
    globalTiltedIrradiance,
    sunshineDuration,
    visibility,
  };
}

// timestamps（rows と同じ並び）の中から now に最も近い時刻の行ラベルを返す。
// x 軸が rows[].time の文字列（カテゴリ）なので、ReferenceLine の x にはこのラベルを渡す。
export function nearestTimeLabel(
  timestamps: string[],
  rows: { time: string }[],
  now: Date,
): string | undefined {
  if (timestamps.length === 0 || timestamps.length !== rows.length) {
    return undefined;
  }
  let bestIndex = 0;
  let bestDiff = Infinity;
  timestamps.forEach((t, i) => {
    const diff = Math.abs(new Date(t).getTime() - now.getTime());
    if (diff < bestDiff) {
      bestDiff = diff;
      bestIndex = i;
    }
  });
  return rows[bestIndex].time;
}

// timestamps（rows と同じ並び）の中で日付（年月日）が前の要素から変わるインデックスの
// 行ラベルを、変わった先の日付ラベル（例: "8/12"）とセットで返す。
// 48時間分のグラフだと日付の境目がどこか分かりにくいという声があったため、
// ReferenceLine で区切り線を引けるようにする。
export function dateBoundaryLabels(
  timestamps: string[],
  rows: { time: string }[],
): { time: string; date: string }[] {
  if (timestamps.length === 0 || timestamps.length !== rows.length) {
    return [];
  }
  const boundaries: { time: string; date: string }[] = [];
  const lastDate = timestamps[timestamps.length - 1].slice(0, 10);
  for (let i = 1; i < timestamps.length; i++) {
    const previousDate = timestamps[i - 1].slice(0, 10);
    const currentDate = timestamps[i].slice(0, 10);
    if (currentDate !== previousDate) {
      if (currentDate === lastDate) {
        boundaries.push({ time: rows[i].time, date: "ここから今日" });
        continue;
      }
      const month = Number(currentDate.slice(5, 7));
      const day = Number(currentDate.slice(8, 10));
      boundaries.push({ time: rows[i].time, date: `${month}/${day}` });
    }
  }
  return boundaries;
}

// dateBoundaryLabels の結果のうち最後の境目（＝今日が始まる境目）から末尾までを
// 「今日」の範囲として返す。境目が無い（表示されている時間帯が全て同じ日）ときは
// 区別する意味が無いため null を返す。
//
// グラフに今日と過去の境目の縦線（ReferenceLine）はあるが、パッと見で分かりにくい
// という声を受け、背景色でも区別できるようにする（Issue #643）。
export function todayRange(
  dateBoundaries: { time: string; date: string }[],
  rows: { time: string }[],
): { x1: string; x2: string } | null {
  if (dateBoundaries.length === 0 || rows.length === 0) {
    return null;
  }
  const last = dateBoundaries[dateBoundaries.length - 1];
  return { x1: last.time, x2: rows[rows.length - 1].time };
}

// thunderstorm_hours（雷を伴う天気になる時刻の一覧、timestamps の部分集合）を、
// グラフに ReferenceArea で塗れる連続した範囲（x1〜x2）にまとめる。ThunderstormOutlook
// は文章だけで、グラフを見ながら雷の時間帯を把握したいという声があった（Issue #379）。
// バラバラの時刻ごとに描くと帯というより点線に見えてしまうため、連続区間ごとにまとめる。
export function thunderstormRanges(
  timestamps: string[],
  thunderstormHours: string[],
  rows: { time: string }[],
): { x1: string; x2: string }[] {
  if (timestamps.length === 0 || timestamps.length !== rows.length || thunderstormHours.length === 0) {
    return [];
  }
  const hourSet = new Set(thunderstormHours);
  const ranges: { x1: string; x2: string }[] = [];
  let start: number | null = null;
  for (let i = 0; i < timestamps.length; i++) {
    if (hourSet.has(timestamps[i])) {
      if (start === null) {
        start = i;
      }
    } else if (start !== null) {
      ranges.push({ x1: rows[start].time, x2: rows[i - 1].time });
      start = null;
    }
  }
  if (start !== null) {
    ranges.push({ x1: rows[start].time, x2: rows[timestamps.length - 1].time });
  }
  return ranges;
}

// 時刻(0〜23)を「朝・昼・夕方・夜」に割り当てる。境界は app/weather.py の
// _time_of_day() と揃える。
function timeOfDayPeriod(hour: number): "朝" | "昼" | "夕方" | "夜" {
  if (hour >= 5 && hour < 11) return "朝";
  if (hour >= 11 && hour < 16) return "昼";
  if (hour >= 16 && hour < 19) return "夕方";
  return "夜";
}

// timestamps（rows と同じ並び）を朝・昼・夕方の連続区間にまとめ、thunderstormRanges
// と同じ要領でグラフに ReferenceArea で塗れる範囲（x1〜x2）を返す。夜間は既存の
// nightRanges（API の is_day を使った既存の背景）と役割が重なるため対象外にする。
//
// 気温グラフの背景が常に無地で、どの時間帯を見ているか掴みにくいという声を
// 受けて追加する（Issue #682）。日の出・日の入りの実際の時刻ではなく、
// 固定の時間帯区分（_time_of_day と同じ）で十分という方針。
export function timeOfDayRanges(
  timestamps: string[],
  rows: { time: string }[],
): { x1: string; x2: string; period: "朝" | "昼" | "夕方" }[] {
  if (timestamps.length === 0 || timestamps.length !== rows.length) {
    return [];
  }
  const ranges: { x1: string; x2: string; period: "朝" | "昼" | "夕方" }[] = [];
  let start: number | null = null;
  let currentPeriod: "朝" | "昼" | "夕方" | "夜" | null = null;
  for (let i = 0; i < timestamps.length; i++) {
    const period = timeOfDayPeriod(Number(timestamps[i].slice(11, 13)));
    if (period !== currentPeriod) {
      if (start !== null && currentPeriod !== null && currentPeriod !== "夜") {
        ranges.push({ x1: rows[start].time, x2: rows[i - 1].time, period: currentPeriod });
      }
      start = i;
      currentPeriod = period;
    }
  }
  if (start !== null && currentPeriod !== null && currentPeriod !== "夜") {
    ranges.push({ x1: rows[start].time, x2: rows[timestamps.length - 1].time, period: currentPeriod });
  }
  return ranges;
}

// night_hours（夜間(is_day=0)の時刻一覧、timestamps の部分集合）を、thunderstormRanges
// と同じ考え方でグラフに ReferenceArea で塗れる連続した範囲（x1〜x2）にまとめる。
// 雨の時間帯（雷雨帯）と合わせて夜の時間帯も背景の色で分かるようにしたいという
// 声があった（Issue #509）。thunderstorm_hours と違い、今日一日に絞らずグラフに
// 表示されている全時間帯（過去日＋当日）が対象。
export function nightRanges(
  timestamps: string[],
  nightHours: string[],
  rows: { time: string }[],
): { x1: string; x2: string }[] {
  if (timestamps.length === 0 || timestamps.length !== rows.length || nightHours.length === 0) {
    return [];
  }
  const hourSet = new Set(nightHours);
  const ranges: { x1: string; x2: string }[] = [];
  let start: number | null = null;
  for (let i = 0; i < timestamps.length; i++) {
    if (hourSet.has(timestamps[i])) {
      if (start === null) {
        start = i;
      }
    } else if (start !== null) {
      ranges.push({ x1: rows[start].time, x2: rows[i - 1].time });
      start = null;
    }
  }
  if (start !== null) {
    ranges.push({ x1: rows[start].time, x2: rows[timestamps.length - 1].time });
  }
  return ranges;
}

// 降水確率（precipitationProbability の values、timestamps と同じ並び）が
// しきい値以上の時間帯を、thunderstormRanges と同じ要領で連続区間にまとめる。
// 雷の時間帯と同じ気温グラフで見たいという声を受ける（Issue #469）。雷雨帯と
// 見分けが付くよう、色は chartColors().precipitation を別に使う。
const PRECIPITATION_PROBABILITY_THRESHOLD = 50;

export function precipitationRanges(
  timestamps: string[],
  precipitationProbabilityValues: (number | null)[] | undefined,
  rows: { time: string }[],
): { x1: string; x2: string }[] {
  if (
    !precipitationProbabilityValues ||
    timestamps.length === 0 ||
    timestamps.length !== rows.length ||
    timestamps.length !== precipitationProbabilityValues.length
  ) {
    return [];
  }
  const ranges: { x1: string; x2: string }[] = [];
  let start: number | null = null;
  for (let i = 0; i < timestamps.length; i++) {
    const value = precipitationProbabilityValues[i];
    if (value !== null && value >= PRECIPITATION_PROBABILITY_THRESHOLD) {
      if (start === null) {
        start = i;
      }
    } else if (start !== null) {
      ranges.push({ x1: rows[start].time, x2: rows[i - 1].time });
      start = null;
    }
  }
  if (start !== null) {
    ranges.push({ x1: rows[start].time, x2: rows[timestamps.length - 1].time });
  }
  return ranges;
}

// 紫外線指数（uvIndex の values、timestamps と同じ並び）がしきい値以上の時間帯を、
// precipitationRanges と同じ要領で連続区間にまとめる。紫外線指数の最大値・ピーク
// 時刻（uvIndexPeak）は既にあるが、グラフで紫外線が強い時間帯も色で分かるように
// したいという声を受ける（Issue #578）。しきい値は国際的な紫外線指数の区分
// （Moderate 以上）の目安である 6 とする。
const UV_STRONG_THRESHOLD = 6;

export function uvStrongRanges(
  timestamps: string[],
  uvIndexValues: (number | null)[] | undefined,
  rows: { time: string }[],
): { x1: string; x2: string }[] {
  if (
    !uvIndexValues ||
    timestamps.length === 0 ||
    timestamps.length !== rows.length ||
    timestamps.length !== uvIndexValues.length
  ) {
    return [];
  }
  const ranges: { x1: string; x2: string }[] = [];
  let start: number | null = null;
  for (let i = 0; i < timestamps.length; i++) {
    const value = uvIndexValues[i];
    if (value !== null && value >= UV_STRONG_THRESHOLD) {
      if (start === null) {
        start = i;
      }
    } else if (start !== null) {
      ranges.push({ x1: rows[start].time, x2: rows[i - 1].time });
      start = null;
    }
  }
  if (start !== null) {
    ranges.push({ x1: rows[start].time, x2: rows[timestamps.length - 1].time });
  }
  return ranges;
}

// 夜間表示（App.tsx の NIGHT_THEME）では背景が濃紺になるため、目盛り・グリッド線・
// 現在時刻線のデフォルト色（グレー系）はコントラストが低く読みにくい。
// 昼夜で色を切り替える。
//
// 気温・体感温度（グラフ本体の常に出ている基本線）も、昼間向けの色（暖色2色が
// 近く、暗い背景ではさらに見分けにくい）のままだと読みにくいという声があった
// （Issue #359）。夜間はコントラストが高く、かつ2色の見分けがつきやすい色にする。
//
// 夜間は離れた色になった一方、昼間配色は気温(#e2492c)・体感温度(#f4a300)が
// どちらも暖色で依然近いという声があった（Issue #587）。体感温度を色相の
// 離れた青系に変える。
function chartColors(isDay: boolean | undefined) {
  if (isDay === false) {
    return {
      grid: "#3a3a5a",
      tick: "#cfcfe6",
      referenceLine: "#8888bb",
      referenceLabel: "#aaaadd",
      temperature: "#f87059",
      apparentTemperature: "#f9dc6c",
      thunderstorm: "#ff8a65",
      night: "#000020",
      precipitation: "#4dabf7",
      uvStrong: "#ffd43b",
      today: "#20c997",
      // 朝・昼・夕方の背景の色味（Issue #682）。夜間配色では他の背景帯が
      // すでに濃い色のため、さらに控えめな色にする。
      timeOfDay: { 朝: "#ffd43b", 昼: "#4dabf7", 夕方: "#ff922b" },
    };
  }
  return {
    grid: "#eee",
    tick: "#666",
    referenceLine: "#888",
    referenceLabel: "#888",
    temperature: "#f53c19",
    apparentTemperature: "#0a7fe8",
    thunderstorm: "#e2492c",
    night: "#1a2744",
    precipitation: "#1971c2",
    uvStrong: "#f08c00",
    today: "#12b886",
    // 朝・昼・夕方の背景の色味（Issue #682）。
    timeOfDay: { 朝: "#ffd43b", 昼: "#74c0fc", 夕方: "#ff922b" },
  };
}

// now と同じローカル日付（年月日）の部分だけを "YYYY-MM-DD" で返す。
// timestamps は Asia/Tokyo のローカル時刻文字列なので、ブラウザのローカル日付と比較する。
function localDateKey(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

// series の紫外線指数のうち、now と同じ日の中で最大の値とその時刻を返す。
// 該当する系列がない、または今日の値が一つもない場合は null。
export function uvIndexPeak(
  data: SeriesResponse,
  now: Date,
): { time: string; value: number } | null {
  const uvIndex = data.series.find((s) => s.label === "紫外線指数");
  if (!uvIndex) {
    return null;
  }
  const today = localDateKey(now);
  let bestIndex = -1;
  let bestValue = -Infinity;
  data.timestamps.forEach((t, i) => {
    if (localDateKey(new Date(t)) !== today) {
      return;
    }
    const value = uvIndex.values[i];
    if (value !== null && value > bestValue) {
      bestValue = value;
      bestIndex = i;
    }
  });
  if (bestIndex === -1) {
    return null;
  }
  return { time: data.timestamps[bestIndex].slice(11, 16), value: bestValue };
}

export function formatUvIndexPeak(data: SeriesResponse, now: Date): string | null {
  const peak = uvIndexPeak(data, now);
  if (!peak) {
    return null;
  }
  return `紫外線指数のピークは${peak.time}ごろ（指数 ${Math.round(peak.value * 10) / 10}）`;
}

// 気温グラフの系列が増え、常に全部重ねて表示すると何の線か分かりにくいという
// 声があった（Issue #262）。気温・降水（雨量・降雪量）は主要な系列として常に
// 表示し、それ以外はチェックボックスで必要な時だけ追加できるようにする。
//
// さらに項目が増え、目当てのチェックボックスを探すのが大変になったという
// 声を受け、カテゴリでグループ分けする（Issue #401）。カテゴリ名は
// displayItems.ts の DISPLAY_ITEMS で使っているものに揃える。
const SECONDARY_SERIES = [
  { key: "temperature80m", label: "上空の気温(80m)", category: "気温" },
  { key: "temperature120m", label: "上空の気温(120m)", category: "気温" },
  { key: "temperature180m", label: "上空の気温(180m)", category: "気温" },
  { key: "temperature1000hPa", label: "1000hPaの気温", category: "気温" },
  { key: "temperature925hPa", label: "925hPaの気温", category: "気温" },
  { key: "temperature850hPa", label: "850hPaの気温", category: "気温" },
  { key: "temperature700hPa", label: "700hPaの気温", category: "気温" },
  { key: "temperature600hPa", label: "600hPaの気温", category: "気温" },
  { key: "temperature500hPa", label: "500hPaの気温", category: "気温" },
  { key: "temperature400hPa", label: "400hPaの気温", category: "気温" },
  { key: "temperature300hPa", label: "300hPaの気温", category: "気温" },
  { key: "temperature200hPa", label: "200hPaの気温", category: "気温" },
  { key: "apparentTemperature", label: "体感温度", category: "気温" },
  { key: "dewPoint", label: "露点温度", category: "気温" },
  { key: "wetBulbTemperature", label: "湿球温度", category: "気温" },
  { key: "vaporPressureDeficit", label: "飽差(VPD)", category: "気温" },
  { key: "soilTemperature0cm", label: "土の温度(地表)", category: "降水・湿度" },
  { key: "soilTemperature6cm", label: "土の温度(6cm)", category: "降水・湿度" },
  { key: "soilTemperature18cm", label: "土の温度(18cm)", category: "降水・湿度" },
  { key: "soilTemperature54cm", label: "土の温度(54cm)", category: "降水・湿度" },
  { key: "soilMoisture", label: "土の水分量(表層)", category: "降水・湿度" },
  { key: "humidity", label: "湿度", category: "降水・湿度" },
  { key: "humidity700hPa", label: "700hPaの湿度", category: "降水・湿度" },
  { key: "humidity600hPa", label: "600hPaの湿度", category: "降水・湿度" },
  { key: "humidity500hPa", label: "500hPaの湿度", category: "降水・湿度" },
  { key: "humidity400hPa", label: "400hPaの湿度", category: "降水・湿度" },
  { key: "humidity300hPa", label: "300hPaの湿度", category: "降水・湿度" },
  { key: "humidity850hPa", label: "850hPaの湿度", category: "降水・湿度" },
  { key: "humidity925hPa", label: "925hPaの湿度", category: "降水・湿度" },
  { key: "precipitableWater", label: "可降水量", category: "降水・湿度" },
  { key: "snowDepth", label: "積雪の深さ", category: "降水・湿度" },
  { key: "precipitationProbability", label: "降水確率", category: "降水・湿度" },
  { key: "evapotranspiration", label: "蒸発散量", category: "降水・湿度" },
  { key: "pressure", label: "気圧", category: "環境" },
  { key: "seaLevelPressure", label: "海面気圧", category: "環境" },
  { key: "cloudCover", label: "雲量", category: "環境" },
  { key: "cloudCoverLow", label: "雲量(低層)", category: "環境" },
  { key: "cloudCoverMid", label: "雲量(中層)", category: "環境" },
  { key: "cloudCoverHigh", label: "雲量(高層)", category: "環境" },
  { key: "convectiveInhibition", label: "対流抑制(CIN)", category: "環境" },
  { key: "liftedIndex", label: "Lifted Index", category: "環境" },
  { key: "boundaryLayerHeight", label: "境界層の高さ", category: "環境" },
  { key: "freezingLevel", label: "凍結高度", category: "環境" },
  { key: "geopotentialHeight700hPa", label: "700hPaの高度", category: "環境" },
  { key: "geopotentialHeight600hPa", label: "600hPaの高度", category: "環境" },
  { key: "geopotentialHeight500hPa", label: "500hPaの高度", category: "環境" },
  { key: "geopotentialHeight400hPa", label: "400hPaの高度", category: "環境" },
  { key: "geopotentialHeight300hPa", label: "300hPaの高度", category: "環境" },
  { key: "geopotentialHeight200hPa", label: "200hPaの高度", category: "環境" },
  { key: "uvIndex", label: "紫外線指数", category: "環境" },
  { key: "shortwaveRadiation", label: "日射量", category: "環境" },
  { key: "globalTiltedIrradiance", label: "傾斜面日射量(発電目安)", category: "環境" },
  { key: "sunshineDuration", label: "日照時間", category: "環境" },
  { key: "visibility", label: "視程", category: "環境" },
  { key: "windSpeed", label: "風速", category: "風" },
  { key: "windDirection", label: "風向き", category: "風" },
  { key: "windGusts", label: "瞬間風速", category: "風" },
  { key: "windSpeed700hPa", label: "700hPaの風速", category: "風" },
  { key: "windDirection700hPa", label: "700hPaの風向き", category: "風" },
  { key: "windSpeed600hPa", label: "600hPaの風速", category: "風" },
  { key: "windDirection600hPa", label: "600hPaの風向き", category: "風" },
  { key: "windSpeed500hPa", label: "500hPaの風速", category: "風" },
  { key: "windDirection500hPa", label: "500hPaの風向き", category: "風" },
  { key: "windSpeed400hPa", label: "400hPaの風速", category: "風" },
  { key: "windDirection400hPa", label: "400hPaの風向き", category: "風" },
  { key: "windSpeed300hPa", label: "300hPaの風速", category: "風" },
  { key: "windDirection300hPa", label: "300hPaの風向き", category: "風" },
  { key: "windSpeed200hPa", label: "200hPaの風速", category: "風" },
  { key: "windDirection200hPa", label: "200hPaの風向き", category: "風" },
  { key: "upperWindSpeed", label: "上空の風速", category: "風" },
  { key: "upperWindDirection", label: "上空の風向き", category: "風" },
  { key: "upperWindSpeed80m", label: "上空の風速(80m)", category: "風" },
  { key: "upperWindDirection80m", label: "上空の風向き(80m)", category: "風" },
  { key: "upperWindSpeed120m", label: "上空の風速(120m)", category: "風" },
  { key: "upperWindDirection120m", label: "上空の風向き(120m)", category: "風" },
  { key: "upperWindSpeed180m", label: "上空の風速(180m)", category: "風" },
  { key: "upperWindDirection180m", label: "上空の風向き(180m)", category: "風" },
  { key: "windSpeed925hPa", label: "925hPaの風速", category: "風" },
  { key: "windDirection925hPa", label: "925hPaの風向き", category: "風" },
] as const;

// チェックボックスをグループ表示する順番。displayItems.ts の CATEGORY_ORDER と
// 完全には揃えていない（気温グラフには「日照・時刻」の系列が無いため）。
const SECONDARY_SERIES_CATEGORY_ORDER = ["気温", "風", "降水・湿度", "環境"] as const;

// ツールチップで方位略号(N/NNE/...)を添える対象の風向き系列名（Issue #437）。
const WIND_DIRECTION_SERIES_NAMES = new Set([
  "風向き",
  "700hPaの風向き",
  "600hPaの風向き",
  "500hPaの風向き",
  "400hPaの風向き",
  "300hPaの風向き",
  "200hPaの風向き",
  "上空の風向き",
  "上空の風向き(80m)",
  "上空の風向き(120m)",
  "上空の風向き(180m)",
  "925hPaの風向き",
]);

type SecondarySeriesKey = (typeof SECONDARY_SERIES)[number]["key"];

const SECONDARY_SERIES_KEYS = new Set<string>(SECONDARY_SERIES.map(({ key }) => key));

// チェックボックスの色見本用。各項目の stroke 色（下の <Line> 群）と同じ値を
// ここにまとめておく。項目名だけだとグラフのどの色の線か分かりにくいという
// 声（Issue #436）を受けて追加した。
// apparentTemperature だけはダーク/ライトで色が変わる（colors.apparentTemperature）ため、
// ここでは占位の値を置き、描画側で colors から取った値に差し替える。
const SECONDARY_SERIES_COLOR: Record<SecondarySeriesKey, string> = {
  temperature80m: "#4263eb",
  temperature120m: "#5c940d",
  temperature180m: "#ae3ec9",
  temperature1000hPa: "#f08c00",
  temperature925hPa: "#1c7ed6",
  temperature850hPa: "#9c2b6e",
  temperature700hPa: "#fab005",
  temperature600hPa: "#9c36b5",
  temperature500hPa: "#e8590c",
  temperature400hPa: "#1864ab",
  temperature300hPa: "#087f5b",
  temperature200hPa: "#be4bdb",
  apparentTemperature: "",
  dewPoint: "#20c997",
  wetBulbTemperature: "#e8590c",
  vaporPressureDeficit: "#d6336c",
  soilTemperature0cm: "#8d6e63",
  // 土の温度(地表)と同じ茶系で近く見分けづらいという声（Issue #587）を受け、
  // 色相の離れた緑系に変える。
  soilTemperature6cm: "#2f9e44",
  soilTemperature18cm: "#c1440e",
  soilTemperature54cm: "#6f4518",
  soilMoisture: "#1864ab",
  humidity: "#2c7be2",
  humidity700hPa: "#339af0",
  humidity600hPa: "#4dabf7",
  humidity500hPa: "#228be6",
  humidity400hPa: "#1971c2",
  humidity300hPa: "#1864ab",
  humidity850hPa: "#1c7ed6",
  humidity925hPa: "#1098ad",
  precipitableWater: "#0c8599",
  snowDepth: "#364fc7",
  precipitationProbability: "#748ffc",
  evapotranspiration: "#099268",
  pressure: "#495057",
  seaLevelPressure: "#5f3dc4",
  cloudCover: "#868e96",
  cloudCoverLow: "#5c7cfa",
  cloudCoverMid: "#adb5bd",
  cloudCoverHigh: "#343a40",
  convectiveInhibition: "#862e9c",
  liftedIndex: "#f06595",
  boundaryLayerHeight: "#099268",
  freezingLevel: "#4263eb",
  geopotentialHeight700hPa: "#7c2d12",
  geopotentialHeight600hPa: "#9a3412",
  geopotentialHeight500hPa: "#c2410c",
  geopotentialHeight400hPa: "#ea580c",
  geopotentialHeight300hPa: "#fb923c",
  geopotentialHeight200hPa: "#fdba74",
  uvIndex: "#ffd43b",
  shortwaveRadiation: "#fd7e14",
  globalTiltedIrradiance: "#d9480f",
  sunshineDuration: "#f59f00",
  visibility: "#1098ad",
  windSpeed: "#e64980",
  windDirection: "#0ca678",
  windGusts: "#f76707",
  windSpeed700hPa: "#c92a2a",
  windDirection700hPa: "#5c7cfa",
  windSpeed600hPa: "#2f9e44",
  windDirection600hPa: "#1971c2",
  windSpeed500hPa: "#e8590c",
  windDirection500hPa: "#4c6ef5",
  windSpeed400hPa: "#1864ab",
  windDirection400hPa: "#f08c00",
  windSpeed300hPa: "#087f5b",
  windDirection300hPa: "#e8590c",
  windSpeed200hPa: "#5f3dc4",
  windDirection200hPa: "#2b8a3e",
  upperWindSpeed: "#7048e8",
  upperWindDirection: "#1864ab",
  upperWindSpeed80m: "#9c36b5",
  upperWindDirection80m: "#0c8599",
  upperWindSpeed120m: "#2b8a3e",
  upperWindDirection120m: "#495057",
  upperWindSpeed180m: "#e8590c",
  upperWindDirection180m: "#d6336c",
  windSpeed925hPa: "#f06595",
  windDirection925hPa: "#0b7285",
};

// availableSecondary（表示可能な項目）をカテゴリごとにまとめる。カテゴリ内の
// 順序は SECONDARY_SERIES の並びのまま、カテゴリの並びは
// SECONDARY_SERIES_CATEGORY_ORDER に従う。表示可能な項目が1つも無いカテゴリは
// 見出しごと出さない。
function groupSecondaryByCategory<T extends { category: string }>(
  items: readonly T[],
): { category: string; items: T[] }[] {
  return SECONDARY_SERIES_CATEGORY_ORDER.map((category) => ({
    category,
    items: items.filter((item) => item.category === category),
  })).filter((group) => group.items.length > 0);
}

// チェックボックスの一覧は SECONDARY_SERIES 全件を常に出す（Issue #448）。
// データの有無に関わらず並びが変わらないよう、コンポーネントの外で1回だけ計算する。
const ALL_SECONDARY_GROUPED = groupSecondaryByCategory(SECONDARY_SERIES);

// チェックボックスの選択状態を保存するキー。毎回同じ組み合わせを選び直すのが
// 面倒という声を受け、次回表示時にも引き継ぐ（Issue #310）。
const VISIBLE_SECONDARY_STORAGE_KEY = "loop-engineering-lab:temperature-chart-visible-secondary";

// localStorage が使えない環境（プライベートブラウジング等）でも落ちないようにする。
// 保存が無い、あるいは壊れている場合は降水確率のみ ON のデフォルトに戻す。
function readStoredVisibleSecondary(): Set<SecondarySeriesKey> | undefined {
  try {
    const stored = localStorage.getItem(VISIBLE_SECONDARY_STORAGE_KEY);
    if (stored === null) {
      return undefined;
    }
    const parsed: unknown = JSON.parse(stored);
    if (!Array.isArray(parsed)) {
      return undefined;
    }
    return new Set(parsed.filter((key): key is SecondarySeriesKey => SECONDARY_SERIES_KEYS.has(key)));
  } catch {
    return undefined;
  }
}

function writeStoredVisibleSecondary(keys: Set<SecondarySeriesKey>) {
  try {
    localStorage.setItem(VISIBLE_SECONDARY_STORAGE_KEY, JSON.stringify([...keys]));
  } catch {
    // 保存できなくても表示は続行する。
  }
}

// よく見る組み合わせを名前をつけて保存できるようにする（Issue #488）。
// VISIBLE_SECONDARY_STORAGE_KEY が「直前の選択」を1つだけ覚えるのに対し、
// こちらは複数の組み合わせを名前つきで保持する別のキー。
type ChartPreset = { name: string; keys: SecondarySeriesKey[] };

const CHART_PRESETS_STORAGE_KEY = "loop-engineering-lab:temperature-chart-presets";

// readStoredVisibleSecondary と同じく、localStorage が使えない・壊れている
// 場合は空の一覧に倒す。
function readStoredPresets(): ChartPreset[] {
  try {
    const stored = localStorage.getItem(CHART_PRESETS_STORAGE_KEY);
    if (stored === null) {
      return [];
    }
    const parsed: unknown = JSON.parse(stored);
    if (!Array.isArray(parsed)) {
      return [];
    }
    return parsed.filter(
      (preset): preset is ChartPreset =>
        typeof preset === "object" &&
        preset !== null &&
        typeof (preset as ChartPreset).name === "string" &&
        Array.isArray((preset as ChartPreset).keys),
    ).map((preset) => ({
      name: preset.name,
      keys: preset.keys.filter((key): key is SecondarySeriesKey => SECONDARY_SERIES_KEYS.has(key)),
    }));
  } catch {
    return [];
  }
}

function writeStoredPresets(presets: ChartPreset[]) {
  try {
    localStorage.setItem(CHART_PRESETS_STORAGE_KEY, JSON.stringify(presets));
  } catch {
    // 保存できなくても表示は続行する。
  }
}

const NARROW_VIEWPORT_MAX_DIMENSION = 480;

// スマホ幅では固定 12px の目盛りが相対的に読みにくいという声があったため、
// 狭い画面では目盛りを大きくする。
//
// innerWidth だけで判定すると、スマホを横向きにしたときに innerWidth が
// 閾値を超えて PC 向けの表示に戻ってしまう（Issue #538）。画面の向きに関わらず
// スマホ相当の画面サイズを検出できるよう、innerWidth と innerHeight の
// 小さい方（＝画面の短辺）で判定する。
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

type LegendPayloadEntry = { value?: string; color?: string };

// Legend のデフォルト描画は横一列に並べるだけで折り返さず、スマホで複数系列を
// 選ぶと凡例が画面の外にはみ出て読めなくなるという声があった（Issue #417）。
// flexWrap で折り返す独自の凡例に差し替える。
function WrappingLegend({
  payload,
  isNarrow,
  color,
}: {
  payload?: LegendPayloadEntry[];
  isNarrow: boolean;
  color: string;
}) {
  if (!payload || payload.length === 0) return null;
  return (
    <ul
      style={{
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        gap: isNarrow ? "4px 10px" : "4px 14px",
        padding: 0,
        margin: isNarrow ? "4px 0 0" : "8px 0 0",
        listStyle: "none",
        // 文字が小さいという声（Issue #445）を受けて、14px に統一した
        // （元は isNarrow ? 12 : 13 で、狭い画面のほうがむしろ小さかった）。
        // その後もスマホでまだ小さいという声があり、狭い画面ではさらに大きくする
        // （Issue #717。PC幅（isNarrow が false）の見た目は変えない）。
        fontSize: isNarrow ? 16 : 14,
        color,
      }}
    >
      {payload.map((entry, i) => (
        <li key={`legend-${entry.value ?? i}`} style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
          <span
            style={{
              display: "inline-block",
              width: 10,
              height: 10,
              borderRadius: "50%",
              background: entry.color,
              flexShrink: 0,
            }}
          />
          {entry.value}
        </li>
      ))}
    </ul>
  );
}

export function TemperatureChart({ data, isDay }: { data: SeriesResponse; isDay?: boolean }) {
  const {
    rows,
    temperatureUnit,
    temperature80m,
    temperature120m,
    temperature180m,
    temperature1000hPa,
    temperature925hPa,
    temperature850hPa,
    temperature700hPa,
    temperature600hPa,
    temperature500hPa,
    temperature400hPa,
    temperature300hPa,
    temperature200hPa,
    freezingLevel,
    geopotentialHeight700hPa,
    geopotentialHeight600hPa,
    geopotentialHeight500hPa,
    geopotentialHeight400hPa,
    geopotentialHeight300hPa,
    geopotentialHeight200hPa,
    soilTemperature0cm,
    soilTemperature6cm,
    soilTemperature18cm,
    soilTemperature54cm,
    soilMoisture,
    apparentTemperature,
    dewPoint,
    wetBulbTemperature,
    vaporPressureDeficit,
    humidity,
    humidity700hPa,
    humidity600hPa,
    humidity500hPa,
    humidity400hPa,
    humidity300hPa,
    humidity850hPa,
    humidity925hPa,
    precipitableWater,
    rain,
    showers,
    snow,
    snowUnit,
    snowMaxMm,
    snowDepth,
    precipitationProbability,
    evapotranspiration,
    pressure,
    seaLevelPressure,
    cloudCover,
    cloudCoverLow,
    cloudCoverMid,
    cloudCoverHigh,
    convectiveInhibition,
    liftedIndex,
    boundaryLayerHeight,
    windSpeed,
    windDirection,
    windGusts,
    windSpeed700hPa,
    windDirection700hPa,
    windSpeed600hPa,
    windDirection600hPa,
    windSpeed500hPa,
    windDirection500hPa,
    windSpeed400hPa,
    windDirection400hPa,
    windSpeed300hPa,
    windDirection300hPa,
    windSpeed200hPa,
    windDirection200hPa,
    upperWindSpeed,
    upperWindDirection,
    upperWindSpeed80m,
    upperWindDirection80m,
    upperWindSpeed120m,
    upperWindDirection120m,
    upperWindSpeed180m,
    upperWindDirection180m,
    windSpeed925hPa,
    windDirection925hPa,
    uvIndex,
    shortwaveRadiation,
    globalTiltedIrradiance,
    sunshineDuration,
    visibility,
  } = toChartData(data);
  const isNarrow = useIsNarrowViewport();
  const tickFontSize = isNarrow ? 17 : 12;
  // スマホでは軸の数字だけでなく気温の線自体も見分けにくいという声（Issue #526）を受け、
  // 主系列（気温）の線をスマホ幅のときだけ太くする。3pxでもまだ細いという声
  // （Issue #761）を受け、スマホ幅のときの太さをさらに上げる。
  const temperatureLineWidth = isNarrow ? 4 : 2;
  const axisWidth = isNarrow ? 68 : 56;
  // 目盛りを拡大した分、右端のラベルが枠からはみ出さないよう余白も広げる。
  const chartRightMargin = isNarrow ? 40 : 24;
  // スマホだとグラフ下の余白が広くスクロールが長くなるという声（Issue #430）を受け、
  // 狭い画面では高さと下側の余白を削る。広い画面の表示は変えない。
  const chartHeight = isNarrow ? 300 : 360;
  const chartBottomMargin = isNarrow ? 4 : 8;
  const nowLabel = nearestTimeLabel(data.timestamps, rows, new Date());
  const dateBoundaries = dateBoundaryLabels(data.timestamps, rows);
  const todayBackgroundRange = todayRange(dateBoundaries, rows);
  const uvPeakText = formatUvIndexPeak(data, new Date());
  const colors = chartColors(isDay);
  const stormRanges = thunderstormRanges(data.timestamps, data.thunderstorm_hours, rows);
  const nightBackgroundRanges = nightRanges(data.timestamps, data.night_hours, rows);
  const timeOfDayBackgroundRanges = timeOfDayRanges(data.timestamps, rows);
  const wetRanges = precipitationRanges(data.timestamps, precipitationProbability?.values, rows);
  const uvStrongBackgroundRanges = uvStrongRanges(data.timestamps, uvIndex?.values, rows);

  // 降水確率は「傘が要るかすぐ分かりたい」という要望から、他の副系列と違い
  // デフォルトで表示する（Issue #272）。湿度もよく見る項目として初期からONにする
  // （Issue #457）。保存された選択があればそちらを使う（Issue #310）。
  const [visibleSecondary, setVisibleSecondary] = useState<Set<SecondarySeriesKey>>(
    () => readStoredVisibleSecondary() ?? new Set(["precipitationProbability", "humidity"]),
  );
  // よく見る組み合わせを名前をつけて保存し、後から選んで切り替えたいという
  // 声を受けて追加する（Issue #488）。visibleSecondary（直前の選択）とは別に
  // 複数保持できる。
  const [presets, setPresets] = useState<ChartPreset[]>(() => readStoredPresets());
  const [newPresetName, setNewPresetName] = useState("");
  // チェックボックスが増えて目当ての項目を探すのが大変という声を受け、
  // 項目名で絞り込めるようにする（Issue #543）。絞り込みは表示のみに作用し、
  // 選択状態（visibleSecondary）やその保存には影響しない。
  const [secondaryFilter, setSecondaryFilter] = useState("");
  // データがある項目（キーの一覧）。以前はこれでチェックボックスの一覧自体を
  // 絞り込んでいたが、「ある項目は急に消える」という不整合に見えるという
  // 指摘があった（Issue #448）。一覧は ALL_SECONDARY_GROUPED で常に全件出し、
  // ここでは disabled 表示の判定にだけ使う。
  const availableSecondaryItems = useMemo(
    () =>
      SECONDARY_SERIES.filter(({ key }) => {
        switch (key) {
          case "temperature80m":
            return Boolean(temperature80m);
          case "temperature120m":
            return Boolean(temperature120m);
          case "temperature180m":
            return Boolean(temperature180m);
          case "temperature1000hPa":
            return Boolean(temperature1000hPa);
          case "temperature925hPa":
            return Boolean(temperature925hPa);
          case "temperature850hPa":
            return Boolean(temperature850hPa);
          case "temperature700hPa":
            return Boolean(temperature700hPa);
          case "temperature600hPa":
            return Boolean(temperature600hPa);
          case "temperature500hPa":
            return Boolean(temperature500hPa);
          case "temperature400hPa":
            return Boolean(temperature400hPa);
          case "temperature300hPa":
            return Boolean(temperature300hPa);
          case "temperature200hPa":
            return Boolean(temperature200hPa);
          case "freezingLevel":
            return Boolean(freezingLevel);
          case "geopotentialHeight700hPa":
            return Boolean(geopotentialHeight700hPa);
          case "geopotentialHeight600hPa":
            return Boolean(geopotentialHeight600hPa);
          case "geopotentialHeight500hPa":
            return Boolean(geopotentialHeight500hPa);
          case "geopotentialHeight400hPa":
            return Boolean(geopotentialHeight400hPa);
          case "geopotentialHeight300hPa":
            return Boolean(geopotentialHeight300hPa);
          case "geopotentialHeight200hPa":
            return Boolean(geopotentialHeight200hPa);
          case "soilTemperature0cm":
            return Boolean(soilTemperature0cm);
          case "soilTemperature6cm":
            return Boolean(soilTemperature6cm);
          case "soilTemperature18cm":
            return Boolean(soilTemperature18cm);
          case "soilTemperature54cm":
            return Boolean(soilTemperature54cm);
          case "soilMoisture":
            return Boolean(soilMoisture);
          case "apparentTemperature":
            return Boolean(apparentTemperature);
          case "dewPoint":
            return Boolean(dewPoint);
          case "wetBulbTemperature":
            return Boolean(wetBulbTemperature);
          case "vaporPressureDeficit":
            return Boolean(vaporPressureDeficit);
          case "humidity":
            return Boolean(humidity);
          case "humidity700hPa":
            return Boolean(humidity700hPa);
          case "humidity600hPa":
            return Boolean(humidity600hPa);
          case "humidity500hPa":
            return Boolean(humidity500hPa);
          case "humidity400hPa":
            return Boolean(humidity400hPa);
          case "humidity300hPa":
            return Boolean(humidity300hPa);
          case "humidity850hPa":
            return Boolean(humidity850hPa);
          case "humidity925hPa":
            return Boolean(humidity925hPa);
          case "precipitableWater":
            return Boolean(precipitableWater);
          case "snowDepth":
            return Boolean(snowDepth);
          case "precipitationProbability":
            return Boolean(precipitationProbability);
          case "evapotranspiration":
            return Boolean(evapotranspiration);
          case "pressure":
            return Boolean(pressure);
          case "seaLevelPressure":
            return Boolean(seaLevelPressure);
          case "cloudCover":
            return Boolean(cloudCover);
          case "cloudCoverLow":
            return Boolean(cloudCoverLow);
          case "cloudCoverMid":
            return Boolean(cloudCoverMid);
          case "cloudCoverHigh":
            return Boolean(cloudCoverHigh);
          case "convectiveInhibition":
            return Boolean(convectiveInhibition);
          case "liftedIndex":
            return Boolean(liftedIndex);
          case "boundaryLayerHeight":
            return Boolean(boundaryLayerHeight);
          case "windSpeed":
            return Boolean(windSpeed);
          case "windDirection":
            return Boolean(windDirection);
          case "windGusts":
            return Boolean(windGusts);
          case "windSpeed700hPa":
            return Boolean(windSpeed700hPa);
          case "windDirection700hPa":
            return Boolean(windDirection700hPa);
          case "windSpeed500hPa":
            return Boolean(windSpeed500hPa);
          case "windDirection500hPa":
            return Boolean(windDirection500hPa);
          case "windSpeed400hPa":
            return Boolean(windSpeed400hPa);
          case "windDirection400hPa":
            return Boolean(windDirection400hPa);
          case "windSpeed300hPa":
            return Boolean(windSpeed300hPa);
          case "windDirection300hPa":
            return Boolean(windDirection300hPa);
          case "windSpeed200hPa":
            return Boolean(windSpeed200hPa);
          case "windDirection200hPa":
            return Boolean(windDirection200hPa);
          case "upperWindSpeed":
            return Boolean(upperWindSpeed);
          case "upperWindDirection":
            return Boolean(upperWindDirection);
          case "upperWindSpeed80m":
            return Boolean(upperWindSpeed80m);
          case "upperWindDirection80m":
            return Boolean(upperWindDirection80m);
          case "upperWindSpeed120m":
            return Boolean(upperWindSpeed120m);
          case "upperWindDirection120m":
            return Boolean(upperWindDirection120m);
          case "upperWindSpeed180m":
            return Boolean(upperWindSpeed180m);
          case "upperWindDirection180m":
            return Boolean(upperWindDirection180m);
          case "windSpeed600hPa":
            return Boolean(windSpeed600hPa);
          case "windDirection600hPa":
            return Boolean(windDirection600hPa);
          case "windSpeed925hPa":
            return Boolean(windSpeed925hPa);
          case "windDirection925hPa":
            return Boolean(windDirection925hPa);
          case "uvIndex":
            return Boolean(uvIndex);
          case "shortwaveRadiation":
            return Boolean(shortwaveRadiation);
          case "globalTiltedIrradiance":
            return Boolean(globalTiltedIrradiance);
          case "sunshineDuration":
            return Boolean(sunshineDuration);
          case "visibility":
            return Boolean(visibility);
        }
      }),
    [
      temperature80m,
      temperature120m,
      temperature180m,
      temperature1000hPa,
      temperature925hPa,
      temperature700hPa,
      temperature600hPa,
      temperature500hPa,
      temperature400hPa,
      temperature300hPa,
      temperature200hPa,
      freezingLevel,
      geopotentialHeight700hPa,
      geopotentialHeight600hPa,
      geopotentialHeight500hPa,
      geopotentialHeight400hPa,
      geopotentialHeight300hPa,
      geopotentialHeight200hPa,
      soilTemperature0cm,
      soilTemperature6cm,
      soilTemperature18cm,
      soilTemperature54cm,
      soilMoisture,
      apparentTemperature,
      dewPoint,
      humidity,
      humidity700hPa,
      humidity600hPa,
      humidity500hPa,
      humidity400hPa,
      humidity300hPa,
      humidity850hPa,
      precipitableWater,
      snowDepth,
      precipitationProbability,
      evapotranspiration,
      pressure,
      seaLevelPressure,
      cloudCover,
      cloudCoverLow,
      cloudCoverMid,
      cloudCoverHigh,
      convectiveInhibition,
      liftedIndex,
      boundaryLayerHeight,
      windSpeed,
      windDirection,
      windGusts,
      windSpeed700hPa,
      windDirection700hPa,
      windSpeed500hPa,
      windDirection500hPa,
      windSpeed400hPa,
      windDirection400hPa,
      windSpeed300hPa,
      windDirection300hPa,
      windSpeed200hPa,
      windDirection200hPa,
      upperWindSpeed,
      upperWindDirection,
      upperWindSpeed80m,
      upperWindDirection80m,
      upperWindSpeed120m,
      upperWindDirection120m,
      upperWindSpeed180m,
      upperWindDirection180m,
      windSpeed600hPa,
      windDirection600hPa,
      windSpeed925hPa,
      windDirection925hPa,
      uvIndex,
      shortwaveRadiation,
      globalTiltedIrradiance,
      sunshineDuration,
      visibility,
    ],
  );
  const availableSecondaryKeys = useMemo(
    () => new Set<SecondarySeriesKey>(availableSecondaryItems.map(({ key }) => key)),
    [availableSecondaryItems],
  );
  // 絞り込み文字列に項目名（label）が一致するものだけを残す。空文字のときは
  // 全件（ALL_SECONDARY_GROUPED）のまま。選択状態は見た目の表示・非表示とは
  // 別の state（visibleSecondary）なので、絞り込みで隠れても保持される。
  const filteredSecondaryGrouped = useMemo(() => {
    const trimmed = secondaryFilter.trim();
    if (trimmed === "") {
      return ALL_SECONDARY_GROUPED;
    }
    return groupSecondaryByCategory(SECONDARY_SERIES.filter(({ label }) => label.includes(trimmed)));
  }, [secondaryFilter]);

  function toggleSecondary(key: SecondarySeriesKey) {
    setVisibleSecondary((prev) => {
      const next = new Set(prev);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      writeStoredVisibleSecondary(next);
      return next;
    });
  }

  // 項目が増え、1つずつオフにするのが大変という声を受けて追加（Issue #443）。
  function clearSecondary() {
    const next = new Set<SecondarySeriesKey>();
    writeStoredVisibleSecondary(next);
    setVisibleSecondary(next);
  }

  // 現在のチェック状態を名前をつけて保存する。同じ名前が既にあれば上書きする。
  function savePreset() {
    const name = newPresetName.trim();
    if (!name) {
      return;
    }
    setPresets((prev) => {
      const next = [...prev.filter((preset) => preset.name !== name), { name, keys: [...visibleSecondary] }];
      writeStoredPresets(next);
      return next;
    });
    setNewPresetName("");
  }

  function applyPreset(preset: ChartPreset) {
    const next = new Set(preset.keys);
    writeStoredVisibleSecondary(next);
    setVisibleSecondary(next);
  }

  function deletePreset(name: string) {
    setPresets((prev) => {
      const next = prev.filter((preset) => preset.name !== name);
      writeStoredPresets(next);
      return next;
    });
  }

  const showTemperature80m = temperature80m && visibleSecondary.has("temperature80m");
  const showTemperature120m = temperature120m && visibleSecondary.has("temperature120m");
  const showTemperature180m = temperature180m && visibleSecondary.has("temperature180m");
  const showTemperature1000hPa = temperature1000hPa && visibleSecondary.has("temperature1000hPa");
  const showTemperature925hPa = temperature925hPa && visibleSecondary.has("temperature925hPa");
  const showTemperature850hPa = temperature850hPa && visibleSecondary.has("temperature850hPa");
  const showTemperature700hPa = temperature700hPa && visibleSecondary.has("temperature700hPa");
  const showTemperature600hPa = temperature600hPa && visibleSecondary.has("temperature600hPa");
  const showTemperature500hPa = temperature500hPa && visibleSecondary.has("temperature500hPa");
  const showTemperature400hPa = temperature400hPa && visibleSecondary.has("temperature400hPa");
  const showTemperature300hPa = temperature300hPa && visibleSecondary.has("temperature300hPa");
  const showTemperature200hPa = temperature200hPa && visibleSecondary.has("temperature200hPa");
  const showFreezingLevel = freezingLevel && visibleSecondary.has("freezingLevel");
  const showGeopotentialHeight700hPa =
    geopotentialHeight700hPa && visibleSecondary.has("geopotentialHeight700hPa");
  const showGeopotentialHeight600hPa =
    geopotentialHeight600hPa && visibleSecondary.has("geopotentialHeight600hPa");
  const showGeopotentialHeight500hPa =
    geopotentialHeight500hPa && visibleSecondary.has("geopotentialHeight500hPa");
  const showGeopotentialHeight400hPa =
    geopotentialHeight400hPa && visibleSecondary.has("geopotentialHeight400hPa");
  const showGeopotentialHeight300hPa =
    geopotentialHeight300hPa && visibleSecondary.has("geopotentialHeight300hPa");
  const showGeopotentialHeight200hPa =
    geopotentialHeight200hPa && visibleSecondary.has("geopotentialHeight200hPa");
  const showSoilTemperature0cm = soilTemperature0cm && visibleSecondary.has("soilTemperature0cm");
  const showSoilTemperature6cm = soilTemperature6cm && visibleSecondary.has("soilTemperature6cm");
  const showSoilTemperature18cm = soilTemperature18cm && visibleSecondary.has("soilTemperature18cm");
  const showSoilTemperature54cm = soilTemperature54cm && visibleSecondary.has("soilTemperature54cm");
  const showSoilMoisture = soilMoisture && visibleSecondary.has("soilMoisture");
  const showApparentTemperature = apparentTemperature && visibleSecondary.has("apparentTemperature");
  const showDewPoint = dewPoint && visibleSecondary.has("dewPoint");
  const showWetBulbTemperature = wetBulbTemperature && visibleSecondary.has("wetBulbTemperature");
  const showVaporPressureDeficit = vaporPressureDeficit && visibleSecondary.has("vaporPressureDeficit");
  const showHumidity = humidity && visibleSecondary.has("humidity");
  const showHumidity700hPa = humidity700hPa && visibleSecondary.has("humidity700hPa");
  const showHumidity600hPa = humidity600hPa && visibleSecondary.has("humidity600hPa");
  const showHumidity500hPa = humidity500hPa && visibleSecondary.has("humidity500hPa");
  const showHumidity400hPa = humidity400hPa && visibleSecondary.has("humidity400hPa");
  const showHumidity300hPa = humidity300hPa && visibleSecondary.has("humidity300hPa");
  const showHumidity850hPa = humidity850hPa && visibleSecondary.has("humidity850hPa");
  const showHumidity925hPa = humidity925hPa && visibleSecondary.has("humidity925hPa");
  const showPrecipitableWater = precipitableWater && visibleSecondary.has("precipitableWater");
  const showSnowDepth = snowDepth && visibleSecondary.has("snowDepth");
  const showPrecipitationProbability = precipitationProbability && visibleSecondary.has("precipitationProbability");
  const showEvapotranspiration = evapotranspiration && visibleSecondary.has("evapotranspiration");
  const showPressure = pressure && visibleSecondary.has("pressure");
  const showSeaLevelPressure = seaLevelPressure && visibleSecondary.has("seaLevelPressure");
  const showCloudCover = cloudCover && visibleSecondary.has("cloudCover");
  const showCloudCoverLow = cloudCoverLow && visibleSecondary.has("cloudCoverLow");
  const showCloudCoverMid = cloudCoverMid && visibleSecondary.has("cloudCoverMid");
  const showCloudCoverHigh = cloudCoverHigh && visibleSecondary.has("cloudCoverHigh");
  const showConvectiveInhibition = convectiveInhibition && visibleSecondary.has("convectiveInhibition");
  const showLiftedIndex = liftedIndex && visibleSecondary.has("liftedIndex");
  const showBoundaryLayerHeight = boundaryLayerHeight && visibleSecondary.has("boundaryLayerHeight");
  const showWindSpeed = windSpeed && visibleSecondary.has("windSpeed");
  const showWindDirection = windDirection && visibleSecondary.has("windDirection");
  const showWindGusts = windGusts && visibleSecondary.has("windGusts");
  const showWindSpeed700hPa = windSpeed700hPa && visibleSecondary.has("windSpeed700hPa");
  const showWindDirection700hPa = windDirection700hPa && visibleSecondary.has("windDirection700hPa");
  const showWindSpeed600hPa = windSpeed600hPa && visibleSecondary.has("windSpeed600hPa");
  const showWindDirection600hPa = windDirection600hPa && visibleSecondary.has("windDirection600hPa");
  const showWindSpeed500hPa = windSpeed500hPa && visibleSecondary.has("windSpeed500hPa");
  const showWindDirection500hPa = windDirection500hPa && visibleSecondary.has("windDirection500hPa");
  const showWindSpeed400hPa = windSpeed400hPa && visibleSecondary.has("windSpeed400hPa");
  const showWindDirection400hPa = windDirection400hPa && visibleSecondary.has("windDirection400hPa");
  const showWindSpeed300hPa = windSpeed300hPa && visibleSecondary.has("windSpeed300hPa");
  const showWindDirection300hPa = windDirection300hPa && visibleSecondary.has("windDirection300hPa");
  const showWindSpeed200hPa = windSpeed200hPa && visibleSecondary.has("windSpeed200hPa");
  const showWindDirection200hPa = windDirection200hPa && visibleSecondary.has("windDirection200hPa");
  const showUpperWindSpeed = upperWindSpeed && visibleSecondary.has("upperWindSpeed");
  const showUpperWindDirection = upperWindDirection && visibleSecondary.has("upperWindDirection");
  const showUpperWindSpeed80m = upperWindSpeed80m && visibleSecondary.has("upperWindSpeed80m");
  const showUpperWindDirection80m = upperWindDirection80m && visibleSecondary.has("upperWindDirection80m");
  const showUpperWindSpeed120m = upperWindSpeed120m && visibleSecondary.has("upperWindSpeed120m");
  const showUpperWindDirection120m = upperWindDirection120m && visibleSecondary.has("upperWindDirection120m");
  const showUpperWindSpeed180m = upperWindSpeed180m && visibleSecondary.has("upperWindSpeed180m");
  const showUpperWindDirection180m = upperWindDirection180m && visibleSecondary.has("upperWindDirection180m");
  const showWindSpeed925hPa = windSpeed925hPa && visibleSecondary.has("windSpeed925hPa");
  const showWindDirection925hPa = windDirection925hPa && visibleSecondary.has("windDirection925hPa");
  const showUvIndex = uvIndex && visibleSecondary.has("uvIndex");
  const showShortwaveRadiation = shortwaveRadiation && visibleSecondary.has("shortwaveRadiation");
  const showGlobalTiltedIrradiance = globalTiltedIrradiance && visibleSecondary.has("globalTiltedIrradiance");
  const showSunshineDuration = sunshineDuration && visibleSecondary.has("sunshineDuration");
  const showVisibility = visibility && visibleSecondary.has("visibility");

  return (
    <>
    {uvPeakText && (
      <p style={{ color: colors.tick, fontSize: 14, margin: "0 0 8px" }}>{uvPeakText}</p>
    )}
    {ALL_SECONDARY_GROUPED.length > 0 && (
      <div style={{ display: "flex", flexDirection: "column", gap: 4, margin: "0 0 8px" }}>
        <input
          type="text"
          value={secondaryFilter}
          onChange={(e) => setSecondaryFilter(e.target.value)}
          placeholder="項目名で絞り込み"
          style={{
            fontSize: isNarrow ? 15 : 13,
            padding: isNarrow ? "6px 8px" : "2px 6px",
            border: `1px solid ${colors.grid}`,
            borderRadius: 4,
            background: "none",
            color: colors.tick,
            width: isNarrow ? "100%" : 200,
          }}
        />
        {visibleSecondary.size > 0 && (
          <button
            type="button"
            onClick={clearSecondary}
            style={{
              alignSelf: "flex-start",
              fontSize: isNarrow ? 13 : 12,
              color: colors.tick,
              background: "none",
              border: `1px solid ${colors.grid}`,
              borderRadius: 4,
              padding: isNarrow ? "6px 10px" : "2px 8px",
              cursor: "pointer",
            }}
          >
            すべてオフ
          </button>
        )}
        <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 8px", alignItems: "center" }}>
          {presets.map((preset) => (
            <span
              key={preset.name}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 4,
                fontSize: isNarrow ? 13 : 12,
                color: colors.tick,
                border: `1px solid ${colors.grid}`,
                borderRadius: 4,
                padding: isNarrow ? "4px 8px" : "2px 6px",
              }}
            >
              <button
                type="button"
                onClick={() => applyPreset(preset)}
                style={{
                  background: "none",
                  border: "none",
                  color: colors.tick,
                  cursor: "pointer",
                  padding: 0,
                  fontSize: "inherit",
                }}
              >
                {preset.name}
              </button>
              <button
                type="button"
                onClick={() => deletePreset(preset.name)}
                aria-label={`${preset.name}を削除`}
                style={{
                  background: "none",
                  border: "none",
                  color: colors.tick,
                  cursor: "pointer",
                  padding: 0,
                  fontSize: "inherit",
                  opacity: 0.6,
                }}
              >
                ×
              </button>
            </span>
          ))}
          <input
            type="text"
            value={newPresetName}
            onChange={(e) => setNewPresetName(e.target.value)}
            placeholder="組み合わせの名前"
            style={{
              fontSize: isNarrow ? 15 : 13,
              padding: isNarrow ? "6px 8px" : "2px 6px",
              border: `1px solid ${colors.grid}`,
              borderRadius: 4,
              background: "none",
              color: colors.tick,
              width: isNarrow ? "100%" : 140,
            }}
          />
          <button
            type="button"
            onClick={savePreset}
            disabled={!newPresetName.trim()}
            style={{
              fontSize: isNarrow ? 13 : 12,
              color: colors.tick,
              background: "none",
              border: `1px solid ${colors.grid}`,
              borderRadius: 4,
              padding: isNarrow ? "6px 10px" : "2px 8px",
              cursor: newPresetName.trim() ? "pointer" : "default",
              opacity: newPresetName.trim() ? 1 : 0.5,
            }}
          >
            お気に入りに保存
          </button>
        </div>
        {filteredSecondaryGrouped.length === 0 && (
          <p style={{ fontSize: isNarrow ? 13 : 12, color: colors.tick, opacity: 0.7, margin: 0 }}>
            一致する項目がありません
          </p>
        )}
        {filteredSecondaryGrouped.map(({ category, items }) => (
          <div key={category} style={{ display: "flex", flexWrap: "wrap", gap: "4px 12px", alignItems: "center" }}>
            <span style={{ fontSize: isNarrow ? 13 : 12, color: colors.tick, opacity: 0.7, minWidth: isNarrow ? "100%" : undefined }}>
              {category}
            </span>
            {items.map(({ key, label }) => {
              // Open-Meteo のレスポンスにキー自体が無い項目は、以前はチェックボックス
              // ごと画面から消していたが、「ある項目は急に消える」という不整合に
              // 見えるという指摘があった（Issue #448）。一覧には常に出し、選べない
              // ことと理由が分かるよう disabled にして「(データなし)」を添える。
              const hasData = availableSecondaryKeys.has(key);
              return (
                <label
                  key={key}
                  style={{
                    fontSize: isNarrow ? 15 : 13,
                    color: colors.tick,
                    opacity: hasData ? 1 : 0.5,
                    cursor: hasData ? "pointer" : "default",
                    display: "inline-flex",
                    alignItems: "center",
                    // スマホだと指では小さくて押しにくいという声があったため、
                    // 狭い画面ではラベル全体の余白も広げてタップ領域を確保する。
                    // 20px でもまだ狙いにくいという声（Issue #413）を受け、さらに広げた。
                    padding: isNarrow ? "8px 4px" : 0,
                  }}
                >
                  <input
                    type="checkbox"
                    checked={hasData && visibleSecondary.has(key)}
                    disabled={!hasData}
                    onChange={() => hasData && toggleSecondary(key)}
                    style={{
                      marginRight: 6,
                      width: isNarrow ? 24 : 13,
                      height: isNarrow ? 24 : 13,
                    }}
                  />
                  <span
                    aria-hidden="true"
                    style={{
                      display: "inline-block",
                      width: 10,
                      height: 10,
                      borderRadius: 2,
                      marginRight: 6,
                      backgroundColor: !hasData
                        ? colors.grid
                        : key === "apparentTemperature"
                          ? colors.apparentTemperature
                          : SECONDARY_SERIES_COLOR[key],
                    }}
                  />
                  {label}
                  {!hasData && "(データなし)"}
                </label>
              );
            })}
          </div>
        ))}
      </div>
    )}
    <ResponsiveContainer width="100%" height={chartHeight}>
      <LineChart data={rows} margin={{ top: 16, right: chartRightMargin, bottom: chartBottomMargin, left: 0 }}>
        <defs>
          {/* 降水確率（wetRanges）と紫外線が強い時間帯（uvStrongBackgroundRanges）を
              どちらも単色の半透明塗りにすると、重なった時間帯が色の混ざった中間色に
              なって見分けられないという声があった（Issue #619）。紫外線側だけ斜線の
              パターン塗りにして、降水確率の塗りと重なっても模様で見分けられるようにする。 */}
          <pattern
            id="uvStrongStripePattern"
            width={8}
            height={8}
            patternUnits="userSpaceOnUse"
            patternTransform="rotate(45)"
          >
            <line x1={0} y1={0} x2={0} y2={8} stroke={colors.uvStrong} strokeWidth={4} />
          </pattern>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke={colors.grid} />
        <XAxis dataKey="time" minTickGap={40} tick={{ fontSize: tickFontSize, fill: colors.tick }} />
        {timeOfDayBackgroundRanges.map((range) => (
          <ReferenceArea
            key={`timeofday-${range.x1}`}
            yAxisId="temperature"
            x1={range.x1}
            x2={range.x2}
            fill={colors.timeOfDay[range.period]}
            fillOpacity={0.06}
            stroke="none"
            ifOverflow="extendDomain"
          />
        ))}
        {todayBackgroundRange && (
          <ReferenceArea
            yAxisId="temperature"
            x1={todayBackgroundRange.x1}
            x2={todayBackgroundRange.x2}
            fill={colors.today}
            fillOpacity={0.08}
            stroke="none"
            ifOverflow="extendDomain"
          />
        )}
        {nightBackgroundRanges.map((range) => (
          <ReferenceArea
            key={`night-${range.x1}`}
            yAxisId="temperature"
            x1={range.x1}
            x2={range.x2}
            fill={colors.night}
            fillOpacity={0.12}
            ifOverflow="extendDomain"
          />
        ))}
        {wetRanges.map((range) => (
          <ReferenceArea
            key={`wet-${range.x1}`}
            yAxisId="temperature"
            x1={range.x1}
            x2={range.x2}
            fill={colors.precipitation}
            fillOpacity={0.12}
            stroke="none"
            ifOverflow="extendDomain"
          />
        ))}
        {uvStrongBackgroundRanges.map((range) => (
          <ReferenceArea
            key={`uv-${range.x1}`}
            yAxisId="temperature"
            x1={range.x1}
            x2={range.x2}
            fill="url(#uvStrongStripePattern)"
            fillOpacity={0.6}
            stroke="none"
            ifOverflow="extendDomain"
          />
        ))}
        {stormRanges.map((range) => (
          <ReferenceArea
            key={`storm-${range.x1}`}
            yAxisId="temperature"
            x1={range.x1}
            x2={range.x2}
            fill={colors.thunderstorm}
            fillOpacity={0.15}
            stroke={colors.thunderstorm}
            strokeOpacity={0.4}
            ifOverflow="extendDomain"
          />
        ))}
        {nowLabel && (
          <ReferenceLine
            yAxisId="temperature"
            x={nowLabel}
            stroke={colors.referenceLine}
            strokeDasharray="4 4"
            label={{ value: "現在", position: "top", fontSize: tickFontSize, fill: colors.referenceLine }}
          />
        )}
        {dateBoundaries.map((boundary) => (
          <ReferenceLine
            key={boundary.time}
            yAxisId="temperature"
            x={boundary.time}
            stroke={colors.referenceLine}
            strokeDasharray="1 3"
            label={{ value: boundary.date, position: "top", fontSize: tickFontSize, fill: colors.referenceLabel }}
          />
        ))}
        <YAxis
          yAxisId="temperature"
          unit={temperatureUnit}
          width={axisWidth}
          domain={["dataMin - 1", "dataMax + 1"]}
          tick={{ fontSize: tickFontSize, fill: colors.tick }}
        />
        {showHumidity && (
          <YAxis
            yAxisId="humidity"
            orientation="right"
            unit={humidity!.unit}
            width={axisWidth}
            domain={[humidity!.min as number, humidity!.max as number]}
            tick={{ fontSize: tickFontSize }}
          />
        )}
        {showHumidity600hPa && (
          // 600hPaの湿度も0〜100%固定なので、700hPaの湿度と同じく固定スケールの軸にする。
          <YAxis yAxisId="humidity600hPa" hide domain={[0, 100]} />
        )}
        {showHumidity500hPa && (
          // 500hPaの湿度も同様に固定スケールの軸にする。
          <YAxis yAxisId="humidity500hPa" hide domain={[0, 100]} />
        )}
        {showHumidity400hPa && (
          // 400hPaの湿度も同様に固定スケールの軸にする。
          <YAxis yAxisId="humidity400hPa" hide domain={[0, 100]} />
        )}
        {showHumidity300hPa && (
          // 300hPaの湿度も同様に固定スケールの軸にする。
          <YAxis yAxisId="humidity300hPa" hide domain={[0, 100]} />
        )}
        {showHumidity700hPa && (
          // 700hPaの湿度は0〜100%固定なので、雲量と同じく固定スケールの軸にする。
          <YAxis yAxisId="humidity700hPa" hide domain={[0, 100]} />
        )}
        {showHumidity850hPa && (
          // 850hPaの湿度も0〜100%固定なので、700hPaの湿度と同じく固定スケールの軸にする。
          <YAxis yAxisId="humidity850hPa" hide domain={[0, 100]} />
        )}
        {showHumidity925hPa && (
          // 925hPaの湿度も0〜100%固定なので、850hPaの湿度と同じく固定スケールの軸にする。
          <YAxis yAxisId="humidity925hPa" hide domain={[0, 100]} />
        )}
        {showPrecipitableWater && (
          // 可降水量も他系列と単位・スケールが違うので、独立した軸にする。
          <YAxis
            yAxisId="precipitableWater"
            hide
            domain={[0, Math.max(precipitableWater!.max ?? 0, 1) + 1]}
          />
        )}
        {showSoilMoisture && (
          // 土の水分量(m³/m³)は他系列と単位・スケールが違うので、独立した軸にする。
          <YAxis
            yAxisId="soilMoisture"
            hide
            domain={[0, Math.max(soilMoisture!.max ?? 0, 0.1) + 0.05]}
          />
        )}
        {(rain || showers || snow) && (
          // 気温・湿度と軸が重ならないよう、降水量の軸は目盛りを描画しない（スケールのみ利用）。
          // snowMaxMm は snow?.max（バックエンドが返す変換前(cm)の最大値）を mm 換算した
          // もの（レビュー指摘: 揃えないと軸のdomain上限がプロット値より小さくなり、
          // 降雪量の多い日にラインが上端で切れる）。
          <YAxis
            yAxisId="precipitation"
            hide
            domain={[0, Math.max(rain?.max ?? 0, showers?.max ?? 0, snowMaxMm ?? 0) + 1]}
          />
        )}
        {showPrecipitationProbability && (
          // 降水確率は % 固定なので 0〜100 のスケールで、他系列とは別軸にする。
          <YAxis yAxisId="precipitationProbability" hide domain={[0, 100]} />
        )}
        {showUvIndex && (
          // 紫外線指数は他系列と単位もスケールも違うので、独立した軸にする。
          <YAxis yAxisId="uvIndex" hide domain={[0, Math.max(uvIndex!.max ?? 0, 1) + 1]} />
        )}
        {showSunshineDuration && (
          // 日照時間（分に変換済み）も他系列と単位・スケールが違うので、独立した軸にする。
          <YAxis
            yAxisId="sunshineDuration"
            hide
            domain={[0, Math.max((sunshineDuration!.max ?? 0) / 60, 1) + 1]}
          />
        )}
        {showEvapotranspiration && (
          // 蒸発散量も他系列と単位・スケールが違うので、独立した軸にする。
          <YAxis
            yAxisId="evapotranspiration"
            hide
            domain={[0, Math.max(evapotranspiration!.max ?? 0, 1) + 1]}
          />
        )}
        {showVaporPressureDeficit && (
          // 飽差(VPD)は kPa 単位で気温とスケールが違うので、独立した軸にする。
          <YAxis
            yAxisId="vaporPressureDeficit"
            hide
            domain={[0, Math.max(vaporPressureDeficit!.max ?? 0, 1) + 1]}
          />
        )}
        {showWindSpeed && (
          // 風速も他系列と単位・スケールが違うので、独立した軸にする。
          <YAxis yAxisId="windSpeed" hide domain={[0, Math.max(windSpeed!.max ?? 0, 1) + 1]} />
        )}
        {showWindDirection && (
          // 風向きは度数（0〜360）固定なので、風速とは別軸にする。
          <YAxis yAxisId="windDirection" hide domain={[0, 360]} />
        )}
        {showWindGusts && (
          // 瞬間風速は風速より大きくなるので、風速とも軸を分ける。
          <YAxis yAxisId="windGusts" hide domain={[0, Math.max(windGusts!.max ?? 0, 1) + 1]} />
        )}
        {showWindSpeed700hPa && (
          // 700hPa の風速も他の風速系列とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="windSpeed700hPa"
            hide
            domain={[0, Math.max(windSpeed700hPa!.max ?? 0, 1) + 1]}
          />
        )}
        {showWindDirection700hPa && (
          // 700hPa の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="windDirection700hPa" hide domain={[0, 360]} />
        )}
        {showWindSpeed600hPa && (
          // 600hPa の風速も他の風速系列とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="windSpeed600hPa"
            hide
            domain={[0, Math.max(windSpeed600hPa!.max ?? 0, 1) + 1]}
          />
        )}
        {showWindDirection600hPa && (
          // 600hPa の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="windDirection600hPa" hide domain={[0, 360]} />
        )}
        {showWindSpeed500hPa && (
          // 500hPa の風速も他の風速系列とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="windSpeed500hPa"
            hide
            domain={[0, Math.max(windSpeed500hPa!.max ?? 0, 1) + 1]}
          />
        )}
        {showWindDirection500hPa && (
          // 500hPa の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="windDirection500hPa" hide domain={[0, 360]} />
        )}
        {showWindSpeed400hPa && (
          // 400hPa の風速も他の風速系列とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="windSpeed400hPa"
            hide
            domain={[0, Math.max(windSpeed400hPa!.max ?? 0, 1) + 1]}
          />
        )}
        {showWindDirection400hPa && (
          // 400hPa の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="windDirection400hPa" hide domain={[0, 360]} />
        )}
        {showWindSpeed300hPa && (
          // 300hPa の風速も他の風速系列とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="windSpeed300hPa"
            hide
            domain={[0, Math.max(windSpeed300hPa!.max ?? 0, 1) + 1]}
          />
        )}
        {showWindDirection300hPa && (
          // 300hPa の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="windDirection300hPa" hide domain={[0, 360]} />
        )}
        {showWindSpeed200hPa && (
          // 200hPa の風速も他の風速系列とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="windSpeed200hPa"
            hide
            domain={[0, Math.max(windSpeed200hPa!.max ?? 0, 1) + 1]}
          />
        )}
        {showWindDirection200hPa && (
          // 200hPa の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="windDirection200hPa" hide domain={[0, 360]} />
        )}
        {showUpperWindSpeed && (
          // 上空の風速は地上より大きくなるので、地上の風速とも軸を分ける。
          <YAxis
            yAxisId="upperWindSpeed"
            hide
            domain={[0, Math.max(upperWindSpeed!.max ?? 0, 1) + 1]}
          />
        )}
        {showUpperWindDirection && (
          // 上空の風向きも度数（0〜360）固定なので、地上の風向きとは別軸にする。
          <YAxis yAxisId="upperWindDirection" hide domain={[0, 360]} />
        )}
        {showUpperWindSpeed80m && (
          // 80m 高度の風速も850hPaの風速とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="upperWindSpeed80m"
            hide
            domain={[0, Math.max(upperWindSpeed80m!.max ?? 0, 1) + 1]}
          />
        )}
        {showUpperWindDirection80m && (
          // 80m 高度の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="upperWindDirection80m" hide domain={[0, 360]} />
        )}
        {showUpperWindSpeed120m && (
          // 120m 高度の風速も他の風速系列とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="upperWindSpeed120m"
            hide
            domain={[0, Math.max(upperWindSpeed120m!.max ?? 0, 1) + 1]}
          />
        )}
        {showUpperWindDirection120m && (
          // 120m 高度の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="upperWindDirection120m" hide domain={[0, 360]} />
        )}
        {showUpperWindSpeed180m && (
          // 180m 高度の風速も他の風速系列とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="upperWindSpeed180m"
            hide
            domain={[0, Math.max(upperWindSpeed180m!.max ?? 0, 1) + 1]}
          />
        )}
        {showUpperWindDirection180m && (
          // 180m 高度の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="upperWindDirection180m" hide domain={[0, 360]} />
        )}
        {showWindSpeed925hPa && (
          // 925hPa の風速も他の風速系列とスケールが異なるため、軸を分ける。
          <YAxis
            yAxisId="windSpeed925hPa"
            hide
            domain={[0, Math.max(windSpeed925hPa!.max ?? 0, 1) + 1]}
          />
        )}
        {showWindDirection925hPa && (
          // 925hPa の風向きも度数（0〜360）固定なので、他の風向き系列とは別軸にする。
          <YAxis yAxisId="windDirection925hPa" hide domain={[0, 360]} />
        )}
        {(showPressure || showSeaLevelPressure) && (
          // 気圧・海面気圧は他系列と単位・スケールが違うので、独立した軸にする。
          // 海面気圧は地上気圧（surface_pressure）と単位・スケールが近いため、
          // 軸は共有し、表示中の系列の min/max から範囲を決める。
          <YAxis
            yAxisId="pressure"
            hide
            domain={[
              Math.min(
                ...[showPressure ? pressure!.min : null, showSeaLevelPressure ? seaLevelPressure!.min : null].filter(
                  (v): v is number => v !== null && v !== undefined,
                ),
              ) - 1,
              Math.max(
                ...[showPressure ? pressure!.max : null, showSeaLevelPressure ? seaLevelPressure!.max : null].filter(
                  (v): v is number => v !== null && v !== undefined,
                ),
              ) + 1,
            ]}
          />
        )}
        {(showCloudCover || showCloudCoverLow || showCloudCoverMid || showCloudCoverHigh) && (
          // 雲量（全体・低層・中層・高層）は % 固定なので、降水確率と同じく
          // 0〜100 のスケールで軸を共有する。
          <YAxis yAxisId="cloudCover" hide domain={[0, 100]} />
        )}
        {showConvectiveInhibition && (
          // 対流抑制(CIN)は0以下の値を取るので、他系列とは別軸にする。
          <YAxis
            yAxisId="convectiveInhibition"
            hide
            domain={[(convectiveInhibition!.min ?? 0) - 1, Math.max(convectiveInhibition!.max ?? 0, 0)]}
          />
        )}
        {showLiftedIndex && (
          // Lifted Index は正負どちらも取りうるので、他系列とは別軸にする。
          <YAxis
            yAxisId="liftedIndex"
            hide
            domain={[(liftedIndex!.min ?? 0) - 1, (liftedIndex!.max ?? 0) + 1]}
          />
        )}
        {showBoundaryLayerHeight && (
          // 境界層の高さは m 単位で他系列よりスケールが大きく違うので、独立した軸にする。
          <YAxis
            yAxisId="boundaryLayerHeight"
            hide
            domain={[0, Math.max(boundaryLayerHeight!.max ?? 0, 1) + 50]}
          />
        )}
        {showVisibility && (
          // 視程は m 単位で他系列よりスケールが大きく違うので、独立した軸にする。
          <YAxis
            yAxisId="visibility"
            hide
            domain={[0, Math.max(visibility!.max ?? 0, 1) + 1]}
          />
        )}
        {showFreezingLevel && (
          // 凍結高度は m 単位で他系列よりスケールが大きく違うので、独立した軸にする。
          <YAxis
            yAxisId="freezingLevel"
            hide
            domain={[0, Math.max(freezingLevel!.max ?? 0, 1) + 50]}
          />
        )}
        {showGeopotentialHeight700hPa && (
          // 気圧面の高度は m 単位で他系列よりスケールが大きく違うので、独立した軸にする。
          <YAxis
            yAxisId="geopotentialHeight700hPa"
            hide
            domain={[0, Math.max(geopotentialHeight700hPa!.max ?? 0, 1) + 50]}
          />
        )}
        {showGeopotentialHeight600hPa && (
          <YAxis
            yAxisId="geopotentialHeight600hPa"
            hide
            domain={[0, Math.max(geopotentialHeight600hPa!.max ?? 0, 1) + 50]}
          />
        )}
        {showGeopotentialHeight500hPa && (
          <YAxis
            yAxisId="geopotentialHeight500hPa"
            hide
            domain={[0, Math.max(geopotentialHeight500hPa!.max ?? 0, 1) + 50]}
          />
        )}
        {showGeopotentialHeight400hPa && (
          <YAxis
            yAxisId="geopotentialHeight400hPa"
            hide
            domain={[0, Math.max(geopotentialHeight400hPa!.max ?? 0, 1) + 50]}
          />
        )}
        {showGeopotentialHeight300hPa && (
          <YAxis
            yAxisId="geopotentialHeight300hPa"
            hide
            domain={[0, Math.max(geopotentialHeight300hPa!.max ?? 0, 1) + 50]}
          />
        )}
        {showGeopotentialHeight200hPa && (
          <YAxis
            yAxisId="geopotentialHeight200hPa"
            hide
            domain={[0, Math.max(geopotentialHeight200hPa!.max ?? 0, 1) + 50]}
          />
        )}
        {showShortwaveRadiation && (
          // 日射量（W/m²）も他系列と単位・スケールが違うので、独立した軸にする。
          <YAxis
            yAxisId="shortwaveRadiation"
            hide
            domain={[0, Math.max(shortwaveRadiation!.max ?? 0, 1) + 10]}
          />
        )}
        {showGlobalTiltedIrradiance && (
          // 傾斜面日射量は日射量と同じ単位(W/m²)だが値の水準が変わるため、
          // 独立した軸にする（他の系列と同じ方針）。
          <YAxis
            yAxisId="globalTiltedIrradiance"
            hide
            domain={[0, Math.max(globalTiltedIrradiance!.max ?? 0, 1) + 10]}
          />
        )}
        {showSnowDepth && (
          // 積雪の深さは m 単位で降雪量（cm）とスケールが違うので、独立した軸にする。
          <YAxis
            yAxisId="snowDepth"
            hide
            domain={[0, Math.max(snowDepth!.max ?? 0, 1) + 1]}
          />
        )}
        <Tooltip
          // スマホのタップで狙った時間を押しにくいという声を受け、反応した位置を
          // 示す縦線を既定の細い線から太い半透明の帯に変える。実際に反応する
          // 時刻（最も近いデータ点）自体は変えず、見た目の分かりやすさだけを
          // 上げる（Issue #752）。
          cursor={{ stroke: colors.grid, strokeWidth: 24, strokeOpacity: 0.35 }}
          formatter={(v: number, name: string) => {
            const unit =
              name === "気温"
                ? temperatureUnit
                : name === "上空の気温(80m)"
                  ? temperature80m?.unit
                  : name === "上空の気温(120m)"
                    ? temperature120m?.unit
                    : name === "上空の気温(180m)"
                      ? temperature180m?.unit
                  : name === "1000hPaの気温"
                    ? temperature1000hPa?.unit
                  : name === "925hPaの気温"
                    ? temperature925hPa?.unit
                  : name === "850hPaの気温"
                    ? temperature850hPa?.unit
                  : name === "700hPaの気温"
                    ? temperature700hPa?.unit
                  : name === "600hPaの気温"
                    ? temperature600hPa?.unit
                  : name === "500hPaの気温"
                    ? temperature500hPa?.unit
                  : name === "400hPaの気温"
                    ? temperature400hPa?.unit
                  : name === "300hPaの気温"
                    ? temperature300hPa?.unit
                  : name === "200hPaの気温"
                    ? temperature200hPa?.unit
                  : name === "凍結高度"
                    ? freezingLevel?.unit
                  : name === "700hPaの高度"
                    ? geopotentialHeight700hPa?.unit
                  : name === "600hPaの高度"
                    ? geopotentialHeight600hPa?.unit
                  : name === "500hPaの高度"
                    ? geopotentialHeight500hPa?.unit
                  : name === "400hPaの高度"
                    ? geopotentialHeight400hPa?.unit
                  : name === "300hPaの高度"
                    ? geopotentialHeight300hPa?.unit
                  : name === "200hPaの高度"
                    ? geopotentialHeight200hPa?.unit
                  : name === "土の温度(地表)"
                    ? soilTemperature0cm?.unit
                  : name === "土の温度(6cm)"
                    ? soilTemperature6cm?.unit
                  : name === "土の温度(18cm)"
                    ? soilTemperature18cm?.unit
                  : name === "土の温度(54cm)"
                    ? soilTemperature54cm?.unit
                  : name === "土の水分量(表層)"
                    ? soilMoisture?.unit
                  : name === "体感温度"
                    ? apparentTemperature?.unit
                  : name === "露点温度"
                    ? dewPoint?.unit
                  : name === "湿球温度"
                    ? wetBulbTemperature?.unit
                  : name === "飽差(VPD)"
                    ? vaporPressureDeficit?.unit
                    : name === "湿度"
                    ? humidity?.unit
                    : name === "700hPaの湿度"
                    ? humidity700hPa?.unit
                    : name === "600hPaの湿度"
                    ? humidity600hPa?.unit
                    : name === "500hPaの湿度"
                    ? humidity500hPa?.unit
                    : name === "400hPaの湿度"
                    ? humidity400hPa?.unit
                    : name === "300hPaの湿度"
                    ? humidity300hPa?.unit
                    : name === "850hPaの湿度"
                    ? humidity850hPa?.unit
                    : name === "925hPaの湿度"
                    ? humidity925hPa?.unit
                    : name === "可降水量"
                    ? precipitableWater?.unit
                    : name === "雨量"
                      ? rain?.unit
                      : name === "にわか雨量"
                        ? showers?.unit
                        : name === "降雪量"
                        ? snowUnit
                        : name === "降水確率"
                          ? precipitationProbability?.unit
                          : name === "蒸発散量"
                            ? evapotranspiration?.unit
                          : name === "気圧"
                            ? pressure?.unit
                            : name === "海面気圧"
                              ? seaLevelPressure?.unit
                            : name === "雲量"
                              ? cloudCover?.unit
                              : name === "雲量(低層)"
                                ? cloudCoverLow?.unit
                                : name === "雲量(中層)"
                                  ? cloudCoverMid?.unit
                                  : name === "雲量(高層)"
                                    ? cloudCoverHigh?.unit
                                    : name === "対流抑制(CIN)"
                                      ? convectiveInhibition?.unit
                                      : name === "Lifted Index"
                                        ? liftedIndex?.unit
                                        : name === "境界層の高さ"
                                          ? boundaryLayerHeight?.unit
                              : name === "風速"
                                ? windSpeed?.unit
                                : name === "風向き"
                                  ? windDirection?.unit
                                  : name === "瞬間風速"
                                    ? windGusts?.unit
                                    : name === "700hPaの風速"
                                      ? windSpeed700hPa?.unit
                                      : name === "700hPaの風向き"
                                        ? windDirection700hPa?.unit
                                      : name === "600hPaの風速"
                                        ? windSpeed600hPa?.unit
                                        : name === "600hPaの風向き"
                                          ? windDirection600hPa?.unit
                                      : name === "500hPaの風速"
                                        ? windSpeed500hPa?.unit
                                        : name === "500hPaの風向き"
                                          ? windDirection500hPa?.unit
                                      : name === "400hPaの風速"
                                        ? windSpeed400hPa?.unit
                                        : name === "400hPaの風向き"
                                          ? windDirection400hPa?.unit
                                      : name === "300hPaの風速"
                                        ? windSpeed300hPa?.unit
                                        : name === "300hPaの風向き"
                                          ? windDirection300hPa?.unit
                                      : name === "200hPaの風速"
                                        ? windSpeed200hPa?.unit
                                        : name === "200hPaの風向き"
                                          ? windDirection200hPa?.unit
                                    : name === "上空の風速"
                                    ? upperWindSpeed?.unit
                                    : name === "上空の風向き"
                                      ? upperWindDirection?.unit
                                      : name === "上空の風速(80m)"
                                        ? upperWindSpeed80m?.unit
                                        : name === "上空の風向き(80m)"
                                          ? upperWindDirection80m?.unit
                                        : name === "上空の風速(120m)"
                                          ? upperWindSpeed120m?.unit
                                          : name === "上空の風向き(120m)"
                                            ? upperWindDirection120m?.unit
                                          : name === "上空の風速(180m)"
                                            ? upperWindSpeed180m?.unit
                                            : name === "上空の風向き(180m)"
                                              ? upperWindDirection180m?.unit
                                        : name === "925hPaの風速"
                                          ? windSpeed925hPa?.unit
                                          : name === "925hPaの風向き"
                                            ? windDirection925hPa?.unit
                                        : name === "視程"
                                          ? visibility?.unit
                                          : name === "積雪の深さ"
                                            ? snowDepth?.unit
                                            : name === "日照時間"
                                              ? "分"
                                              : name === "日射量"
                                                ? shortwaveRadiation?.unit
                                                : name === "傾斜面日射量(発電目安)"
                                                  ? globalTiltedIrradiance?.unit
                                                  : uvIndex?.unit;
            // 風向き系列は度数(°)だけだとパッと見て分からないという声を受け、
            // 短い方位表記(N/NNE/...)を添える（Issue #437）。度数の値自体は変えない。
            const abbreviation = WIND_DIRECTION_SERIES_NAMES.has(name)
              ? ` (${compassAbbreviation(v)})`
              : "";
            return [`${v}${unit ?? ""}${abbreviation}`, name];
          }}
        />
        <Legend
          content={(props) => (
            <WrappingLegend
              payload={props.payload as LegendPayloadEntry[] | undefined}
              isNarrow={isNarrow}
              color={colors.tick}
            />
          )}
        />
        <Line
          yAxisId="temperature"
          type="monotone"
          dataKey="temperature"
          stroke={colors.temperature}
          strokeWidth={temperatureLineWidth}
          dot={false}
          // スマホのタップで狙った時間を押しにくいという声を受け、タップした
          // 位置に出る点を既定より大きくし、どこに反応したか分かりやすくする
          // （Issue #752）。当たり判定自体（最も近い時刻への反応）は変えない。
          activeDot={{ r: 7 }}
          isAnimationActive={false}
          name="気温"
        />
        {showTemperature80m && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature80m"
            stroke="#4263eb"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="5 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="上空の気温(80m)"
            connectNulls
          />
        )}
        {showTemperature120m && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature120m"
            stroke="#5c940d"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="5 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="上空の気温(120m)"
            connectNulls
          />
        )}
        {showTemperature180m && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature180m"
            stroke="#ae3ec9"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="5 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="上空の気温(180m)"
            connectNulls
          />
        )}
        {showTemperature1000hPa && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature1000hPa"
            stroke="#f08c00"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="3 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="1000hPaの気温"
            connectNulls
          />
        )}
        {showTemperature925hPa && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature925hPa"
            stroke="#1c7ed6"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="3 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="925hPaの気温"
            connectNulls
          />
        )}
        {showTemperature850hPa && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature850hPa"
            stroke="#9c2b6e"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="3 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="850hPaの気温"
            connectNulls
          />
        )}
        {showTemperature700hPa && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature700hPa"
            stroke="#fab005"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="3 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="700hPaの気温"
            connectNulls
          />
        )}
        {showTemperature600hPa && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature600hPa"
            stroke="#9c36b5"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="3 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="600hPaの気温"
            connectNulls
          />
        )}
        {showTemperature500hPa && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature500hPa"
            stroke="#e8590c"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="3 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="500hPaの気温"
            connectNulls
          />
        )}
        {showTemperature400hPa && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature400hPa"
            stroke="#1864ab"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="3 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="400hPaの気温"
            connectNulls
          />
        )}
        {showTemperature300hPa && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature300hPa"
            stroke="#087f5b"
            strokeDasharray="3 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="300hPaの気温"
            connectNulls
          />
        )}
        {showTemperature200hPa && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="temperature200hPa"
            stroke="#be4bdb"
            strokeDasharray="3 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="200hPaの気温"
            connectNulls
          />
        )}
        {showFreezingLevel && (
          <Line
            yAxisId="freezingLevel"
            type="monotone"
            dataKey="freezingLevel"
            stroke="#4263eb"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="凍結高度"
            connectNulls
          />
        )}
        {showGeopotentialHeight700hPa && (
          <Line
            yAxisId="geopotentialHeight700hPa"
            type="monotone"
            dataKey="geopotentialHeight700hPa"
            stroke="#7c2d12"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="700hPaの高度"
            connectNulls
          />
        )}
        {showGeopotentialHeight600hPa && (
          <Line
            yAxisId="geopotentialHeight600hPa"
            type="monotone"
            dataKey="geopotentialHeight600hPa"
            stroke="#9a3412"
            strokeDasharray="2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="600hPaの高度"
            connectNulls
          />
        )}
        {showGeopotentialHeight500hPa && (
          <Line
            yAxisId="geopotentialHeight500hPa"
            type="monotone"
            dataKey="geopotentialHeight500hPa"
            stroke="#c2410c"
            strokeDasharray="6 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="500hPaの高度"
            connectNulls
          />
        )}
        {showGeopotentialHeight400hPa && (
          <Line
            yAxisId="geopotentialHeight400hPa"
            type="monotone"
            dataKey="geopotentialHeight400hPa"
            stroke="#ea580c"
            strokeDasharray="1 3"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="400hPaの高度"
            connectNulls
          />
        )}
        {showGeopotentialHeight300hPa && (
          <Line
            yAxisId="geopotentialHeight300hPa"
            type="monotone"
            dataKey="geopotentialHeight300hPa"
            stroke="#fb923c"
            strokeDasharray="8 2 2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="300hPaの高度"
            connectNulls
          />
        )}
        {showGeopotentialHeight200hPa && (
          <Line
            yAxisId="geopotentialHeight200hPa"
            type="monotone"
            dataKey="geopotentialHeight200hPa"
            stroke="#fdba74"
            strokeDasharray="4 2 1 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="200hPaの高度"
            connectNulls
          />
        )}
        {showSoilTemperature0cm && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="soilTemperature0cm"
            stroke="#8d6e63"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="1 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="土の温度(地表)"
            connectNulls
          />
        )}
        {showSoilTemperature6cm && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="soilTemperature6cm"
            stroke="#2f9e44"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="1 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="土の温度(6cm)"
            connectNulls
          />
        )}
        {showSoilTemperature18cm && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="soilTemperature18cm"
            stroke="#c1440e"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="1 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="土の温度(18cm)"
            connectNulls
          />
        )}
        {showSoilTemperature54cm && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="soilTemperature54cm"
            stroke="#6f4518"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="1 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="土の温度(54cm)"
            connectNulls
          />
        )}
        {showSoilMoisture && (
          <Line
            yAxisId="soilMoisture"
            type="monotone"
            dataKey="soilMoisture"
            stroke={SECONDARY_SERIES_COLOR.soilMoisture}
            strokeDasharray="2 2"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="土の水分量(表層)"
          />
        )}
        {showApparentTemperature && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="apparentTemperature"
            stroke={colors.apparentTemperature}
            strokeDasharray="4 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="体感温度"
          />
        )}
        {showDewPoint && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="dewPoint"
            stroke="#20c997"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="2 3"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="露点温度"
            connectNulls
          />
        )}
        {showWetBulbTemperature && (
          <Line
            yAxisId="temperature"
            type="monotone"
            dataKey="wetBulbTemperature"
            stroke="#e8590c"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeDasharray="6 2"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="湿球温度"
            connectNulls
          />
        )}
        {showVaporPressureDeficit && (
          <Line
            yAxisId="vaporPressureDeficit"
            type="monotone"
            dataKey="vaporPressureDeficit"
            stroke="#d6336c"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="飽差(VPD)"
            connectNulls
          />
        )}
        {showHumidity && (
          <Line
            yAxisId="humidity"
            type="monotone"
            dataKey="humidity"
            stroke="#2c7be2"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="湿度"
          />
        )}
        {showHumidity700hPa && (
          <Line
            yAxisId="humidity700hPa"
            type="monotone"
            dataKey="humidity700hPa"
            stroke="#339af0"
            strokeDasharray="2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="700hPaの湿度"
            connectNulls
          />
        )}
        {showHumidity600hPa && (
          <Line
            yAxisId="humidity600hPa"
            type="monotone"
            dataKey="humidity600hPa"
            stroke="#4dabf7"
            strokeDasharray="6 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="600hPaの湿度"
            connectNulls
          />
        )}
        {showHumidity500hPa && (
          <Line
            yAxisId="humidity500hPa"
            type="monotone"
            dataKey="humidity500hPa"
            stroke="#228be6"
            strokeDasharray="1 3"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="500hPaの湿度"
            connectNulls
          />
        )}
        {showHumidity400hPa && (
          <Line
            yAxisId="humidity400hPa"
            type="monotone"
            dataKey="humidity400hPa"
            stroke="#1971c2"
            strokeDasharray="8 2 2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="400hPaの湿度"
            connectNulls
          />
        )}
        {showHumidity300hPa && (
          <Line
            yAxisId="humidity300hPa"
            type="monotone"
            dataKey="humidity300hPa"
            stroke="#1864ab"
            strokeDasharray="3 1 1 1"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="300hPaの湿度"
            connectNulls
          />
        )}
        {showHumidity850hPa && (
          <Line
            yAxisId="humidity850hPa"
            type="monotone"
            dataKey="humidity850hPa"
            stroke="#1c7ed6"
            strokeDasharray="5 2 1 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="850hPaの湿度"
            connectNulls
          />
        )}
        {showHumidity925hPa && (
          <Line
            yAxisId="humidity925hPa"
            type="monotone"
            dataKey="humidity925hPa"
            stroke={SECONDARY_SERIES_COLOR.humidity925hPa}
            strokeDasharray="4 1 2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="925hPaの湿度"
            connectNulls
          />
        )}
        {showPrecipitableWater && (
          <Line
            yAxisId="precipitableWater"
            type="monotone"
            dataKey="precipitableWater"
            stroke={SECONDARY_SERIES_COLOR.precipitableWater}
            strokeDasharray="4 4"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="可降水量"
            connectNulls
          />
        )}
        {rain && (
          // 気温・湿度よりスケールが小さく見えにくいという声があったため、線を太くする。
          <Line
            yAxisId="precipitation"
            type="monotone"
            dataKey="rain"
            stroke="#12b886"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={3}
            dot={false}
            isAnimationActive={false}
            name="雨量"
          />
        )}
        {showers && (
          // まとまった雨（rain）と見分けやすいよう、暖色にする（Issue #607）。
          <Line
            yAxisId="precipitation"
            type="monotone"
            dataKey="showers"
            stroke="#fd7e14"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={3}
            dot={false}
            isAnimationActive={false}
            name="にわか雨量"
          />
        )}
        {snow && (
          <Line
            yAxisId="precipitation"
            type="monotone"
            dataKey="snow"
            stroke="#4dabf7"
            strokeDasharray="2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={3}
            dot={false}
            isAnimationActive={false}
            name="降雪量"
          />
        )}
        {showSnowDepth && (
          <Line
            yAxisId="snowDepth"
            type="monotone"
            dataKey="snowDepth"
            stroke="#364fc7"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="積雪の深さ"
            connectNulls
          />
        )}
        {showPrecipitationProbability && (
          <Line
            yAxisId="precipitationProbability"
            type="monotone"
            dataKey="precipitationProbability"
            stroke="#748ffc"
            strokeDasharray="6 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="降水確率"
            connectNulls
          />
        )}
        {showEvapotranspiration && (
          <Line
            yAxisId="evapotranspiration"
            type="monotone"
            dataKey="evapotranspiration"
            stroke="#099268"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="蒸発散量"
            connectNulls
          />
        )}
        {showPressure && (
          <Line
            yAxisId="pressure"
            type="monotone"
            dataKey="pressure"
            stroke="#495057"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="気圧"
            connectNulls
          />
        )}
        {showSeaLevelPressure && (
          <Line
            yAxisId="pressure"
            type="monotone"
            dataKey="seaLevelPressure"
            stroke="#5f3dc4"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="海面気圧"
            connectNulls
          />
        )}
        {showCloudCover && (
          <Line
            yAxisId="cloudCover"
            type="monotone"
            dataKey="cloudCover"
            stroke="#868e96"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="雲量"
            connectNulls
          />
        )}
        {showCloudCoverLow && (
          <Line
            yAxisId="cloudCover"
            type="monotone"
            dataKey="cloudCoverLow"
            stroke="#5c7cfa"
            strokeDasharray="2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="雲量(低層)"
            connectNulls
          />
        )}
        {showCloudCoverMid && (
          <Line
            yAxisId="cloudCover"
            type="monotone"
            dataKey="cloudCoverMid"
            stroke="#adb5bd"
            strokeDasharray="6 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="雲量(中層)"
            connectNulls
          />
        )}
        {showCloudCoverHigh && (
          <Line
            yAxisId="cloudCover"
            type="monotone"
            dataKey="cloudCoverHigh"
            stroke="#343a40"
            strokeDasharray="1 3"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="雲量(高層)"
            connectNulls
          />
        )}
        {showConvectiveInhibition && (
          <Line
            yAxisId="convectiveInhibition"
            type="monotone"
            dataKey="convectiveInhibition"
            stroke="#862e9c"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="対流抑制(CIN)"
            connectNulls
          />
        )}
        {showLiftedIndex && (
          <Line
            yAxisId="liftedIndex"
            type="monotone"
            dataKey="liftedIndex"
            stroke="#f06595"
            strokeDasharray="2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="Lifted Index"
          />
        )}
        {showBoundaryLayerHeight && (
          <Line
            yAxisId="boundaryLayerHeight"
            type="monotone"
            dataKey="boundaryLayerHeight"
            stroke="#099268"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="境界層の高さ"
            connectNulls
          />
        )}
        {/* 風速はかつて雨量と同じ色（#12b886）で重なると見分けがつかなかったため別の色にした（Issue #334）。 */}
        {showWindSpeed && (
          <Line
            yAxisId="windSpeed"
            type="monotone"
            dataKey="windSpeed"
            stroke="#e64980"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="風速"
            connectNulls
          />
        )}
        {showWindDirection && (
          <Line
            yAxisId="windDirection"
            type="monotone"
            dataKey="windDirection"
            stroke="#0ca678"
            strokeDasharray="2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="風向き"
            connectNulls
          />
        )}
        {showWindGusts && (
          <Line
            yAxisId="windGusts"
            type="monotone"
            dataKey="windGusts"
            stroke="#f76707"
            strokeDasharray="6 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="瞬間風速"
            connectNulls
          />
        )}
        {showWindSpeed700hPa && (
          <Line
            yAxisId="windSpeed700hPa"
            type="monotone"
            dataKey="windSpeed700hPa"
            stroke="#c92a2a"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="700hPaの風速"
            connectNulls
          />
        )}
        {showWindDirection700hPa && (
          <Line
            yAxisId="windDirection700hPa"
            type="monotone"
            dataKey="windDirection700hPa"
            stroke="#5c7cfa"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="700hPaの風向き"
            connectNulls
          />
        )}
        {showWindSpeed600hPa && (
          <Line
            yAxisId="windSpeed600hPa"
            type="monotone"
            dataKey="windSpeed600hPa"
            stroke="#2f9e44"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="600hPaの風速"
            connectNulls
          />
        )}
        {showWindDirection600hPa && (
          <Line
            yAxisId="windDirection600hPa"
            type="monotone"
            dataKey="windDirection600hPa"
            stroke="#1971c2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="600hPaの風向き"
            connectNulls
          />
        )}
        {showWindSpeed500hPa && (
          <Line
            yAxisId="windSpeed500hPa"
            type="monotone"
            dataKey="windSpeed500hPa"
            stroke="#e8590c"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="500hPaの風速"
            connectNulls
          />
        )}
        {showWindDirection500hPa && (
          <Line
            yAxisId="windDirection500hPa"
            type="monotone"
            dataKey="windDirection500hPa"
            stroke="#4c6ef5"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="500hPaの風向き"
            connectNulls
          />
        )}
        {showWindSpeed400hPa && (
          <Line
            yAxisId="windSpeed400hPa"
            type="monotone"
            dataKey="windSpeed400hPa"
            stroke="#1864ab"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="400hPaの風速"
            connectNulls
          />
        )}
        {showWindDirection400hPa && (
          <Line
            yAxisId="windDirection400hPa"
            type="monotone"
            dataKey="windDirection400hPa"
            stroke="#f08c00"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="400hPaの風向き"
            connectNulls
          />
        )}
        {showWindSpeed300hPa && (
          <Line
            yAxisId="windSpeed300hPa"
            type="monotone"
            dataKey="windSpeed300hPa"
            stroke="#087f5b"
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="300hPaの風速"
            connectNulls
          />
        )}
        {showWindDirection300hPa && (
          <Line
            yAxisId="windDirection300hPa"
            type="monotone"
            dataKey="windDirection300hPa"
            stroke="#e8590c"
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="300hPaの風向き"
            connectNulls
          />
        )}
        {showWindSpeed200hPa && (
          <Line
            yAxisId="windSpeed200hPa"
            type="monotone"
            dataKey="windSpeed200hPa"
            stroke="#5f3dc4"
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="200hPaの風速"
            connectNulls
          />
        )}
        {showWindDirection200hPa && (
          <Line
            yAxisId="windDirection200hPa"
            type="monotone"
            dataKey="windDirection200hPa"
            stroke="#2b8a3e"
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="200hPaの風向き"
            connectNulls
          />
        )}
        {showUpperWindSpeed && (
          <Line
            yAxisId="upperWindSpeed"
            type="monotone"
            dataKey="upperWindSpeed"
            stroke="#7048e8"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="上空の風速"
            connectNulls
          />
        )}
        {showUpperWindDirection && (
          <Line
            yAxisId="upperWindDirection"
            type="monotone"
            dataKey="upperWindDirection"
            stroke="#1864ab"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="上空の風向き"
            connectNulls
          />
        )}
        {showUpperWindSpeed80m && (
          <Line
            yAxisId="upperWindSpeed80m"
            type="monotone"
            dataKey="upperWindSpeed80m"
            stroke="#9c36b5"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="上空の風速(80m)"
            connectNulls
          />
        )}
        {showUpperWindDirection80m && (
          <Line
            yAxisId="upperWindDirection80m"
            type="monotone"
            dataKey="upperWindDirection80m"
            stroke="#0c8599"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="上空の風向き(80m)"
            connectNulls
          />
        )}
        {showUpperWindSpeed120m && (
          <Line
            yAxisId="upperWindSpeed120m"
            type="monotone"
            dataKey="upperWindSpeed120m"
            stroke="#2b8a3e"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="上空の風速(120m)"
            connectNulls
          />
        )}
        {showUpperWindDirection120m && (
          <Line
            yAxisId="upperWindDirection120m"
            type="monotone"
            dataKey="upperWindDirection120m"
            stroke="#495057"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="上空の風向き(120m)"
            connectNulls
          />
        )}
        {showUpperWindSpeed180m && (
          <Line
            yAxisId="upperWindSpeed180m"
            type="monotone"
            dataKey="upperWindSpeed180m"
            stroke="#e8590c"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="上空の風速(180m)"
            connectNulls
          />
        )}
        {showUpperWindDirection180m && (
          <Line
            yAxisId="upperWindDirection180m"
            type="monotone"
            dataKey="upperWindDirection180m"
            stroke="#d6336c"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="上空の風向き(180m)"
            connectNulls
          />
        )}
        {showWindSpeed925hPa && (
          <Line
            yAxisId="windSpeed925hPa"
            type="monotone"
            dataKey="windSpeed925hPa"
            stroke="#f06595"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="925hPaの風速"
            connectNulls
          />
        )}
        {showWindDirection925hPa && (
          <Line
            yAxisId="windDirection925hPa"
            type="monotone"
            dataKey="windDirection925hPa"
            stroke="#0b7285"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            strokeDasharray="4 2"
            dot={false}
            isAnimationActive={false}
            name="925hPaの風向き"
            connectNulls
          />
        )}
        {showUvIndex && (
          <Line
            yAxisId="uvIndex"
            type="monotone"
            dataKey="uvIndex"
            stroke="#ffd43b"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="紫外線指数"
            connectNulls
          />
        )}
        {showShortwaveRadiation && (
          <Line
            yAxisId="shortwaveRadiation"
            type="monotone"
            dataKey="shortwaveRadiation"
            stroke="#fd7e14"
            strokeDasharray="2 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="日射量"
            connectNulls
          />
        )}
        {showGlobalTiltedIrradiance && (
          <Line
            yAxisId="globalTiltedIrradiance"
            type="monotone"
            dataKey="globalTiltedIrradiance"
            stroke="#d9480f"
            strokeDasharray="6 2"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="傾斜面日射量(発電目安)"
            connectNulls
          />
        )}
        {showSunshineDuration && (
          <Line
            yAxisId="sunshineDuration"
            type="monotone"
            dataKey="sunshineDuration"
            stroke="#f59f00"
            strokeDasharray="1 3"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="日照時間"
            connectNulls
          />
        )}
        {showVisibility && (
          <Line
            yAxisId="visibility"
            type="monotone"
            dataKey="visibility"
            stroke="#1098ad"
            strokeDasharray="4 4"
            strokeOpacity={isDay === false ? 0.72 : 1}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            name="視程"
            connectNulls
          />
        )}
      </LineChart>
    </ResponsiveContainer>
    </>
  );
}
