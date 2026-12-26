import type { SeriesResponse } from "./api";

// 地点を小さい地図ピンで見たいという声を受け、OpenStreetMap の embed.html を
// 小さな iframe として埋め込む（Issue #696）。API キー不要で最小の実装になる
// ため、依頼者の了承を得てこの方式を採用した。表示ロジックは Coordinates.tsx /
// LocationName.tsx と同様、純関数に切り出す。

// ピンの周囲にどれだけの範囲を表示するか（度数）。狙いは「小さいピンだけ」
// なので、広域の地図ではなく地点周辺だけが見える程度の狭さにする。
const BBOX_MARGIN_DEGREES = 0.01;

export function formatMapEmbedUrl(data: SeriesResponse): string {
  const { latitude, longitude } = data.coordinates;
  const bbox = [
    longitude - BBOX_MARGIN_DEGREES,
    latitude - BBOX_MARGIN_DEGREES,
    longitude + BBOX_MARGIN_DEGREES,
    latitude + BBOX_MARGIN_DEGREES,
  ].join(",");
  const marker = `${latitude},${longitude}`;
  return `https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&layer=mapnik&marker=${marker}`;
}

// 「結構小さくてどのへんなのかパッと分かりにくい」という声を受け、表示サイズを
// 大きくする（Issue #774）。ピン周辺に表示する範囲（BBOX_MARGIN_DEGREES）は
// 変えず、ピクセルサイズのみ元の縦横比（90:70）を保って拡大する。
const MAP_WIDTH = 150;
const MAP_HEIGHT = 117;

export function LocationMap({ data }: { data: SeriesResponse }) {
  return (
    <iframe
      title="地点の地図"
      src={formatMapEmbedUrl(data)}
      width={MAP_WIDTH}
      height={MAP_HEIGHT}
      style={{ border: 0, borderRadius: 4, marginLeft: 8, verticalAlign: "middle" }}
      loading="lazy"
    />
  );
}
