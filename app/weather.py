"""Open-Meteo から天気を取得し、API レスポンスの形に整える。

取得（fetch_forecast）と整形（format_forecast）を分けてある。
整形はネットワークに触らない純関数なので、スタブ入力だけでテストできる。
CI が赤いとき「外部 API が落ちた」ではなく「コードが壊れた」と読めるようにするため。
"""

from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx

JST = ZoneInfo("Asia/Tokyo")

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# 東京駅付近（千代田区）。題材が固定でよい段階なので定数で持つ。
DEFAULT_LATITUDE = 35.68
DEFAULT_LONGITUDE = 139.76
# 「東京」だけだと大まかすぎるという声を受け、この座標に見合った詳しい地名にする
# （Issue #493）。緯度経度を切り替える複数地点対応ではなく、表示名のみの変更。
# 都道府県と市区町村を別項目で使いたいという声を受け（Issue #517）、
# 2つに分けて持つ。DEFAULT_LOCATION_NAME は後方互換のため、この2つを連結した値。
DEFAULT_PREFECTURE_NAME = "東京都"
DEFAULT_CITY_NAME = "千代田区"
DEFAULT_LOCATION_NAME = DEFAULT_PREFECTURE_NAME + DEFAULT_CITY_NAME

# 海外の友人に天気をシェアするときに使いたいという声を受け、ローマ字表記も
# 返す（Issue #558）。地点が固定のため、都道府県・市区町村名と同じく定数で持つ。
DEFAULT_PREFECTURE_NAME_ROMAJI = "Tokyo"
DEFAULT_CITY_NAME_ROMAJI = "Chiyoda"

# 度数 → 16 方位。北を境界の中心（348.75°〜11.25°）として 22.5° 刻みで割り当てる。
COMPASS_POINTS = [
    "北", "北北東", "北東", "東北東",
    "東", "東南東", "南東", "南南東",
    "南", "南南西", "南西", "西南西",
    "西", "西北西", "北西", "北北西",
]


def _compass_direction(degrees: float) -> str:
    """度数（0〜360）を 16 方位の方角表記に変換する。"""
    index = int((degrees + 11.25) / 22.5) % len(COMPASS_POINTS)
    return COMPASS_POINTS[index]


# 16 方位の短い英字略号。COMPASS_POINTS と同じ並び順・境界。
COMPASS_ABBREVIATIONS = [
    "N", "NNE", "NE", "ENE",
    "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW",
    "W", "WNW", "NW", "NNW",
]


def _compass_abbreviation(degrees: float) -> str:
    """度数（0〜360）を 16 方位の短い略号（N/NNE/...）に変換する。

    日本語の方角表記（北北東など）は画面によっては長すぎるという声があった。
    _compass_direction と同じ境界（北を 348.75°〜11.25° の中心に置く）を使う。
    """
    index = int((degrees + 11.25) / 22.5) % len(COMPASS_ABBREVIATIONS)
    return COMPASS_ABBREVIATIONS[index]


# WMO Weather interpretation codes（Open-Meteo の weather_code）→ 日本語表記。
# https://open-meteo.com/en/docs で定義されているコード表に基づく。
WEATHER_CODES = {
    0: "快晴",
    1: "晴れ",
    2: "薄曇り",
    3: "曇り",
    45: "霧",
    48: "霧（着氷性）",
    51: "霧雨（弱い）",
    53: "霧雨",
    55: "霧雨（強い）",
    56: "霧雨（着氷性・弱い）",
    57: "霧雨（着氷性・強い）",
    61: "雨（弱い）",
    63: "雨",
    65: "雨（強い）",
    66: "雨（着氷性・弱い）",
    67: "雨（着氷性・強い）",
    71: "雪（弱い）",
    73: "雪",
    75: "雪（強い）",
    77: "雪（霧状）",
    80: "にわか雨（弱い）",
    81: "にわか雨",
    82: "にわか雨（強い）",
    85: "にわか雪（弱い）",
    86: "にわか雪（強い）",
    95: "雷雨",
    96: "雷雨（ひょうを伴う・弱い）",
    99: "雷雨（ひょうを伴う・強い）",
}


def _weather_description(code: int) -> str:
    """WMO Weather code を日本語の天気表記に変換する。未知のコードは不明として返す。"""
    return WEATHER_CODES.get(code, "不明")


# WEATHER_CODES の英語版。海外の友人に天気をシェアしたいという声を受けて
# 追加する（Issue #563）。WEATHER_CODES と同じキー（WMO コード）を使う。
WEATHER_CODES_EN = {
    0: "Clear",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Freezing fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Heavy drizzle",
    56: "Light freezing drizzle",
    57: "Heavy freezing drizzle",
    61: "Light rain",
    63: "Rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Light snow",
    73: "Snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Light rain showers",
    81: "Rain showers",
    82: "Heavy rain showers",
    85: "Light snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with light hail",
    99: "Thunderstorm with heavy hail",
}


def _weather_description_en(code: int) -> str:
    """WMO Weather code を英語の短い天気表記に変換する。未知のコードは Unknown。"""
    return WEATHER_CODES_EN.get(code, "Unknown")


def _condition_sentence(
    description: str, temperature: float, wind_speed_kmh: float, wind_compass: str
) -> str:
    """天気の状況を、気温・風も含めた一文にする。

    Condition.tsx の表示が「晴れ」のような単語だけで、気温や風も一緒に知りたい
    という声を受けて追加する（Issue #486）。_weather_description 自体は
    HourlyConditions.tsx など短い語で使う箇所にも使われているため変えない。
    """
    return f"{description}、気温{round(temperature, 1)}°C、{wind_compass}の風 {round(wind_speed_kmh, 1)}km/h"


COORDINATE_PRECISION = 2


def _round_coordinate(value: float) -> float:
    """緯度・経度を小数第2位に丸める。Open-Meteo はグリッドに合わせた長い小数を返すことがある。"""
    return round(value, COORDINATE_PRECISION)


PRESSURE_PRECISION = 2


def _round_pressure(value: float | None) -> float | None:
    """気圧を小数第2位に丸める。

    もう少し細かい桁数で見たいという声を受け、小数第1位から第2位に変更した
    （Issue #665）。欠測（None）はそのまま返す。丸め処理を挟む前は current の
    値をそのまま返しており None でも問題なかったため、丸め処理側で欠測を吸収する。
    """
    return value if value is None else round(value, PRESSURE_PRECISION)


WIND_SPEED_PRECISION = 1


def _round_wind_speed(value: float | None) -> float | None:
    """風速を小数第1位に丸める。気圧と同じく、細かすぎる小数で返ってくることがある。

    欠測（None）はそのまま返す（_round_pressure と同じ方針）。
    """
    return value if value is None else round(value, WIND_SPEED_PRECISION)


HUMIDITY_PRECISION = 1


def _round_humidity(value: float | None) -> float | None:
    """湿度を小数第1位に丸める。他の項目と同じく、桁数が値によってばらつくことがある。

    欠測（None）はそのまま返す（_round_pressure / _round_wind_speed と同じ方針）。
    """
    return value if value is None else round(value, HUMIDITY_PRECISION)


SOIL_MOISTURE_PRECISION = 3


def _round_soil_moisture(value: float | None) -> float | None:
    """土壌水分を小数第3位に丸める。他の項目と同じく、桁数が値によってばらつくことがある。

    欠測（None）はそのまま返す（_round_pressure / _round_wind_speed / _round_humidity
    と同じ方針）。
    """
    return value if value is None else round(value, SOIL_MOISTURE_PRECISION)


VISIBILITY_PRECISION = 0


def _round_visibility(value: float | None) -> float | None:
    """視程を整数mに丸める。現在値表示（Visibility.tsx の formatVisibility）と同じ方針。

    Open-Meteo の hourly の視程は小数点以下の桁数が長くなることがあり、
    グラフのツールチップにそのまま出ると他の項目と桁数が揃わない。
    欠測（None）はそのまま返す（_round_pressure / _round_wind_speed / _round_humidity
    / _round_soil_moisture と同じ方針）。
    """
    return value if value is None else round(value, VISIBILITY_PRECISION)


PRECIPITATION_PRECISION = 1


def _round_precipitation(value: float | None) -> float | None:
    """雨量を小数第1位に丸める。他の項目と同じく、桁数が値によってばらつくことがある。

    グラフのツールチップにそのまま出すと他の項目と桁数が揃わない（_round_visibility
    と同じ経緯）。欠測（None）はそのまま返す（_round_pressure / _round_wind_speed
    / _round_humidity / _round_soil_moisture / _round_visibility と同じ方針）。
    """
    return value if value is None else round(value, PRECIPITATION_PRECISION)


EVAPOTRANSPIRATION_PRECISION = 1


def _round_evapotranspiration(value: float | None) -> float | None:
    """蒸発散量を小数第1位に丸める。他の項目と同じく、桁数が値によってばらつくことがある。

    気温グラフのツールチップにそのまま出すと他の項目と桁数が揃わない
    （_round_visibility / _round_precipitation と同じ経緯）。欠測（None）は
    そのまま返す（_round_pressure 以降の各丸め関数と同じ方針）。
    """
    return value if value is None else round(value, EVAPOTRANSPIRATION_PRECISION)


TEMPERATURE_PRECISION = 1


def _round_temperature(value: float | None) -> float | None:
    """気温系の値（露点温度・湿球温度）を小数第1位に丸める。他の項目と同じく、
    桁数が値によってばらつくことがある。

    気温グラフのツールチップにそのまま出すと他の項目と桁数が揃わない
    （_round_visibility / _round_precipitation と同じ経緯）。欠測（None）は
    そのまま返す（_round_pressure / _round_wind_speed / _round_humidity /
    _round_soil_moisture / _round_visibility / _round_precipitation と同じ方針）。
    """
    return value if value is None else round(value, TEMPERATURE_PRECISION)


def _clamp_uv_index(value: float | None) -> float | None:
    """紫外線指数の下限を0にする。

    Open-Meteo は日の出・日の入り前後の時間帯で、補間によりごく小さい負の値
    （例: -0.05）を返すことがある。紫外線指数は定義上0未満にならないため、
    ここで補正する。欠測（None）はそのまま返す（_round_pressure と同じ方針）。
    """
    return value if value is None else max(value, 0.0)


def _zero_uv_index_at_night(
    values: list[float | None], is_day: list[int]
) -> list[float | None]:
    """夜間（is_day=0）の紫外線指数を0にする。

    Open-Meteo は日没直後の時間帯で、補間によりごく小さい正の値
    （例: 0.1〜0.2）を残すことがある。紫外線指数は夜間0のはずなので、
    _clamp_uv_index が負の値を0にするのと同じ考え方で、is_day を使って
    夜間の値を0に補正する。欠測（None）はそのまま返す。
    """
    return [0.0 if (v is not None and day == 0) else v for v, day in zip(values, is_day)]


def _zero_solar_radiation_at_night(value: float | None, is_day: int) -> float | None:
    """夜間（is_day=0）の日射量を0にする。

    Open-Meteo は日没直後の時間帯で、補間によりごく小さい正の値
    （例: 1〜2 W/m²）を残すことがある。日射量は夜間0のはずなので、
    _zero_uv_index_at_night と同じ考え方で、is_day を使って
    夜間の値を0に補正する。欠測（None）はそのまま返す。
    """
    return 0.0 if (value is not None and is_day == 0) else value


def _daylight_duration_hours(sunrise: str, sunset: str) -> float:
    """sunrise / sunset（ISO8601）から可照時間を時間単位で計算する。"""
    return (datetime.fromisoformat(sunset) - datetime.fromisoformat(sunrise)).total_seconds() / 3600


def _seconds_to_hours(seconds: float | None) -> float | None:
    """秒を時間に変換する。Open-Meteo が値なしで null を返すことがあるため None を素通しする。"""
    return seconds / 3600 if seconds is not None else None


def format_fetch_duration_ms(elapsed_seconds: float) -> dict[str, Any]:
    """Open-Meteo への問い合わせにかかった時間を fetch_duration_ms の形にする。

    取得にどのくらい時間かかったか知りたいという声を受けて追加する
    （Issue #784）。計測自体（time.perf_counter）はネットワークに触る
    main.py 側で行い、ここでは秒→ミリ秒の変換と丸めだけを担う。
    """
    return {"value": round(elapsed_seconds * 1000, 1), "unit": "ms"}


# Open-Meteo に要求する項目。1 項目 1 行で書く。
#
# 以前はカンマ区切りの文字列を暗黙の連結で組み立てていたが、項目を足す変更が
# 必ず同じ行の末尾を編集することになり、項目追加の PR 同士が毎回競合していた。
# さらに競合を「両方残す」で解決しようとすると、連結して
# "...shortwave_radiationvisibility,..." のような 1 つの項目名になってしまう。
# 構文エラーにならず既存のスタブでもテストが通るため、実際に API を叩くまで
# 気づけない。1 項目 1 行なら追加は行の挿入だけになり、どちらも起きない。
CURRENT_FIELDS = [
    "temperature_2m",
    "relative_humidity_2m",
    "relative_humidity_850hPa",
    "relative_humidity_925hPa",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "wind_speed_80m",
    "wind_direction_80m",
    "wind_speed_120m",
    "wind_direction_120m",
    "wind_speed_180m",
    "wind_direction_180m",
    "apparent_temperature",
    "precipitation",
    "rain",
    "showers",
    "snowfall",
    "surface_pressure",
    "pressure_msl",
    "cloud_cover",
    "cloud_cover_low",
    "cloud_cover_mid",
    "cloud_cover_high",
    "weather_code",
    "is_day",
    "visibility",
    "freezing_level_height",
    "dew_point_2m",
    "temperature_80m",
    "temperature_120m",
    "temperature_180m",
    "temperature_850hPa",
    "vapour_pressure_deficit",
    "wet_bulb_temperature_2m",
    "soil_temperature_0cm",
    "soil_temperature_6cm",
    "soil_temperature_18cm",
    "soil_temperature_54cm",
    "soil_moisture_0_to_1cm",
    "soil_moisture_1_to_3cm",
    "soil_moisture_3_to_9cm",
    "soil_moisture_9_to_27cm",
    "soil_moisture_27_to_81cm",
    "shortwave_radiation",
    "direct_radiation",
    "diffuse_radiation",
    "direct_normal_irradiance",
    "snow_depth",
    "uv_index",
]

DAILY_FIELDS = [
    "weather_code",
    "uv_index_max",
    "uv_index_clear_sky_max",
    "shortwave_radiation_sum",
    "sunrise",
    "sunset",
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "precipitation_probability_max",
    "precipitation_probability_mean",
    "precipitation_probability_min",
    "sunshine_duration",
    "et0_fao_evapotranspiration",
    "precipitation_hours",
    "precipitation_sum",
    "rain_sum",
    "showers_sum",
    "snowfall_sum",
    "wind_speed_10m_max",
    "wind_direction_10m_dominant",
    "wind_gusts_10m_max",
    "apparent_temperature_max",
    "apparent_temperature_min",
    "apparent_temperature_mean",
    "relative_humidity_2m_max",
    "relative_humidity_2m_min",
    "relative_humidity_2m_mean",
]

HOURLY_FIELDS = [
    "weather_code",
    "cape",
    "convective_inhibition",
    "lifted_index",
    "boundary_layer_height",
    "cloud_cover",
    "cloud_cover_low",
    "cloud_cover_mid",
    "cloud_cover_high",
    "temperature_2m",
    "temperature_80m",
    "temperature_120m",
    "temperature_180m",
    "temperature_1000hPa",
    "temperature_925hPa",
    "temperature_850hPa",
    "temperature_700hPa",
    "temperature_600hPa",
    "temperature_500hPa",
    "temperature_400hPa",
    "temperature_300hPa",
    "temperature_200hPa",
    "freezing_level_height",
    "geopotential_height_925hPa",
    "geopotential_height_850hPa",
    "geopotential_height_700hPa",
    "geopotential_height_600hPa",
    "geopotential_height_500hPa",
    "geopotential_height_400hPa",
    "geopotential_height_300hPa",
    "geopotential_height_200hPa",
    "soil_temperature_0cm",
    "soil_temperature_6cm",
    "soil_temperature_18cm",
    "soil_temperature_54cm",
    "soil_moisture_0_to_1cm",
    "dew_point_2m",
    "wet_bulb_temperature_2m",
    "vapour_pressure_deficit",
    "relative_humidity_2m",
    "relative_humidity_700hPa",
    # 湿度は700hPa/850hPaまでだった一方、気温・風は300hPaまで見られるように
    # なっていたという声を受け、同じ高さまで追加する（Issue #672）。
    "relative_humidity_600hPa",
    "relative_humidity_500hPa",
    "relative_humidity_400hPa",
    "relative_humidity_300hPa",
    "relative_humidity_850hPa",
    "relative_humidity_925hPa",
    "total_column_integrated_water_vapour",
    "precipitation",
    "rain",
    "showers",
    "snowfall",
    "snow_depth",
    # 積雪の深さ(snow_depth)はあるが、雪に変わる高さ自体は見れなかったという
    # 声を受けて追加する（Issue #597）。
    "snowfall_height",
    "precipitation_probability",
    "et0_fao_evapotranspiration",
    "evapotranspiration",
    "apparent_temperature",
    "surface_pressure",
    "pressure_msl",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "wind_speed_700hPa",
    "wind_direction_700hPa",
    "wind_speed_600hPa",
    "wind_direction_600hPa",
    "wind_speed_500hPa",
    "wind_direction_500hPa",
    "wind_speed_400hPa",
    "wind_direction_400hPa",
    "wind_speed_300hPa",
    "wind_direction_300hPa",
    "wind_speed_200hPa",
    "wind_direction_200hPa",
    "wind_speed_850hPa",
    "wind_direction_850hPa",
    "wind_speed_925hPa",
    "wind_direction_925hPa",
    "wind_speed_80m",
    "wind_direction_80m",
    "wind_speed_120m",
    "wind_direction_120m",
    "wind_speed_180m",
    "wind_direction_180m",
    "is_day",
    "uv_index",
    "uv_index_clear_sky",
    "shortwave_radiation",
    "global_tilted_irradiance",
    "sunshine_duration",
    "visibility",
]


# /weather の生レスポンスは項目が多く探しづらいという声を受け、フロント
# （frontend/src/displayItems.ts の DisplayCategory）と同じカテゴリ分けを
# 返せるようにする（Issue #605）。既存のレスポンス構造自体は変えず、
# 別途 /weather/fields で項目名→カテゴリ名の対応を返す。
# フロントの5カテゴリに入らない地点情報は「位置情報」という別カテゴリにする。
FIELD_CATEGORIES: dict[str, str] = {
    "location_name": "位置情報",
    "prefecture_name": "位置情報",
    "city_name": "位置情報",
    "prefecture_name_romaji": "位置情報",
    "city_name_romaji": "位置情報",
    "coordinates": "位置情報",
    "elevation": "位置情報",
    "timezone": "位置情報",
    "temperature": "気温",
    "apparent_temperature": "気温",
    "dew_point": "気温",
    "temperature_max": "気温",
    "temperature_min": "気温",
    "temperature_mean": "気温",
    "apparent_temperature_max": "気温",
    "apparent_temperature_min": "気温",
    "apparent_temperature_mean": "気温",
    "temperature_80m": "気温",
    "temperature_120m": "気温",
    "temperature_180m": "気温",
    "temperature_aloft": "気温",
    "temperature_diff_ground_aloft": "気温",
    "vapor_pressure_deficit": "気温",
    "wet_bulb_temperature": "気温",
    "condition": "気温",
    "tomorrow": "気温",
    "wind_speed": "風",
    "wind_direction": "風",
    "wind_gusts": "風",
    "wind_speed_80m": "風",
    "wind_direction_80m": "風",
    "wind_speed_120m": "風",
    "wind_direction_120m": "風",
    "wind_speed_180m": "風",
    "wind_direction_180m": "風",
    "wind_speed_max": "風",
    "wind_gusts_max": "風",
    "wind_direction_dominant": "風",
    "humidity": "降水・湿度",
    "humidity_max": "降水・湿度",
    "humidity_min": "降水・湿度",
    "humidity_mean": "降水・湿度",
    "humidity_aloft": "降水・湿度",
    "humidity_diff_ground_aloft": "降水・湿度",
    "humidity_aloft_925hpa": "降水・湿度",
    "soil_temperature": "降水・湿度",
    "soil_temperature_deep": "降水・湿度",
    "soil_temperature_deeper": "降水・湿度",
    "soil_temperature_deepest": "降水・湿度",
    "soil_moisture": "降水・湿度",
    "soil_moisture_deep": "降水・湿度",
    "soil_moisture_deeper": "降水・湿度",
    "soil_moisture_deepest": "降水・湿度",
    "soil_moisture_bedrock": "降水・湿度",
    "precipitation": "降水・湿度",
    "precipitation_probability": "降水・湿度",
    "precipitation_probability_mean": "降水・湿度",
    "precipitation_probability_min": "降水・湿度",
    "precipitation_hours": "降水・湿度",
    "precipitation_sum": "降水・湿度",
    "rain_sum": "降水・湿度",
    "showers_sum": "降水・湿度",
    "snowfall_sum": "降水・湿度",
    "rain": "降水・湿度",
    "showers": "降水・湿度",
    "snowfall": "降水・湿度",
    "snow_depth": "降水・湿度",
    "evapotranspiration": "降水・湿度",
    "pressure": "環境",
    "sea_level_pressure": "環境",
    "cloud_cover": "環境",
    "cloud_cover_low": "環境",
    "cloud_cover_mid": "環境",
    "cloud_cover_high": "環境",
    "visibility": "環境",
    "freezing_level_height": "環境",
    "solar_radiation": "環境",
    "solar_radiation_direct": "環境",
    "solar_radiation_diffuse": "環境",
    "solar_radiation_direct_normal": "環境",
    "solar_radiation_sum": "環境",
    "uv_index": "環境",
    "uv_index_max": "環境",
    "uv_index_clear_sky_max": "環境",
    "sunrise": "日照・時刻",
    "sunset": "日照・時刻",
    "daylight_duration": "日照・時刻",
    "sunshine_duration": "日照・時刻",
    "observed_at": "日照・時刻",
    "observed_at_display": "日照・時刻",
    "observed_at_display_ja": "日照・時刻",
    "is_day": "日照・時刻",
}

# 実 API での応答確認ができていない（.get() で読んでいる）ため null になり得る
# 項目の理由一覧。都度レスポンスに注釈するのではなく一覧として返す方針にした
# （Issue #605、依頼者の回答 (a)）。
_UNCONFIRMED_FIELD_NULL_REASON = (
    "この項目はOpen-Meteoの実際の応答でまだ確認できていないため、"
    "Open-Meteoがこのキーを返さない場合はnullになります（コード側の不具合ではありません）"
)

NULLABLE_FIELD_REASONS: dict[str, str] = {
    "temperature_80m": _UNCONFIRMED_FIELD_NULL_REASON,
    "wind_speed_80m": _UNCONFIRMED_FIELD_NULL_REASON,
    "wind_direction_80m": _UNCONFIRMED_FIELD_NULL_REASON,
    "temperature_120m": _UNCONFIRMED_FIELD_NULL_REASON,
    "temperature_180m": _UNCONFIRMED_FIELD_NULL_REASON,
    "wind_speed_120m": _UNCONFIRMED_FIELD_NULL_REASON,
    "wind_direction_120m": _UNCONFIRMED_FIELD_NULL_REASON,
    "wind_speed_180m": _UNCONFIRMED_FIELD_NULL_REASON,
    "wind_direction_180m": _UNCONFIRMED_FIELD_NULL_REASON,
    "temperature_aloft": _UNCONFIRMED_FIELD_NULL_REASON,
    "temperature_diff_ground_aloft": (
        "temperature_aloft が null のときは地上気温との差を計算できないため null になります"
    ),
    "humidity_aloft": _UNCONFIRMED_FIELD_NULL_REASON,
    "humidity_diff_ground_aloft": (
        "humidity_aloft が null のときは地上湿度との差を計算できないため null になります"
    ),
    "humidity_aloft_925hpa": _UNCONFIRMED_FIELD_NULL_REASON,
    "soil_temperature_deep": _UNCONFIRMED_FIELD_NULL_REASON,
    "soil_temperature_deeper": _UNCONFIRMED_FIELD_NULL_REASON,
    "soil_temperature_deepest": _UNCONFIRMED_FIELD_NULL_REASON,
    "soil_moisture_deep": _UNCONFIRMED_FIELD_NULL_REASON,
    "soil_moisture_deeper": _UNCONFIRMED_FIELD_NULL_REASON,
    "soil_moisture_deepest": _UNCONFIRMED_FIELD_NULL_REASON,
    "soil_moisture_bedrock": _UNCONFIRMED_FIELD_NULL_REASON,
    "precipitation_probability_mean": _UNCONFIRMED_FIELD_NULL_REASON,
    "precipitation_probability_min": _UNCONFIRMED_FIELD_NULL_REASON,
    "solar_radiation_direct_normal": _UNCONFIRMED_FIELD_NULL_REASON,
    "uv_index_clear_sky_max": _UNCONFIRMED_FIELD_NULL_REASON,
}


# /weather/fields にカテゴリ・null理由はあるが単位(℃や%など)が無く、単位だけ
# 知りたい場合でも /weather 本体を見る必要があるという声を受け、項目名→単位の
# 対応表も返せるようにする（Issue #681）。値は format_forecast() の各項目が
# 使っている既定の単位文字列（例: units.get("temperature_2m", "°C") の "°C"）と
# 揃える。location_name や condition のような文字列・構造体の項目は単位の概念が
# 無いため、ここには含めない。
FIELD_UNITS: dict[str, str] = {
    "elevation": "m",
    "temperature": "°C",
    "apparent_temperature": "°C",
    "dew_point": "°C",
    "temperature_max": "°C",
    "temperature_min": "°C",
    "temperature_mean": "°C",
    "apparent_temperature_max": "°C",
    "apparent_temperature_min": "°C",
    "apparent_temperature_mean": "°C",
    "temperature_80m": "°C",
    "temperature_120m": "°C",
    "temperature_180m": "°C",
    "temperature_aloft": "°C",
    "temperature_diff_ground_aloft": "°C",
    "vapor_pressure_deficit": "kPa",
    "wet_bulb_temperature": "°C",
    "wind_speed": "km/h",
    "wind_direction": "°",
    "wind_gusts": "km/h",
    "wind_speed_80m": "km/h",
    "wind_direction_80m": "°",
    "wind_speed_120m": "km/h",
    "wind_direction_120m": "°",
    "wind_speed_180m": "km/h",
    "wind_direction_180m": "°",
    "wind_speed_max": "km/h",
    "wind_gusts_max": "km/h",
    "wind_direction_dominant": "°",
    "humidity": "%",
    "humidity_max": "%",
    "humidity_min": "%",
    "humidity_mean": "%",
    "humidity_aloft": "%",
    "humidity_diff_ground_aloft": "%",
    "humidity_aloft_925hpa": "%",
    "soil_temperature": "°C",
    "soil_temperature_deep": "°C",
    "soil_temperature_deeper": "°C",
    "soil_temperature_deepest": "°C",
    "soil_moisture": "m³/m³",
    "soil_moisture_deep": "m³/m³",
    "soil_moisture_deeper": "m³/m³",
    "soil_moisture_deepest": "m³/m³",
    "soil_moisture_bedrock": "m³/m³",
    "precipitation": "mm",
    "precipitation_probability": "%",
    "precipitation_probability_mean": "%",
    "precipitation_probability_min": "%",
    "precipitation_hours": "h",
    "precipitation_sum": "mm",
    "rain_sum": "mm",
    "showers_sum": "mm",
    "snowfall_sum": "cm",
    "rain": "mm",
    "showers": "mm",
    "snowfall": "cm",
    "snow_depth": "m",
    "evapotranspiration": "mm",
    "pressure": "hPa",
    "sea_level_pressure": "hPa",
    "cloud_cover": "%",
    "cloud_cover_low": "%",
    "cloud_cover_mid": "%",
    "cloud_cover_high": "%",
    "visibility": "m",
    "freezing_level_height": "m",
    "solar_radiation": "W/m²",
    "solar_radiation_direct": "W/m²",
    "solar_radiation_diffuse": "W/m²",
    "solar_radiation_direct_normal": "W/m²",
    "solar_radiation_sum": "MJ/m²",
    "uv_index": "",
    "uv_index_max": "",
    "uv_index_clear_sky_max": "",
    "daylight_duration": "h",
    "sunshine_duration": "h",
}


# 単位(FIELD_UNITS)の記号だけだと何の略か分からないという声を受け、単位記号→
# 簡単な説明の対応表も返せるようにする（Issue #736）。キーは FIELD_UNITS の
# 値（単位記号）の集合で、単位を持たない項目（空文字列）は対象外。
UNIT_DESCRIPTIONS: dict[str, str] = {
    "m": "メートル",
    "°C": "摂氏",
    "kPa": "キロパスカル",
    "km/h": "時速キロメートル",
    "°": "度（方位角、0が北）",
    "%": "パーセント",
    "m³/m³": "立方メートル毎立方メートル（体積に対する割合）",
    "mm": "ミリメートル",
    "h": "時間",
    "cm": "センチメートル",
    "hPa": "ヘクトパスカル",
    "W/m²": "ワット毎平方メートル",
    "MJ/m²": "メガジュール毎平方メートル",
}


# 単位の簡単な説明(UNIT_DESCRIPTIONS)は日本語のみだったが、海外の友達にも
# 見せたいという声を受け、英語版も返せるようにする（Issue #784）。キーは
# UNIT_DESCRIPTIONS と同じ単位記号の集合。
UNIT_DESCRIPTIONS_EN: dict[str, str] = {
    "m": "meters",
    "°C": "degrees Celsius",
    "kPa": "kilopascals",
    "km/h": "kilometers per hour",
    "°": "degrees (compass bearing, 0 is north)",
    "%": "percent",
    "m³/m³": "cubic meters per cubic meter (volume fraction)",
    "mm": "millimeters",
    "h": "hours",
    "cm": "centimeters",
    "hPa": "hectopascals",
    "W/m²": "watts per square meter",
    "MJ/m²": "megajoules per square meter",
}


def weather_field_metadata() -> dict[str, Any]:
    """/weather の各項目について、カテゴリ・null になり得る理由・単位を返す。

    /weather 自体のレスポンス構造は変えず、別のエンドポイントとして提供する
    （Issue #605）。単位(units)は後から追加した（Issue #681）。単位記号の
    簡単な説明(unit_descriptions)はさらに後から追加した（Issue #736）。
    英語版(unit_descriptions_en)はさらに後から追加した（Issue #784）。
    """
    return {
        "categories": dict(FIELD_CATEGORIES),
        "nullable_fields": dict(NULLABLE_FIELD_REASONS),
        "units": dict(FIELD_UNITS),
        "unit_descriptions": dict(UNIT_DESCRIPTIONS),
        "unit_descriptions_en": dict(UNIT_DESCRIPTIONS_EN),
    }


# /weather/series も項目（系列）が多く、どれが何のカテゴリか分かりにくいという
# 声を受け、/weather/fields と同様にカテゴリ対応表を返せるようにする（Issue #629）。
# /weather/series の各系列は label（例:「瞬間風速」）しか持たず、Open-Meteo の
# フィールド名を外部に出していないため、FIELD_CATEGORIES（フィールド名→カテゴリ）
# とは別に label→カテゴリの対応表として持つ。カテゴリ名自体は FIELD_CATEGORIES と
# 揃える（フロントの DisplayCategory と同じ5カテゴリ）。
SERIES_LABEL_CATEGORIES: dict[str, str] = {
    "気温": "気温",
    "上空の気温(80m)": "気温",
    "上空の気温(120m)": "気温",
    "上空の気温(180m)": "気温",
    "1000hPaの気温": "気温",
    "925hPaの気温": "気温",
    "850hPaの気温": "気温",
    "700hPaの気温": "気温",
    "600hPaの気温": "気温",
    "500hPaの気温": "気温",
    "400hPaの気温": "気温",
    "300hPaの気温": "気温",
    "200hPaの気温": "気温",
    "体感温度": "気温",
    "露点温度": "気温",
    "湿球温度": "気温",
    "飽差(VPD)": "気温",
    "凍結高度": "環境",
    "925hPaの高度": "環境",
    "850hPaの高度": "環境",
    "700hPaの高度": "環境",
    "600hPaの高度": "環境",
    "500hPaの高度": "環境",
    "400hPaの高度": "環境",
    "300hPaの高度": "環境",
    "200hPaの高度": "環境",
    "土の温度(地表)": "降水・湿度",
    "土の温度(6cm)": "降水・湿度",
    "土の温度(18cm)": "降水・湿度",
    "土の温度(54cm)": "降水・湿度",
    "土の水分量(表層)": "降水・湿度",
    "湿度": "降水・湿度",
    "700hPaの湿度": "降水・湿度",
    "600hPaの湿度": "降水・湿度",
    "500hPaの湿度": "降水・湿度",
    "400hPaの湿度": "降水・湿度",
    "300hPaの湿度": "降水・湿度",
    "850hPaの湿度": "降水・湿度",
    "925hPaの湿度": "降水・湿度",
    "可降水量": "降水・湿度",
    "雨量": "降水・湿度",
    "にわか雨量": "降水・湿度",
    "降雪量": "降水・湿度",
    "積雪の深さ": "降水・湿度",
    "雪に変わる高さ": "降水・湿度",
    "降水確率": "降水・湿度",
    "蒸発散量": "降水・湿度",
    "実蒸発散量": "降水・湿度",
    "気圧": "環境",
    "海面気圧": "環境",
    "対流抑制(CIN)": "環境",
    "Lifted Index": "環境",
    "境界層の高さ": "環境",
    "雲量": "環境",
    "雲量(低層)": "環境",
    "雲量(中層)": "環境",
    "雲量(高層)": "環境",
    "風速": "風",
    "風向き": "風",
    "瞬間風速": "風",
    "700hPaの風速": "風",
    "700hPaの風向き": "風",
    "600hPaの風速": "風",
    "600hPaの風向き": "風",
    "500hPaの風速": "風",
    "500hPaの風向き": "風",
    "400hPaの風速": "風",
    "400hPaの風向き": "風",
    "300hPaの風速": "風",
    "300hPaの風向き": "風",
    "200hPaの風速": "風",
    "200hPaの風向き": "風",
    "上空の風速": "風",
    "上空の風向き": "風",
    "925hPaの風速": "風",
    "925hPaの風向き": "風",
    "上空の風速(80m)": "風",
    "上空の風向き(80m)": "風",
    "上空の風速(120m)": "風",
    "上空の風向き(120m)": "風",
    "上空の風速(180m)": "風",
    "上空の風向き(180m)": "風",
    "紫外線指数": "環境",
    "紫外線指数(快晴時の目安)": "環境",
    "日射量": "環境",
    "傾斜面日射量(発電目安)": "環境",
    "日照時間": "日照・時刻",
    "視程": "環境",
}


def weather_series_field_metadata() -> dict[str, Any]:
    """/weather/series の各系列（label）について、カテゴリを返す。

    /weather/series 自体のレスポンス構造・値は変えず、/weather/fields と同様に
    別のエンドポイントとして提供する（Issue #629）。
    """
    return {
        "categories": dict(SERIES_LABEL_CATEGORIES),
    }


def fetch_forecast(
    latitude: float = DEFAULT_LATITUDE,
    longitude: float = DEFAULT_LONGITUDE,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Open-Meteo を叩いて生の JSON を返す。ここだけがネットワークに触る。"""
    response = httpx.get(
        OPEN_METEO_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": ",".join(CURRENT_FIELDS),
            "daily": ",".join(DAILY_FIELDS),
            "timezone": "Asia/Tokyo",
            # 明日の天気も見たいという声を受け、今日分(forecast_days=1)に加えて
            # 明日分も daily に含める（Issue #639）。current（今の値）は forecast_days
            # に関係なく常に1件のスナップショットのため、この変更の影響を受けない。
            # hourly は別の fetch_hourly_series() が forecast_days=1 で取得しており、
            # ここでは触れていないため /weather/series の時系列には影響しない。
            "forecast_days": 2,
        },
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def fetch_yesterday_precipitation(
    latitude: float = DEFAULT_LATITUDE,
    longitude: float = DEFAULT_LONGITUDE,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """前日の降水量だけを別リクエストで取得する。

    fetch_forecast() の DAILY_FIELDS は「daily[field][0] が本日分」という前提で
    全項目を読んでおり、past_days を fetch_forecast() 側に足すとこの前提が崩れる
    （Issue #716）。そのため past_days=1 はここだけの別リクエストに閉じ、
    fetch_forecast() 側のインデックスには影響させない。past_days 自体は
    fetch_hourly_series() で既に使われているパラメータ。
    """
    response = httpx.get(
        OPEN_METEO_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "daily": "precipitation_sum",
            "past_days": 1,
            "forecast_days": 1,
            "timezone": "Asia/Tokyo",
        },
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


# 太陽光パネルの発電目安(global_tilted_irradiance)を求めるための想定値。
# 各家庭の実際の設置角度は分からないため、一般的な傾斜屋根を想定した固定値
# （南向き・30度）を使う。個別の設置には対応しない。
SOLAR_PANEL_TILT_DEGREES = 30
SOLAR_PANEL_AZIMUTH_DEGREES = 0


class WeatherSeriesFetchError(Exception):
    """fetch_hourly_series が Open-Meteo への通信に失敗したときに送出する。

    エラーメッセージがそっけない、失敗時刻も知りたいという声を受けて、
    分かりやすいメッセージと failed_at を持たせる（Issue #755）。
    """

    def __init__(self, failed_at: datetime):
        self.failed_at = failed_at
        super().__init__(
            "気象データ(Open-Meteo)の取得に失敗しました"
            f"（{failed_at.strftime('%Y-%m-%d %H:%M JST')}）。"
            "しばらく待って再度お試しください。"
        )


def fetch_hourly_series(
    latitude: float = DEFAULT_LATITUDE,
    longitude: float = DEFAULT_LONGITUDE,
    past_days: int = 1,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """気温と湿度の時系列を取得する。ここだけがネットワークに触る。"""
    try:
        response = httpx.get(
            OPEN_METEO_URL,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "hourly": ",".join(HOURLY_FIELDS),
                "past_days": past_days,
                "forecast_days": 1,
                "tilt": SOLAR_PANEL_TILT_DEGREES,
                "azimuth": SOLAR_PANEL_AZIMUTH_DEGREES,
            },
            timeout=timeout,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise WeatherSeriesFetchError(datetime.now(JST)) from exc
    return response.json()


def _dedupe_consecutive_hours(hourly: dict[str, Any]) -> dict[str, Any]:
    """hourly["time"] に隣接する重複があれば、各キーの配列から同じインデックスを取り除く。

    /weather/series で同じ時刻が連続して出ることがあるという報告を受けた対応
    （Issue #697）。この実行環境は Open-Meteo に到達できず根本原因（Open-Meteo
    側の挙動かどうか）を確認できていないため、原因を直さず出力側で防御的に
    取り除く。timestamps 以外の全ての時系列（time と同じ長さの配列）に同じ
    インデックスを適用し、ずれが起きないようにする。
    """
    times = hourly.get("time", [])
    keep_indices: list[int] = []
    previous: str | None = None
    for index, time in enumerate(times):
        if time != previous:
            keep_indices.append(index)
            previous = time
    if len(keep_indices) == len(times):
        return hourly
    return {
        key: [values[i] for i in keep_indices]
        if isinstance(values, list) and len(values) == len(times)
        else values
        for key, values in hourly.items()
    }


def _format_observed_at_display(observed_at: str) -> str:
    """observed_at（Open-MeteoのISO8601文字列、timezone=Asia/Tokyoでの地方時）を
    読みやすい形式にする。タイムゾーンのオフセットは付かないため、JSTを明記する。
    """
    return datetime.fromisoformat(observed_at).strftime("%Y-%m-%d %H:%M JST")


def _format_observed_at_display_ja(observed_at: str) -> str:
    """observed_at を「12月17日 7時33分」のような日本語表記にする（Issue #741）。

    既存の observed_at_display（例: 2026-12-17 07:33 JST）とは別の表記を
    求める声を受けて追加する。observed_at_display 自体は変更しない。
    """
    dt = datetime.fromisoformat(observed_at)
    return f"{dt.month}月{dt.day}日 {dt.hour}時{dt.minute:02d}分"


def _to_utc_timestamp(jst_timestamp: str) -> str:
    """/weather/series の timestamps（JSTの地方時、オフセット無し）をUTCに変換する。

    他所で使う際にいちいち変換するのが面倒という声を受けて追加する（Issue #707）。
    JST 0時〜8時台は日付も1日戻るため、timedelta で日付のアンダーフローも
    自動で処理させる（時刻だけの引き算だと日付がずれたままになる）。
    """
    dt = datetime.fromisoformat(jst_timestamp) - timedelta(hours=9)
    return dt.strftime("%Y-%m-%dT%H:%MZ")


def format_forecast(raw: dict[str, Any]) -> dict[str, Any]:
    """Open-Meteo の生 JSON を、API が返す形に整える。

    生の JSON は値と単位が current / current_units に分かれているので、
    利用側が扱いやすいよう 1 つの辞書にまとめ直す。
    """
    current = raw["current"]
    units = raw.get("current_units", {})
    daily = raw["daily"]
    daily_units = raw.get("daily_units", {})

    # temperature_850hPa は実 API での応答確認ができていないため、地上気温との
    # 差を計算する前に None かどうかを見ておく。None のまま引き算すると
    # TypeError になる（temperature_aloft 自体は .get() の結果をそのまま
    # 返しているだけなので影響しない）。
    temperature_aloft_value = current.get("temperature_850hPa")

    # relative_humidity_850hPa も同様に実 API での応答確認ができていないため、
    # 地上湿度との差を計算する前に None かどうかを見ておく（temperature_aloft_value
    # と同じ方針）。
    humidity_aloft_value = current.get("relative_humidity_850hPa")

    # relative_humidity_925hPa も同様に実 API での応答確認ができていないため、
    # .get() で読む（humidity_aloft_value と同じ方針）（Issue #766）。
    humidity_aloft_925_value = current.get("relative_humidity_925hPa")

    # wind_direction_80m も同様に実 API での応答確認ができていないため、
    # コンパス方位に変換する前に None かどうかを見ておく（temperature_aloft_value
    # と同じ方針）（Issue #768）。
    wind_direction_80m_value = current.get("wind_direction_80m")

    # wind_direction_120m / wind_direction_180m も同様に実 API での応答確認が
    # できていないため、.get() で読んでおく（wind_direction_80m_value と同じ
    # 方針）（Issue #789）。
    wind_direction_120m_value = current.get("wind_direction_120m")
    wind_direction_180m_value = current.get("wind_direction_180m")

    # 日射量が夜間にもごく小さい正の値（1〜2 W/m²程度）で残ることがあるという
    # 声を受け、_zero_uv_index_at_night と同じ考え方で is_day を使って補正する
    # （Issue #692）。current["is_day"] は CURRENT_FIELDS に常に含まれる。
    is_day_now = current["is_day"]

    return {
        "location_name": DEFAULT_LOCATION_NAME,
        "prefecture_name": DEFAULT_PREFECTURE_NAME,
        "city_name": DEFAULT_CITY_NAME,
        "prefecture_name_romaji": DEFAULT_PREFECTURE_NAME_ROMAJI,
        "city_name_romaji": DEFAULT_CITY_NAME_ROMAJI,
        "observed_at": current["time"],
        # observed_at はOpen-Meteoの生のISO8601文字列のままで読みにくいという
        # 声を受け、読みやすい形式を別フィールドで追加する（Issue #612）。
        # observed_at 自体は既存利用者を壊さないよう変更しない。
        "observed_at_display": _format_observed_at_display(current["time"]),
        # 日本語の日付表記（「12月17日 7時33分」）でも見たいという声を受け、
        # observed_at_display とは別のフィールドで追加する（Issue #741）。
        "observed_at_display_ja": _format_observed_at_display_ja(current["time"]),
        "coordinates": {
            "latitude": _round_coordinate(raw["latitude"]),
            "longitude": _round_coordinate(raw["longitude"]),
        },
        "temperature": {
            "value": current["temperature_2m"],
            "unit": units.get("temperature_2m", "°C"),
        },
        "apparent_temperature": {
            "value": current["apparent_temperature"],
            "unit": units.get("apparent_temperature", "°C"),
        },
        "dew_point": {
            "value": current["dew_point_2m"],
            "unit": units.get("dew_point_2m", "°C"),
        },
        "temperature_max": {
            "value": daily["temperature_2m_max"][0],
            "unit": daily_units.get("temperature_2m_max", "°C"),
            "date": daily["time"][0],
        },
        "temperature_min": {
            "value": daily["temperature_2m_min"][0],
            "unit": daily_units.get("temperature_2m_min", "°C"),
            "date": daily["time"][0],
        },
        "temperature_mean": {
            "value": daily["temperature_2m_mean"][0],
            "unit": daily_units.get("temperature_2m_mean", "°C"),
        },
        "apparent_temperature_max": {
            "value": daily["apparent_temperature_max"][0],
            "unit": daily_units.get("apparent_temperature_max", "°C"),
        },
        "apparent_temperature_min": {
            "value": daily["apparent_temperature_min"][0],
            "unit": daily_units.get("apparent_temperature_min", "°C"),
        },
        "apparent_temperature_mean": {
            "value": daily["apparent_temperature_mean"][0],
            "unit": daily_units.get("apparent_temperature_mean", "°C"),
        },
        "temperature_80m": {
            # 今の気温と並べて上空(80m)の気温も見たいという声を受けて追加する
            # （Issue #762）。/weather/series では既に同じ項目を系列として
            # 返しているが、/weather の現在値には無かった。temperature_850hPa
            # と同様、実 API での応答確認ができていないため .get() で読み、
            # 無ければ None を返す。
            "value": current.get("temperature_80m"),
            "unit": units.get("temperature_80m", "°C"),
        },
        "temperature_120m": {
            # 80mの気温に続き、120mも今の値として見たいという声を受けて追加
            # する（Issue #789）。temperature_80m と同様、実 API での応答確認が
            # できていないため .get() で読み、無ければ None を返す。
            "value": current.get("temperature_120m"),
            "unit": units.get("temperature_120m", "°C"),
        },
        "temperature_180m": {
            # temperature_120m と同様（Issue #789）。
            "value": current.get("temperature_180m"),
            "unit": units.get("temperature_180m", "°C"),
        },
        "temperature_aloft": {
            # temperature_850hPa は今回新規に要求した項目で、実 API での応答確認が
            # できていない（フィクスチャ未更新）。他の新規項目と同様 .get() で読み、
            # 無ければ None を返す（#164 / #67-#68 と同型の KeyError を避ける）。
            "value": temperature_aloft_value,
            "unit": units.get("temperature_850hPa", "°C"),
        },
        "temperature_diff_ground_aloft": {
            "value": (
                current["temperature_2m"] - temperature_aloft_value
                if temperature_aloft_value is not None
                else None
            ),
            "unit": "°C",
        },
        "vapor_pressure_deficit": {
            "value": current["vapour_pressure_deficit"],
            "unit": units.get("vapour_pressure_deficit", "kPa"),
        },
        "wet_bulb_temperature": {
            "value": current["wet_bulb_temperature_2m"],
            "unit": units.get("wet_bulb_temperature_2m", "°C"),
        },
        "soil_temperature": {
            "value": current["soil_temperature_0cm"],
            "unit": units.get("soil_temperature_0cm", "°C"),
        },
        "soil_temperature_deep": {
            # soil_temperature_6cm は今回新規に要求した項目で、実 API での
            # 応答確認ができていない（フィクスチャ未更新）。実際にはこのキーで
            # 返らない可能性を排除できないため、他の項目と違い .get() で読み、
            # 無ければ None を返す（#164 / #67-#68 と同型の KeyError を避ける）。
            "value": current.get("soil_temperature_6cm"),
            "unit": units.get("soil_temperature_6cm", "°C"),
        },
        "soil_temperature_deeper": {
            # soil_temperature_18cm も同様に実 API での応答確認ができていないため
            # .get() で読む（soil_temperature_deep と同じ方針）。
            "value": current.get("soil_temperature_18cm"),
            "unit": units.get("soil_temperature_18cm", "°C"),
        },
        "soil_temperature_deepest": {
            # soil_temperature_54cm も同様に実 API での応答確認ができていないため
            # .get() で読む（soil_temperature_deep / soil_temperature_deeper と同じ方針）。
            "value": current.get("soil_temperature_54cm"),
            "unit": units.get("soil_temperature_54cm", "°C"),
        },
        "soil_moisture": {
            "value": _round_soil_moisture(current["soil_moisture_0_to_1cm"]),
            "unit": units.get("soil_moisture_0_to_1cm", "m³/m³"),
        },
        "soil_moisture_deep": {
            # soil_moisture_1_to_3cm は今回新規に要求した項目で、実 API での
            # 応答確認ができていない（フィクスチャ未更新）。実際にはこのキーで
            # 返らない可能性を排除できないため、他の項目と違い .get() で読み、
            # 無ければ None を返す（#164 / #67-#68 と同型の KeyError を避ける）。
            "value": _round_soil_moisture(current.get("soil_moisture_1_to_3cm")),
            "unit": units.get("soil_moisture_1_to_3cm", "m³/m³"),
        },
        "soil_moisture_deeper": {
            # soil_moisture_3_to_9cm も同様に実 API での応答確認ができていない
            # （soil_moisture_deep と同じ方針）。
            "value": _round_soil_moisture(current.get("soil_moisture_3_to_9cm")),
            "unit": units.get("soil_moisture_3_to_9cm", "m³/m³"),
        },
        "soil_moisture_deepest": {
            # soil_moisture_9_to_27cm も同様に実 API での応答確認ができていない
            # （soil_moisture_deep / soil_moisture_deeper と同じ方針）。
            "value": _round_soil_moisture(current.get("soil_moisture_9_to_27cm")),
            "unit": units.get("soil_moisture_9_to_27cm", "m³/m³"),
        },
        "soil_moisture_bedrock": {
            # soil_moisture_27_to_81cm も同様に実 API での応答確認ができていない
            # （soil_moisture_deep / soil_moisture_deeper / soil_moisture_deepest と同じ方針）。
            # deep/deeper/deepest の比較級は soil_moisture_9_to_27cm で使い切っている
            # ため、Open-Meteo の最深層（岩盤に近い層）を指す別名にした。
            "value": _round_soil_moisture(current.get("soil_moisture_27_to_81cm")),
            "unit": units.get("soil_moisture_27_to_81cm", "m³/m³"),
        },
        "humidity": {
            "value": _round_humidity(current["relative_humidity_2m"]),
            "unit": units.get("relative_humidity_2m", "%"),
        },
        "humidity_max": {
            "value": _round_humidity(daily["relative_humidity_2m_max"][0]),
            "unit": daily_units.get("relative_humidity_2m_max", "%"),
        },
        "humidity_min": {
            "value": _round_humidity(daily["relative_humidity_2m_min"][0]),
            "unit": daily_units.get("relative_humidity_2m_min", "%"),
        },
        "humidity_mean": {
            "value": _round_humidity(daily["relative_humidity_2m_mean"][0]),
            "unit": daily_units.get("relative_humidity_2m_mean", "%"),
        },
        "humidity_aloft": {
            # relative_humidity_850hPa は今回新規に要求した項目で、実 API での応答確認が
            # できていない（フィクスチャ未更新）。他の新規項目と同様 .get() で読み、
            # 無ければ None を返す（#164 / #67-#68 と同型の KeyError を避ける）。
            "value": _round_humidity(humidity_aloft_value),
            "unit": units.get("relative_humidity_850hPa", "%"),
        },
        "humidity_diff_ground_aloft": {
            "value": (
                current["relative_humidity_2m"] - humidity_aloft_value
                if humidity_aloft_value is not None
                else None
            ),
            "unit": "%",
        },
        "humidity_aloft_925hpa": {
            "value": _round_humidity(humidity_aloft_925_value),
            "unit": units.get("relative_humidity_925hPa", "%"),
        },
        "wind_speed": {
            "value": _round_wind_speed(current["wind_speed_10m"]),
            "unit": units.get("wind_speed_10m", "km/h"),
        },
        "wind_direction": {
            "value": current["wind_direction_10m"],
            "unit": units.get("wind_direction_10m", "°"),
            "compass": _compass_direction(current["wind_direction_10m"]),
            "abbreviation": _compass_abbreviation(current["wind_direction_10m"]),
        },
        "wind_gusts": {
            "value": _round_wind_speed(current["wind_gusts_10m"]),
            "unit": units.get("wind_gusts_10m", "km/h"),
        },
        "wind_speed_80m": {
            # 上空(80m)の風も今の値として見たいという声を受けて追加する
            # （Issue #768）。temperature_80m と同様、実 API での応答確認が
            # できていないため .get() で読み、無ければ None を返す。
            "value": _round_wind_speed(current.get("wind_speed_80m")),
            "unit": units.get("wind_speed_80m", "km/h"),
        },
        "wind_direction_80m": {
            "value": wind_direction_80m_value,
            "unit": units.get("wind_direction_80m", "°"),
            "compass": (
                _compass_direction(wind_direction_80m_value)
                if wind_direction_80m_value is not None
                else None
            ),
            "abbreviation": (
                _compass_abbreviation(wind_direction_80m_value)
                if wind_direction_80m_value is not None
                else None
            ),
        },
        "wind_speed_120m": {
            # 80mの風に続き、120mも今の値として見たいという声を受けて追加する
            # （Issue #789）。wind_speed_80m と同様、実 API での応答確認が
            # できていないため .get() で読み、無ければ None を返す。
            "value": _round_wind_speed(current.get("wind_speed_120m")),
            "unit": units.get("wind_speed_120m", "km/h"),
        },
        "wind_direction_120m": {
            "value": wind_direction_120m_value,
            "unit": units.get("wind_direction_120m", "°"),
            "compass": (
                _compass_direction(wind_direction_120m_value)
                if wind_direction_120m_value is not None
                else None
            ),
            "abbreviation": (
                _compass_abbreviation(wind_direction_120m_value)
                if wind_direction_120m_value is not None
                else None
            ),
        },
        "wind_speed_180m": {
            # wind_speed_120m と同様（Issue #789）。
            "value": _round_wind_speed(current.get("wind_speed_180m")),
            "unit": units.get("wind_speed_180m", "km/h"),
        },
        "wind_direction_180m": {
            "value": wind_direction_180m_value,
            "unit": units.get("wind_direction_180m", "°"),
            "compass": (
                _compass_direction(wind_direction_180m_value)
                if wind_direction_180m_value is not None
                else None
            ),
            "abbreviation": (
                _compass_abbreviation(wind_direction_180m_value)
                if wind_direction_180m_value is not None
                else None
            ),
        },
        "wind_speed_max": {
            "value": _round_wind_speed(daily["wind_speed_10m_max"][0]),
            "unit": daily_units.get("wind_speed_10m_max", "km/h"),
        },
        "wind_gusts_max": {
            "value": _round_wind_speed(daily["wind_gusts_10m_max"][0]),
            "unit": daily_units.get("wind_gusts_10m_max", "km/h"),
        },
        "wind_direction_dominant": {
            "value": daily["wind_direction_10m_dominant"][0],
            "unit": daily_units.get("wind_direction_10m_dominant", "°"),
            "compass": _compass_direction(daily["wind_direction_10m_dominant"][0]),
            "abbreviation": _compass_abbreviation(daily["wind_direction_10m_dominant"][0]),
        },
        "precipitation": {
            "value": current["precipitation"],
            "unit": units.get("precipitation", "mm"),
        },
        "precipitation_probability": {
            "value": daily["precipitation_probability_max"][0],
            "unit": daily_units.get("precipitation_probability_max", "%"),
            "date": daily["time"][0],
        },
        "precipitation_probability_mean": {
            # precipitation_probability_mean は今回新規に要求した項目で、実 API
            # での応答確認ができていない（フィクスチャ未更新）。他の新規項目と
            # 同様 .get() で読み、無ければ None を返す（#164 / #67-#68 と同型の
            # KeyError を避ける）。
            "value": daily.get("precipitation_probability_mean", [None])[0],
            "unit": daily_units.get("precipitation_probability_mean", "%"),
        },
        "precipitation_probability_min": {
            # precipitation_probability_min も同様に実 API での応答確認ができて
            # いない（precipitation_probability_mean と同じ方針）。
            "value": daily.get("precipitation_probability_min", [None])[0],
            "unit": daily_units.get("precipitation_probability_min", "%"),
        },
        "precipitation_hours": {
            "value": daily["precipitation_hours"][0],
            "unit": daily_units.get("precipitation_hours", "h"),
        },
        "precipitation_sum": {
            "value": daily["precipitation_sum"][0],
            "unit": daily_units.get("precipitation_sum", "mm"),
        },
        "rain_sum": {
            "value": daily["rain_sum"][0],
            "unit": daily_units.get("rain_sum", "mm"),
        },
        "showers_sum": {
            "value": daily["showers_sum"][0],
            "unit": daily_units.get("showers_sum", "mm"),
        },
        "snowfall_sum": {
            "value": daily["snowfall_sum"][0],
            "unit": daily_units.get("snowfall_sum", "cm"),
        },
        "rain": {
            "value": current["rain"],
            "unit": units.get("rain", "mm"),
        },
        "showers": {
            "value": current["showers"],
            "unit": units.get("showers", "mm"),
        },
        "snowfall": {
            "value": current["snowfall"],
            "unit": units.get("snowfall", "cm"),
        },
        "pressure": {
            "value": _round_pressure(current["surface_pressure"]),
            "unit": units.get("surface_pressure", "hPa"),
        },
        "sea_level_pressure": {
            "value": _round_pressure(current["pressure_msl"]),
            "unit": units.get("pressure_msl", "hPa"),
        },
        "cloud_cover": {
            "value": current["cloud_cover"],
            "unit": units.get("cloud_cover", "%"),
        },
        "cloud_cover_low": {
            "value": current["cloud_cover_low"],
            "unit": units.get("cloud_cover_low", "%"),
        },
        "cloud_cover_mid": {
            "value": current["cloud_cover_mid"],
            "unit": units.get("cloud_cover_mid", "%"),
        },
        "cloud_cover_high": {
            "value": current["cloud_cover_high"],
            "unit": units.get("cloud_cover_high", "%"),
        },
        "visibility": {
            "value": current["visibility"],
            "unit": units.get("visibility", "m"),
        },
        "freezing_level_height": {
            "value": current["freezing_level_height"],
            "unit": units.get("freezing_level_height", "m"),
        },
        "solar_radiation": {
            "value": _zero_solar_radiation_at_night(current["shortwave_radiation"], is_day_now),
            "unit": units.get("shortwave_radiation", "W/m²"),
        },
        "solar_radiation_direct": {
            "value": _zero_solar_radiation_at_night(current["direct_radiation"], is_day_now),
            "unit": units.get("direct_radiation", "W/m²"),
        },
        "solar_radiation_diffuse": {
            "value": _zero_solar_radiation_at_night(current["diffuse_radiation"], is_day_now),
            "unit": units.get("diffuse_radiation", "W/m²"),
        },
        # パネルの角度に関係ない直射日光の強さ（太陽に正対する面で測った直達日射量）
        # がほしいという声を受けて追加する（Issue #478）。direct_radiation は水平面
        # 基準のため、パネル角度の影響を受けない値としては別の項目になる。
        "solar_radiation_direct_normal": {
            "value": _zero_solar_radiation_at_night(
                current.get("direct_normal_irradiance"), is_day_now
            ),
            "unit": units.get("direct_normal_irradiance", "W/m²"),
        },
        "solar_radiation_sum": {
            "value": daily["shortwave_radiation_sum"][0],
            "unit": daily_units.get("shortwave_radiation_sum", "MJ/m²"),
        },
        "snow_depth": {
            "value": current["snow_depth"],
            "unit": units.get("snow_depth", "m"),
        },
        "uv_index": {
            "value": _clamp_uv_index(current["uv_index"]),
            "unit": units.get("uv_index", ""),
        },
        "uv_index_max": {
            "value": _clamp_uv_index(daily["uv_index_max"][0]),
            "unit": daily_units.get("uv_index_max", ""),
        },
        "uv_index_clear_sky_max": {
            # uv_index_clear_sky_max は今回新規に要求した項目で、実 API での応答確認が
            # できていない（フィクスチャ未更新）。実際にはこのキーで返らない可能性を
            # 排除できないため、他の新規項目と同様 .get() で読み、無ければ None を返す
            # （#164 / #67-#68 と同型の KeyError を避ける）。
            "value": _clamp_uv_index(daily.get("uv_index_clear_sky_max", [None])[0]),
            "unit": daily_units.get("uv_index_clear_sky_max", ""),
        },
        "sunshine_duration": {
            "value": _seconds_to_hours(daily["sunshine_duration"][0]),
            "unit": "h",
        },
        "evapotranspiration": {
            "value": daily["et0_fao_evapotranspiration"][0],
            "unit": daily_units.get("et0_fao_evapotranspiration", "mm"),
        },
        "sunrise": daily["sunrise"][0],
        "sunset": daily["sunset"][0],
        "daylight_duration": {
            "value": _daylight_duration_hours(daily["sunrise"][0], daily["sunset"][0]),
            "unit": "h",
        },
        "is_day": bool(current["is_day"]),
        "condition": {
            "code": current["weather_code"],
            "description": _weather_description(current["weather_code"]),
            "description_en": _weather_description_en(current["weather_code"]),
            "sentence": _condition_sentence(
                _weather_description(current["weather_code"]),
                current["temperature_2m"],
                current["wind_speed_10m"],
                _compass_direction(current["wind_direction_10m"]),
            ),
        },
        # 今日の分だけじゃなく明日の天気も見たいという声を受けて追加する
        # （Issue #639）。相談の結果、表示するのは明日分のみで、画面も新しい
        # ページを作らず今の画面に項目を増やす形でよいとの回答だったため、
        # daily の2件目（明日）をそのままこの1項目にまとめる。
        "tomorrow": {
            "date": daily["time"][1],
            "condition": {
                "code": daily["weather_code"][1],
                "description": _weather_description(daily["weather_code"][1]),
                "description_en": _weather_description_en(daily["weather_code"][1]),
            },
            "temperature_max": {
                "value": daily["temperature_2m_max"][1],
                "unit": daily_units.get("temperature_2m_max", "°C"),
            },
            "temperature_min": {
                "value": daily["temperature_2m_min"][1],
                "unit": daily_units.get("temperature_2m_min", "°C"),
            },
            "precipitation_probability_max": {
                "value": daily["precipitation_probability_max"][1],
                "unit": daily_units.get("precipitation_probability_max", "%"),
            },
        },
        "elevation": {
            "value": raw["elevation"],
            "unit": "m",
        },
        # 海外の友人と時間の話をするときにUTCとの差を知りたいという声を受けて
        # 追加する（Issue #772）。Open-Meteoへの問い合わせ自体は既に
        # timezone=Asia/Tokyo 済みで、生レスポンスのtimezone系のキーは
        # 常に揃っている（地点が固定のため欠測の心配はない）。
        "timezone": {
            "name": raw["timezone"],
            "abbreviation": raw["timezone_abbreviation"],
            "utc_offset_seconds": raw["utc_offset_seconds"],
        },
    }


# 天気コードを、サマリーで使う粗い区分にまとめる。
# 「晴れ時々曇り」程度の粒度なので、コードの細かい差（弱い/強い）は落とす。
def _weather_group(code: int) -> str:
    if code in (0, 1):
        return "晴れ"
    if code in (2, 3):
        return "曇り"
    if code in (45, 48):
        return "霧"
    if code in (71, 73, 75, 77, 85, 86):
        return "雪"
    if code in (95, 96, 99):
        return "雷雨"
    return "雨"


# 時刻を「朝・昼・夕方・夜」に割り当てる。変化を伝えるときの言い回しに使う。
def _time_of_day(hour: int) -> str:
    if 5 <= hour < 11:
        return "朝"
    if 11 <= hour < 16:
        return "昼"
    if 16 <= hour < 19:
        return "夕方"
    return "夜"


def summarize_day(timestamps: list[str], codes: list[int]) -> str:
    """1 日の天気コードの推移を「晴れ時々曇り、夕方から雨」のような一言にする。

    多いものを主、次点を従として「A 時々 B」と並べ、後半で天気が変わるなら
    「〜から C」を足す。時系列の細部ではなく、一日の印象を伝えるのが目的。
    """
    groups = [_weather_group(c) for c in codes]
    if not groups:
        return "天気の情報がありません"

    counts: dict[str, int] = {}
    for g in groups:
        counts[g] = counts.get(g, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], groups.index(kv[0])))

    main = ranked[0][0]

    # 天気が変わるなら、変わり始めの時間帯を添える。
    # 主たる天気と違う区分が現れ、そこから最後まで続く箇所を探す。
    changed_to = None
    for i in range(1, len(groups)):
        if groups[i] == main:
            continue
        if all(g != main for g in groups[i:]):
            changed_to = (groups[i], _time_of_day(int(timestamps[i][11:13])))
            break

    summary = main
    # 「時々」の相手が変化先と同じだと「晴れ時々雨、夕方から雨」と重複するので、
    # そのときは「時々」を省いて変化の言い回しだけにする。
    sub = ranked[1][0] if len(ranked) > 1 and ranked[1][1] >= max(2, len(groups) // 8) else None
    if sub and (changed_to is None or sub != changed_to[0]):
        summary = f"{main}時々{sub}"
    if changed_to:
        summary += f"、{changed_to[1]}から{changed_to[0]}"

    return summary


def daily_representative_condition(codes: list[int]) -> dict[str, Any] | None:
    """1 日の天気コードのうち最も多く現れたものを、一日を代表する1つのコードとして返す。

    summarize_day は「晴れ時々曇り」のような文章にまとめるが、アイコン表示や
    自分のツールで使うには1つのコードが欲しいという声を受けて追加する
    （Issue #557）。同数のときは時系列で先に現れた方を優先する。
    codes が空なら None を返す。
    """
    if not codes:
        return None

    counts: dict[int, int] = {}
    for c in codes:
        counts[c] = counts.get(c, 0) + 1
    best_code = max(counts, key=lambda c: (counts[c], -codes.index(c)))
    return {"code": best_code, "description": _weather_description(best_code)}


# 雷を伴う天気の WMO コード。95=雷雨、96/99=ひょうを伴う雷雨。
THUNDERSTORM_CODES = (95, 96, 99)


def thunderstorm_hours(timestamps: list[str], codes: list[int]) -> list[str]:
    """雷を伴う天気になる時刻を返す。無ければ空リスト。

    夕立が来そうかを知りたいという用途なので、時刻そのものを返して
    利用側で「何時ごろ」と伝えられるようにする。
    """
    return [t for t, c in zip(timestamps, codes) if c in THUNDERSTORM_CODES]


def night_hours(timestamps: list[str], is_day: list[int]) -> list[str]:
    """夜間（is_day=0）の時刻を返す。無ければ空リスト。

    気温グラフの背景で夜の時間帯も色分けしたいという声を受けて追加する
    （Issue #509）。thunderstorm_hours と同じ形（時刻の一覧）で返し、
    利用側（フロント）で連続区間にまとめて ReferenceArea として描ける
    ようにする。
    """
    return [t for t, day in zip(timestamps, is_day) if day == 0]


def _peak_value(timestamps: list[str], values: list[float | None]) -> dict[str, Any] | None:
    """系列が最大になる時刻と値を返す。値が全て欠測なら None。"""
    best_index = None
    best_value = None
    for i, v in enumerate(values):
        if v is None:
            continue
        if best_value is None or v > best_value:
            best_value = v
            best_index = i
    if best_index is None:
        return None
    return {"time": timestamps[best_index], "value": best_value}


def cape_peak(timestamps: list[str], values: list[float | None]) -> dict[str, Any] | None:
    """CAPE（対流有効位置エネルギー）が最大になる時刻と値を返す。

    雷雨が来る時刻（thunderstorm_hours）に加え、どのくらい強まりそうかの
    目安として使う。値が全て欠測なら None。
    """
    return _peak_value(timestamps, values)


def _trough_value(timestamps: list[str], values: list[float | None]) -> dict[str, Any] | None:
    """系列が最小になる時刻と値を返す（_peak_value と対になる最小値版）。"""
    best_index = None
    best_value = None
    for i, v in enumerate(values):
        if v is None:
            continue
        if best_value is None or v < best_value:
            best_value = v
            best_index = i
    if best_index is None:
        return None
    return {"time": timestamps[best_index], "value": best_value}


def _format_fetched_at_display(fetched_at: datetime) -> str:
    """fetched_at を _format_observed_at_display と同じ読みやすい形式にする。"""
    return fetched_at.strftime("%Y-%m-%d %H:%M JST")


def format_yesterday_precipitation(raw: dict[str, Any]) -> dict[str, Any]:
    """fetch_yesterday_precipitation() の生レスポンスから前日の降水量を取り出す。

    今日の降水量（precipitation_sum、format_forecast() 側）と比較できるように
    する（Issue #716）。past_days=1 / forecast_days=1 のリクエストなので
    daily の各配列は [前日, 本日] の2件になり、前日分は index 0。
    """
    daily = raw["daily"]
    daily_units = raw.get("daily_units", {})
    return {
        "precipitation_sum_yesterday": {
            "value": _round_precipitation(daily["precipitation_sum"][0]),
            "unit": daily_units.get("precipitation_sum", "mm"),
        },
    }


def filter_weather_fields(
    data: dict[str, Any], fields: list[str] | None
) -> dict[str, Any]:
    """/weather のレスポンスを、指定された項目名だけに絞る。

    毎回全項目が返って重いという声を受け、/weather/series の labels
    （Issue #730）と同じ考え方の軽量オプションを設ける（Issue #740）。
    fields が None（未指定）なら絞り込まず全件を返す。存在しない項目名は
    labels と同じ方針で黙って無視し、400にはしない。
    """
    if fields is None:
        return data
    field_set = set(fields)
    return {key: value for key, value in data.items() if key in field_set}


def _series_by_time(
    timestamps: list[str], series_list: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """series（項目ごとに values 配列を持つ列指向の形）を、時刻ごとにまとめた
    行指向の形に変換する。

    「項目ごとに配列が分かれてて見づらい」という声を受け、既存の timestamps /
    series はグラフ描画がそのまま使うため変更せず、別のキーで追加する
    （Issue #701）。
    """
    return [
        {
            "time": time,
            "values": {
                series["label"]: series["values"][index] for series in series_list
            },
        }
        for index, time in enumerate(timestamps)
    ]


def format_hourly_series(
    raw: dict[str, Any], now: datetime | None = None, labels: list[str] | None = None
) -> dict[str, Any]:
    """時系列の生 JSON を、1 つのチャートに重ねられる形に整える。

    気温(°C)と湿度(%)は単位もスケールも違うので、同じ軸には載せられない。
    系列ごとに unit と min/max を持たせ、利用側が軸を分けて描けるようにする。
    時刻は共通の 1 本（timestamps）にまとめ、系列側は値の配列だけを持つ。

    時系列には observed_at のような単一の観測時刻が無いため、いつ取得した
    データか分からないという声を受け、この整形処理を呼んだ時点の日本時間を
    fetched_at / fetched_at_display として付加する（Issue #650）。テストから
    固定時刻を注入できるよう now を引数で受け取る。

    項目が増えて重く感じるという声を受け、よく使う系列だけに絞れる軽量
    オプションを設ける（Issue #730）。labels に系列のラベル（例:「気温」）の
    一覧を渡すと、series / by_time をそれに含まれるものだけに絞る。
    timestamps や conditions、daily_summary 等の日次サマリーは系列の絞り込みに
    関係なく常にフルで返す（サマリー自体は軽量なため）。labels が None（未指定）
    なら全件を返す既存の挙動のまま。一致する系列が無いラベルは黙って無視する
    （存在しない項目名を渡しても400にはしない）。
    """
    fetched_at = now if now is not None else datetime.now(JST)
    hourly = _dedupe_consecutive_hours(raw["hourly"])
    units = raw.get("hourly_units", {})
    timestamps = hourly["time"]

    if "uv_index" in hourly:
        uv_index = [_clamp_uv_index(v) for v in hourly["uv_index"]]
        if "is_day" in hourly:
            uv_index = _zero_uv_index_at_night(uv_index, hourly["is_day"])
        hourly["uv_index"] = uv_index

    if "uv_index_clear_sky" in hourly:
        uv_index_clear_sky = [_clamp_uv_index(v) for v in hourly["uv_index_clear_sky"]]
        if "is_day" in hourly:
            uv_index_clear_sky = _zero_uv_index_at_night(uv_index_clear_sky, hourly["is_day"])
        hourly["uv_index_clear_sky"] = uv_index_clear_sky

    if "visibility" in hourly:
        hourly["visibility"] = [_round_visibility(v) for v in hourly["visibility"]]

    if "rain" in hourly:
        hourly["rain"] = [_round_precipitation(v) for v in hourly["rain"]]

    if "showers" in hourly:
        hourly["showers"] = [_round_precipitation(v) for v in hourly["showers"]]

    if "et0_fao_evapotranspiration" in hourly:
        hourly["et0_fao_evapotranspiration"] = [
            _round_evapotranspiration(v) for v in hourly["et0_fao_evapotranspiration"]
        ]

    if "evapotranspiration" in hourly:
        hourly["evapotranspiration"] = [
            _round_evapotranspiration(v) for v in hourly["evapotranspiration"]
        ]

    if "dew_point_2m" in hourly:
        hourly["dew_point_2m"] = [_round_temperature(v) for v in hourly["dew_point_2m"]]

    if "wet_bulb_temperature_2m" in hourly:
        hourly["wet_bulb_temperature_2m"] = [
            _round_temperature(v) for v in hourly["wet_bulb_temperature_2m"]
        ]

    def _series(key: str, label: str, default_unit: str) -> dict[str, Any] | None:
        """key が hourly に無ければ None を返し、系列自体を出さない。

        新規に要求した項目（例: temperature_120m / temperature_180m）は実 API
        での応答確認ができておらず、Open-Meteo が実際にはそのキーを返さない
        可能性を排除できない（レビュー指摘: PR #376）。存在しないキーを添字で
        読むと `/weather/series` 全体が KeyError で壊れるため、無ければ静かに
        系列を省く。フロント側は `data.series.find(...)` が undefined になり、
        まだ無い項目と同じ扱い（チェックボックス非表示）になる。
        """
        if key not in hourly:
            return None
        values = hourly[key]
        present = [v for v in values if v is not None]
        return {
            "label": label,
            "unit": units.get(key, default_unit),
            "values": values,
            "min": min(present) if present else None,
            "max": max(present) if present else None,
        }

    # 天気コードは数値の大小に意味がなく、他の系列と同じ軸には載せられない。
    # グラフに重ねるのではなく時刻ごとのアイコンとして出すため、series とは別に返す。
    conditions = [
        {"code": code, "description": _weather_description(code)}
        for code in hourly["weather_code"]
    ]

    # サマリーは「今日一日」の話なので、末尾の日付（＝当日）の分だけを見る。
    # timestamps は past_days を含む 48 点あり、全体を平均すると前日が混ざる。
    today = timestamps[-1][:10]
    today_index = [i for i, t in enumerate(timestamps) if t[:10] == today]
    daily_summary = summarize_day(
        [timestamps[i] for i in today_index],
        [hourly["weather_code"][i] for i in today_index],
    )
    daily_condition = daily_representative_condition(
        [hourly["weather_code"][i] for i in today_index],
    )

    thunder_hours = thunderstorm_hours(
        [timestamps[i] for i in today_index],
        [hourly["weather_code"][i] for i in today_index],
    )

    # 夜の時間帯はグラフ全体（過去日＋当日）を通して塗りたいため、thunder_hours
    # と異なり today_index に絞らず timestamps 全体を対象にする。
    night_hours_all = night_hours(timestamps, hourly["is_day"]) if "is_day" in hourly else []

    cape_peak_today = cape_peak(
        [timestamps[i] for i in today_index],
        [hourly["cape"][i] for i in today_index],
    )

    # 最大風速・最大瞬間風速が「何時ごろの予想か分からない」という声を受け、
    # cape_peak と同じ考え方（今日一日のうち系列が最大になる時刻と値）を
    # 風速・突風にも適用する。
    wind_speed_peak_today = _peak_value(
        [timestamps[i] for i in today_index],
        [hourly["wind_speed_10m"][i] for i in today_index],
    )
    wind_gusts_peak_today = _peak_value(
        [timestamps[i] for i in today_index],
        [hourly["wind_gusts_10m"][i] for i in today_index],
    )

    # 気温そのものの最高・最低も「何時頃だったか分からない」という声を受け、
    # apparent_temperature_peak と同じ考え方を気温にも適用する。
    temperature_peak_today = _peak_value(
        [timestamps[i] for i in today_index],
        [hourly["temperature_2m"][i] for i in today_index],
    )
    temperature_trough_today = _trough_value(
        [timestamps[i] for i in today_index],
        [hourly["temperature_2m"][i] for i in today_index],
    )

    # 体感温度の最高・最低が「何時頃だったか分からない」という声を受け、
    # wind_speed_peak と同じ考え方を体感温度（最高・最低の両方）にも適用する。
    apparent_temperature_peak_today = _peak_value(
        [timestamps[i] for i in today_index],
        [hourly["apparent_temperature"][i] for i in today_index],
    )
    apparent_temperature_trough_today = _trough_value(
        [timestamps[i] for i in today_index],
        [hourly["apparent_temperature"][i] for i in today_index],
    )

    # 日射量が一番強かった時刻も同じ考え方で加える。
    shortwave_radiation_peak_today = _peak_value(
        [timestamps[i] for i in today_index],
        [hourly["shortwave_radiation"][i] for i in today_index],
    )

    series_list = [
        s
        for s in [
            _series("temperature_2m", "気温", "°C"),
            _series("temperature_80m", "上空の気温(80m)", "°C"),
            _series("temperature_120m", "上空の気温(120m)", "°C"),
            _series("temperature_180m", "上空の気温(180m)", "°C"),
            _series("temperature_1000hPa", "1000hPaの気温", "°C"),
            _series("temperature_925hPa", "925hPaの気温", "°C"),
            # 湿度・風は既に850hPaの系列があり（relative_humidity_850hPa、
            # wind_speed_850hPa）、気温の現在値(temperature_850hPa)も既にある
            # 一方、時系列だけ無いという声を受けて追加する（Issue #780）。
            _series("temperature_850hPa", "850hPaの気温", "°C"),
            # 風は700hPaまで系列があり、湿度も700hPaの系列が既にある
            # （relative_humidity_700hPa、Issue #502）一方、気温だけ700hPaが
            # 無いという声を受けて追加する（Issue #533）。
            _series("temperature_700hPa", "700hPaの気温", "°C"),
            # 風・湿度は既に600hPaまであり（風はIssue #515）、気温は700hPaまで
            # 見られるようになった一方、600hPaが無いという声を受けて追加する
            # （Issue #542）。
            _series("temperature_600hPa", "600hPaの気温", "°C"),
            # 500hPaの風向き・風速（Issue #487）は既にあり、気温だけ600hPaで
            # 止まっていたという声を受けて追加する。
            _series("temperature_500hPa", "500hPaの気温", "°C"),
            # 500hPaまで見られるようになった一方、400hPaも追加してほしいという
            # 声を受けて追加する（Issue #610）。
            _series("temperature_400hPa", "400hPaの気温", "°C"),
            # 400hPaまで見られるようになった一方、300hPaも追加してほしいという
            # 声を受けて追加する（Issue #644）。
            _series("temperature_300hPa", "300hPaの気温", "°C"),
            # 300hPaまで見られるようになった一方、旅客機が飛ぶ高さ(200hPa)の
            # 風向き・風速は既にある（Issue #705）ので、同じ高さの気温も
            # 見たいという声を受けて追加する（Issue #742）。
            _series("temperature_200hPa", "200hPaの気温", "°C"),
            _series("freezing_level_height", "凍結高度", "m"),
            # 気温・風は既に925hPa・850hPaまで見られる一方、高度は700hPaまでだった
            # という声を受けて追加する（Issue #750）。
            _series("geopotential_height_925hPa", "925hPaの高度", "m"),
            _series("geopotential_height_850hPa", "850hPaの高度", "m"),
            _series("geopotential_height_700hPa", "700hPaの高度", "m"),
            _series("geopotential_height_600hPa", "600hPaの高度", "m"),
            _series("geopotential_height_500hPa", "500hPaの高度", "m"),
            _series("geopotential_height_400hPa", "400hPaの高度", "m"),
            _series("geopotential_height_300hPa", "300hPaの高度", "m"),
            _series("geopotential_height_200hPa", "200hPaの高度", "m"),
            _series("soil_temperature_0cm", "土の温度(地表)", "°C"),
            _series("soil_temperature_6cm", "土の温度(6cm)", "°C"),
            _series("soil_temperature_18cm", "土の温度(18cm)", "°C"),
            _series("soil_temperature_54cm", "土の温度(54cm)", "°C"),
            _series("soil_moisture_0_to_1cm", "土の水分量(表層)", "m³/m³"),
            _series("apparent_temperature", "体感温度", "°C"),
            _series("dew_point_2m", "露点温度", "°C"),
            _series("wet_bulb_temperature_2m", "湿球温度", "°C"),
            _series("vapour_pressure_deficit", "飽差(VPD)", "kPa"),
            _series("relative_humidity_2m", "湿度", "%"),
            # 850hPa気温・湿度は既にあり、風は700hPaまで見られるようになった一方、
            # 700hPaの湿度が無いという声を受けて追加する（Issue #502）。
            _series("relative_humidity_700hPa", "700hPaの湿度", "%"),
            # 気温・風は300hPaまで見られる一方、湿度は700hPa/850hPaで止まって
            # いたという声を受け、同じ高さまで追加する（Issue #672）。
            _series("relative_humidity_600hPa", "600hPaの湿度", "%"),
            _series("relative_humidity_500hPa", "500hPaの湿度", "%"),
            _series("relative_humidity_400hPa", "400hPaの湿度", "%"),
            _series("relative_humidity_300hPa", "300hPaの湿度", "%"),
            # 850hPa気温は既にあり、700hPaの湿度も見られるようになった一方、
            # 850hPaの湿度が無いという声を受けて追加する（Issue #576）。
            _series("relative_humidity_850hPa", "850hPaの湿度", "%"),
            # 気温・風は925hPaまで見られる一方、湿度は850hPaで止まっていたという
            # 声を受けて追加する（Issue #757）。
            _series("relative_humidity_925hPa", "925hPaの湿度", "%"),
            _series("total_column_integrated_water_vapour", "可降水量", "mm"),
            _series("rain", "雨量", "mm"),
            # まとまった雨なのか一時的な雨なのか時間帯ごとに見分けたいという
            # 声を受けて追加する（Issue #607）。現在値・本日合計では既に
            # 「雨」と「にわか雨」が分かれている（Showers.tsx）が、時間ごとの
            # 系列は「雨量」(rain) しか無かった。
            _series("showers", "にわか雨量", "mm"),
            _series("snowfall", "降雪量", "cm"),
            _series("snow_depth", "積雪の深さ", "m"),
            # 積雪の深さは見られる一方、雪に変わる高さ(snowfall_height)が無い
            # という声を受けて追加する（Issue #597）。
            _series("snowfall_height", "雪に変わる高さ", "m"),
            _series("precipitation_probability", "降水確率", "%"),
            _series("et0_fao_evapotranspiration", "蒸発散量", "mm"),
            _series("evapotranspiration", "実蒸発散量", "mm"),
            _series("surface_pressure", "気圧", "hPa"),
            _series("pressure_msl", "海面気圧", "hPa"),
            _series("convective_inhibition", "対流抑制(CIN)", "J/kg"),
            # CAPE 以外の大気不安定指数もほしいという声を受けて追加する
            # （Issue #480）。値が低い/負であるほど大気が不安定とされる。
            _series("lifted_index", "Lifted Index", "°C"),
            _series("boundary_layer_height", "境界層の高さ", "m"),
            _series("cloud_cover", "雲量", "%"),
            _series("cloud_cover_low", "雲量(低層)", "%"),
            _series("cloud_cover_mid", "雲量(中層)", "%"),
            _series("cloud_cover_high", "雲量(高層)", "%"),
            _series("wind_speed_10m", "風速", "km/h"),
            _series("wind_direction_10m", "風向き", "°"),
            _series("wind_gusts_10m", "瞬間風速", "km/h"),
            _series("wind_speed_700hPa", "700hPaの風速", "km/h"),
            _series("wind_direction_700hPa", "700hPaの風向き", "°"),
            _series("wind_speed_600hPa", "600hPaの風速", "km/h"),
            _series("wind_direction_600hPa", "600hPaの風向き", "°"),
            _series("wind_speed_500hPa", "500hPaの風速", "km/h"),
            _series("wind_direction_500hPa", "500hPaの風向き", "°"),
            # 気温の400hPa追加（Issue #610）に合わせて、風も同じ高さまで見られる
            # ようにする。
            _series("wind_speed_400hPa", "400hPaの風速", "km/h"),
            _series("wind_direction_400hPa", "400hPaの風向き", "°"),
            # 気温の300hPa追加（Issue #644）に合わせて、風も同じ高さまで見られる
            # ようにする。
            _series("wind_speed_300hPa", "300hPaの風速", "km/h"),
            _series("wind_direction_300hPa", "300hPaの風向き", "°"),
            # 300hPaまで見られるようになった一方、旅客機が飛ぶ高さ(200hPa)も
            # 見たいという声を受けて追加する（Issue #705）。
            _series("wind_speed_200hPa", "200hPaの風速", "km/h"),
            _series("wind_direction_200hPa", "200hPaの風向き", "°"),
            _series("wind_speed_850hPa", "上空の風速", "km/h"),
            _series("wind_direction_850hPa", "上空の風向き", "°"),
            _series("wind_speed_925hPa", "925hPaの風速", "km/h"),
            _series("wind_direction_925hPa", "925hPaの風向き", "°"),
            _series("wind_speed_80m", "上空の風速(80m)", "km/h"),
            _series("wind_direction_80m", "上空の風向き(80m)", "°"),
            _series("wind_speed_120m", "上空の風速(120m)", "km/h"),
            _series("wind_direction_120m", "上空の風向き(120m)", "°"),
            _series("wind_speed_180m", "上空の風速(180m)", "km/h"),
            _series("wind_direction_180m", "上空の風向き(180m)", "°"),
            _series("uv_index", "紫外線指数", ""),
            _series("uv_index_clear_sky", "紫外線指数(快晴時の目安)", ""),
            _series("shortwave_radiation", "日射量", "W/m²"),
            _series("global_tilted_irradiance", "傾斜面日射量(発電目安)", "W/m²"),
            _series("sunshine_duration", "日照時間", "s"),
            _series("visibility", "視程", "m"),
        ]
        if s is not None
    ]
    if labels is not None:
        wanted = set(labels)
        series_list = [s for s in series_list if s["label"] in wanted]
    series_by_time = _series_by_time(timestamps, series_list)

    return {
        # /weather の location_name 等と揃える。地点が固定のため format_forecast と
        # 同じ定数を使う（Issue #568）。
        "location_name": DEFAULT_LOCATION_NAME,
        "prefecture_name": DEFAULT_PREFECTURE_NAME,
        "city_name": DEFAULT_CITY_NAME,
        "prefecture_name_romaji": DEFAULT_PREFECTURE_NAME_ROMAJI,
        "city_name_romaji": DEFAULT_CITY_NAME_ROMAJI,
        "fetched_at": fetched_at.isoformat(),
        "fetched_at_display": _format_fetched_at_display(fetched_at),
        "timestamps": timestamps,
        "timestamps_utc": [_to_utc_timestamp(t) for t in timestamps],
        "conditions": conditions,
        "daily_summary": daily_summary,
        "daily_condition": daily_condition,
        "thunderstorm_hours": thunder_hours,
        "night_hours": night_hours_all,
        "cape_peak": cape_peak_today,
        "wind_speed_peak": wind_speed_peak_today,
        "wind_gusts_peak": wind_gusts_peak_today,
        "temperature_peak": temperature_peak_today,
        "temperature_trough": temperature_trough_today,
        "apparent_temperature_peak": apparent_temperature_peak_today,
        "apparent_temperature_trough": apparent_temperature_trough_today,
        "shortwave_radiation_peak": shortwave_radiation_peak_today,
        "series": series_list,
        "by_time": series_by_time,
        "coordinates": {
            "latitude": _round_coordinate(raw["latitude"]),
            "longitude": _round_coordinate(raw["longitude"]),
        },
    }
