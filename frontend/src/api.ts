// API のベース URL。VITE_API_BASE を指定すればそれを最優先で使う。
//
// 未指定のとき:
// - 開発（dev サーバー）は "/api"。vite.config.ts のプロキシが本番へ中継する。
//   本番 API Gateway の CORS 有無に関わらずローカルで動く。
// - 本番ビルドは API Gateway を直接叩く。ブラウザから叩くので API 側の
//   CORS が要る（infra/apigateway.tf。apply 済みが前提）。
const PROD_API = "https://9sa9pqvlsc.execute-api.ap-northeast-1.amazonaws.com";
const API_BASE =
  import.meta.env.VITE_API_BASE ?? (import.meta.env.DEV ? "/api" : PROD_API);

// /weather/series のレスポンス。系列ごとに unit と min/max を持つ。
export type Series = {
  label: string;
  unit: string;
  values: (number | null)[];
  min: number | null;
  max: number | null;
};

export type HourlyCondition = { code: number; description: string };

export type SeriesResponse = {
  location_name: string;
  prefecture_name: string;
  city_name: string;
  prefecture_name_romaji: string;
  city_name_romaji: string;
  fetched_at: string;
  fetched_at_display: string;
  timestamps: string[];
  conditions: HourlyCondition[];
  daily_summary: string;
  daily_condition: HourlyCondition | null;
  thunderstorm_hours: string[];
  night_hours: string[];
  cape_peak: { time: string; value: number } | null;
  wind_speed_peak: { time: string; value: number } | null;
  wind_gusts_peak: { time: string; value: number } | null;
  temperature_peak: { time: string; value: number } | null;
  temperature_trough: { time: string; value: number } | null;
  apparent_temperature_peak: { time: string; value: number } | null;
  apparent_temperature_trough: { time: string; value: number } | null;
  shortwave_radiation_peak: { time: string; value: number } | null;
  series: Series[];
  coordinates: { latitude: number; longitude: number };
};

// /weather のレスポンス。現在値の表示に使うのは temperature と sunrise/sunset のみ。
export type WeatherResponse = {
  temperature: { value: number; unit: string };
  apparent_temperature: { value: number; unit: string };
  apparent_temperature_max: { value: number; unit: string };
  apparent_temperature_min: { value: number; unit: string };
  apparent_temperature_mean: { value: number; unit: string };
  // 実 API での応答未確認の項目。取れないときは value が null になるので、
  // 表示側で必ず null を扱う。
  temperature_80m: { value: number | null; unit: string };
  temperature_120m: { value: number | null; unit: string };
  temperature_180m: { value: number | null; unit: string };
  temperature_aloft: { value: number | null; unit: string };
  temperature_diff_ground_aloft: { value: number | null; unit: string };
  temperature_max: { value: number; unit: string; date: string };
  temperature_min: { value: number; unit: string; date: string };
  temperature_mean: { value: number; unit: string };
  // 稀に null になることがある（Humidity.tsx 参照）。
  humidity: { value: number | null; unit: string };
  humidity_max: { value: number; unit: string };
  humidity_min: { value: number; unit: string };
  humidity_mean: { value: number; unit: string };
  // 実 API での応答未確認の項目。取れないときは value が null になるので、
  // 表示側で必ず null を扱う。
  humidity_aloft: { value: number | null; unit: string };
  humidity_diff_ground_aloft: { value: number | null; unit: string };
  // 実 API での応答未確認の項目（humidity_aloft と同じ方針）。取れないときは
  // value が null になるので、表示側で必ず null を扱う。
  humidity_aloft_925hpa: { value: number | null; unit: string };
  dew_point: { value: number; unit: string };
  vapor_pressure_deficit: { value: number; unit: string };
  wet_bulb_temperature: { value: number; unit: string };
  soil_temperature: { value: number; unit: string };
  // 実 API での応答未確認の項目（PR #279 のレビュー参照）。取れないときは
  // value が null になるので、表示側で必ず null を扱う。
  soil_temperature_deep: { value: number | null; unit: string };
  // 実 API での応答未確認の項目（soil_temperature_deep と同じ方針）。取れないときは
  // value が null になるので、表示側で必ず null を扱う。
  soil_temperature_deeper: { value: number | null; unit: string };
  // 実 API での応答未確認の項目（soil_temperature_deep / soil_temperature_deeper と同じ方針）。
  // 取れないときは value が null になるので、表示側で必ず null を扱う。
  soil_temperature_deepest: { value: number | null; unit: string };
  soil_moisture: { value: number; unit: string };
  // 実 API での応答未確認の項目（PR #267 のレビュー参照）。取れないときは
  // value が null になるので、表示側で必ず null を扱う。
  soil_moisture_deep: { value: number | null; unit: string };
  // 実 API での応答未確認の項目（soil_moisture_deep と同じ方針）。取れないときは
  // value が null になるので、表示側で必ず null を扱う。
  soil_moisture_deeper: { value: number | null; unit: string };
  // 実 API での応答未確認の項目（soil_moisture_deep / soil_moisture_deeper と同じ方針）。
  // 取れないときは value が null になるので、表示側で必ず null を扱う。
  soil_moisture_deepest: { value: number | null; unit: string };
  // 実 API での応答未確認の項目（soil_moisture_deep / soil_moisture_deeper /
  // soil_moisture_deepest と同じ方針）。取れないときは value が null になるので、
  // 表示側で必ず null を扱う。
  soil_moisture_bedrock: { value: number | null; unit: string };
  pressure: { value: number; unit: string };
  sea_level_pressure: { value: number; unit: string };
  cloud_cover: { value: number; unit: string };
  cloud_cover_low: { value: number; unit: string };
  cloud_cover_mid: { value: number; unit: string };
  cloud_cover_high: { value: number; unit: string };
  visibility: { value: number; unit: string };
  freezing_level_height: { value: number; unit: string };
  snow_depth: { value: number; unit: string };
  uv_index: { value: number; unit: string };
  uv_index_max: { value: number; unit: string };
  // 実 API での応答未確認の項目（app/weather.py のコメント参照）。取れないときは
  // value が null になるので、表示側で必ず null を扱う。
  uv_index_clear_sky_max: { value: number | null; unit: string };
  precipitation: { value: number; unit: string };
  precipitation_probability: { value: number; unit: string; date: string };
  // 実 API での応答未確認の項目（PR #386 のレビュー参照）。取れないときは
  // value が null になるので、表示側で必ず null を扱う。
  precipitation_probability_mean: { value: number | null; unit: string };
  precipitation_probability_min: { value: number | null; unit: string };
  precipitation_hours: { value: number; unit: string };
  precipitation_sum: { value: number; unit: string };
  // 前日の降水量との比較用。別リクエストで取得するため値自体は null になり
  // 得ない想定だが、丸め関数は他の降水量項目と同じく null を素通りさせる
  // 実装になっている（app/weather.py の _round_precipitation 参照）。
  precipitation_sum_yesterday: { value: number; unit: string };
  rain_sum: { value: number; unit: string };
  showers_sum: { value: number; unit: string };
  snowfall_sum: { value: number; unit: string };
  rain: { value: number; unit: string };
  showers: { value: number; unit: string };
  snowfall: { value: number; unit: string };
  solar_radiation: { value: number; unit: string };
  solar_radiation_direct: { value: number; unit: string };
  solar_radiation_diffuse: { value: number; unit: string };
  solar_radiation_direct_normal: { value: number | null; unit: string };
  solar_radiation_sum: { value: number; unit: string };
  wind_speed: { value: number; unit: string };
  wind_direction: { value: number; unit: string; compass: string; abbreviation: string };
  wind_direction_dominant: { value: number; unit: string; compass: string; abbreviation: string };
  // 実 API での応答未確認の項目（temperature_80m と同じ方針）。取れないときは
  // value が null になるので、表示側で必ず null を扱う。
  wind_speed_80m: { value: number | null; unit: string };
  wind_direction_80m: {
    value: number | null;
    unit: string;
    compass: string | null;
    abbreviation: string | null;
  };
  // 実 API での応答未確認の項目（wind_speed_80m / wind_direction_80m と同じ方針）。
  wind_speed_120m: { value: number | null; unit: string };
  wind_direction_120m: {
    value: number | null;
    unit: string;
    compass: string | null;
    abbreviation: string | null;
  };
  wind_speed_180m: { value: number | null; unit: string };
  wind_direction_180m: {
    value: number | null;
    unit: string;
    compass: string | null;
    abbreviation: string | null;
  };
  wind_speed_max: { value: number; unit: string };
  wind_gusts: { value: number; unit: string };
  wind_gusts_max: { value: number; unit: string };
  sunrise: string;
  sunset: string;
  sunshine_duration: { value: number; unit: string };
  evapotranspiration: { value: number; unit: string };
  daylight_duration: { value: number; unit: string };
  condition: { code: number; description: string; description_en: string; sentence: string };
  tomorrow: {
    date: string;
    condition: { code: number; description: string; description_en: string };
    temperature_max: { value: number; unit: string };
    temperature_min: { value: number; unit: string };
    precipitation_probability_max: { value: number; unit: string };
  };
  is_day: boolean;
  observed_at: string;
  observed_at_display_ja: string;
  location_name: string;
  prefecture_name: string;
  city_name: string;
  prefecture_name_romaji: string;
  city_name_romaji: string;
  elevation: { value: number; unit: string };
  // 海外の友人と時間の話をするときにUTCとの差を知りたいという声を受けて
  // 追加された（Issue #772）。データには既にあったが画面にはまだ出ていなかった
  // ため表示を追加する（Issue #790）。
  timezone: { name: string; abbreviation: string; utc_offset_seconds: number };
};

export async function fetchSeries(): Promise<SeriesResponse> {
  const res = await fetch(`${API_BASE}/weather/series`);
  if (!res.ok) {
    throw new Error(`API returned ${res.status}`);
  }
  return res.json();
}

export async function fetchWeather(): Promise<WeatherResponse> {
  const res = await fetch(`${API_BASE}/weather`);
  if (!res.ok) {
    throw new Error(`API returned ${res.status}`);
  }
  return res.json();
}
