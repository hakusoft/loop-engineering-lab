"""最小の FastAPI アプリ。ループが一周することの確認が目的。"""

import time

from fastapi import FastAPI, HTTPException, Query

from app.observability import init_sentry
from app.weather import (
    WeatherSeriesFetchError,
    fetch_forecast,
    fetch_hourly_series,
    fetch_yesterday_precipitation,
    filter_weather_fields,
    format_fetch_duration_ms,
    format_forecast,
    format_hourly_series,
    format_yesterday_precipitation,
    weather_field_metadata,
    weather_series_field_metadata,
)

init_sentry()

app = FastAPI(title="loop-engineering-lab")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/weather")
def weather(
    fields: str | None = Query(
        None,
        description=(
            "絞り込みたい項目名（/weather/fields が返すキー。例: temperature）を"
            "カンマ区切りで指定する。未指定なら全項目を返す。"
        ),
    ),
) -> dict:
    """現在の天気を返す。

    前日の降水量は、本日分の daily[field][0] 前提を崩さないよう別リクエスト
    （fetch_yesterday_precipitation）で取得し、ここでマージする（Issue #716）。

    項目が多く重いという声を受け、fields でよく使う項目だけに絞れる軽量
    オプションを設ける（Issue #740）。

    取得にどのくらい時間かかったか知りたいという声を受け、Open-Meteo への
    問い合わせ（fetch_forecast + fetch_yesterday_precipitation の合計）に
    かかった時間を fetch_duration_ms として返す（Issue #784）。
    """
    start = time.perf_counter()
    data = format_forecast(fetch_forecast())
    data.update(format_yesterday_precipitation(fetch_yesterday_precipitation()))
    data["fetch_duration_ms"] = format_fetch_duration_ms(time.perf_counter() - start)
    field_list = [f.strip() for f in fields.split(",") if f.strip()] if fields else None
    return filter_weather_fields(data, field_list)


@app.get("/weather/fields")
def weather_fields() -> dict:
    """/weather の各項目のカテゴリと、null になり得る理由を返す。

    /weather のレスポンス構造自体は変えず、項目が多く探しづらいという声に
    対して項目名→カテゴリ名の対応表を別に提供する（Issue #605）。
    """
    return weather_field_metadata()


@app.get("/weather/series")
def weather_series(
    labels: str | None = Query(
        None,
        description=(
            "絞り込みたい系列のラベル（/weather/series/fields が返すラベル。"
            "例: 気温）をカンマ区切りで指定する。未指定なら全系列を返す。"
        ),
    ),
) -> dict:
    """気温と湿度の時系列を返す。

    1 つのチャートに重ねて描ける形。系列ごとに unit と min/max を持つので、
    利用側で軸を分けられる。

    項目が増えて重く感じるという声を受け、labels でよく使う系列だけに絞れる
    軽量オプションを設ける（Issue #730）。timestamps 等のサマリー部分は
    絞り込みに関係なく常にフルで返す。
    """
    label_list = [label.strip() for label in labels.split(",") if label.strip()] if labels else None
    try:
        series = fetch_hourly_series()
    except WeatherSeriesFetchError as exc:
        raise HTTPException(
            status_code=502,
            detail={"error": str(exc), "failed_at": exc.failed_at.isoformat()},
        ) from exc
    return format_hourly_series(series, labels=label_list)


@app.get("/weather/series/fields")
def weather_series_fields() -> dict:
    """/weather/series の各系列（label）のカテゴリを返す。

    /weather/series のレスポンス構造自体は変えず、系列が多く探しづらいという
    声に対してラベル→カテゴリ名の対応表を別に提供する（Issue #629）。
    """
    return weather_series_field_metadata()
