"""format_forecast のテスト。ネットワークには触らない。

スタブは Open-Meteo が実際に返す形をそのまま写したもの。
"""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest

import app.weather as weather_module
from app.weather import (
    WeatherSeriesFetchError,
    fetch_hourly_series,
    summarize_day,
    daily_representative_condition,
    thunderstorm_hours,
    night_hours,
    cape_peak,
    _trough_value,
    COMPASS_ABBREVIATIONS,
    COMPASS_POINTS,
    CURRENT_FIELDS,
    DAILY_FIELDS,
    HOURLY_FIELDS,
    FIELD_CATEGORIES,
    FIELD_UNITS,
    UNIT_DESCRIPTIONS,
    UNIT_DESCRIPTIONS_EN,
    NULLABLE_FIELD_REASONS,
    SERIES_LABEL_CATEGORIES,
    weather_field_metadata,
    weather_series_field_metadata,
    _clamp_uv_index,
    _compass_abbreviation,
    _compass_direction,
    _condition_sentence,
    _daylight_duration_hours,
    _round_coordinate,
    _round_evapotranspiration,
    _round_humidity,
    _round_precipitation,
    _round_pressure,
    _round_soil_moisture,
    _round_temperature,
    _round_visibility,
    _round_wind_speed,
    _seconds_to_hours,
    WEATHER_CODES,
    WEATHER_CODES_EN,
    _weather_description,
    _weather_description_en,
    _zero_uv_index_at_night,
    _zero_solar_radiation_at_night,
    _dedupe_consecutive_hours,
    _to_utc_timestamp,
    filter_weather_fields,
    format_fetch_duration_ms,
    format_forecast,
    format_hourly_series,
    format_yesterday_precipitation,
)

STUB_RESPONSE = {
    "latitude": 35.68,
    "longitude": 139.76,
    "elevation": 40.0,
    "timezone": "Asia/Tokyo",
    "timezone_abbreviation": "GMT+9",
    "utc_offset_seconds": 32400,
    "current_units": {
        "time": "iso8601",
        "temperature_2m": "°C",
        "relative_humidity_2m": "%",
        "relative_humidity_850hPa": "%",
        "relative_humidity_925hPa": "%",
        "wind_speed_10m": "km/h",
        "wind_direction_10m": "°",
        "wind_gusts_10m": "km/h",
        "wind_speed_80m": "km/h",
        "wind_direction_80m": "°",
        "wind_speed_120m": "km/h",
        "wind_direction_120m": "°",
        "wind_speed_180m": "km/h",
        "wind_direction_180m": "°",
        "apparent_temperature": "°C",
        "precipitation": "mm",
        "rain": "mm",
        "showers": "mm",
        "snowfall": "cm",
        "surface_pressure": "hPa",
        "pressure_msl": "hPa",
        "cloud_cover": "%",
        "cloud_cover_low": "%",
        "cloud_cover_mid": "%",
        "cloud_cover_high": "%",
        "visibility": "m",
        "freezing_level_height": "m",
        "dew_point_2m": "°C",
        "temperature_80m": "°C",
        "temperature_120m": "°C",
        "temperature_180m": "°C",
        "temperature_850hPa": "°C",
        "vapour_pressure_deficit": "kPa",
        "wet_bulb_temperature_2m": "°C",
        "soil_temperature_0cm": "°C",
        "soil_temperature_6cm": "°C",
        "soil_temperature_18cm": "°C",
        "soil_temperature_54cm": "°C",
        "soil_moisture_0_to_1cm": "m³/m³",
        "soil_moisture_1_to_3cm": "m³/m³",
        "soil_moisture_3_to_9cm": "m³/m³",
        "shortwave_radiation": "W/m²",
        "direct_radiation": "W/m²",
        "diffuse_radiation": "W/m²",
        "direct_normal_irradiance": "W/m²",
        "snow_depth": "m",
        "uv_index": "",
    },
    "current": {
        "time": "2026-07-21T09:00",
        "temperature_2m": 28.4,
        "relative_humidity_2m": 71,
        "relative_humidity_850hPa": 58.4,
        "relative_humidity_925hPa": 65.2,
        "wind_speed_10m": 12.3,
        "wind_direction_10m": 250,
        "wind_gusts_10m": 24.8,
        "wind_speed_80m": 18.6,
        "wind_direction_80m": 230,
        "wind_speed_120m": 21.4,
        "wind_direction_120m": 232,
        "wind_speed_180m": 25.0,
        "wind_direction_180m": 236,
        "apparent_temperature": 33.1,
        "precipitation": 0.0,
        "rain": 0.0,
        "showers": 0.0,
        "snowfall": 0.0,
        "surface_pressure": 1008.2,
        "pressure_msl": 1012.6,
        "cloud_cover": 40,
        "cloud_cover_low": 10,
        "cloud_cover_mid": 20,
        "cloud_cover_high": 30,
        "weather_code": 1,
        "is_day": 1,
        "visibility": 24140.0,
        "freezing_level_height": 4800.0,
        "dew_point_2m": 22.6,
        "temperature_80m": 27.6,
        "temperature_120m": 24.2,
        "temperature_180m": 23.4,
        "temperature_850hPa": 15.9,
        "vapour_pressure_deficit": 1.42,
        "wet_bulb_temperature_2m": 24.3,
        "soil_temperature_0cm": 30.5,
        "soil_temperature_6cm": 27.8,
        "soil_temperature_18cm": 25.1,
        "soil_temperature_54cm": 21.6,
        "soil_moisture_0_to_1cm": 0.28,
        "soil_moisture_1_to_3cm": 0.31,
        "soil_moisture_3_to_9cm": 0.33,
        "soil_moisture_9_to_27cm": 0.35,
        "soil_moisture_27_to_81cm": 0.37,
        "shortwave_radiation": 412.0,
        "direct_radiation": 298.0,
        "diffuse_radiation": 114.0,
        "direct_normal_irradiance": 612.5,
        "snow_depth": 0.0,
        "uv_index": 5.2,
    },
    "daily_units": {
        "time": "iso8601",
        "uv_index_max": "",
        "uv_index_clear_sky_max": "",
        "shortwave_radiation_sum": "MJ/m²",
        "sunrise": "iso8601",
        "sunset": "iso8601",
        "temperature_2m_max": "°C",
        "temperature_2m_min": "°C",
        "temperature_2m_mean": "°C",
        "precipitation_probability_max": "%",
        "precipitation_probability_mean": "%",
        "precipitation_probability_min": "%",
        "sunshine_duration": "s",
        "et0_fao_evapotranspiration": "mm",
        "precipitation_hours": "h",
        "precipitation_sum": "mm",
        "rain_sum": "mm",
        "showers_sum": "mm",
        "snowfall_sum": "cm",
        "wind_speed_10m_max": "km/h",
        "wind_direction_10m_dominant": "°",
        "apparent_temperature_max": "°C",
        "apparent_temperature_min": "°C",
        "apparent_temperature_mean": "°C",
        "wind_gusts_10m_max": "km/h",
        "relative_humidity_2m_max": "%",
        "relative_humidity_2m_min": "%",
        "relative_humidity_2m_mean": "%",
    },
    "daily": {
        "time": ["2026-07-21", "2026-07-22"],
        "weather_code": [1, 61],
        "uv_index_max": [7.8],
        "uv_index_clear_sky_max": [8.1],
        "shortwave_radiation_sum": [23.4],
        "sunrise": ["2026-07-21T04:44"],
        "sunset": ["2026-07-21T18:47"],
        "temperature_2m_max": [33.2, 29.5],
        "temperature_2m_min": [24.7, 22.0],
        "temperature_2m_mean": [28.9],
        "precipitation_probability_max": [20, 70],
        "precipitation_probability_mean": [11],
        "precipitation_probability_min": [2],
        "sunshine_duration": [36420.0],
        "et0_fao_evapotranspiration": [4.33],
        "precipitation_hours": [3.0],
        "precipitation_sum": [12.5],
        "rain_sum": [12.5],
        "showers_sum": [1.5],
        "snowfall_sum": [0.0],
        "wind_speed_10m_max": [18.4],
        "wind_direction_10m_dominant": [250],
        "apparent_temperature_max": [36.9],
        "apparent_temperature_min": [26.1],
        "apparent_temperature_mean": [31.2],
        "wind_gusts_10m_max": [42.6],
        "relative_humidity_2m_max": [85],
        "relative_humidity_2m_min": [55],
        "relative_humidity_2m_mean": [68],
    },
}


def test_format_forecast_maps_values_and_units():
    result = format_forecast(STUB_RESPONSE)

    assert result["observed_at"] == "2026-07-21T09:00"
    assert result["observed_at_display"] == "2026-07-21 09:00 JST"
    assert result["observed_at_display_ja"] == "7月21日 9時00分"
    assert result["temperature"] == {"value": 28.4, "unit": "°C"}
    assert result["apparent_temperature"] == {"value": 33.1, "unit": "°C"}
    assert result["dew_point"] == {"value": 22.6, "unit": "°C"}
    assert result["temperature_80m"] == {"value": 27.6, "unit": "°C"}
    assert result["temperature_120m"] == {"value": 24.2, "unit": "°C"}
    assert result["temperature_180m"] == {"value": 23.4, "unit": "°C"}
    assert result["temperature_aloft"] == {"value": 15.9, "unit": "°C"}
    assert result["temperature_diff_ground_aloft"]["unit"] == "°C"
    assert result["temperature_diff_ground_aloft"]["value"] == pytest.approx(12.5)
    assert result["vapor_pressure_deficit"] == {"value": 1.42, "unit": "kPa"}
    assert result["wet_bulb_temperature"] == {"value": 24.3, "unit": "°C"}
    assert result["soil_temperature"] == {"value": 30.5, "unit": "°C"}
    assert result["soil_temperature_deep"] == {"value": 27.8, "unit": "°C"}
    assert result["soil_temperature_deeper"] == {"value": 25.1, "unit": "°C"}
    assert result["soil_temperature_deepest"] == {"value": 21.6, "unit": "°C"}
    assert result["soil_moisture"] == {"value": 0.28, "unit": "m³/m³"}
    assert result["soil_moisture_deep"] == {"value": 0.31, "unit": "m³/m³"}
    assert result["soil_moisture_deeper"] == {"value": 0.33, "unit": "m³/m³"}
    assert result["soil_moisture_deepest"] == {"value": 0.35, "unit": "m³/m³"}
    assert result["soil_moisture_bedrock"] == {"value": 0.37, "unit": "m³/m³"}
    assert result["humidity"] == {"value": 71, "unit": "%"}
    assert result["wind_speed"] == {"value": 12.3, "unit": "km/h"}
    assert result["wind_direction"] == {
        "value": 250,
        "unit": "°",
        "compass": "西南西",
        "abbreviation": "WSW",
    }
    assert result["wind_gusts"] == {"value": 24.8, "unit": "km/h"}
    assert result["wind_speed_80m"] == {"value": 18.6, "unit": "km/h"}
    assert result["wind_direction_80m"] == {
        "value": 230,
        "unit": "°",
        "compass": "南西",
        "abbreviation": "SW",
    }
    assert result["wind_speed_120m"] == {"value": 21.4, "unit": "km/h"}
    assert result["wind_direction_120m"] == {
        "value": 232,
        "unit": "°",
        "compass": "南西",
        "abbreviation": "SW",
    }
    assert result["wind_speed_180m"] == {"value": 25.0, "unit": "km/h"}
    assert result["wind_direction_180m"] == {
        "value": 236,
        "unit": "°",
        "compass": "南西",
        "abbreviation": "SW",
    }
    assert result["precipitation"] == {"value": 0.0, "unit": "mm"}
    assert result["rain"] == {"value": 0.0, "unit": "mm"}
    assert result["showers"] == {"value": 0.0, "unit": "mm"}
    assert result["snowfall"] == {"value": 0.0, "unit": "cm"}
    assert result["pressure"] == {"value": 1008.2, "unit": "hPa"}
    assert result["sea_level_pressure"] == {"value": 1012.6, "unit": "hPa"}
    assert result["cloud_cover"] == {"value": 40, "unit": "%"}
    assert result["cloud_cover_low"] == {"value": 10, "unit": "%"}
    assert result["cloud_cover_mid"] == {"value": 20, "unit": "%"}
    assert result["cloud_cover_high"] == {"value": 30, "unit": "%"}
    assert result["visibility"] == {"value": 24140.0, "unit": "m"}
    assert result["freezing_level_height"] == {"value": 4800.0, "unit": "m"}
    assert result["solar_radiation"] == {"value": 412.0, "unit": "W/m²"}
    assert result["solar_radiation_direct"] == {"value": 298.0, "unit": "W/m²"}
    assert result["solar_radiation_direct_normal"] == {"value": 612.5, "unit": "W/m²"}
    assert result["solar_radiation_diffuse"] == {"value": 114.0, "unit": "W/m²"}
    assert result["solar_radiation_sum"] == {"value": 23.4, "unit": "MJ/m²"}
    assert result["snow_depth"] == {"value": 0.0, "unit": "m"}
    assert result["uv_index"] == {"value": 5.2, "unit": ""}
    assert result["uv_index_max"] == {"value": 7.8, "unit": ""}
    assert result["uv_index_clear_sky_max"] == {"value": 8.1, "unit": ""}
    assert result["temperature_max"] == {"value": 33.2, "unit": "°C", "date": "2026-07-21"}
    assert result["temperature_min"] == {"value": 24.7, "unit": "°C", "date": "2026-07-21"}
    assert result["temperature_mean"] == {"value": 28.9, "unit": "°C"}
    assert result["apparent_temperature_max"] == {"value": 36.9, "unit": "°C"}
    assert result["apparent_temperature_min"] == {"value": 26.1, "unit": "°C"}
    assert result["apparent_temperature_mean"] == {"value": 31.2, "unit": "°C"}
    assert result["humidity_max"] == {"value": 85, "unit": "%"}
    assert result["humidity_min"] == {"value": 55, "unit": "%"}
    assert result["humidity_mean"] == {"value": 68, "unit": "%"}
    assert result["humidity_aloft"] == {"value": 58.4, "unit": "%"}
    assert result["humidity_diff_ground_aloft"]["unit"] == "%"
    assert result["humidity_diff_ground_aloft"]["value"] == pytest.approx(12.6)
    assert result["humidity_aloft_925hpa"] == {"value": 65.2, "unit": "%"}
    assert result["precipitation_probability"] == {
        "value": 20,
        "unit": "%",
        "date": "2026-07-21",
    }
    assert result["precipitation_probability_mean"] == {"value": 11, "unit": "%"}
    assert result["precipitation_probability_min"] == {"value": 2, "unit": "%"}
    assert result["sunshine_duration"] == {"value": 36420.0 / 3600, "unit": "h"}
    assert result["evapotranspiration"] == {"value": 4.33, "unit": "mm"}
    assert result["precipitation_hours"] == {"value": 3.0, "unit": "h"}
    assert result["precipitation_sum"] == {"value": 12.5, "unit": "mm"}
    assert result["rain_sum"] == {"value": 12.5, "unit": "mm"}
    assert result["showers_sum"] == {"value": 1.5, "unit": "mm"}
    assert result["snowfall_sum"] == {"value": 0.0, "unit": "cm"}
    assert result["wind_speed_max"] == {"value": 18.4, "unit": "km/h"}
    assert result["wind_gusts_max"] == {"value": 42.6, "unit": "km/h"}
    assert result["wind_direction_dominant"] == {
        "value": 250,
        "unit": "°",
        "compass": "西南西",
        "abbreviation": "WSW",
    }
    assert result["sunrise"] == "2026-07-21T04:44"
    assert result["sunset"] == "2026-07-21T18:47"
    assert result["daylight_duration"] == {"value": 14.05, "unit": "h"}
    assert result["is_day"] is True
    assert result["condition"] == {
        "code": 1,
        "description": "晴れ",
        "description_en": "Mainly clear",
        "sentence": "晴れ、気温28.4°C、西南西の風 12.3km/h",
    }
    assert result["tomorrow"] == {
        "date": "2026-07-22",
        "condition": {
            "code": 61,
            "description": "雨（弱い）",
            "description_en": "Light rain",
        },
        "temperature_max": {"value": 29.5, "unit": "°C"},
        "temperature_min": {"value": 22.0, "unit": "°C"},
        "precipitation_probability_max": {"value": 70, "unit": "%"},
    }
    assert result["coordinates"] == {"latitude": 35.68, "longitude": 139.76}
    assert result["location_name"] == "東京都千代田区"
    assert result["prefecture_name"] == "東京都"
    assert result["city_name"] == "千代田区"
    assert result["prefecture_name_romaji"] == "Tokyo"
    assert result["city_name_romaji"] == "Chiyoda"
    assert result["elevation"] == {"value": 40.0, "unit": "m"}
    assert result["timezone"] == {
        "name": "Asia/Tokyo",
        "abbreviation": "GMT+9",
        "utc_offset_seconds": 32400,
    }


def test_format_yesterday_precipitation_reads_first_day_as_yesterday():
    """past_days=1 / forecast_days=1 のレスポンスでは daily の index 0 が前日分。

    fetch_forecast() 側（本日分が index 0 という前提）とは別のリクエストの
    結果であり、互いのインデックスの意味を混同していないことを確認する
    （Issue #716）。
    """
    raw = {
        "daily": {
            "time": ["2026-07-20", "2026-07-21"],
            "precipitation_sum": [3.45, 12.5],
        },
        "daily_units": {"precipitation_sum": "mm"},
    }

    result = format_yesterday_precipitation(raw)

    assert result["precipitation_sum_yesterday"] == {"value": 3.5, "unit": "mm"}


def test_filter_weather_fields_keeps_only_requested_keys():
    """fields を渡すと、指定した項目名だけに絞られる（Issue #740）。"""
    data = {"temperature": {"value": 20.1, "unit": "°C"}, "humidity": {"value": 50, "unit": "%"}}

    result = filter_weather_fields(data, ["temperature"])

    assert result == {"temperature": {"value": 20.1, "unit": "°C"}}


def test_filter_weather_fields_ignores_unknown_field_name():
    """存在しない項目名を渡しても落ちず、単に該当する項目が無いだけになる
    （/weather/series の labels と同じ方針）。"""
    data = {"temperature": {"value": 20.1, "unit": "°C"}}

    result = filter_weather_fields(data, ["存在しない項目"])

    assert result == {}


def test_filter_weather_fields_without_fields_returns_everything():
    """fields を渡さない（None）既存の挙動は変わらない。"""
    data = {"temperature": {"value": 20.1, "unit": "°C"}, "humidity": {"value": 50, "unit": "%"}}

    assert filter_weather_fields(data, None) == data


def test_format_forecast_groups_location_and_precipitation_fields():
    """地点名・観測時刻は先頭に、降水関連の項目はまとめて連続させる。"""
    result = format_forecast(STUB_RESPONSE)
    keys = list(result.keys())

    assert keys.index("location_name") < keys.index("temperature")
    assert keys.index("observed_at") < keys.index("temperature")

    precipitation_keys = [
        "precipitation",
        "precipitation_probability",
        "precipitation_probability_mean",
        "precipitation_probability_min",
        "precipitation_hours",
        "precipitation_sum",
    ]
    positions = sorted(keys.index(k) for k in precipitation_keys)
    assert positions[-1] - positions[0] == len(precipitation_keys) - 1


def test_format_forecast_groups_temperature_and_humidity_fields():
    """気温系・湿度系は、現在値と本日の最高・最低が隣接するようにまとめる。"""
    result = format_forecast(STUB_RESPONSE)
    keys = list(result.keys())

    temperature_keys = [
        "temperature",
        "apparent_temperature",
        "dew_point",
        "temperature_max",
        "temperature_min",
        "temperature_mean",
        "apparent_temperature_max",
        "apparent_temperature_min",
        "apparent_temperature_mean",
    ]
    positions = sorted(keys.index(k) for k in temperature_keys)
    assert positions[-1] - positions[0] == len(temperature_keys) - 1

    humidity_keys = ["humidity", "humidity_max", "humidity_min", "humidity_mean"]
    positions = sorted(keys.index(k) for k in humidity_keys)
    assert positions[-1] - positions[0] == len(humidity_keys) - 1


def test_compass_direction_maps_cardinal_points():
    assert _compass_direction(0) == "北"
    assert _compass_direction(90) == "東"
    assert _compass_direction(180) == "南"
    assert _compass_direction(270) == "西"


def test_compass_direction_maps_boundary_values():
    assert _compass_direction(11.24) == "北"
    assert _compass_direction(11.25) == "北北東"


def test_compass_direction_wraps_around_north():
    assert _compass_direction(348.74) == "北北西"
    assert _compass_direction(348.75) == "北"
    assert _compass_direction(349) == "北"
    assert _compass_direction(360) == "北"


def test_compass_abbreviation_maps_cardinal_points():
    assert _compass_abbreviation(0) == "N"
    assert _compass_abbreviation(90) == "E"
    assert _compass_abbreviation(180) == "S"
    assert _compass_abbreviation(270) == "W"


def test_compass_abbreviation_matches_compass_direction_for_wind_speed():
    # Wind.tsx の formatWindSpeed で compass の代わりに使う想定のため、
    # STUB_RESPONSE の風向き（250°、西南西）と対応が取れていることを確認する。
    assert _compass_abbreviation(250) == "WSW"


def test_compass_abbreviation_maps_boundary_values():
    assert _compass_abbreviation(11.24) == "N"
    assert _compass_abbreviation(11.25) == "NNE"


def test_compass_abbreviation_wraps_around_north():
    assert _compass_abbreviation(348.74) == "NNW"
    assert _compass_abbreviation(348.75) == "N"
    assert _compass_abbreviation(349) == "N"
    assert _compass_abbreviation(360) == "N"


def test_compass_abbreviation_always_matches_compass_direction():
    """compass と abbreviation は同じ16方位表を指すため、全度数で対応が取れること。

    レビュー指摘（PR #420）: _compass_abbreviation が _compass_direction の
    +11.25 の境界補正を欠いたまま実装され、0〜359°のうち約半分でずれていた。
    カーディナルポイント（0/90/180/270）はどちらの式でも同じインデックスに
    なるため、そのテストだけでは検出できなかった。度数を1つずつ全数チェックする。
    """
    compass_to_abbreviation = dict(zip(COMPASS_POINTS, COMPASS_ABBREVIATIONS))
    for degrees in range(360):
        assert _compass_abbreviation(degrees) == compass_to_abbreviation[_compass_direction(degrees)]


STUB_SERIES = {
    "latitude": 35.68,
    "longitude": 139.76,
    "hourly_units": {
        "time": "iso8601",
        "weather_code": "wmo code",
        "cape": "J/kg",
        "convective_inhibition": "J/kg",
        "lifted_index": "°C",
        "boundary_layer_height": "m",
        "cloud_cover": "%",
        "cloud_cover_low": "%",
        "cloud_cover_mid": "%",
        "cloud_cover_high": "%",
        "temperature_2m": "°C",
        "temperature_80m": "°C",
        "temperature_120m": "°C",
        "temperature_180m": "°C",
        "temperature_1000hPa": "°C",
        "temperature_925hPa": "°C",
        "temperature_850hPa": "°C",
        "temperature_700hPa": "°C",
        "temperature_600hPa": "°C",
        "temperature_500hPa": "°C",
        "temperature_400hPa": "°C",
        "temperature_300hPa": "°C",
        "temperature_200hPa": "°C",
        "freezing_level_height": "m",
        "geopotential_height_925hPa": "m",
        "geopotential_height_850hPa": "m",
        "geopotential_height_700hPa": "m",
        "geopotential_height_600hPa": "m",
        "geopotential_height_500hPa": "m",
        "geopotential_height_400hPa": "m",
        "geopotential_height_300hPa": "m",
        "geopotential_height_200hPa": "m",
        "soil_temperature_0cm": "°C",
        "soil_temperature_6cm": "°C",
        "soil_temperature_18cm": "°C",
        "soil_temperature_54cm": "°C",
        "soil_moisture_0_to_1cm": "m³/m³",
        "apparent_temperature": "°C",
        "dew_point_2m": "°C",
        "wet_bulb_temperature_2m": "°C",
        "vapour_pressure_deficit": "kPa",
        "relative_humidity_2m": "%",
        "relative_humidity_700hPa": "%",
        "relative_humidity_600hPa": "%",
        "relative_humidity_500hPa": "%",
        "relative_humidity_400hPa": "%",
        "relative_humidity_300hPa": "%",
        "relative_humidity_850hPa": "%",
        "relative_humidity_925hPa": "%",
        "total_column_integrated_water_vapour": "mm",
        "rain": "mm",
        "showers": "mm",
        "snowfall": "cm",
        "snow_depth": "m",
        "snowfall_height": "m",
        "precipitation_probability": "%",
        "et0_fao_evapotranspiration": "mm",
        "evapotranspiration": "mm",
        "surface_pressure": "hPa",
        "pressure_msl": "hPa",
        "wind_speed_10m": "km/h",
        "wind_direction_10m": "°",
        "wind_gusts_10m": "km/h",
        "wind_speed_700hPa": "km/h",
        "wind_direction_700hPa": "°",
        "wind_speed_600hPa": "km/h",
        "wind_direction_600hPa": "°",
        "wind_speed_500hPa": "km/h",
        "wind_direction_500hPa": "°",
        "wind_speed_400hPa": "km/h",
        "wind_direction_400hPa": "°",
        "wind_speed_300hPa": "km/h",
        "wind_direction_300hPa": "°",
        "wind_speed_200hPa": "km/h",
        "wind_direction_200hPa": "°",
        "wind_speed_850hPa": "km/h",
        "wind_direction_850hPa": "°",
        "wind_speed_925hPa": "km/h",
        "wind_direction_925hPa": "°",
        "wind_speed_80m": "km/h",
        "wind_direction_80m": "°",
        "wind_speed_120m": "km/h",
        "wind_direction_120m": "°",
        "wind_speed_180m": "km/h",
        "wind_direction_180m": "°",
        "is_day": "",
        "uv_index": "",
        "uv_index_clear_sky": "",
        "shortwave_radiation": "W/m²",
        "global_tilted_irradiance": "W/m²",
        "sunshine_duration": "s",
        "visibility": "m",
    },
    "hourly": {
        "time": ["2026-07-21T00:00", "2026-07-21T01:00", "2026-07-21T02:00"],
        "weather_code": [0, 3, 61],
        "cape": [120.0, 480.0, 90.0],
        "convective_inhibition": [-15.0, -60.0, -5.0],
        "lifted_index": [2.5, -3.0, 1.0],
        "boundary_layer_height": [850.0, 620.0, 300.0],
        "cloud_cover": [20, 55, 90],
        "cloud_cover_low": [10, 40, 80],
        "cloud_cover_mid": [15, 30, 50],
        "cloud_cover_high": [5, 20, 35],
        "temperature_2m": [26.1, 25.4, 24.9],
        "temperature_80m": [24.8, 24.1, 23.6],
        "temperature_120m": [24.2, 23.5, 23.0],
        "temperature_180m": [23.4, 22.7, 22.2],
        "temperature_1000hPa": [27.0, 26.3, 25.7],
        "temperature_925hPa": [23.6, 23.0, 22.5],
        "temperature_850hPa": [17.0, 16.5, 16.0],
        "temperature_700hPa": [10.4, 9.8, 9.1],
        "temperature_600hPa": [4.1, 3.6, 3.0],
        "temperature_500hPa": [-4.2, -4.8, -5.3],
        "temperature_400hPa": [-16.8, -17.5, -18.2],
        "temperature_300hPa": [-30.4, -31.2, -32.0],
        "temperature_200hPa": [-42.5, -43.3, -44.1],
        "freezing_level_height": [3200.0, 3100.0, 3000.0],
        "geopotential_height_925hPa": [760.0, 755.0, 750.0],
        "geopotential_height_850hPa": [1510.0, 1505.0, 1500.0],
        "geopotential_height_700hPa": [3120.0, 3105.0, 3090.0],
        "geopotential_height_600hPa": [4410.0, 4395.0, 4380.0],
        "geopotential_height_500hPa": [5820.0, 5805.0, 5790.0],
        "geopotential_height_400hPa": [7340.0, 7320.0, 7300.0],
        "geopotential_height_300hPa": [9220.0, 9195.0, 9170.0],
        "geopotential_height_200hPa": [11800.0, 11770.0, 11740.0],
        "soil_temperature_0cm": [29.8, 28.6, 27.1],
        "soil_temperature_6cm": [27.5, 27.0, 26.4],
        "soil_temperature_18cm": [25.2, 25.0, 24.8],
        "soil_temperature_54cm": [21.9, 21.8, 21.7],
        "soil_moisture_0_to_1cm": [0.32, 0.30, 0.29],
        "apparent_temperature": [27.3, 26.5, 25.8],
        "dew_point_2m": [21.8, 21.5, 21.2],
        "wet_bulb_temperature_2m": [23.5, 23.1, 22.6],
        "vapour_pressure_deficit": [0.85, 0.78, 0.68],
        "relative_humidity_2m": [78, 81, 85],
        "relative_humidity_700hPa": [55.0, 60.0, 62.0],
        "relative_humidity_600hPa": [48.0, 52.0, 54.0],
        "relative_humidity_500hPa": [40.0, 43.0, 45.0],
        "relative_humidity_400hPa": [32.0, 34.0, 36.0],
        "relative_humidity_300hPa": [25.0, 27.0, 28.0],
        "relative_humidity_850hPa": [68.0, 71.0, 74.0],
        "relative_humidity_925hPa": [72.0, 75.0, 78.0],
        "total_column_integrated_water_vapour": [42.5, 45.1, 48.3],
        "rain": [0.0, 0.5, 1.2],
        "showers": [0.0, 0.0, 0.8],
        "snowfall": [0.0, 0.0, 0.0],
        "snow_depth": [0.02, 0.02, 0.03],
        "snowfall_height": [1800.0, 1750.0, 1700.0],
        "precipitation_probability": [10, 30, 60],
        "et0_fao_evapotranspiration": [0.1, 0.2, 0.3],
        "evapotranspiration": [0.3, 0.5, 0.9],
        "surface_pressure": [1008.2, 1008.0, 1007.6],
        "pressure_msl": [1010.5, 1010.3, 1009.9],
        "wind_speed_10m": [8.1, 9.4, 10.2],
        "wind_direction_10m": [200.0, 210.0, 220.0],
        "wind_gusts_10m": [15.2, 17.8, 19.6],
        "wind_speed_700hPa": [30.2, 32.0, 33.6],
        "wind_direction_700hPa": [225.0, 235.0, 245.0],
        "wind_speed_600hPa": [36.5, 38.4, 40.1],
        "wind_direction_600hPa": [232.0, 241.0, 250.0],
        "wind_speed_500hPa": [42.8, 45.2, 47.5],
        "wind_direction_500hPa": [240.0, 248.0, 256.0],
        "wind_speed_400hPa": [50.1, 52.6, 54.9],
        "wind_direction_400hPa": [244.0, 252.0, 260.0],
        "wind_speed_300hPa": [58.3, 60.9, 63.4],
        "wind_direction_300hPa": [248.0, 255.0, 263.0],
        "wind_speed_200hPa": [68.1, 71.4, 74.6],
        "wind_direction_200hPa": [251.0, 258.0, 266.0],
        "wind_speed_850hPa": [24.5, 26.1, 28.3],
        "wind_direction_850hPa": [230.0, 240.0, 250.0],
        "wind_speed_925hPa": [20.1, 21.4, 22.8],
        "wind_direction_925hPa": [235.0, 245.0, 255.0],
        "wind_speed_80m": [18.2, 19.5, 20.1],
        "wind_direction_80m": [228.0, 238.0, 248.0],
        "wind_speed_120m": [21.4, 22.8, 23.9],
        "wind_direction_120m": [232.0, 242.0, 252.0],
        "wind_speed_180m": [25.0, 26.6, 27.9],
        "wind_direction_180m": [236.0, 246.0, 256.0],
        "is_day": [1, 1, 1],
        "uv_index": [0.2, 1.5, 3.1],
        "uv_index_clear_sky": [0.3, 1.8, 3.6],
        "shortwave_radiation": [412.0, 350.0, 0.0],
        "global_tilted_irradiance": [430.0, 300.0, 0.0],
        "sunshine_duration": [3600.0, 1800.0, 0.0],
        "visibility": [22000.0, 18500.0, 9200.0],
    },
}


def test_format_hourly_series_includes_location_name():
    """/weather と同じ地点名項目を返す（Issue #568）。"""
    result = format_hourly_series(STUB_SERIES)

    assert result["location_name"] == "東京都千代田区"
    assert result["prefecture_name"] == "東京都"
    assert result["city_name"] == "千代田区"
    assert result["prefecture_name_romaji"] == "Tokyo"
    assert result["city_name_romaji"] == "Chiyoda"


def test_format_hourly_series_includes_fetched_at():
    """いつ取得したデータか分からないという声を受けて追加する（Issue #650）。"""
    fixed_now = datetime(2026, 10, 28, 5, 12, tzinfo=ZoneInfo("Asia/Tokyo"))
    result = format_hourly_series(STUB_SERIES, now=fixed_now)

    assert result["fetched_at"] == fixed_now.isoformat()
    assert result["fetched_at_display"] == "2026-10-28 05:12 JST"


def test_series_shares_one_timeline():
    result = format_hourly_series(STUB_SERIES)

    assert result["timestamps"] == STUB_SERIES["hourly"]["time"]
    for series in result["series"]:
        assert len(series["values"]) == len(result["timestamps"])


def test_series_includes_utc_timestamps():
    """timestamps(JST)の変換が地味に面倒という声を受けて追加する（Issue #707）。
    既存の timestamps キーの形式・値は変更しない。

    STUB_SERIES の時刻(00:00〜02:00 JST)はUTCとの日付の境目(JST 9時)を
    跨ぐため、日付が1日戻ることも合わせて確認する。
    """
    result = format_hourly_series(STUB_SERIES)

    assert len(result["timestamps_utc"]) == len(result["timestamps"])
    assert result["timestamps_utc"] == [
        "2026-07-20T15:00Z",
        "2026-07-20T16:00Z",
        "2026-07-20T17:00Z",
    ]


def test_to_utc_timestamp_crosses_date_boundary():
    """JST 0時〜8時台はUTCでは前日になる。日付を跨がない時間帯との両方を確認する。"""
    assert _to_utc_timestamp("2026-07-21T00:00") == "2026-07-20T15:00Z"
    assert _to_utc_timestamp("2026-07-21T08:00") == "2026-07-20T23:00Z"
    assert _to_utc_timestamp("2026-07-21T09:00") == "2026-07-21T00:00Z"
    assert _to_utc_timestamp("2026-07-21T23:00") == "2026-07-21T14:00Z"


def test_format_hourly_series_includes_by_time():
    """series（項目ごとの配列）が見づらいという声を受け、時刻でまとめた形も
    別キーで返す（Issue #701）。既存の timestamps / series は変更しない。
    """
    result = format_hourly_series(STUB_SERIES)

    assert len(result["by_time"]) == len(result["timestamps"])
    for index, time in enumerate(result["timestamps"]):
        entry = result["by_time"][index]
        assert entry["time"] == time
        for series in result["series"]:
            assert entry["values"][series["label"]] == series["values"][index]


def test_series_by_time_omits_labels_for_missing_series():
    """系列が無い項目（_series が None を返すもの）は by_time にも出さない。"""
    hourly = {k: v for k, v in STUB_SERIES["hourly"].items() if k != "lifted_index"}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    assert all("Lifted Index" not in entry["values"] for entry in result["by_time"])


def test_format_hourly_series_includes_daily_condition():
    """今日一日を代表する1つの天気コードを返す（weather_code=[0, 3, 61] は全て1回ずつ
    なので、時系列で先頭の 0 が選ばれる）。"""
    result = format_hourly_series(STUB_SERIES)
    assert result["daily_condition"] == {"code": 0, "description": "快晴"}


def test_format_hourly_series_labels_filters_series_and_by_time():
    """labels を渡すと series / by_time がそれに含まれる系列だけに絞られる（Issue #730）。"""
    result = format_hourly_series(STUB_SERIES, labels=["気温"])

    assert [s["label"] for s in result["series"]] == ["気温"]
    assert all(set(entry["values"].keys()) == {"気温"} for entry in result["by_time"])


def test_format_hourly_series_labels_ignores_unknown_label():
    """存在しないラベルを渡しても落ちず、単に該当する系列が無いだけになる。"""
    result = format_hourly_series(STUB_SERIES, labels=["存在しない項目"])

    assert result["series"] == []
    assert all(entry["values"] == {} for entry in result["by_time"])


def test_format_hourly_series_labels_does_not_affect_summary_fields():
    """labels で絞り込んでも、サマリー部分（timestamps・daily_summary 等）は
    絞り込みに関係なく常にフルで返る。"""
    full = format_hourly_series(STUB_SERIES)
    filtered = format_hourly_series(STUB_SERIES, labels=["気温"])

    assert filtered["timestamps"] == full["timestamps"]
    assert filtered["daily_summary"] == full["daily_summary"]
    assert filtered["daily_condition"] == full["daily_condition"]


def test_format_hourly_series_without_labels_returns_everything():
    """labels を渡さない（None）既存の挙動は変わらない。"""
    full = format_hourly_series(STUB_SERIES)
    explicit_none = format_hourly_series(STUB_SERIES, labels=None)

    assert explicit_none["series"] == full["series"]
    assert explicit_none["by_time"] == full["by_time"]


def test_series_keeps_units_separate_for_split_axes():
    """気温と湿度は単位が違うので、系列ごとに unit を持つ。"""
    result = format_hourly_series(STUB_SERIES)
    by_label = {s["label"]: s for s in result["series"]}
    temperature = by_label["気温"]
    temperature_80m = by_label["上空の気温(80m)"]
    temperature_120m = by_label["上空の気温(120m)"]
    temperature_180m = by_label["上空の気温(180m)"]
    temperature_1000hPa = by_label["1000hPaの気温"]
    temperature_925hPa = by_label["925hPaの気温"]
    temperature_850hPa = by_label["850hPaの気温"]
    temperature_700hPa = by_label["700hPaの気温"]
    temperature_600hPa = by_label["600hPaの気温"]
    temperature_500hPa = by_label["500hPaの気温"]
    temperature_400hPa = by_label["400hPaの気温"]
    temperature_300hPa = by_label["300hPaの気温"]
    temperature_200hPa = by_label["200hPaの気温"]
    freezing_level = by_label["凍結高度"]
    geopotential_height_925hPa = by_label["925hPaの高度"]
    geopotential_height_850hPa = by_label["850hPaの高度"]
    geopotential_height_700hPa = by_label["700hPaの高度"]
    geopotential_height_600hPa = by_label["600hPaの高度"]
    geopotential_height_500hPa = by_label["500hPaの高度"]
    geopotential_height_400hPa = by_label["400hPaの高度"]
    geopotential_height_300hPa = by_label["300hPaの高度"]
    geopotential_height_200hPa = by_label["200hPaの高度"]
    soil_temperature_0cm = by_label["土の温度(地表)"]
    soil_temperature_6cm = by_label["土の温度(6cm)"]
    soil_temperature_18cm = by_label["土の温度(18cm)"]
    soil_temperature_54cm = by_label["土の温度(54cm)"]
    soil_moisture_0_to_1cm = by_label["土の水分量(表層)"]
    apparent_temperature = by_label["体感温度"]
    dew_point = by_label["露点温度"]
    wet_bulb_temperature = by_label["湿球温度"]
    vapor_pressure_deficit = by_label["飽差(VPD)"]
    humidity = by_label["湿度"]
    humidity_700hpa = by_label["700hPaの湿度"]
    humidity_600hpa = by_label["600hPaの湿度"]
    humidity_500hpa = by_label["500hPaの湿度"]
    humidity_400hpa = by_label["400hPaの湿度"]
    humidity_300hpa = by_label["300hPaの湿度"]
    humidity_850hpa = by_label["850hPaの湿度"]
    rain = by_label["雨量"]
    showers = by_label["にわか雨量"]
    snow = by_label["降雪量"]
    snow_depth = by_label["積雪の深さ"]
    snowfall_height = by_label["雪に変わる高さ"]
    precipitation_probability = by_label["降水確率"]
    evapotranspiration = by_label["蒸発散量"]
    evapotranspiration_actual = by_label["実蒸発散量"]
    pressure = by_label["気圧"]
    sea_level_pressure = by_label["海面気圧"]
    cloud_cover = by_label["雲量"]
    cloud_cover_low = by_label["雲量(低層)"]
    cloud_cover_mid = by_label["雲量(中層)"]
    cloud_cover_high = by_label["雲量(高層)"]
    convective_inhibition = by_label["対流抑制(CIN)"]
    lifted_index = by_label["Lifted Index"]
    boundary_layer_height = by_label["境界層の高さ"]
    wind_direction = by_label["風向き"]
    wind_gusts = by_label["瞬間風速"]
    upper_wind_direction = by_label["上空の風向き"]
    upper_wind_speed_80m = by_label["上空の風速(80m)"]
    upper_wind_direction_80m = by_label["上空の風向き(80m)"]
    upper_wind_speed_120m = by_label["上空の風速(120m)"]
    upper_wind_direction_120m = by_label["上空の風向き(120m)"]
    upper_wind_speed_180m = by_label["上空の風速(180m)"]
    upper_wind_direction_180m = by_label["上空の風向き(180m)"]
    wind_speed_700hPa = by_label["700hPaの風速"]
    wind_direction_700hPa = by_label["700hPaの風向き"]
    wind_speed_600hPa = by_label["600hPaの風速"]
    wind_direction_600hPa = by_label["600hPaの風向き"]
    wind_speed_500hPa = by_label["500hPaの風速"]
    wind_direction_500hPa = by_label["500hPaの風向き"]
    wind_speed_400hPa = by_label["400hPaの風速"]
    wind_direction_400hPa = by_label["400hPaの風向き"]
    wind_speed_300hPa = by_label["300hPaの風速"]
    wind_direction_300hPa = by_label["300hPaの風向き"]
    wind_speed_200hPa = by_label["200hPaの風速"]
    wind_direction_200hPa = by_label["200hPaの風向き"]
    wind_speed_925hPa = by_label["925hPaの風速"]
    wind_direction_925hPa = by_label["925hPaの風向き"]
    uv_index = by_label["紫外線指数"]
    uv_index_clear_sky = by_label["紫外線指数(快晴時の目安)"]
    shortwave_radiation = by_label["日射量"]
    global_tilted_irradiance = by_label["傾斜面日射量(発電目安)"]
    sunshine_duration = by_label["日照時間"]
    visibility = by_label["視程"]

    assert temperature["label"] == "気温"
    assert temperature["unit"] == "°C"
    assert temperature_80m["label"] == "上空の気温(80m)"
    assert temperature_80m["unit"] == "°C"
    assert temperature_120m["label"] == "上空の気温(120m)"
    assert temperature_120m["unit"] == "°C"
    assert temperature_180m["label"] == "上空の気温(180m)"
    assert temperature_180m["unit"] == "°C"
    assert temperature_1000hPa["label"] == "1000hPaの気温"
    assert temperature_1000hPa["unit"] == "°C"
    assert temperature_925hPa["label"] == "925hPaの気温"
    assert temperature_925hPa["unit"] == "°C"
    assert temperature_850hPa["label"] == "850hPaの気温"
    assert temperature_850hPa["unit"] == "°C"
    assert temperature_700hPa["label"] == "700hPaの気温"
    assert temperature_700hPa["unit"] == "°C"
    assert temperature_600hPa["label"] == "600hPaの気温"
    assert temperature_600hPa["unit"] == "°C"
    assert temperature_500hPa["label"] == "500hPaの気温"
    assert temperature_500hPa["unit"] == "°C"
    assert temperature_400hPa["label"] == "400hPaの気温"
    assert temperature_400hPa["unit"] == "°C"
    assert temperature_300hPa["label"] == "300hPaの気温"
    assert temperature_300hPa["unit"] == "°C"
    assert temperature_200hPa["label"] == "200hPaの気温"
    assert temperature_200hPa["unit"] == "°C"
    assert freezing_level["label"] == "凍結高度"
    assert freezing_level["unit"] == "m"
    assert geopotential_height_925hPa["label"] == "925hPaの高度"
    assert geopotential_height_925hPa["unit"] == "m"
    assert geopotential_height_850hPa["label"] == "850hPaの高度"
    assert geopotential_height_850hPa["unit"] == "m"
    assert geopotential_height_700hPa["label"] == "700hPaの高度"
    assert geopotential_height_700hPa["unit"] == "m"
    assert geopotential_height_600hPa["label"] == "600hPaの高度"
    assert geopotential_height_600hPa["unit"] == "m"
    assert geopotential_height_500hPa["label"] == "500hPaの高度"
    assert geopotential_height_500hPa["unit"] == "m"
    assert geopotential_height_400hPa["label"] == "400hPaの高度"
    assert geopotential_height_400hPa["unit"] == "m"
    assert geopotential_height_300hPa["label"] == "300hPaの高度"
    assert geopotential_height_300hPa["unit"] == "m"
    assert geopotential_height_200hPa["label"] == "200hPaの高度"
    assert geopotential_height_200hPa["unit"] == "m"
    assert soil_temperature_0cm["label"] == "土の温度(地表)"
    assert soil_temperature_0cm["unit"] == "°C"
    assert soil_temperature_6cm["label"] == "土の温度(6cm)"
    assert soil_temperature_6cm["unit"] == "°C"
    assert soil_temperature_18cm["label"] == "土の温度(18cm)"
    assert soil_temperature_18cm["unit"] == "°C"
    assert soil_temperature_54cm["label"] == "土の温度(54cm)"
    assert soil_temperature_54cm["unit"] == "°C"
    assert soil_moisture_0_to_1cm["label"] == "土の水分量(表層)"
    assert soil_moisture_0_to_1cm["unit"] == "m³/m³"
    assert apparent_temperature["label"] == "体感温度"
    assert apparent_temperature["unit"] == "°C"
    assert dew_point["label"] == "露点温度"
    assert dew_point["unit"] == "°C"
    assert wet_bulb_temperature["label"] == "湿球温度"
    assert wet_bulb_temperature["unit"] == "°C"
    assert vapor_pressure_deficit["label"] == "飽差(VPD)"
    assert vapor_pressure_deficit["unit"] == "kPa"
    assert humidity["label"] == "湿度"
    assert humidity["unit"] == "%"
    assert humidity_700hpa["label"] == "700hPaの湿度"
    assert humidity_700hpa["unit"] == "%"
    assert humidity_850hpa["label"] == "850hPaの湿度"
    assert humidity_600hpa["label"] == "600hPaの湿度"
    assert humidity_600hpa["unit"] == "%"
    assert humidity_500hpa["label"] == "500hPaの湿度"
    assert humidity_500hpa["unit"] == "%"
    assert humidity_400hpa["label"] == "400hPaの湿度"
    assert humidity_400hpa["unit"] == "%"
    assert humidity_300hpa["label"] == "300hPaの湿度"
    assert humidity_300hpa["unit"] == "%"
    assert humidity_850hpa["unit"] == "%"
    assert rain["label"] == "雨量"
    assert rain["unit"] == "mm"
    assert showers["label"] == "にわか雨量"
    assert showers["unit"] == "mm"
    assert snow["label"] == "降雪量"
    assert snow["unit"] == "cm"
    assert snow_depth["label"] == "積雪の深さ"
    assert snow_depth["unit"] == "m"
    assert snowfall_height["label"] == "雪に変わる高さ"
    assert snowfall_height["unit"] == "m"
    assert precipitation_probability["label"] == "降水確率"
    assert precipitation_probability["unit"] == "%"
    assert evapotranspiration["label"] == "蒸発散量"
    assert evapotranspiration["unit"] == "mm"
    assert evapotranspiration_actual["label"] == "実蒸発散量"
    assert evapotranspiration_actual["unit"] == "mm"
    assert pressure["label"] == "気圧"
    assert pressure["unit"] == "hPa"
    assert sea_level_pressure["label"] == "海面気圧"
    assert sea_level_pressure["unit"] == "hPa"
    assert cloud_cover["label"] == "雲量"
    assert cloud_cover["unit"] == "%"
    assert cloud_cover_low["label"] == "雲量(低層)"
    assert cloud_cover_low["unit"] == "%"
    assert cloud_cover_mid["label"] == "雲量(中層)"
    assert cloud_cover_mid["unit"] == "%"
    assert cloud_cover_high["label"] == "雲量(高層)"
    assert cloud_cover_high["unit"] == "%"
    assert convective_inhibition["label"] == "対流抑制(CIN)"
    assert convective_inhibition["unit"] == "J/kg"
    assert lifted_index["label"] == "Lifted Index"
    assert lifted_index["unit"] == "°C"
    assert boundary_layer_height["label"] == "境界層の高さ"
    assert boundary_layer_height["unit"] == "m"
    assert wind_direction["label"] == "風向き"
    assert wind_direction["unit"] == "°"
    assert wind_gusts["label"] == "瞬間風速"
    assert wind_gusts["unit"] == "km/h"
    assert upper_wind_direction["label"] == "上空の風向き"
    assert upper_wind_direction["unit"] == "°"
    assert upper_wind_speed_80m["label"] == "上空の風速(80m)"
    assert upper_wind_speed_80m["unit"] == "km/h"
    assert upper_wind_direction_80m["label"] == "上空の風向き(80m)"
    assert upper_wind_direction_80m["unit"] == "°"
    assert upper_wind_speed_120m["label"] == "上空の風速(120m)"
    assert upper_wind_speed_120m["unit"] == "km/h"
    assert upper_wind_direction_120m["label"] == "上空の風向き(120m)"
    assert upper_wind_direction_120m["unit"] == "°"
    assert upper_wind_speed_180m["label"] == "上空の風速(180m)"
    assert upper_wind_speed_180m["unit"] == "km/h"
    assert upper_wind_direction_180m["label"] == "上空の風向き(180m)"
    assert upper_wind_direction_180m["unit"] == "°"
    assert wind_speed_700hPa["label"] == "700hPaの風速"
    assert wind_speed_700hPa["unit"] == "km/h"
    assert wind_direction_700hPa["label"] == "700hPaの風向き"
    assert wind_direction_700hPa["unit"] == "°"
    assert wind_speed_600hPa["label"] == "600hPaの風速"
    assert wind_speed_600hPa["unit"] == "km/h"
    assert wind_direction_600hPa["label"] == "600hPaの風向き"
    assert wind_direction_600hPa["unit"] == "°"
    assert wind_speed_500hPa["label"] == "500hPaの風速"
    assert wind_speed_500hPa["unit"] == "km/h"
    assert wind_direction_500hPa["label"] == "500hPaの風向き"
    assert wind_direction_500hPa["unit"] == "°"
    assert wind_speed_400hPa["label"] == "400hPaの風速"
    assert wind_speed_400hPa["unit"] == "km/h"
    assert wind_direction_400hPa["label"] == "400hPaの風向き"
    assert wind_direction_400hPa["unit"] == "°"
    assert wind_speed_300hPa["label"] == "300hPaの風速"
    assert wind_speed_300hPa["unit"] == "km/h"
    assert wind_direction_300hPa["label"] == "300hPaの風向き"
    assert wind_direction_300hPa["unit"] == "°"
    assert wind_speed_200hPa["label"] == "200hPaの風速"
    assert wind_speed_200hPa["unit"] == "km/h"
    assert wind_direction_200hPa["label"] == "200hPaの風向き"
    assert wind_direction_200hPa["unit"] == "°"
    assert wind_speed_925hPa["label"] == "925hPaの風速"
    assert wind_speed_925hPa["unit"] == "km/h"
    assert wind_direction_925hPa["label"] == "925hPaの風向き"
    assert wind_direction_925hPa["unit"] == "°"
    assert uv_index["label"] == "紫外線指数"
    assert uv_index["unit"] == ""
    assert uv_index_clear_sky["label"] == "紫外線指数(快晴時の目安)"
    assert uv_index_clear_sky["unit"] == ""
    assert shortwave_radiation["label"] == "日射量"
    assert shortwave_radiation["unit"] == "W/m²"
    assert global_tilted_irradiance["label"] == "傾斜面日射量(発電目安)"
    assert global_tilted_irradiance["unit"] == "W/m²"
    assert sunshine_duration["label"] == "日照時間"
    assert sunshine_duration["unit"] == "s"
    assert visibility["label"] == "視程"
    assert visibility["unit"] == "m"


def test_series_exposes_min_max_for_axis_scaling():
    """軸を分けて描けるよう、系列ごとに範囲を持つ。"""
    result = format_hourly_series(STUB_SERIES)
    by_label = {s["label"]: s for s in result["series"]}
    temperature = by_label["気温"]
    temperature_80m = by_label["上空の気温(80m)"]
    temperature_120m = by_label["上空の気温(120m)"]
    temperature_180m = by_label["上空の気温(180m)"]
    temperature_1000hPa = by_label["1000hPaの気温"]
    temperature_925hPa = by_label["925hPaの気温"]
    temperature_850hPa = by_label["850hPaの気温"]
    temperature_700hPa = by_label["700hPaの気温"]
    temperature_600hPa = by_label["600hPaの気温"]
    temperature_500hPa = by_label["500hPaの気温"]
    temperature_400hPa = by_label["400hPaの気温"]
    temperature_300hPa = by_label["300hPaの気温"]
    temperature_200hPa = by_label["200hPaの気温"]
    freezing_level = by_label["凍結高度"]
    geopotential_height_925hPa = by_label["925hPaの高度"]
    geopotential_height_850hPa = by_label["850hPaの高度"]
    geopotential_height_700hPa = by_label["700hPaの高度"]
    geopotential_height_600hPa = by_label["600hPaの高度"]
    geopotential_height_500hPa = by_label["500hPaの高度"]
    geopotential_height_400hPa = by_label["400hPaの高度"]
    geopotential_height_300hPa = by_label["300hPaの高度"]
    geopotential_height_200hPa = by_label["200hPaの高度"]
    soil_temperature_0cm = by_label["土の温度(地表)"]
    soil_temperature_6cm = by_label["土の温度(6cm)"]
    soil_temperature_18cm = by_label["土の温度(18cm)"]
    soil_temperature_54cm = by_label["土の温度(54cm)"]
    soil_moisture_0_to_1cm = by_label["土の水分量(表層)"]
    apparent_temperature = by_label["体感温度"]
    dew_point = by_label["露点温度"]
    wet_bulb_temperature = by_label["湿球温度"]
    vapor_pressure_deficit = by_label["飽差(VPD)"]
    humidity = by_label["湿度"]
    humidity_700hpa = by_label["700hPaの湿度"]
    humidity_600hpa = by_label["600hPaの湿度"]
    humidity_500hpa = by_label["500hPaの湿度"]
    humidity_400hpa = by_label["400hPaの湿度"]
    humidity_300hpa = by_label["300hPaの湿度"]
    humidity_850hpa = by_label["850hPaの湿度"]
    rain = by_label["雨量"]
    showers = by_label["にわか雨量"]
    snow = by_label["降雪量"]
    snow_depth = by_label["積雪の深さ"]
    snowfall_height = by_label["雪に変わる高さ"]
    precipitation_probability = by_label["降水確率"]
    evapotranspiration = by_label["蒸発散量"]
    evapotranspiration_actual = by_label["実蒸発散量"]
    pressure = by_label["気圧"]
    sea_level_pressure = by_label["海面気圧"]
    cloud_cover = by_label["雲量"]
    cloud_cover_low = by_label["雲量(低層)"]
    cloud_cover_mid = by_label["雲量(中層)"]
    cloud_cover_high = by_label["雲量(高層)"]
    convective_inhibition = by_label["対流抑制(CIN)"]
    lifted_index = by_label["Lifted Index"]
    boundary_layer_height = by_label["境界層の高さ"]
    wind_direction = by_label["風向き"]
    wind_gusts = by_label["瞬間風速"]
    upper_wind_direction = by_label["上空の風向き"]
    upper_wind_speed_80m = by_label["上空の風速(80m)"]
    upper_wind_direction_80m = by_label["上空の風向き(80m)"]
    upper_wind_speed_120m = by_label["上空の風速(120m)"]
    upper_wind_direction_120m = by_label["上空の風向き(120m)"]
    upper_wind_speed_180m = by_label["上空の風速(180m)"]
    upper_wind_direction_180m = by_label["上空の風向き(180m)"]
    wind_speed_700hPa = by_label["700hPaの風速"]
    wind_direction_700hPa = by_label["700hPaの風向き"]
    wind_speed_600hPa = by_label["600hPaの風速"]
    wind_direction_600hPa = by_label["600hPaの風向き"]
    wind_speed_500hPa = by_label["500hPaの風速"]
    wind_direction_500hPa = by_label["500hPaの風向き"]
    wind_speed_400hPa = by_label["400hPaの風速"]
    wind_direction_400hPa = by_label["400hPaの風向き"]
    wind_speed_300hPa = by_label["300hPaの風速"]
    wind_direction_300hPa = by_label["300hPaの風向き"]
    wind_speed_200hPa = by_label["200hPaの風速"]
    wind_direction_200hPa = by_label["200hPaの風向き"]
    wind_speed_925hPa = by_label["925hPaの風速"]
    wind_direction_925hPa = by_label["925hPaの風向き"]
    uv_index = by_label["紫外線指数"]
    uv_index_clear_sky = by_label["紫外線指数(快晴時の目安)"]
    shortwave_radiation = by_label["日射量"]
    global_tilted_irradiance = by_label["傾斜面日射量(発電目安)"]
    sunshine_duration = by_label["日照時間"]
    visibility = by_label["視程"]

    assert (temperature["min"], temperature["max"]) == (24.9, 26.1)
    assert (temperature_80m["min"], temperature_80m["max"]) == (23.6, 24.8)
    assert (temperature_120m["min"], temperature_120m["max"]) == (23.0, 24.2)
    assert (temperature_180m["min"], temperature_180m["max"]) == (22.2, 23.4)
    assert (temperature_1000hPa["min"], temperature_1000hPa["max"]) == (25.7, 27.0)
    assert (temperature_925hPa["min"], temperature_925hPa["max"]) == (22.5, 23.6)
    assert (temperature_850hPa["min"], temperature_850hPa["max"]) == (16.0, 17.0)
    assert (temperature_700hPa["min"], temperature_700hPa["max"]) == (9.1, 10.4)
    assert (temperature_600hPa["min"], temperature_600hPa["max"]) == (3.0, 4.1)
    assert (temperature_500hPa["min"], temperature_500hPa["max"]) == (-5.3, -4.2)
    assert (temperature_400hPa["min"], temperature_400hPa["max"]) == (-18.2, -16.8)
    assert (temperature_300hPa["min"], temperature_300hPa["max"]) == (-32.0, -30.4)
    assert (temperature_200hPa["min"], temperature_200hPa["max"]) == (-44.1, -42.5)
    assert (freezing_level["min"], freezing_level["max"]) == (3000.0, 3200.0)
    assert (geopotential_height_925hPa["min"], geopotential_height_925hPa["max"]) == (750.0, 760.0)
    assert (geopotential_height_850hPa["min"], geopotential_height_850hPa["max"]) == (1500.0, 1510.0)
    assert (geopotential_height_700hPa["min"], geopotential_height_700hPa["max"]) == (3090.0, 3120.0)
    assert (geopotential_height_600hPa["min"], geopotential_height_600hPa["max"]) == (4380.0, 4410.0)
    assert (geopotential_height_500hPa["min"], geopotential_height_500hPa["max"]) == (5790.0, 5820.0)
    assert (geopotential_height_400hPa["min"], geopotential_height_400hPa["max"]) == (7300.0, 7340.0)
    assert (geopotential_height_300hPa["min"], geopotential_height_300hPa["max"]) == (9170.0, 9220.0)
    assert (geopotential_height_200hPa["min"], geopotential_height_200hPa["max"]) == (11740.0, 11800.0)
    assert (soil_temperature_0cm["min"], soil_temperature_0cm["max"]) == (27.1, 29.8)
    assert (soil_temperature_6cm["min"], soil_temperature_6cm["max"]) == (26.4, 27.5)
    assert (soil_temperature_18cm["min"], soil_temperature_18cm["max"]) == (24.8, 25.2)
    assert (soil_temperature_54cm["min"], soil_temperature_54cm["max"]) == (21.7, 21.9)
    assert (soil_moisture_0_to_1cm["min"], soil_moisture_0_to_1cm["max"]) == (0.29, 0.32)
    assert (apparent_temperature["min"], apparent_temperature["max"]) == (25.8, 27.3)
    assert (dew_point["min"], dew_point["max"]) == (21.2, 21.8)
    assert (wet_bulb_temperature["min"], wet_bulb_temperature["max"]) == (22.6, 23.5)
    assert (vapor_pressure_deficit["min"], vapor_pressure_deficit["max"]) == (0.68, 0.85)
    assert (humidity["min"], humidity["max"]) == (78, 85)
    assert (humidity_700hpa["min"], humidity_700hpa["max"]) == (55.0, 62.0)
    assert (humidity_600hpa["min"], humidity_600hpa["max"]) == (48.0, 54.0)
    assert (humidity_500hpa["min"], humidity_500hpa["max"]) == (40.0, 45.0)
    assert (humidity_400hpa["min"], humidity_400hpa["max"]) == (32.0, 36.0)
    assert (humidity_300hpa["min"], humidity_300hpa["max"]) == (25.0, 28.0)
    assert (humidity_850hpa["min"], humidity_850hpa["max"]) == (68.0, 74.0)
    assert (rain["min"], rain["max"]) == (0.0, 1.2)
    assert (showers["min"], showers["max"]) == (0.0, 0.8)
    assert (snow["min"], snow["max"]) == (0.0, 0.0)
    assert (snow_depth["min"], snow_depth["max"]) == (0.02, 0.03)
    assert (snowfall_height["min"], snowfall_height["max"]) == (1700.0, 1800.0)
    assert (precipitation_probability["min"], precipitation_probability["max"]) == (10, 60)
    assert (evapotranspiration["min"], evapotranspiration["max"]) == (0.1, 0.3)
    assert (evapotranspiration_actual["min"], evapotranspiration_actual["max"]) == (0.3, 0.9)
    assert (pressure["min"], pressure["max"]) == (1007.6, 1008.2)
    assert (sea_level_pressure["min"], sea_level_pressure["max"]) == (1009.9, 1010.5)
    assert (cloud_cover["min"], cloud_cover["max"]) == (20, 90)
    assert (cloud_cover_low["min"], cloud_cover_low["max"]) == (10, 80)
    assert (cloud_cover_mid["min"], cloud_cover_mid["max"]) == (15, 50)
    assert (cloud_cover_high["min"], cloud_cover_high["max"]) == (5, 35)
    assert (convective_inhibition["min"], convective_inhibition["max"]) == (-60.0, -5.0)
    assert (lifted_index["min"], lifted_index["max"]) == (-3.0, 2.5)
    assert (boundary_layer_height["min"], boundary_layer_height["max"]) == (300.0, 850.0)
    assert (wind_direction["min"], wind_direction["max"]) == (200.0, 220.0)
    assert (wind_gusts["min"], wind_gusts["max"]) == (15.2, 19.6)
    assert (upper_wind_direction["min"], upper_wind_direction["max"]) == (230.0, 250.0)
    assert (upper_wind_speed_80m["min"], upper_wind_speed_80m["max"]) == (18.2, 20.1)
    assert (upper_wind_direction_80m["min"], upper_wind_direction_80m["max"]) == (228.0, 248.0)
    assert (upper_wind_speed_120m["min"], upper_wind_speed_120m["max"]) == (21.4, 23.9)
    assert (upper_wind_direction_120m["min"], upper_wind_direction_120m["max"]) == (232.0, 252.0)
    assert (upper_wind_speed_180m["min"], upper_wind_speed_180m["max"]) == (25.0, 27.9)
    assert (upper_wind_direction_180m["min"], upper_wind_direction_180m["max"]) == (236.0, 256.0)
    assert (wind_speed_700hPa["min"], wind_speed_700hPa["max"]) == (30.2, 33.6)
    assert (wind_direction_700hPa["min"], wind_direction_700hPa["max"]) == (225.0, 245.0)
    assert (wind_speed_600hPa["min"], wind_speed_600hPa["max"]) == (36.5, 40.1)
    assert (wind_direction_600hPa["min"], wind_direction_600hPa["max"]) == (232.0, 250.0)
    assert (wind_speed_500hPa["min"], wind_speed_500hPa["max"]) == (42.8, 47.5)
    assert (wind_direction_500hPa["min"], wind_direction_500hPa["max"]) == (240.0, 256.0)
    assert (wind_speed_400hPa["min"], wind_speed_400hPa["max"]) == (50.1, 54.9)
    assert (wind_direction_400hPa["min"], wind_direction_400hPa["max"]) == (244.0, 260.0)
    assert (wind_speed_300hPa["min"], wind_speed_300hPa["max"]) == (58.3, 63.4)
    assert (wind_direction_300hPa["min"], wind_direction_300hPa["max"]) == (248.0, 263.0)
    assert (wind_speed_200hPa["min"], wind_speed_200hPa["max"]) == (68.1, 74.6)
    assert (wind_direction_200hPa["min"], wind_direction_200hPa["max"]) == (251.0, 266.0)
    assert (wind_speed_925hPa["min"], wind_speed_925hPa["max"]) == (20.1, 22.8)
    assert (wind_direction_925hPa["min"], wind_direction_925hPa["max"]) == (235.0, 255.0)
    assert (uv_index["min"], uv_index["max"]) == (0.2, 3.1)
    assert (uv_index_clear_sky["min"], uv_index_clear_sky["max"]) == (0.3, 3.6)
    assert (shortwave_radiation["min"], shortwave_radiation["max"]) == (0.0, 412.0)
    assert (global_tilted_irradiance["min"], global_tilted_irradiance["max"]) == (0.0, 430.0)
    assert (sunshine_duration["min"], sunshine_duration["max"]) == (0.0, 3600.0)
    assert (visibility["min"], visibility["max"]) == (9200.0, 22000.0)


def test_series_tolerates_missing_values():
    """Open-Meteo は欠測を null で返すことがある。範囲計算で落ちない。

    降水確率は過去分（past_days）で null になることがある。
    """
    # 要求項目が増えてもこのテストを直さずに済むよう、スタブのキーから組み立てる。
    # 欠測の扱いを見たいので値は None にし、気温と雨量だけ 1 点だけ値を入れる。
    hourly = {
        key: [None, None] for key in STUB_SERIES["hourly"] if key not in ("time", "weather_code")
    }
    hourly["time"] = ["2026-07-21T00:00", "2026-07-21T01:00"]
    hourly["weather_code"] = [0, 3]
    hourly["temperature_2m"] = [26.1, None]
    hourly["rain"] = [0.0, None]
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)
    by_label = {s["label"]: s for s in result["series"]}
    temperature = by_label["気温"]
    apparent_temperature = by_label["体感温度"]
    humidity = by_label["湿度"]
    rain = by_label["雨量"]
    snow = by_label["降雪量"]
    precipitation_probability = by_label["降水確率"]
    pressure = by_label["気圧"]
    uv_index = by_label["紫外線指数"]

    assert temperature["min"] == 26.1
    assert apparent_temperature["min"] is None  # 全欠測でも例外にしない
    assert humidity["min"] is None  # 全欠測でも例外にしない
    assert len(humidity["values"]) == 2
    assert rain["min"] == 0.0
    assert snow["min"] is None
    assert precipitation_probability["min"] is None
    assert pressure["min"] is None
    assert uv_index["min"] is None


def test_format_hourly_series_omits_series_for_keys_not_in_response():
    """実 API での応答確認ができていないキー（例: temperature_120m）が実際には
    返ってこなかった場合、系列を添字アクセスで落とさず静かに省く（レビュー指摘: PR #376）。
    """
    hourly = {k: v for k, v in STUB_SERIES["hourly"].items() if k != "temperature_120m"}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)
    labels = {s["label"] for s in result["series"]}

    assert "上空の気温(120m)" not in labels
    assert "上空の気温(80m)" in labels  # 他の系列には影響しない


def test_format_hourly_series_omits_convective_inhibition_and_boundary_layer_height_when_missing():
    """convective_inhibition / boundary_layer_height も実 API での応答確認が
    できていないキーのため、無ければ添字アクセスで落とさず静かに省く
    （レビュー指摘: PR #382、temperature_120m と同型）。
    """
    hourly = {
        k: v
        for k, v in STUB_SERIES["hourly"].items()
        if k not in ("convective_inhibition", "boundary_layer_height")
    }
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)
    labels = {s["label"] for s in result["series"]}

    assert "対流抑制(CIN)" not in labels
    assert "境界層の高さ" not in labels
    assert "気温" in labels  # 他の系列には影響しない


def test_format_hourly_series_omits_lifted_index_when_missing():
    """lifted_index も実 API での応答確認ができていないキーのため、無ければ
    添字アクセスで落とさず静かに省く（Issue #480、temperature_120m と同型）。
    """
    hourly = {k: v for k, v in STUB_SERIES["hourly"].items() if k != "lifted_index"}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)
    labels = {s["label"] for s in result["series"]}

    assert "Lifted Index" not in labels
    assert "気温" in labels  # 他の系列には影響しない


def test_format_hourly_series_omits_relative_humidity_700hpa_when_missing():
    """relative_humidity_700hPa も実 API での応答確認ができていないキーのため、
    無ければ添字アクセスで落とさず静かに省く（Issue #502、temperature_120m と同型）。
    """
    hourly = {
        k: v for k, v in STUB_SERIES["hourly"].items() if k != "relative_humidity_700hPa"
    }
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)
    labels = {s["label"] for s in result["series"]}

    assert "700hPaの湿度" not in labels
    assert "気温" in labels  # 他の系列には影響しない


def test_format_hourly_series_omits_temperature_700hpa_when_missing():
    """temperature_700hPa も実 API での応答確認ができていないキーのため、
    無ければ添字アクセスで落とさず静かに省く（Issue #533、temperature_120m と同型）。
    """
    hourly = {k: v for k, v in STUB_SERIES["hourly"].items() if k != "temperature_700hPa"}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)
    labels = {s["label"] for s in result["series"]}

    assert "700hPaの気温" not in labels
    assert "気温" in labels  # 他の系列には影響しない


def test_format_hourly_series_omits_temperature_600hpa_when_missing():
    """temperature_600hPa も実 API での応答確認ができていないキーのため、
    無ければ添字アクセスで落とさず静かに省く（Issue #542、temperature_700hPa と同型）。
    """
    hourly = {k: v for k, v in STUB_SERIES["hourly"].items() if k != "temperature_600hPa"}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)
    labels = {s["label"] for s in result["series"]}

    assert "600hPaの気温" not in labels
    assert "気温" in labels  # 他の系列には影響しない


def test_format_hourly_series_omits_temperature_500hpa_when_missing():
    """temperature_500hPa も実 API での応答確認ができていないキーのため、
    無ければ添字アクセスで落とさず静かに省く（temperature_700hPa と同型）。
    """
    hourly = {k: v for k, v in STUB_SERIES["hourly"].items() if k != "temperature_500hPa"}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)
    labels = {s["label"] for s in result["series"]}

    assert "500hPaの気温" not in labels
    assert "気温" in labels  # 他の系列には影響しない


def test_format_forecast_falls_back_when_units_missing():
    """current_units / daily_units が欠けても既定の単位で返す。"""
    raw = {k: v for k, v in STUB_RESPONSE.items() if k not in ("current_units", "daily_units")}

    result = format_forecast(raw)

    assert result["temperature"] == {"value": 28.4, "unit": "°C"}
    assert result["wind_speed"] == {"value": 12.3, "unit": "km/h"}
    assert result["wind_gusts"] == {"value": 24.8, "unit": "km/h"}
    assert result["cloud_cover"] == {"value": 40, "unit": "%"}
    assert result["uv_index_max"] == {"value": 7.8, "unit": ""}
    assert result["temperature_max"] == {"value": 33.2, "unit": "°C", "date": "2026-07-21"}
    assert result["precipitation_probability"] == {
        "value": 20,
        "unit": "%",
        "date": "2026-07-21",
    }
    assert result["sunshine_duration"] == {"value": 36420.0 / 3600, "unit": "h"}
    assert result["precipitation_hours"] == {"value": 3.0, "unit": "h"}
    assert result["precipitation_sum"] == {"value": 12.5, "unit": "mm"}
    assert result["rain_sum"] == {"value": 12.5, "unit": "mm"}
    assert result["showers_sum"] == {"value": 1.5, "unit": "mm"}
    assert result["snowfall_sum"] == {"value": 0.0, "unit": "cm"}
    assert result["wind_speed_max"] == {"value": 18.4, "unit": "km/h"}
    assert result["wind_gusts_max"] == {"value": 42.6, "unit": "km/h"}
    assert result["visibility"] == {"value": 24140.0, "unit": "m"}
    assert result["sea_level_pressure"] == {"value": 1012.6, "unit": "hPa"}
    assert result["solar_radiation"] == {"value": 412.0, "unit": "W/m²"}
    assert result["dew_point"] == {"value": 22.6, "unit": "°C"}
    assert result["location_name"] == "東京都千代田区"
    assert result["prefecture_name"] == "東京都"
    assert result["city_name"] == "千代田区"
    assert result["prefecture_name_romaji"] == "Tokyo"
    assert result["city_name_romaji"] == "Chiyoda"
    assert result["elevation"] == {"value": 40.0, "unit": "m"}
    assert result["timezone"] == {
        "name": "Asia/Tokyo",
        "abbreviation": "GMT+9",
        "utc_offset_seconds": 32400,
    }


def test_format_forecast_maps_is_day_false_at_night():
    """Open-Meteo は is_day を 1/0 の整数で返すので、真偽値に変換する。"""
    raw = {**STUB_RESPONSE, "current": {**STUB_RESPONSE["current"], "is_day": 0}}

    result = format_forecast(raw)

    assert result["is_day"] is False


def test_format_forecast_zeroes_solar_radiation_at_night():
    """夜間(is_day=0)は日射量が補間でごく小さい正の値を残すことがあるため0にする。"""
    raw = {**STUB_RESPONSE, "current": {**STUB_RESPONSE["current"], "is_day": 0}}

    result = format_forecast(raw)

    assert result["solar_radiation"]["value"] == 0.0
    assert result["solar_radiation_direct"]["value"] == 0.0
    assert result["solar_radiation_diffuse"]["value"] == 0.0
    assert result["solar_radiation_direct_normal"]["value"] == 0.0


def test_format_forecast_keeps_solar_radiation_during_day():
    """is_day=1 のときは既存の値をそのまま返す。"""
    result = format_forecast(STUB_RESPONSE)

    assert result["solar_radiation"]["value"] == 412.0
    assert result["solar_radiation_direct"]["value"] == 298.0
    assert result["solar_radiation_diffuse"]["value"] == 114.0
    assert result["solar_radiation_direct_normal"]["value"] == 612.5


def test_zero_solar_radiation_at_night_passes_through_missing_value():
    assert _zero_solar_radiation_at_night(None, 0) is None


def test_weather_description_maps_representative_codes():
    assert _weather_description(0) == "快晴"
    assert _weather_description(3) == "曇り"
    assert _weather_description(63) == "雨"
    assert _weather_description(73) == "雪"
    assert _weather_description(95) == "雷雨"


def test_weather_description_falls_back_for_unknown_code():
    assert _weather_description(1234) == "不明"


def test_weather_description_en_maps_all_known_codes():
    # WEATHER_CODES のキーと1対1に対応していることを確認する。片方だけ
    # 更新してキーが片方で抜けると、既知のコードでも "Unknown" になってしまう。
    assert set(WEATHER_CODES_EN.keys()) == set(WEATHER_CODES.keys())
    assert _weather_description_en(0) == "Clear"
    assert _weather_description_en(63) == "Rain"
    assert _weather_description_en(73) == "Snow"
    assert _weather_description_en(95) == "Thunderstorm"


def test_weather_description_en_falls_back_for_unknown_code():
    assert _weather_description_en(1234) == "Unknown"


def test_condition_sentence_combines_description_temperature_and_wind():
    assert (
        _condition_sentence("晴れ", 28.4, 12.3, "西南西")
        == "晴れ、気温28.4°C、西南西の風 12.3km/h"
    )
    # 丸め方は他の項目と同じく小数第1位。
    assert (
        _condition_sentence("曇り", 5.049, 3.049, "北")
        == "曇り、気温5.0°C、北の風 3.0km/h"
    )


def test_round_coordinate_rounds_to_two_decimal_places():
    assert _round_coordinate(35.700001) == 35.7
    assert _round_coordinate(139.759999) == 139.76


def test_format_forecast_rounds_coordinates():
    raw = {**STUB_RESPONSE, "latitude": 35.700001, "longitude": 139.759999}

    result = format_forecast(raw)

    assert result["coordinates"] == {"latitude": 35.7, "longitude": 139.76}


def test_format_hourly_series_rounds_coordinates():
    raw = {**STUB_SERIES, "latitude": 35.700001, "longitude": 139.759999}

    result = format_hourly_series(raw)

    assert result["coordinates"] == {"latitude": 35.7, "longitude": 139.76}


def test_round_pressure_rounds_to_two_decimal_places():
    assert _round_pressure(1013.943127843) == 1013.94
    assert _round_pressure(998.153) == 998.15


def test_round_pressure_passes_through_none():
    """欠測（None）は丸めずにそのまま返す。round(None, 1) は TypeError になるため。"""
    assert _round_pressure(None) is None


def test_format_forecast_tolerates_missing_pressure():
    """current の気圧が欠測（None）でも例外にしない。"""
    raw = {
        **STUB_RESPONSE,
        "current": {
            **STUB_RESPONSE["current"],
            "surface_pressure": None,
            "pressure_msl": None,
        },
    }

    result = format_forecast(raw)

    assert result["pressure"]["value"] is None
    assert result["sea_level_pressure"]["value"] is None


def test_format_forecast_tolerates_missing_soil_moisture_deep():
    """soil_moisture_1_to_3cm が current に無くても KeyError にしない。

    この項目は実 API での応答を確認できないまま追加した（PR #267 のレビュー
    参照）。Open-Meteo が実際にはこのキーを返さない可能性を排除できないため、
    #164 / #67-#68 と同型の KeyError を避けて None を返す。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v for k, v in STUB_RESPONSE["current"].items() if k != "soil_moisture_1_to_3cm"
        },
    }

    result = format_forecast(raw)

    assert result["soil_moisture_deep"]["value"] is None


def test_format_forecast_tolerates_missing_soil_moisture_deeper():
    """soil_moisture_3_to_9cm が current に無くても KeyError にしない。

    soil_moisture_1_to_3cm と同様、実 API での応答を確認できないまま追加した項目。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v for k, v in STUB_RESPONSE["current"].items() if k != "soil_moisture_3_to_9cm"
        },
    }

    result = format_forecast(raw)

    assert result["soil_moisture_deeper"]["value"] is None


def test_format_forecast_tolerates_missing_wind_80m():
    """wind_speed_80m / wind_direction_80m が current に無くても KeyError にしない。

    temperature_80m と同様、実 API での応答確認ができていないまま追加した項目
    （Issue #768）。Open-Meteo が実際にはこれらのキーを返さない可能性を
    排除できないため、#164 / #67-#68 と同型の KeyError を避けて None を返す。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v
            for k, v in STUB_RESPONSE["current"].items()
            if k not in ("wind_speed_80m", "wind_direction_80m")
        },
    }

    result = format_forecast(raw)

    assert result["wind_speed_80m"]["value"] is None
    assert result["wind_direction_80m"] == {"value": None, "unit": "°", "compass": None, "abbreviation": None}


def test_format_forecast_tolerates_missing_wind_120m_180m():
    """wind_speed_120m / wind_direction_120m / wind_speed_180m / wind_direction_180m が
    current に無くても KeyError にしない。

    wind_speed_80m / wind_direction_80m と同様、実 API での応答確認ができていない
    まま追加した項目（Issue #789）。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v
            for k, v in STUB_RESPONSE["current"].items()
            if k
            not in (
                "wind_speed_120m",
                "wind_direction_120m",
                "wind_speed_180m",
                "wind_direction_180m",
            )
        },
    }

    result = format_forecast(raw)

    assert result["wind_speed_120m"]["value"] is None
    assert result["wind_direction_120m"] == {"value": None, "unit": "°", "compass": None, "abbreviation": None}
    assert result["wind_speed_180m"]["value"] is None
    assert result["wind_direction_180m"] == {"value": None, "unit": "°", "compass": None, "abbreviation": None}


def test_format_forecast_tolerates_missing_soil_moisture_deepest():
    """soil_moisture_9_to_27cm が current に無くても KeyError にしない。

    soil_moisture_1_to_3cm / soil_moisture_3_to_9cm と同様、実 API での応答を
    確認できないまま追加した項目（Issue #391）。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v for k, v in STUB_RESPONSE["current"].items() if k != "soil_moisture_9_to_27cm"
        },
    }

    result = format_forecast(raw)

    assert result["soil_moisture_deepest"]["value"] is None


def test_format_forecast_tolerates_missing_soil_moisture_bedrock():
    """soil_moisture_27_to_81cm が current に無くても KeyError にしない。

    soil_moisture_9_to_27cm と同様、実 API での応答を確認できないまま
    追加した項目（Issue #429）。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v for k, v in STUB_RESPONSE["current"].items() if k != "soil_moisture_27_to_81cm"
        },
    }

    result = format_forecast(raw)

    assert result["soil_moisture_bedrock"]["value"] is None


def test_format_forecast_tolerates_missing_precipitation_probability_mean():
    """precipitation_probability_mean が daily に無くても KeyError にしない。

    この項目は実 API での応答を確認できないまま追加した（PR #386 のレビュー
    参照）。Open-Meteo が実際にはこのキーを返さない可能性を排除できないため、
    #164 / #67-#68 と同型の KeyError を避けて None を返す。
    """
    raw = {
        **STUB_RESPONSE,
        "daily": {
            k: v
            for k, v in STUB_RESPONSE["daily"].items()
            if k != "precipitation_probability_mean"
        },
    }

    result = format_forecast(raw)

    assert result["precipitation_probability_mean"]["value"] is None


def test_format_forecast_tolerates_missing_precipitation_probability_min():
    """precipitation_probability_min が daily に無くても KeyError にしない。

    precipitation_probability_mean と同様、実 API での応答を確認できないまま
    追加した項目。
    """
    raw = {
        **STUB_RESPONSE,
        "daily": {
            k: v
            for k, v in STUB_RESPONSE["daily"].items()
            if k != "precipitation_probability_min"
        },
    }

    result = format_forecast(raw)

    assert result["precipitation_probability_min"]["value"] is None


def test_format_forecast_tolerates_missing_temperature_80m():
    """temperature_80m が current に無くても TypeError にしない。

    この項目は実 API での応答を確認できないまま追加した（Issue #762）。
    temperature_aloft と異なり差分の計算をしないため、value が None に
    なることだけを確認する。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v for k, v in STUB_RESPONSE["current"].items() if k != "temperature_80m"
        },
    }

    result = format_forecast(raw)

    assert result["temperature_80m"]["value"] is None


def test_format_forecast_tolerates_missing_temperature_120m_180m():
    """temperature_120m / temperature_180m が current に無くても TypeError にしない。

    temperature_80m と同様、実 API での応答を確認できないまま追加した項目
    （Issue #789）。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v
            for k, v in STUB_RESPONSE["current"].items()
            if k not in ("temperature_120m", "temperature_180m")
        },
    }

    result = format_forecast(raw)

    assert result["temperature_120m"]["value"] is None
    assert result["temperature_180m"]["value"] is None


def test_format_forecast_tolerates_missing_temperature_850hpa():
    """temperature_850hPa が current に無くても TypeError にしない。

    この項目は実 API での応答を確認できないまま追加した（Issue #311 / PR #315
    のレビュー参照）。temperature_diff_ground_aloft は地上気温との差分を計算する
    ため、None のまま引き算すると TypeError: float - NoneType になっていた。
    temperature_aloft・temperature_diff_ground_aloft のいずれも None を返す。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v for k, v in STUB_RESPONSE["current"].items() if k != "temperature_850hPa"
        },
    }

    result = format_forecast(raw)

    assert result["temperature_aloft"]["value"] is None
    assert result["temperature_diff_ground_aloft"]["value"] is None


def test_format_forecast_tolerates_missing_relative_humidity_850hpa():
    """relative_humidity_850hPa が current に無くても TypeError にしない。

    この項目は実 API での応答を確認できないまま追加した（Issue #435）。
    temperature_850hPa と同じ理由（None のまま引き算すると TypeError）で
    humidity_aloft・humidity_diff_ground_aloft のいずれも None を返す。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v
            for k, v in STUB_RESPONSE["current"].items()
            if k != "relative_humidity_850hPa"
        },
    }

    result = format_forecast(raw)

    assert result["humidity_aloft"]["value"] is None
    assert result["humidity_diff_ground_aloft"]["value"] is None


def test_format_forecast_tolerates_missing_relative_humidity_925hpa():
    """relative_humidity_925hPa が current に無くても TypeError にしない。

    relative_humidity_850hPa と同じ理由（実 API での応答未確認）で .get() で
    読んでおり、無いときは humidity_aloft_925hpa が None を返す（Issue #766）。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v
            for k, v in STUB_RESPONSE["current"].items()
            if k != "relative_humidity_925hPa"
        },
    }

    result = format_forecast(raw)

    assert result["humidity_aloft_925hpa"]["value"] is None


def test_format_forecast_tolerates_missing_direct_normal_irradiance():
    """direct_normal_irradiance が current に無くても TypeError にしない。

    この項目は実 API での応答を確認できないまま追加した（Issue #478）。
    solar_radiation_direct_normal は None を返す。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v
            for k, v in STUB_RESPONSE["current"].items()
            if k != "direct_normal_irradiance"
        },
    }

    result = format_forecast(raw)

    assert result["solar_radiation_direct_normal"]["value"] is None


def test_format_forecast_tolerates_missing_soil_temperature_deep():
    """soil_temperature_6cm が current に無くても KeyError にしない。

    この項目は実 API での応答を確認できないまま追加した（PR #279 のレビュー
    参照）。Open-Meteo が実際にはこのキーを返さない可能性を排除できないため、
    #164 / #67-#68 と同型の KeyError を避けて None を返す。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v for k, v in STUB_RESPONSE["current"].items() if k != "soil_temperature_6cm"
        },
    }

    result = format_forecast(raw)

    assert result["soil_temperature_deep"]["value"] is None


def test_format_forecast_tolerates_missing_soil_temperature_deeper():
    """soil_temperature_18cm が current に無くても KeyError にしない。

    soil_temperature_deep と同じ方針（実 API での応答未確認、Issue #309）。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v for k, v in STUB_RESPONSE["current"].items() if k != "soil_temperature_18cm"
        },
    }

    result = format_forecast(raw)

    assert result["soil_temperature_deeper"]["value"] is None


def test_format_forecast_tolerates_missing_soil_temperature_deepest():
    """soil_temperature_54cm が current に無くても KeyError にしない。

    soil_temperature_deep / soil_temperature_deeper と同じ方針（実 API での
    応答未確認、Issue #346）。
    """
    raw = {
        **STUB_RESPONSE,
        "current": {
            k: v for k, v in STUB_RESPONSE["current"].items() if k != "soil_temperature_54cm"
        },
    }

    result = format_forecast(raw)

    assert result["soil_temperature_deepest"]["value"] is None


def test_format_forecast_tolerates_missing_uv_index_clear_sky_max():
    """uv_index_clear_sky_max が daily に無くても KeyError にしない。

    soil_temperature_deepest 等と同じ方針（実 API での応答未確認、Issue #345）。
    """
    raw = {
        **STUB_RESPONSE,
        "daily": {
            k: v for k, v in STUB_RESPONSE["daily"].items() if k != "uv_index_clear_sky_max"
        },
    }

    result = format_forecast(raw)

    assert result["uv_index_clear_sky_max"]["value"] is None


def test_format_forecast_rounds_pressure():
    """気圧は Open-Meteo が桁の長い小数を返すことがあるため、小数第2位に丸める。"""
    raw = {
        **STUB_RESPONSE,
        "current": {
            **STUB_RESPONSE["current"],
            "surface_pressure": 1008.243127,
            "pressure_msl": 1012.649999,
        },
    }

    result = format_forecast(raw)

    assert result["pressure"] == {"value": 1008.24, "unit": "hPa"}
    assert result["sea_level_pressure"] == {"value": 1012.65, "unit": "hPa"}


def test_clamp_uv_index_floors_negative_values_to_zero():
    """Open-Meteo は日の出・日の入り前後でごく小さい負の値を返すことがある。"""
    assert _clamp_uv_index(-0.05) == 0.0


def test_clamp_uv_index_passes_through_positive_values():
    assert _clamp_uv_index(5.2) == 5.2


def test_clamp_uv_index_passes_through_none():
    assert _clamp_uv_index(None) is None


def test_format_forecast_clamps_negative_uv_index():
    """紫外線指数が負の値で返ってきても0以上に補正する。"""
    raw = {
        **STUB_RESPONSE,
        "current": {**STUB_RESPONSE["current"], "uv_index": -0.05},
        "daily": {
            **STUB_RESPONSE["daily"],
            "uv_index_max": [-0.01],
            "uv_index_clear_sky_max": [-0.02],
        },
    }

    result = format_forecast(raw)

    assert result["uv_index"] == {"value": 0.0, "unit": ""}
    assert result["uv_index_max"] == {"value": 0.0, "unit": ""}
    assert result["uv_index_clear_sky_max"] == {"value": 0.0, "unit": ""}


def test_format_hourly_series_clamps_negative_uv_index():
    """紫外線指数の系列も負の値を0に補正し、min/maxの計算にも反映する。"""
    hourly = {**STUB_SERIES["hourly"], "uv_index": [-0.05, 0.2, 1.5]}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    uv_index = next(s for s in result["series"] if s["label"] == "紫外線指数")
    assert uv_index["values"] == [0.0, 0.2, 1.5]
    assert uv_index["min"] == 0.0


def test_zero_uv_index_at_night_floors_night_values_to_zero():
    assert _zero_uv_index_at_night([0.2, 1.5, 3.1], [0, 1, 1]) == [0.0, 1.5, 3.1]


def test_zero_uv_index_at_night_passes_through_missing_values():
    assert _zero_uv_index_at_night([None, 1.5], [0, 1]) == [None, 1.5]


def test_format_hourly_series_zeroes_uv_index_at_night():
    """夜間(is_day=0)は紫外線指数が補間でごく小さい正の値を残すことがあるため0にする。"""
    hourly = {
        **STUB_SERIES["hourly"],
        "is_day": [0, 1, 1],
        "uv_index": [0.2, 1.5, 3.1],
    }
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    uv_index = next(s for s in result["series"] if s["label"] == "紫外線指数")
    assert uv_index["values"] == [0.0, 1.5, 3.1]
    assert uv_index["min"] == 0.0


def test_format_hourly_series_clamps_and_zeroes_uv_index_clear_sky():
    """快晴時紫外線指数の目安も、実際の紫外線指数と同じ補正（負値0・夜間0）を適用する。

    Issue #472: 実際の紫外線指数(uv_index)と時間ごとに比較する用途のため、
    片方だけ未補正だと夜間や日の出直後の比較がずれる。
    """
    hourly = {
        **STUB_SERIES["hourly"],
        "is_day": [0, 1, 1],
        "uv_index_clear_sky": [-0.05, 0.2, 1.5],
    }
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    uv_index_clear_sky = next(
        s for s in result["series"] if s["label"] == "紫外線指数(快晴時の目安)"
    )
    assert uv_index_clear_sky["values"] == [0.0, 0.2, 1.5]
    assert uv_index_clear_sky["min"] == 0.0


def test_format_hourly_series_rounds_visibility():
    """視程の系列は整数mに丸める。他の系列と違って小数点以下の桁数が長くなることがある
    という報告（Slack）への対応。min/maxの計算にも丸め後の値が反映される。"""
    hourly = {**STUB_SERIES["hourly"], "visibility": [24140.399999999998, 18500.0, 9199.600000000001]}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    visibility = next(s for s in result["series"] if s["label"] == "視程")
    assert visibility["values"] == [24140.0, 18500.0, 9200.0]
    assert (visibility["min"], visibility["max"]) == (9200.0, 24140.0)


def test_round_visibility_rounds_to_integer():
    assert _round_visibility(24140.399999999998) == 24140.0
    assert _round_visibility(9199.600000000001) == 9200.0


def test_round_visibility_passes_through_none():
    """欠測（None）は丸めずにそのまま返す（_round_wind_speed 等と同じ方針）。"""
    assert _round_visibility(None) is None


def test_round_wind_speed_rounds_to_one_decimal_place():
    assert _round_wind_speed(12.349999) == 12.3
    assert _round_wind_speed(24.849999) == 24.8


def test_format_hourly_series_rounds_rain():
    """雨量の系列は小数第1位に丸める。他の系列と違って小数点以下の桁数が長くなることがある
    という報告（Slack）への対応。min/maxの計算にも丸め後の値が反映される。"""
    hourly = {**STUB_SERIES["hourly"], "rain": [0.049999999999, 0.5, 1.249999999999]}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    rain = next(s for s in result["series"] if s["label"] == "雨量")
    assert rain["values"] == [0.0, 0.5, 1.2]
    assert (rain["min"], rain["max"]) == (0.0, 1.2)


def test_round_precipitation_rounds_to_one_decimal_place():
    assert _round_precipitation(0.049999999999) == 0.0
    assert _round_precipitation(1.249999999999) == 1.2


def test_round_precipitation_passes_through_none():
    """欠測（None）は丸めずにそのまま返す（_round_visibility 等と同じ方針）。"""
    assert _round_precipitation(None) is None


def test_format_hourly_series_rounds_evapotranspiration():
    """蒸発散量の系列は小数第1位に丸める。他の系列と違って小数点以下の桁数が長くなることがある
    という報告（Slack）への対応。rain と同じ方針。"""
    hourly = {
        **STUB_SERIES["hourly"],
        "et0_fao_evapotranspiration": [0.049999999999, 0.15, 0.249999999999],
    }
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    evapotranspiration = next(s for s in result["series"] if s["label"] == "蒸発散量")
    assert evapotranspiration["values"] == [0.0, 0.1, 0.2]
    assert (evapotranspiration["min"], evapotranspiration["max"]) == (0.0, 0.2)


def test_round_evapotranspiration_rounds_to_one_decimal_place():
    assert _round_evapotranspiration(0.049999999999) == 0.0
    assert _round_evapotranspiration(0.249999999999) == 0.2


def test_round_evapotranspiration_passes_through_none():
    """欠測（None）は丸めずにそのまま返す（_round_precipitation 等と同じ方針）。"""
    assert _round_evapotranspiration(None) is None


def test_format_hourly_series_rounds_dew_point_and_wet_bulb_temperature():
    """露点温度・湿球温度の系列は小数第1位に丸める。他の気温項目と違って小数点以下の
    桁数が長くなることがあるという報告（Slack、Issue #479）への対応。"""
    hourly = {
        **STUB_SERIES["hourly"],
        "dew_point_2m": [21.799999999999, 21.5, 21.200000000001],
        "wet_bulb_temperature_2m": [23.549999999999, 23.1, 22.600000000001],
    }
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    dew_point = next(s for s in result["series"] if s["label"] == "露点温度")
    wet_bulb_temperature = next(s for s in result["series"] if s["label"] == "湿球温度")
    assert dew_point["values"] == [21.8, 21.5, 21.2]
    assert wet_bulb_temperature["values"] == [23.5, 23.1, 22.6]


def test_round_temperature_rounds_to_one_decimal_place():
    assert _round_temperature(21.799999999999) == 21.8
    assert _round_temperature(23.549999999999) == 23.5


def test_round_temperature_passes_through_none():
    """欠測（None）は丸めずにそのまま返す（_round_visibility 等と同じ方針）。"""
    assert _round_temperature(None) is None


def test_round_wind_speed_passes_through_none():
    """欠測（None）は丸めずにそのまま返す。round(None, 1) は TypeError になるため。"""
    assert _round_wind_speed(None) is None


def test_format_forecast_rounds_wind_speed():
    """風速・突風は Open-Meteo が桁の長い小数を返すことがあるため、小数第1位に丸める。"""
    raw = {
        **STUB_RESPONSE,
        "current": {
            **STUB_RESPONSE["current"],
            "wind_speed_10m": 12.349999,
            "wind_gusts_10m": 24.849999,
        },
        "daily": {
            **STUB_RESPONSE["daily"],
            "wind_speed_10m_max": [18.449999],
            "wind_gusts_10m_max": [42.649999],
        },
    }

    result = format_forecast(raw)

    assert result["wind_speed"] == {"value": 12.3, "unit": "km/h"}
    assert result["wind_gusts"] == {"value": 24.8, "unit": "km/h"}
    assert result["wind_speed_max"] == {"value": 18.4, "unit": "km/h"}
    assert result["wind_gusts_max"] == {"value": 42.6, "unit": "km/h"}


def test_round_humidity_rounds_to_one_decimal_place():
    assert _round_humidity(78.349999) == 78.3
    assert _round_humidity(84.949999) == 84.9


def test_round_humidity_passes_through_none():
    """欠測（None）は丸めずにそのまま返す（_round_pressure / _round_wind_speed と同じ方針）。"""
    assert _round_humidity(None) is None


def test_format_forecast_rounds_humidity():
    """湿度は Open-Meteo が桁の長い小数を返すことがあるため、小数第1位に丸める。"""
    raw = {
        **STUB_RESPONSE,
        "current": {
            **STUB_RESPONSE["current"],
            "relative_humidity_2m": 71.349999,
        },
        "daily": {
            **STUB_RESPONSE["daily"],
            "relative_humidity_2m_max": [85.449999],
            "relative_humidity_2m_min": [55.949999],
            "relative_humidity_2m_mean": [68.349999],
        },
    }

    result = format_forecast(raw)

    assert result["humidity"] == {"value": 71.3, "unit": "%"}
    assert result["humidity_max"] == {"value": 85.4, "unit": "%"}
    assert result["humidity_min"] == {"value": 55.9, "unit": "%"}
    assert result["humidity_mean"] == {"value": 68.3, "unit": "%"}


def test_round_soil_moisture_rounds_to_three_decimal_places():
    assert _round_soil_moisture(0.283000001) == 0.283
    assert _round_soil_moisture(0.309999999) == 0.31


def test_round_soil_moisture_passes_through_none():
    """欠測（None）は丸めずにそのまま返す（_round_pressure と同じ方針）。"""
    assert _round_soil_moisture(None) is None


def test_format_forecast_rounds_soil_moisture():
    """土壌水分は Open-Meteo が桁の長い小数を返すことがあるため、小数第3位に丸める。"""
    raw = {
        **STUB_RESPONSE,
        "current": {
            **STUB_RESPONSE["current"],
            "soil_moisture_0_to_1cm": 0.283000001,
            "soil_moisture_1_to_3cm": 0.309999999,
        },
    }

    result = format_forecast(raw)

    assert result["soil_moisture"] == {"value": 0.283, "unit": "m³/m³"}
    assert result["soil_moisture_deep"] == {"value": 0.31, "unit": "m³/m³"}


def test_daylight_duration_hours_computes_difference_in_hours():
    assert _daylight_duration_hours("2026-07-21T04:44", "2026-07-21T18:47") == 14.05


def test_format_forecast_includes_daylight_duration():
    result = format_forecast(STUB_RESPONSE)

    assert result["daylight_duration"] == {"value": 14.05, "unit": "h"}


def test_seconds_to_hours_passes_through_none():
    assert _seconds_to_hours(None) is None


def test_seconds_to_hours_converts_seconds_to_hours():
    assert _seconds_to_hours(36420.0) == 36420.0 / 3600


def test_format_forecast_handles_missing_sunshine_duration():
    """Open-Meteo が sunshine_duration に null を返すことがある（PR #215 で退行）。"""
    raw = {**STUB_RESPONSE, "daily": {**STUB_RESPONSE["daily"], "sunshine_duration": [None]}}

    result = format_forecast(raw)

    assert result["sunshine_duration"] == {"value": None, "unit": "h"}


def test_format_forecast_reads_pressure_from_requested_field():
    """地上気圧（pressure）は surface_pressure キーで読む。

    current には海面気圧（pressure_msl）も含まれるが、取り違えて
    読むと KeyError になる（LOOP-ENGINEERING-LAB-4 の再発防止）。
    """
    result = format_forecast(STUB_RESPONSE)

    assert result["pressure"] == {"value": 1008.2, "unit": "hPa"}
    assert result["sea_level_pressure"] == {"value": 1012.6, "unit": "hPa"}


def test_format_forecast_reads_cloud_cover_from_requested_field():
    """雲量は fetch_forecast が要求する cloud_cover キーで読む。

    cloudcover は要求していないので current に含まれない。
    別のキー名で読むと KeyError になる（LOOP-ENGINEERING-LAB-5 の再発防止）。
    """
    result = format_forecast(STUB_RESPONSE)

    assert result["cloud_cover"] == {"value": 40, "unit": "%"}


def test_format_forecast_reads_visibility_from_requested_field():
    """視程は fetch_forecast が要求する visibility キーで読む。

    visibility_m は要求していないので current に含まれない。
    別のキー名で読むと KeyError になる（LOOP-ENGINEERING-LAB-8 の再発防止）。
    """
    result = format_forecast(STUB_RESPONSE)

    assert result["visibility"] == {"value": 24140.0, "unit": "m"}


def test_requested_fields_have_no_empty_or_duplicated_names():
    """要求する項目名が空でなく、重複もしていないこと。

    以前はカンマ区切りの文字列を暗黙の連結で組み立てていたため、行を
    足すときにカンマを落とすと "aaabbb" のような 1 つの項目名になり、
    構文エラーにもテストの失敗にもならず実 API でだけ壊れていた。
    リスト化した今その事故は起きないが、項目名そのものの取り違えを
    ここで止める。
    """
    for name, fields in [
        ("current", CURRENT_FIELDS),
        ("daily", DAILY_FIELDS),
        ("hourly", HOURLY_FIELDS),
    ]:
        assert fields, f"{name} の項目が空"
        assert all(f.strip() == f for f in fields), f"{name} に前後の空白を含む項目がある"
        assert all("," not in f for f in fields), f"{name} にカンマを含む項目がある"
        assert len(fields) == len(set(fields)), f"{name} に重複した項目がある"


def test_hourly_fields_uses_correct_water_vapour_parameter_name():
    """可降水量は total_column_integrated_water_vapour が正しい項目名。

    precipitable_water は Open-Meteo に存在しない項目名だった。hourly は
    カンマ区切りで一括送信されるため、1つでも無効な項目名が混ざると
    Open-Meteo はリクエスト全体を 400 で拒否し、/weather/series が
    丸ごと 500 になった（本番 Sentry: LOOP-ENGINEERING-LAB-B、Issue #466）。
    応答に無いキーを読む場合と違い .get() では防げない失敗のため、
    項目名そのものをここで固定する。
    """
    assert "precipitable_water" not in HOURLY_FIELDS
    assert "total_column_integrated_water_vapour" in HOURLY_FIELDS


def test_stub_current_matches_requested_current_fields():
    """スタブの current が、実際に要求している項目と一致していること。

    format_forecast は current の値を読むが、スタブが要求項目とずれて
    いると、実装とスタブが同じ誤りを共有したまま緑になる。実際 #164 は
    snow_depth を要求しながら snow_depth_cm を読み、スタブも同じキーに
    していたため CI をすり抜けて本番で KeyError になった。
    """
    stub_keys = set(STUB_RESPONSE["current"]) - {"time", "interval"}

    assert stub_keys == set(CURRENT_FIELDS)


# 実 API の応答を記録したもの。値ではなく「キーの形」を固定するのが目的。
# 手書きのスタブは実装と同じ誤りを共有しうるが、これは Open-Meteo が実際に
# 返したものなので、キー名の取り違えをここで止められる。
# 更新するときは fetch_forecast() / fetch_hourly_series() の戻り値を
# そのまま書き出す（時系列は先頭 3 点に間引いてよい）。
FIXTURES = Path(__file__).parent / "fixtures"


def _load_fixture(name: str) -> dict:
    with (FIXTURES / name).open() as f:
        return json.load(f)


def _fixture_with_stub_defaults(name: str) -> dict:
    """フィクスチャを読み、足りないキーをスタブの値で補って返す。

    フィクスチャは実 API を叩けるときにしか更新できない。項目を足した直後は
    フィクスチャが古く、そのまま渡すと新しいキーで KeyError になる。ここで
    見たいのは「フィクスチャに在るキーを実装が正しく読めるか」なので、
    足りない分だけ補う。フィクスチャに在るキーは実応答の値がそのまま残るため、
    #164 のようなキー名の取り違えは引き続き検出できる。

    daily はフィクスチャが forecast_days=1 で記録されたままのため、各配列が
    1件分しかない（Issue #639 で forecast_days=2 にする前の記録）。既にある
    キーでも配列がスタブより短い場合は、スタブの続きの要素で埋めて2件目
    （明日分）を補う。1件目は実応答の値のままなので、取り違えの検出は変わらない。
    """
    raw = _load_fixture(name)
    if "hourly" in raw:
        length = len(raw["hourly"]["time"])
        for key, value in STUB_SERIES["hourly"].items():
            if key not in raw["hourly"]:
                raw["hourly"][key] = [value[0] if isinstance(value, list) else value] * length
    else:
        for section, stub in (
            ("current", STUB_RESPONSE["current"]),
            ("daily", STUB_RESPONSE["daily"]),
        ):
            for key, value in stub.items():
                if key not in raw[section]:
                    raw[section][key] = value
                elif (
                    isinstance(value, list)
                    and isinstance(raw[section][key], list)
                    and len(raw[section][key]) < len(value)
                ):
                    raw[section][key] = raw[section][key] + value[len(raw[section][key]) :]
    return raw


def test_format_forecast_works_against_real_api_shape():
    """実 API の応答の形で format_forecast が通ること。

    手書きのスタブは、実装がキー名を間違えるとスタブも同じ間違いになり、
    テストが緑のまま通ってしまう。#164 は snow_depth を要求しながら
    snow_depth_cm を読み、スタブも snow_depth_cm だったため CI をすり抜け、
    本番で KeyError になった。記録した実応答なら同じ誤りを共有できない。
    """
    # フィクスチャは実 API を叩けるときにしか更新できない。項目を足した直後は
    # フィクスチャが古く、format_forecast が新しいキーを読んで KeyError になる。
    # ここで見たいのは「フィクスチャに在るキーを実装が正しく読めるか」なので、
    # 足りないキーはスタブの値で補ってから通す。補った時点で実応答由来では
    # なくなるが、フィクスチャに在るキーは実応答の値がそのまま残るため、
    # #164 のようなキー名の取り違えは引き続き検出できる。
    result = format_forecast(_fixture_with_stub_defaults("forecast.json"))

    # 値は取得時点のものなので、キーが揃っていることだけを見る。
    assert result["snow_depth"]["unit"] == "m"
    assert set(result) >= {
        "temperature",
        "pressure",
        "sea_level_pressure",
        "cloud_cover",
        "visibility",
        "solar_radiation",
        "snow_depth",
        "uv_index",
    }


def test_dedupe_consecutive_hours_removes_adjacent_duplicate_time():
    hourly = {
        "time": ["2026-07-21T00:00", "2026-07-21T00:00", "2026-07-21T01:00"],
        "temperature_2m": [20.0, 20.0, 21.0],
        "weather_code": [0, 0, 1],
    }
    result = _dedupe_consecutive_hours(hourly)
    assert result["time"] == ["2026-07-21T00:00", "2026-07-21T01:00"]
    assert result["temperature_2m"] == [20.0, 21.0]
    assert result["weather_code"] == [0, 1]


def test_dedupe_consecutive_hours_keeps_non_adjacent_repeated_time():
    """隣接していない同じ時刻（通常起きないが）は重複とみなさず残す。"""
    hourly = {"time": ["00:00", "01:00", "00:00"], "temperature_2m": [1.0, 2.0, 3.0]}
    result = _dedupe_consecutive_hours(hourly)
    assert result["time"] == ["00:00", "01:00", "00:00"]
    assert result["temperature_2m"] == [1.0, 2.0, 3.0]


def test_dedupe_consecutive_hours_is_noop_without_duplicates():
    result = _dedupe_consecutive_hours(STUB_SERIES["hourly"])
    assert result == STUB_SERIES["hourly"]


def test_format_hourly_series_dedupes_adjacent_duplicate_timestamps():
    """/weather/series で同じ時刻が連続して出ることがあるという報告への対応（Issue #697）。"""
    hourly = {
        key: [values[0], *values] for key, values in STUB_SERIES["hourly"].items()
    }
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    assert result["timestamps"] == STUB_SERIES["hourly"]["time"]
    temperature = next(s for s in result["series"] if s["label"] == "気温")
    assert temperature["values"] == STUB_SERIES["hourly"]["temperature_2m"]


def test_format_hourly_series_works_against_real_api_shape():
    """実 API の応答の形で format_hourly_series が通ること。

    forecast 側と同じく、項目を足した直後はフィクスチャが古い。足りないキーは
    スタブの値で補ってから通す（詳細は format_forecast 側のテストのコメント）。
    """
    result = format_hourly_series(_fixture_with_stub_defaults("hourly_series.json"))

    # 系列が増えてもこのテストを直さずに済むよう、包含で見る。並び順そのものは
    # グラフの重ね順に関わるだけで、ここで守りたいのは「実応答の形で通ること」。
    assert set(s["label"] for s in result["series"]) >= {
        "気温",
        "体感温度",
        "湿度",
        "雨量",
        "降雪量",
        "降水確率",
        "気圧",
        "紫外線指数",
    }


def test_fixture_current_fields_are_all_requested():
    """記録した実応答の current にあるキーが、全て要求項目に含まれること。

    包含であって一致ではない。要求項目を増やしても、フィクスチャを
    更新するまではフィクスチャ側が古いままになる。フィクスチャの更新には
    実 API を叩く必要があり、外部通信ができない環境では実行できないため、
    厳密一致にすると「項目を足したいがテストが通せない」という行き止まりが
    できる（実際 #193 以降のバックログがこれで止まった）。

    守りたいのはキー名の取り違えの検出（#164）で、それには
    「実応答にあるキーは必ず要求している」方向だけで足りる。
    """
    fixture_keys = set(_load_fixture("forecast.json")["current"]) - {"time", "interval"}

    assert fixture_keys <= set(CURRENT_FIELDS)


def test_fixture_hourly_fields_are_all_requested():
    """記録した実応答の hourly にあるキーが、全て要求項目に含まれること。"""
    fixture_keys = set(_load_fixture("hourly_series.json")["hourly"]) - {"time"}

    assert fixture_keys <= set(HOURLY_FIELDS)


def test_stub_and_fixture_agree_on_shared_current_keys():
    """手書きのスタブと記録した実応答が、両方にあるキーで食い違わないこと。

    既存のテストは読みやすさのため手書きのスタブを使っている。実応答と
    突き合わせておけば、スタブだけが古くなったり、実装に合わせて誤った
    キーに書き換えられたりしたときに気づける。

    ここも包含で見る。新しい項目はスタブに先に入り、フィクスチャは
    実 API を叩けるときに追いつく。#164 のようなキー名の取り違えは
    「フィクスチャにあるキーがスタブにも在る」ことだけで検出できる。
    """
    stub_keys = set(STUB_RESPONSE["current"]) - {"time", "interval"}
    fixture_keys = set(_load_fixture("forecast.json")["current"]) - {"time", "interval"}

    assert fixture_keys <= stub_keys


def test_hourly_series_are_all_requested_fields():
    """系列として出している項目が、全て hourly の要求項目に含まれること。

    要求していない項目を読もうとすれば実 API で KeyError になる。逆向き
    （要求したのに使っていない）は許す。降水量（precipitation）は雨量と
    降雪量に分けて出しているため系列にしておらず、また新しい項目を
    要求してから系列に足すまでの間もここを通れるようにしておく。
    """
    result = format_hourly_series(_fixture_with_stub_defaults("hourly_series.json"))
    labels_to_keys = {
        "気温": "temperature_2m",
        "上空の気温(80m)": "temperature_80m",
        "上空の気温(120m)": "temperature_120m",
        "上空の気温(180m)": "temperature_180m",
        "1000hPaの気温": "temperature_1000hPa",
        "925hPaの気温": "temperature_925hPa",
        "850hPaの気温": "temperature_850hPa",
        "700hPaの気温": "temperature_700hPa",
        "600hPaの気温": "temperature_600hPa",
        "凍結高度": "freezing_level_height",
        "体感温度": "apparent_temperature",
        "露点温度": "dew_point_2m",
        "湿球温度": "wet_bulb_temperature_2m",
        "飽差(VPD)": "vapour_pressure_deficit",
        "湿度": "relative_humidity_2m",
        "雨量": "rain",
        "にわか雨量": "showers",
        "降雪量": "snowfall",
        "積雪の深さ": "snow_depth",
        "雪に変わる高さ": "snowfall_height",
        "降水確率": "precipitation_probability",
        "気圧": "surface_pressure",
        "海面気圧": "pressure_msl",
        "雲量": "cloud_cover",
        "雲量(低層)": "cloud_cover_low",
        "雲量(中層)": "cloud_cover_mid",
        "雲量(高層)": "cloud_cover_high",
        "風速": "wind_speed_10m",
        "風向き": "wind_direction_10m",
        "瞬間風速": "wind_gusts_10m",
        "700hPaの風速": "wind_speed_700hPa",
        "700hPaの風向き": "wind_direction_700hPa",
        "600hPaの風速": "wind_speed_600hPa",
        "600hPaの風向き": "wind_direction_600hPa",
        "500hPaの風速": "wind_speed_500hPa",
        "500hPaの風向き": "wind_direction_500hPa",
        "400hPaの風速": "wind_speed_400hPa",
        "400hPaの風向き": "wind_direction_400hPa",
        "300hPaの風速": "wind_speed_300hPa",
        "300hPaの風向き": "wind_direction_300hPa",
        "200hPaの風速": "wind_speed_200hPa",
        "200hPaの風向き": "wind_direction_200hPa",
        "上空の風速": "wind_speed_850hPa",
        "上空の風向き": "wind_direction_850hPa",
        "925hPaの風速": "wind_speed_925hPa",
        "925hPaの風向き": "wind_direction_925hPa",
        "上空の風速(80m)": "wind_speed_80m",
        "上空の風向き(80m)": "wind_direction_80m",
        "上空の風速(120m)": "wind_speed_120m",
        "上空の風向き(120m)": "wind_direction_120m",
        "上空の風速(180m)": "wind_speed_180m",
        "上空の風向き(180m)": "wind_direction_180m",
        "紫外線指数": "uv_index",
        "紫外線指数(快晴時の目安)": "uv_index_clear_sky",
        "日射量": "shortwave_radiation",
        "傾斜面日射量(発電目安)": "global_tilted_irradiance",
        "日照時間": "sunshine_duration",
        "視程": "visibility",
    }
    used = {labels_to_keys[s["label"]] for s in result["series"] if s["label"] in labels_to_keys}

    assert used <= set(HOURLY_FIELDS)


def test_summarize_day_reports_a_single_weather_plainly():
    """一日ずっと同じ天気なら、余計な言い回しをつけない。"""
    timestamps = [f"2026-08-26T{h:02d}:00" for h in range(24)]

    assert summarize_day(timestamps, [0] * 24) == "晴れ"


def test_summarize_day_mentions_the_second_most_common_weather():
    """混ざっているときは「A 時々 B」と並べる。"""
    timestamps = [f"2026-08-26T{h:02d}:00" for h in range(24)]
    codes = [0, 0, 0, 3, 0, 0, 3, 0] * 3

    assert summarize_day(timestamps, codes) == "晴れ時々曇り"


def test_summarize_day_mentions_when_the_weather_changes():
    """後半で変わって戻らないなら、変わり始めの時間帯を添える。"""
    timestamps = [f"2026-08-26T{h:02d}:00" for h in range(24)]
    codes = [0] * 16 + [61] * 8

    assert summarize_day(timestamps, codes) == "晴れ、夕方から雨"


def test_summarize_day_avoids_repeating_the_same_weather():
    """「時々」の相手と変化先が同じなら、重複しないよう「時々」を落とす。

    「晴れ時々雨、夕方から雨」のように同じ語が二度出るのを避ける。
    """
    timestamps = [f"2026-08-26T{h:02d}:00" for h in range(24)]
    codes = [0] * 14 + [61] * 10
    summary = summarize_day(timestamps, codes)

    assert summary == "晴れ、昼から雨"
    assert summary.count("雨") == 1


def test_summarize_day_handles_empty_input():
    """データが無いときも落ちない。"""
    assert summarize_day([], []) == "天気の情報がありません"


def test_daily_representative_condition_picks_the_most_common_code():
    """最も多く現れたコードを、説明付きで返す。"""
    codes = [1] * 2 + [63] * 5 + [3] * 3
    assert daily_representative_condition(codes) == {"code": 63, "description": "雨"}


def test_daily_representative_condition_breaks_ties_by_first_occurrence():
    """同数のときは時系列で先に現れた方を優先する。"""
    codes = [3, 1, 3, 1]
    assert daily_representative_condition(codes) == {"code": 3, "description": "曇り"}


def test_daily_representative_condition_handles_empty_input():
    """データが無いときは None を返す。"""
    assert daily_representative_condition([]) is None


def test_thunderstorm_hours_lists_hours_with_thunder():
    """雷を伴うコード（95/96/99）の時刻を返す。"""
    timestamps = [f"2026-08-26T{h:02d}:00" for h in range(24)]
    codes = [0] * 14 + [95, 96, 99] + [0] * 7

    assert thunderstorm_hours(timestamps, codes) == [
        "2026-08-26T14:00",
        "2026-08-26T15:00",
        "2026-08-26T16:00",
    ]


def test_thunderstorm_hours_is_empty_without_thunder():
    """雷が無ければ空。画面では何も出さない。"""
    timestamps = [f"2026-08-26T{h:02d}:00" for h in range(24)]

    assert thunderstorm_hours(timestamps, [0, 3, 61] * 8) == []


def test_night_hours_lists_hours_at_night():
    """is_day=0 の時刻を返す。"""
    timestamps = [f"2026-08-26T{h:02d}:00" for h in range(6)]
    is_day = [0, 0, 1, 1, 1, 0]

    assert night_hours(timestamps, is_day) == [
        "2026-08-26T00:00",
        "2026-08-26T01:00",
        "2026-08-26T05:00",
    ]


def test_night_hours_is_empty_during_day():
    """is_day が全て1なら空。画面では何も出さない。"""
    timestamps = [f"2026-08-26T{h:02d}:00" for h in range(6)]

    assert night_hours(timestamps, [1] * 6) == []


def test_format_hourly_series_includes_night_hours():
    """format_hourly_series の戻り値に、夜間(is_day=0)の時刻一覧が含まれる。

    thunderstorm_hours と違い、今日一日（today_index）に絞らず timestamps
    全体（過去日＋当日）を対象にする。
    """
    hourly = {**STUB_SERIES["hourly"], "is_day": [0, 1, 1]}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    assert result["night_hours"] == ["2026-07-21T00:00"]


def test_format_hourly_series_night_hours_is_empty_without_is_day():
    """is_day がレスポンスに無ければ night_hours は空（#164 と同型の KeyError を避ける）。"""
    hourly = {k: v for k, v in STUB_SERIES["hourly"].items() if k != "is_day"}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    assert result["night_hours"] == []


def test_cape_peak_returns_time_and_value_of_max():
    """CAPE が最大になる時刻と値を返す。"""
    timestamps = ["2026-08-26T12:00", "2026-08-26T13:00", "2026-08-26T14:00"]
    values = [500.0, 1800.0, 900.0]

    assert cape_peak(timestamps, values) == {"time": "2026-08-26T13:00", "value": 1800.0}


def test_cape_peak_ignores_missing_values():
    """欠測（None）は最大値の候補から外す。"""
    timestamps = ["2026-08-26T12:00", "2026-08-26T13:00", "2026-08-26T14:00"]
    values = [None, 700.0, None]

    assert cape_peak(timestamps, values) == {"time": "2026-08-26T13:00", "value": 700.0}


def test_cape_peak_is_none_when_all_missing():
    """全て欠測なら None。"""
    timestamps = ["2026-08-26T12:00", "2026-08-26T13:00"]

    assert cape_peak(timestamps, [None, None]) is None


def test_format_hourly_series_includes_cape_peak():
    """format_hourly_series の戻り値に、今日一日の CAPE ピークが含まれる。"""
    result = format_hourly_series(STUB_SERIES)

    assert result["cape_peak"] == {"time": "2026-07-21T01:00", "value": 480.0}


def test_format_hourly_series_includes_wind_speed_and_gusts_peak():
    """format_hourly_series の戻り値に、今日一日の最大風速・最大瞬間風速の
    発生時刻と値が含まれる（cape_peak と同じ考え方）。"""
    result = format_hourly_series(STUB_SERIES)

    assert result["wind_speed_peak"] == {"time": "2026-07-21T02:00", "value": 10.2}
    assert result["wind_gusts_peak"] == {"time": "2026-07-21T02:00", "value": 19.6}


def test_format_hourly_series_wind_peak_is_none_when_all_missing():
    """風速・突風が全て欠測なら None（cape_peak と同じ方針）。"""
    hourly = {
        **STUB_SERIES["hourly"],
        "wind_speed_10m": [None, None, None],
        "wind_gusts_10m": [None, None, None],
    }
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    assert result["wind_speed_peak"] is None
    assert result["wind_gusts_peak"] is None


def test_trough_value_returns_time_and_value_of_min():
    """系列が最小になる時刻と値を返す(_peak_value の最大値版と対になる)。"""
    timestamps = ["2026-08-26T12:00", "2026-08-26T13:00", "2026-08-26T14:00"]
    values = [500.0, 100.0, 900.0]

    assert _trough_value(timestamps, values) == {"time": "2026-08-26T13:00", "value": 100.0}


def test_trough_value_ignores_missing_values():
    """欠測(None)は最小値の候補から外す(_peak_value と同じ方針)。"""
    timestamps = ["2026-08-26T12:00", "2026-08-26T13:00", "2026-08-26T14:00"]
    values = [25.0, None, 20.0]

    assert _trough_value(timestamps, values) == {"time": "2026-08-26T14:00", "value": 20.0}


def test_trough_value_is_none_when_all_missing():
    """全て欠測なら None。"""
    timestamps = ["2026-08-26T12:00", "2026-08-26T13:00"]

    assert _trough_value(timestamps, [None, None]) is None


def test_format_hourly_series_apparent_temperature_trough_ignores_missing_values():
    """体感温度の一部が欠測(None)でも /weather/series が落ちず、
    欠測を除いた最小値を返す(レビュー指摘: _trough_value は _peak_value と
    異なり欠測スキップが抜けており、欠測混在で TypeError になっていた)。"""
    hourly = {
        **STUB_SERIES["hourly"],
        "apparent_temperature": [27.3, None, 25.8],
    }
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    assert result["apparent_temperature_trough"] == {"time": "2026-07-21T02:00", "value": 25.8}


def test_format_hourly_series_includes_apparent_temperature_peak_and_trough():
    """format_hourly_series の戻り値に、今日一日の体感温度の最高・最低の
    発生時刻と値が含まれる(wind_speed_peak と同じ考え方)。"""
    result = format_hourly_series(STUB_SERIES)

    assert result["apparent_temperature_peak"] == {"time": "2026-07-21T00:00", "value": 27.3}
    assert result["apparent_temperature_trough"] == {"time": "2026-07-21T02:00", "value": 25.8}


def test_format_hourly_series_includes_temperature_peak_and_trough():
    """format_hourly_series の戻り値に、今日一日の気温そのものの最高・最低の
    発生時刻と値が含まれる(apparent_temperature_peak と同じ考え方)。"""
    result = format_hourly_series(STUB_SERIES)

    assert result["temperature_peak"] == {"time": "2026-07-21T00:00", "value": 26.1}
    assert result["temperature_trough"] == {"time": "2026-07-21T02:00", "value": 24.9}


def test_format_hourly_series_temperature_peak_is_none_when_all_missing():
    """気温が全て欠測なら None（apparent_temperature_peak と同じ方針）。"""
    hourly = {**STUB_SERIES["hourly"], "temperature_2m": [None, None, None]}
    raw = {**STUB_SERIES, "hourly": hourly}

    result = format_hourly_series(raw)

    assert result["temperature_peak"] is None
    assert result["temperature_trough"] is None


def test_format_hourly_series_includes_shortwave_radiation_peak():
    """format_hourly_series の戻り値に、今日一日の日射量が最大になる
    発生時刻と値が含まれる。"""
    result = format_hourly_series(STUB_SERIES)

    assert result["shortwave_radiation_peak"] == {"time": "2026-07-21T00:00", "value": 412.0}


def test_field_categories_cover_every_format_forecast_key():
    """FIELD_CATEGORIES に format_forecast() の返す全キーのカテゴリがある。

    /weather の生レスポンスが項目が多く探しづらいという声を受け、項目名→
    カテゴリ名の対応を返せるようにした(Issue #605)。項目が増えても漏れが
    無いことをここで確認する。
    """
    result = format_forecast(STUB_RESPONSE)

    assert set(result.keys()) == set(FIELD_CATEGORIES.keys())


def test_nullable_field_reasons_are_subset_of_field_categories():
    """NULLABLE_FIELD_REASONS のキーは FIELD_CATEGORIES のキーの部分集合。

    null になり得る理由を持つ項目は、必ずカテゴリも持つはず(Issue #605)。
    """
    assert set(NULLABLE_FIELD_REASONS.keys()) <= set(FIELD_CATEGORIES.keys())


def test_field_units_are_subset_of_field_categories():
    """FIELD_UNITS のキーは FIELD_CATEGORIES のキーの部分集合。

    単位を持つ項目は、必ずカテゴリも持つはず(NULLABLE_FIELD_REASONS と同じ方針、
    Issue #681)。
    """
    assert set(FIELD_UNITS.keys()) <= set(FIELD_CATEGORIES.keys())


def test_unit_descriptions_cover_every_non_empty_field_unit():
    """UNIT_DESCRIPTIONS は FIELD_UNITS が使う単位記号（空文字列を除く）を全てカバーする。

    単位記号が何の略か分からないという声を受けて追加した対応表(Issue #736)。
    説明が漏れると /weather/fields の unit_descriptions にキーが無いまま
    (フロントで None 扱いになる)なので、ここで全件カバーを保証する。
    """
    unit_symbols = {unit for unit in FIELD_UNITS.values() if unit}
    assert unit_symbols <= set(UNIT_DESCRIPTIONS.keys())


def test_unit_descriptions_en_cover_every_non_empty_field_unit():
    """UNIT_DESCRIPTIONS_EN も同様に FIELD_UNITS の単位記号を全てカバーする。

    海外の友達にも見せたいという声を受けて追加した英語版（Issue #784）。
    test_unit_descriptions_cover_every_non_empty_field_unit と同じ方針。
    """
    unit_symbols = {unit for unit in FIELD_UNITS.values() if unit}
    assert unit_symbols <= set(UNIT_DESCRIPTIONS_EN.keys())


def test_format_fetch_duration_ms_rounds_to_one_decimal():
    """format_fetch_duration_ms() が秒をミリ秒に変換し、小数第1位に丸める。

    取得にどのくらい時間かかったか知りたいという声を受けて追加する
    （Issue #784）。
    """
    assert format_fetch_duration_ms(0.1234) == {"value": 123.4, "unit": "ms"}
    assert format_fetch_duration_ms(0) == {"value": 0.0, "unit": "ms"}


def test_series_label_categories_cover_every_format_hourly_series_label():
    """SERIES_LABEL_CATEGORIES に format_hourly_series() の全系列のラベルがある。

    /weather/series も項目（系列）が多く探しづらいという声を受け、label→
    カテゴリ名の対応を返せるようにした(Issue #629)。系列が増えても漏れが
    無いことをここで確認する。
    """
    result = format_hourly_series(STUB_SERIES)

    labels = {s["label"] for s in result["series"]}
    assert labels == set(SERIES_LABEL_CATEGORIES.keys())


def test_weather_series_field_metadata_returns_categories():
    """weather_series_field_metadata() がラベル→カテゴリの対応表を返す。"""
    result = weather_series_field_metadata()

    assert result == {"categories": SERIES_LABEL_CATEGORIES}


def test_weather_field_metadata_returns_categories_and_nullable_reasons():
    """weather_field_metadata() がカテゴリ対応表とnull理由一覧を返す。"""
    result = weather_field_metadata()

    assert result["categories"]["temperature"] == "気温"
    assert result["categories"]["wind_speed"] == "風"
    assert result["categories"]["humidity"] == "降水・湿度"
    assert result["categories"]["pressure"] == "環境"
    assert result["categories"]["sunrise"] == "日照・時刻"
    assert result["categories"]["location_name"] == "位置情報"
    assert "temperature_aloft" in result["nullable_fields"]
    assert result["units"]["temperature"] == "°C"
    assert result["units"]["humidity"] == "%"
    assert result["units"]["pressure"] == "hPa"
    assert result["units"]["wind_speed"] == "km/h"
    assert "location_name" not in result["units"]
    assert result["unit_descriptions"]["hPa"] == "ヘクトパスカル"
    assert result["unit_descriptions"]["km/h"] == "時速キロメートル"
    assert result["unit_descriptions_en"]["hPa"] == "hectopascals"
    assert result["unit_descriptions_en"]["km/h"] == "kilometers per hour"


def test_fetch_hourly_series_raises_weather_series_fetch_error_on_request_failure(monkeypatch):
    """Open-Meteo への通信が失敗したら、分かりやすいメッセージと失敗時刻を持つ

    WeatherSeriesFetchError を送出する（Issue #755）。もともとのエラーが
    そっけなかった、という声を受けての対応。
    """

    def raise_connect_error(*args, **kwargs):
        raise httpx.ConnectError("boom")

    monkeypatch.setattr(weather_module.httpx, "get", raise_connect_error)

    with pytest.raises(WeatherSeriesFetchError) as excinfo:
        fetch_hourly_series()

    assert "取得に失敗しました" in str(excinfo.value)
    # naive な datetime.now() だと本番(UTC)で「JST」ラベルの時刻が9時間ずれる
    # ため、JST のタイムゾーン情報を持つことを確認する。
    assert excinfo.value.failed_at.tzinfo is not None
    assert excinfo.value.failed_at.utcoffset() == weather_module.JST.utcoffset(
        excinfo.value.failed_at
    )
