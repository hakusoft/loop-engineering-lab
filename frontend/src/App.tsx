import { lazy, Suspense, useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { fetchSeries, fetchWeather, type SeriesResponse, type WeatherResponse } from "./api";
import { CATEGORY_ORDER, DISPLAY_ITEMS } from "./displayItems";
import { categorySummaryValue } from "./categorySummary";
import { LocationName } from "./LocationName";
import { DateWeekday } from "./DateWeekday";
import { Coordinates } from "./Coordinates";
import { LocationMap } from "./LocationMap";
import { formatConditionIcon } from "./Condition";
import { DailySummary } from "./DailySummary";
import { DailyCondition } from "./DailyCondition";
import { SeriesFetchedAt } from "./SeriesFetchedAt";
import { HourlyConditions } from "./HourlyConditions";
import { ThunderstormOutlook } from "./ThunderstormOutlook";
import { WindPeakOutlook } from "./WindPeakOutlook";
import { TemperaturePeakOutlook } from "./TemperaturePeakOutlook";
import { TemperatureTrend } from "./TemperatureTrend";
import { HumidityTrend } from "./HumidityTrend";
import { PressureTrend } from "./PressureTrend";
import { ApparentTemperaturePeakOutlook } from "./ApparentTemperaturePeakOutlook";
import { SolarRadiationPeakOutlook } from "./SolarRadiationPeakOutlook";
import { faviconHrefForWeather } from "./favicon";
import { pageTitleForWeather } from "./pageTitle";
import { AutoRefreshStatus } from "./AutoRefreshStatus";
import { formatObservedAt } from "./ObservedAt";
import { formatTemperature } from "./CurrentTemperature";

// グラフの描画に使う recharts はサイズが大きく、他の項目より先に初回バンドルへ
// 含めると開いた瞬間の読み込みを遅くする要因になる（Issue #308）。グラフだけ
// 別チャンクに分け、必要になってから読み込む。
const TemperatureChart = lazy(() =>
  import("./TemperatureChart").then((m) => ({ default: m.TemperatureChart })),
);

type State =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; data: SeriesResponse };

type WeatherState =
  | { status: "loading" }
  | { status: "error" }
  | { status: "ready"; data: WeatherResponse };

// 画面を開きっぱなしにしていると更新されないという声を受け、この間隔で
// データを再取得する（Issue #361）。
const REFRESH_INTERVAL_MS = 10 * 60 * 1000;

// カテゴリの開閉状態を保存するキーの接頭辞。カテゴリ名ごとに分けて保存する。
const CATEGORY_OPEN_STORAGE_PREFIX = "loop-engineering-lab:category-open:";

// 「もっと見る」の展開状態を保存するキーの接頭辞。カテゴリの開閉状態と同じ方式で、
// カテゴリごとに分けて保存する（Issue #628）。
const MORE_EXPANDED_STORAGE_PREFIX = "loop-engineering-lab:more-expanded:";

// よく見るカテゴリを上に固定したいという声を受け、ピン留めしたカテゴリ名を
// 1つのキーにまとめて保存する（Issue #675）。
const PINNED_CATEGORIES_STORAGE_KEY = "loop-engineering-lab:pinned-categories";

// localStorage が使えない環境（プライベートブラウジング等）でも落ちないようにする。
function readStoredFlag(prefix: string, key: string): boolean | undefined {
  try {
    const stored = localStorage.getItem(prefix + key);
    return stored === null ? undefined : stored === "true";
  } catch {
    return undefined;
  }
}

function writeStoredFlag(prefix: string, key: string, value: boolean) {
  try {
    localStorage.setItem(prefix + key, String(value));
  } catch {
    // 保存できなくても表示は続行する。
  }
}

function readStoredCategoryOpen(title: string): boolean | undefined {
  return readStoredFlag(CATEGORY_OPEN_STORAGE_PREFIX, title);
}

function writeStoredCategoryOpen(title: string, open: boolean) {
  writeStoredFlag(CATEGORY_OPEN_STORAGE_PREFIX, title, open);
}

// localStorage が使えない・保存内容が壊れている場合でも落ちないようにする。
function readStoredPinnedCategories(): Set<string> {
  try {
    const stored = localStorage.getItem(PINNED_CATEGORIES_STORAGE_KEY);
    if (!stored) return new Set();
    const parsed = JSON.parse(stored);
    return Array.isArray(parsed) ? new Set(parsed.filter((v) => typeof v === "string")) : new Set();
  } catch {
    return new Set();
  }
}

function writeStoredPinnedCategories(pinned: Set<string>) {
  try {
    localStorage.setItem(PINNED_CATEGORIES_STORAGE_KEY, JSON.stringify([...pinned]));
  } catch {
    // 保存できなくても表示は続行する。
  }
}

// 表示項目をカテゴリごとに区切る。値・表示ロジックは各コンポーネントのまま変えない。
// 項目が増えて画面が縦に長くなり全体を把握しづらいという要望を受け、カテゴリごとに
// 折りたたみ表示にする（Issue #222）。開閉状態は localStorage に保存し、保存が無い
// カテゴリは先頭カテゴリ（気温）だけ初期状態で開く（Issue #255）。
// カテゴリへのジャンプボタン（下記）が、対象の <details> を見つけて開閉・スクロール
// できるようにするための id。カテゴリ名をそのまま使う（id には Unicode 文字も使える）。
function categoryAnchorId(title: string): string {
  return `category-${title}`;
}

// カテゴリ見出しが並ぶと見分けづらいという声を受け、カテゴリごとに異なる
// アクセントカラーを添える（Issue #664）。チャート（TemperatureChart.tsx の
// chartColors）の系列色と系統を揃え、昼夜どちらの背景でも視認できる彩度にする。
const CATEGORY_ACCENT_COLORS: Record<string, string> = {
  気温: "#e2492c",
  風: "#0ca678",
  "降水・湿度": "#1971c2",
  環境: "#862e9c",
  "日照・時刻": "#f08c00",
};

// 全カテゴリを一括開閉するための信号。token を変えるたびに各 CategoryGroup へ
// 同じ open 値が伝わる（同じ open 値を連続で送っても再度効かせるため）。
type BulkToggleSignal = { open: boolean; token: number };

function CategoryGroup({
  title,
  defaultOpen,
  onOpenChange,
  bulkToggle,
  summaryValue,
  pinned,
  onTogglePin,
  children,
}: {
  title: string;
  defaultOpen: boolean;
  onOpenChange: (title: string, open: boolean) => void;
  bulkToggle: BulkToggleSignal | null;
  summaryValue?: string | null;
  pinned: boolean;
  onTogglePin: (title: string) => void;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(() => readStoredCategoryOpen(title) ?? defaultOpen);

  // マウント時の初期状態も、カテゴリナビ（CategoryNav）の強調表示に伝える。
  useEffect(() => {
    onOpenChange(title, open);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 「全て開く」「全て閉じる」ボタン（CategoryNav 付近）が押されたら、このカテゴリ
  // も合わせて開閉する（Issue #572）。
  useEffect(() => {
    if (bulkToggle === null) return;
    setOpen(bulkToggle.open);
    onOpenChange(title, bulkToggle.open);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bulkToggle]);

  return (
    <details
      id={categoryAnchorId(title)}
      open={open}
      onToggle={(e) => {
        const isOpen = (e.target as HTMLDetailsElement).open;
        setOpen(isOpen);
        writeStoredCategoryOpen(title, isOpen);
        onOpenChange(title, isOpen);
      }}
    >
      <summary
        style={{
          color: "var(--text-tertiary)",
          fontSize: 12,
          fontWeight: 600,
          margin: "0 0 6px",
          cursor: "pointer",
          // カテゴリを開いた状態でスクロールすると、どのカテゴリを見ているか
          // 分からなくなるという声を受け、見出しを画面上部に固定する（Issue #645）。
          // 複数カテゴリを開いても、閲覧中のカテゴリの見出しだけが見える位置に
          // 来るよう sticky にし、下に続く内容が透けないよう背景色を敷く。
          position: "sticky",
          top: 0,
          zIndex: 1,
          background: "var(--surface-background)",
          padding: "4px 0",
        }}
      >
        <span
          aria-hidden="true"
          style={{
            display: "inline-block",
            width: 8,
            height: 8,
            borderRadius: "50%",
            background: CATEGORY_ACCENT_COLORS[title] ?? "var(--text-tertiary)",
            marginRight: 6,
          }}
        />
        {title}
        {summaryValue && (
          <span style={{ fontWeight: 400, marginLeft: 8 }}>{summaryValue}</span>
        )}
        <button
          type="button"
          aria-pressed={pinned}
          aria-label={pinned ? `${title}の固定を解除` : `${title}を上に固定`}
          title={pinned ? "固定を解除" : "上に固定"}
          onClick={(e) => {
            // <summary> 内のクリックは <details> の開閉にも伝わるため、
            // ピン留めの切り替えだけで済むように止める。
            e.preventDefault();
            e.stopPropagation();
            onTogglePin(title);
          }}
          style={{
            background: "none",
            border: "none",
            cursor: "pointer",
            // 絵文字そのものの大きさだけだとタップ領域が狭く、スマホでは
            // わずかに外れた位置を押すと <summary> 側に当たってカテゴリの
            // 開閉が起きてしまう。パディングで実際のヒット領域を広げつつ、
            // 負のマージンで打ち消して周囲のレイアウト・見た目の位置は
            // これまでと変えない（Issue #680）。
            padding: 6,
            margin: "-6px -6px -6px 2px",
            fontSize: 13,
            color: pinned ? "var(--text-secondary)" : "var(--text-tertiary)",
            opacity: pinned ? 1 : 0.5,
          }}
        >
          📌
        </button>
      </summary>
      {/* 開いた直後に主要項目がいろいろ並んで密集して見えるという声を受け、
          項目間の余白を広げる（項目数・順序は変えない、Issue #746）。 */}
      <div style={{ display: "flex", flexDirection: "column", gap: 22, marginTop: 10 }}>
        {children}
      </div>
    </details>
  );
}

// 「もっと見る」内の1項目。group は見出し表示用で、連続する項目が同じ
// group なら1つの見出しの下にまとめる（Issue #732）。
type MoreItem = { group?: string; node: ReactNode };

// 連続する同じ group の項目をひとまとめにする。項目自体の並び順は変えない。
function groupMoreItems(items: MoreItem[]): { group?: string; nodes: ReactNode[] }[] {
  const groups: { group?: string; nodes: ReactNode[] }[] = [];
  for (const item of items) {
    const last = groups[groups.length - 1];
    if (last && last.group === item.group) {
      last.nodes.push(item.node);
    } else {
      groups.push({ group: item.group, nodes: [item.node] });
    }
  }
  return groups;
}

// カテゴリを開いても項目が多すぎてどれが大事か分かりにくいという声を受け、
// 主要項目（primary）だけを初期表示し、残りは「もっと見る」で展開する（Issue #274）。
// 展開状態はカテゴリの開閉状態と同様に localStorage に保存し、次回訪問時も
// 引き継ぐ（Issue #628）。保存が無い場合はカテゴリごとに閉じた状態がデフォルト。
//
// 「もっと見る」の中で項目が増えすぎてどれが大事か探しにくいという声を受け、
// 項目を group ごとに小見出しで区切って表示する（Issue #732）。
function ExpandableItems({
  storageKey,
  primary,
  more,
}: {
  storageKey: string;
  primary: ReactNode[];
  more: MoreItem[];
}) {
  const [expanded, setExpanded] = useState(
    () => readStoredFlag(MORE_EXPANDED_STORAGE_PREFIX, storageKey) ?? false,
  );

  return (
    <>
      {primary}
      {expanded && (
        <Suspense fallback={<p style={{ color: "var(--text-tertiary)", fontSize: 13 }}>読み込み中…</p>}>
          {groupMoreItems(more).map((g, gi) => (
            <div key={gi} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              {g.group && (
                <p
                  style={{
                    color: "var(--text-tertiary)",
                    fontSize: 11,
                    fontWeight: 600,
                    margin: 0,
                  }}
                >
                  {g.group}
                </p>
              )}
              {g.nodes}
            </div>
          ))}
        </Suspense>
      )}
      {more.length > 0 && (
        <button
          type="button"
          onClick={() =>
            setExpanded((prev) => {
              const next = !prev;
              writeStoredFlag(MORE_EXPANDED_STORAGE_PREFIX, storageKey, next);
              return next;
            })
          }
          style={{
            alignSelf: "flex-start",
            background: "none",
            border: "none",
            color: "var(--text-tertiary)",
            fontSize: 13,
            cursor: "pointer",
            padding: "2px 0",
          }}
        >
          {expanded ? "閉じる" : `もっと見る（${more.length}件）`}
        </button>
      )}
    </>
  );
}

// /weather の is_day を基準に、昼夜で背景・文字色を切り替える。
// OS のダークモード設定とは連動せず、あくまで観測地点の昼夜だけを見る。
//
// 各表示コンポーネントの補助テキストは固定の #666 / #999 を使っていたが、
// 夜間の暗い背景（#1a1a2e）に対してコントラストが低く読みにくいという
// 指摘があった（Issue #256）。CSS カスタムプロパティとして昼夜で値を
// 切り替え、各コンポーネントはそれを参照するだけで済むようにする。
const DAY_THEME = {
  background: "#ffffff",
  color: "#111111",
  textSecondary: "#666666",
  textTertiary: "#999999",
};
const NIGHT_THEME = {
  background: "#1a1a2e",
  color: "#e8e8e8",
  textSecondary: "#b8b8d0",
  textTertiary: "#9a9ac0",
};

function themeFor(isDay: boolean | undefined, forceDark: boolean) {
  return forceDark || isDay === false ? NIGHT_THEME : DAY_THEME;
}

// カテゴリが増えて見たいところまで毎回スクロールするのが大変という声を受け、
// カテゴリへ直接ジャンプできるボタンを追加する（Issue #387）。折りたたまれている
// カテゴリは、ネイティブの <details><summary> をクリックしたのと同じ経路（＝
// CategoryGroup の onToggle）で開いてから、開いた状態でスクロールする。
function jumpToCategory(title: string) {
  const details = document.getElementById(categoryAnchorId(title)) as HTMLDetailsElement | null;
  if (!details) return;
  if (!details.open) {
    details.querySelector("summary")?.click();
  }
  details.scrollIntoView({ behavior: "smooth", block: "start" });
}

// 今どのカテゴリが開いているか色で分かると嬉しいという声を受け、開いている
// カテゴリのボタンを強調する（Issue #503）。開閉状態は CategoryGroup から
// onOpenChange で伝わってくる。
function CategoryNav({
  categories,
  openCategories,
  onBulkToggle,
}: {
  categories: string[];
  openCategories: Set<string>;
  onBulkToggle: (open: boolean) => void;
}) {
  return (
    <nav style={{ display: "flex", flexWrap: "wrap", gap: 8, margin: "12px 0", alignItems: "center" }}>
      <button
        type="button"
        onClick={() => onBulkToggle(true)}
        style={{
          background: "none",
          border: "1px solid var(--text-tertiary)",
          borderRadius: 999,
          color: "var(--text-secondary)",
          fontSize: 12,
          padding: "4px 10px",
          cursor: "pointer",
        }}
      >
        全て開く
      </button>
      <button
        type="button"
        onClick={() => onBulkToggle(false)}
        style={{
          background: "none",
          border: "1px solid var(--text-tertiary)",
          borderRadius: 999,
          color: "var(--text-secondary)",
          fontSize: 12,
          padding: "4px 10px",
          cursor: "pointer",
        }}
      >
        全て閉じる
      </button>
      {categories.map((title) => {
        const isOpen = openCategories.has(title);
        return (
          <button
            key={title}
            type="button"
            onClick={() => jumpToCategory(title)}
            style={{
              background: isOpen ? "var(--text-secondary)" : "none",
              border: "1px solid var(--text-tertiary)",
              borderRadius: 999,
              color: isOpen ? "var(--surface-background)" : "var(--text-secondary)",
              fontSize: 12,
              padding: "4px 10px",
              cursor: "pointer",
            }}
          >
            {title}
          </button>
        );
      })}
    </nav>
  );
}

// 画面を下までスクロールしたあと先頭へ戻る手段が無いという声を受けて追加する
// （Issue #503）。
function BackToTopButton() {
  return (
    <button
      type="button"
      onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
      style={{
        position: "fixed",
        right: 16,
        bottom: 16,
        background: "var(--surface-background)",
        border: "1px solid var(--text-tertiary)",
        borderRadius: 999,
        color: "var(--text-secondary)",
        fontSize: 12,
        padding: "8px 14px",
        cursor: "pointer",
        boxShadow: "0 1px 4px rgba(0, 0, 0, 0.2)",
      }}
    >
      先頭へ戻る
    </button>
  );
}

// 先頭へ戻るボタンはあるが、逆に一番下まで飛べる手段が無いという声を受けて
// 追加する（Issue #658）。先頭へ戻るボタンと重ならないよう、その上に重ねて表示する。
function BackToBottomButton() {
  return (
    <button
      type="button"
      onClick={() =>
        window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" })
      }
      style={{
        position: "fixed",
        right: 16,
        bottom: 64,
        background: "var(--surface-background)",
        border: "1px solid var(--text-tertiary)",
        borderRadius: 999,
        color: "var(--text-secondary)",
        fontSize: 12,
        padding: "8px 14px",
        cursor: "pointer",
        boxShadow: "0 1px 4px rgba(0, 0, 0, 0.2)",
      }}
    >
      末尾へ進む
    </button>
  );
}

// 昼夜自動判定とは別に、目が疲れている時など任意のタイミングで暗めの配色に
// 切り替えたいという要望を受け、手動トグルを追加する（Issue #294）。
// 状態は CategoryGroup の開閉状態と同様、localStorage に保存して次回訪問時も引き継ぐ。
const DARK_MODE_OVERRIDE_STORAGE_KEY = "loop-engineering-lab:dark-mode-override";

function readStoredDarkModeOverride(): boolean {
  try {
    return localStorage.getItem(DARK_MODE_OVERRIDE_STORAGE_KEY) === "true";
  } catch {
    return false;
  }
}

function writeStoredDarkModeOverride(value: boolean) {
  try {
    localStorage.setItem(DARK_MODE_OVERRIDE_STORAGE_KEY, String(value));
  } catch {
    // 保存できなくても表示は続行する。
  }
}

// 「暗めの表示」が手動ONによるものか、昼夜自動判定（夜間）によるものかが
// 画面から分からないという声を受けて追加する（Issue #556）。チェックボックス
// の ON/OFF 自体の意味は変えず、今の暗め表示の理由だけを短く添える。
function darkModeStatusLabel(forceDark: boolean, isDay: boolean | undefined): string | null {
  if (forceDark) {
    return "(手動)";
  }
  if (isDay === false) {
    return "(自動・夜間)";
  }
  return null;
}

export default function App() {
  const [state, setState] = useState<State>({ status: "loading" });
  const [weatherState, setWeatherState] = useState<WeatherState>({ status: "loading" });
  const [manualRefreshing, setManualRefreshing] = useState(false);
  const [refreshNotice, setRefreshNotice] = useState<"success" | "error" | null>(null);
  const refreshNoticeTimeoutRef = useRef<number | null>(null);

  // 自動更新（10分ごと）が進行中かどうか。「自動更新中かどうか分かりづらい」
  // という声を受けて追加する（Issue #595）。/weather/series と /weather の
  // 2本を同時に取得しているため、いずれかが進行中なら「自動更新中」とする。
  // 初回読み込み（マウント直後の1回目）は自動更新ではなく、既存の読み込み中
  // 表示で分かるため対象にしない。
  const [seriesAutoRefreshing, setSeriesAutoRefreshing] = useState(false);
  const [weatherAutoRefreshing, setWeatherAutoRefreshing] = useState(false);
  // 次の自動更新までの残り時間を計算する基準時刻。setInterval は手動更新に
  // 関わらずマウント時のスケジュールのまま走り続けるため、マウント時刻を
  // 基準にすれば実際のスケジュールと一致する。
  const mountedAtRef = useRef(Date.now());

  // アンマウント後に setState を呼ばないよう、表示中のタイマーは片付ける。
  useEffect(() => {
    return () => {
      if (refreshNoticeTimeoutRef.current !== null) {
        clearTimeout(refreshNoticeTimeoutRef.current);
      }
    };
  }, []);

  // 画面を開きっぱなしにしていると数字が更新されないという声を受け、初回だけで
  // なく一定間隔で再取得する（Issue #361）。再取得が一時的に失敗しても、
  // 既に表示できているデータがあればそのまま表示を維持し、エラー画面には
  // 切り替えない（初回読み込みが失敗したときだけ、従来通りエラー表示にする）。
  useEffect(() => {
    let alive = true;
    const load = (isAutoRefresh: boolean) => {
      if (isAutoRefresh) setSeriesAutoRefreshing(true);
      fetchSeries()
        .then((data) => alive && setState({ status: "ready", data }))
        .catch(
          (e) =>
            alive &&
            setState((prev) =>
              prev.status === "ready"
                ? prev
                : { status: "error", message: String(e.message ?? e) },
            ),
        )
        .finally(() => {
          if (alive && isAutoRefresh) setSeriesAutoRefreshing(false);
        });
    };
    load(false);
    const id = setInterval(() => load(true), REFRESH_INTERVAL_MS);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, []);

  useEffect(() => {
    let alive = true;
    const load = (isAutoRefresh: boolean) => {
      if (isAutoRefresh) setWeatherAutoRefreshing(true);
      fetchWeather()
        .then((data) => alive && setWeatherState({ status: "ready", data }))
        .catch(
          () =>
            alive &&
            setWeatherState((prev) => (prev.status === "ready" ? prev : { status: "error" })),
        )
        .finally(() => {
          if (alive && isAutoRefresh) setWeatherAutoRefreshing(false);
        });
    };
    load(false);
    const id = setInterval(() => load(true), REFRESH_INTERVAL_MS);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, []);

  // 自動更新（10分ごと）とは別に、今すぐ最新にしたいという声を受け、手動更新
  // ボタンからその場で再取得できるようにする（Issue #459）。上の2つの
  // useEffect と同じ取得・反映ロジックを、ボタン押下時にも一回分だけ実行する。
  // 失敗時に「既に ready なら表示を維持する」判定も、自動更新と揃える
  // （レビュー指摘: 揃えないと手動更新だけ一時的な通信の揺らぎで正常画面が消える）。
  //
  // 更新できたのか分かりにくいという声を受け、完了後に一言（更新しました／
  // 更新に失敗しました）を表示する（Issue #483）。両方の取得が成功したかを
  // 判定するため、成否を boolean で返すようにした。
  const handleManualRefresh = () => {
    setManualRefreshing(true);
    setRefreshNotice(null);
    Promise.allSettled([
      fetchSeries().then(
        (data) => {
          setState({ status: "ready", data });
          return true;
        },
        (e) => {
          setState((prev) =>
            prev.status === "ready"
              ? prev
              : { status: "error", message: String(e.message ?? e) },
          );
          return false;
        },
      ),
      fetchWeather().then(
        (data) => {
          setWeatherState({ status: "ready", data });
          return true;
        },
        () => {
          setWeatherState((prev) => (prev.status === "ready" ? prev : { status: "error" }));
          return false;
        },
      ),
    ])
      .then((results) => {
        const ok = results.every((r) => r.status === "fulfilled" && r.value === true);
        setRefreshNotice(ok ? "success" : "error");
        if (refreshNoticeTimeoutRef.current !== null) {
          clearTimeout(refreshNoticeTimeoutRef.current);
        }
        refreshNoticeTimeoutRef.current = window.setTimeout(() => setRefreshNotice(null), 3000);
      })
      .finally(() => setManualRefreshing(false));
  };

  // ブラウザタブのアイコン(favicon)を、現在の天気アイコンに変える。
  // 取得前・失敗時は既定のfaviconのまま変更しない。
  useEffect(() => {
    if (weatherState.status !== "ready") {
      return;
    }
    const href = faviconHrefForWeather(weatherState.data);
    if (!href) {
      return;
    }
    let link = document.querySelector<HTMLLinkElement>('link[rel="icon"]');
    if (!link) {
      link = document.createElement("link");
      link.rel = "icon";
      document.head.appendChild(link);
    }
    link.href = href;
  }, [weatherState]);

  // 複数タブで開いているとどれが天気のタブか見分けにくいという声を受け、
  // ブラウザタブの名前に今の気温を入れる（Issue #632）。faviconの更新（上の
  // useEffect）と同じ方針で、取得前・失敗時は既定のタイトルのまま変更しない。
  useEffect(() => {
    if (weatherState.status !== "ready") {
      return;
    }
    document.title = pageTitleForWeather(weatherState.data);
  }, [weatherState]);

  const [forceDark, setForceDark] = useState(() => readStoredDarkModeOverride());

  // CategoryNav で今開いているカテゴリを強調するための状態（Issue #503）。
  const [openCategories, setOpenCategories] = useState<Set<string>>(new Set());
  // 「全て開く」「全て閉じる」ボタンの信号（Issue #572）。token は押すたびに
  // 増やし、同じ open 値を連続で送っても各 CategoryGroup の useEffect が
  // 反応するようにする。
  const [bulkToggle, setBulkToggle] = useState<{ open: boolean; token: number } | null>(null);
  const handleBulkToggle = (open: boolean) => {
    setBulkToggle((prev) => ({ open, token: (prev?.token ?? 0) + 1 }));
  };
  const handleCategoryOpenChange = (title: string, open: boolean) => {
    setOpenCategories((prev) => {
      const next = new Set(prev);
      if (open) {
        next.add(title);
      } else {
        next.delete(title);
      }
      return next;
    });
  };

  // よく見るカテゴリを上に固定したいという声を受けたピン留め（Issue #675）。
  // ピン留めした中では CATEGORY_ORDER の相対順を保ち、残りも CATEGORY_ORDER の順のまま。
  const [pinnedCategories, setPinnedCategories] = useState<Set<string>>(() =>
    readStoredPinnedCategories(),
  );
  const handleTogglePin = (title: string) => {
    setPinnedCategories((prev) => {
      const next = new Set(prev);
      if (next.has(title)) {
        next.delete(title);
      } else {
        next.add(title);
      }
      writeStoredPinnedCategories(next);
      return next;
    });
  };
  const orderedCategories = [
    ...CATEGORY_ORDER.filter((category) => pinnedCategories.has(category)),
    ...CATEGORY_ORDER.filter((category) => !pinnedCategories.has(category)),
  ];

  const effectiveIsDay = forceDark
    ? false
    : weatherState.status === "ready"
      ? weatherState.data.is_day
      : undefined;
  const theme = themeFor(effectiveIsDay, forceDark);

  return (
    <main
      style={
        {
          maxWidth: 880,
          minHeight: "100vh",
          margin: "0 auto",
          padding: "24px 16px",
          fontFamily: "system-ui, sans-serif",
          background: theme.background,
          color: theme.color,
          "--text-secondary": theme.textSecondary,
          "--text-tertiary": theme.textTertiary,
          // 固定表示（sticky）にした要素が、手動ダークモード（forceDark）を含む
          // 実効テーマの背景色を参照できるようにする（Issue #337 のレビュー指摘）。
          "--surface-background": theme.background,
        } as CSSProperties
      }
    >
      <div
        style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", flexWrap: "wrap" }}
      >
        <div style={{ display: "flex", alignItems: "baseline", flexWrap: "wrap" }}>
          {/* 気温カテゴリ内（Condition.tsx）のアイコンはスマホだと目立たないという
              声を受け、ページ最上部にも大きく表示する（Issue #577）。現在の天気
              （Condition.tsx と同じ formatConditionIcon）を使う。 */}
          {weatherState.status === "ready" && formatConditionIcon(weatherState.data) && (
            // アイコン・気温・観測時刻が詰まって窮屈に見えるという声を受け、
            // 間隔を広げる（Issue #690）。見た目の大きさ自体は変えない。
            <span aria-hidden="true" style={{ fontSize: 36, marginRight: 12, lineHeight: 1 }}>
              {formatConditionIcon(weatherState.data)}
            </span>
          )}
          {/* 開いた直後、一番見たい今の気温がカテゴリの中に埋もれて見えるという
              声を受け、アイコンと同様にページ最上部にも表示する（Issue #609）。
              値は CurrentTemperature.tsx（カテゴリ内の大きい表示）と同じ
              formatTemperature を使い、表示ロジックは重複させない。 */}
          {weatherState.status === "ready" && (
            <span style={{ fontSize: 28, fontWeight: 700, marginRight: 12, lineHeight: 1 }}>
              {formatTemperature(weatherState.data)}
            </span>
          )}
          {/* アイコン・気温が何時の値か分からないという声を受け、ここにも観測時刻を
              併記する（Issue #657）。値は ObservedAt.tsx と同じ formatObservedAt を
              使い、表示ロジックは重複させない。 */}
          {weatherState.status === "ready" && (
            <span style={{ fontSize: 13, color: "var(--text-tertiary)", marginRight: 8 }}>
              {formatObservedAt(weatherState.data.observed_at)}
            </span>
          )}
          <h1 style={{ fontSize: 20, marginBottom: 4, whiteSpace: "nowrap" }}>東京の天気（48時間）</h1>
          <span style={{ marginLeft: 10 }}>
            <DateWeekday />
          </span>
          {weatherState.status === "ready" && state.status === "ready" && (
            <>
              <LocationName data={weatherState.data} />
              <Coordinates data={state.data} />
              <LocationMap data={state.data} />
            </>
          )}
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <AutoRefreshStatus
            mountedAt={mountedAtRef.current}
            intervalMs={REFRESH_INTERVAL_MS}
            refreshing={seriesAutoRefreshing || weatherAutoRefreshing}
          />
          <button
            type="button"
            onClick={handleManualRefresh}
            disabled={manualRefreshing}
            style={{
              fontSize: 13,
              color: "var(--text-secondary)",
              background: "none",
              border: "1px solid var(--text-tertiary)",
              borderRadius: 999,
              padding: "4px 10px",
              cursor: manualRefreshing ? "default" : "pointer",
              whiteSpace: "nowrap",
            }}
          >
            {manualRefreshing ? "更新中…" : "今すぐ更新"}
          </button>
          {refreshNotice === "success" && (
            <span style={{ fontSize: 12, color: "var(--text-tertiary)", whiteSpace: "nowrap" }}>
              {/* 何時のデータに更新されたのか押した直後に分かりにくいという声を受け、
                  観測時刻を併記する（Issue #589）。 */}
              更新しました
              {weatherState.status === "ready" &&
                `（${formatObservedAt(weatherState.data.observed_at)}）`}
            </span>
          )}
          {refreshNotice === "error" && (
            <span style={{ fontSize: 12, color: "#c00", whiteSpace: "nowrap" }}>
              更新に失敗しました
            </span>
          )}
          <label
            style={{
              fontSize: 13,
              color: "var(--text-secondary)",
              cursor: "pointer",
              display: "inline-flex",
              alignItems: "center",
              whiteSpace: "nowrap",
              // スマホだと指では小さくて押しにくいという声（Issue #611）を受け、
              // 気温グラフの副系列チェックボックス（Issue #284 / #413）と同程度に
              // タップ領域を広げる。
              padding: "8px 4px",
            }}
          >
            <input
              type="checkbox"
              checked={forceDark}
              onChange={(e) => {
                const next = e.target.checked;
                setForceDark(next);
                writeStoredDarkModeOverride(next);
              }}
              style={{ marginRight: 6, width: 24, height: 24 }}
            />
            暗めの表示
          </label>
          {darkModeStatusLabel(forceDark, effectiveIsDay) && (
            <span style={{ fontSize: 12, color: "var(--text-tertiary)", whiteSpace: "nowrap" }}>
              {darkModeStatusLabel(forceDark, effectiveIsDay)}
            </span>
          )}
        </div>
      </div>
      <p style={{ color: "var(--text-secondary)", marginTop: 0, fontSize: 14 }}>
        loop-engineering-lab / <code>/weather/series</code>
        {state.status === "ready" && (
          <span style={{ fontSize: 13, color: "var(--text-tertiary)", marginLeft: 8 }}>
            {state.data.location_name}（{state.data.city_name_romaji}, {state.data.prefecture_name_romaji}）
          </span>
        )}
      </p>

      {weatherState.status === "ready" && (
        <CategoryNav
          categories={CATEGORY_ORDER}
          openCategories={openCategories}
          onBulkToggle={handleBulkToggle}
        />
      )}

      {state.status === "ready" && <SeriesFetchedAt data={state.data} />}
      {state.status === "ready" && <DailySummary data={state.data} />}
      {state.status === "ready" && <DailyCondition data={state.data} />}
      {state.status === "ready" && <ThunderstormOutlook data={state.data} />}
      {state.status === "ready" && <WindPeakOutlook data={state.data} />}
      {state.status === "ready" && <TemperaturePeakOutlook data={state.data} />}
      {state.status === "ready" && <TemperatureTrend data={state.data} />}
      {state.status === "ready" && <HumidityTrend data={state.data} />}
      {state.status === "ready" && <PressureTrend data={state.data} />}
      {state.status === "ready" && <ApparentTemperaturePeakOutlook data={state.data} />}
      {state.status === "ready" && <SolarRadiationPeakOutlook data={state.data} />}

      {weatherState.status === "ready" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 20, marginBottom: 16 }}>
          {orderedCategories.map((category, categoryIndex) => {
            const items = DISPLAY_ITEMS.filter((item) => item.category === category);
            if (items.length === 0) return null;
            const primary = items
              .filter((item) => (item.tier ?? "primary") === "primary")
              .map(({ component: Item }, i) => <Item key={`primary-${i}`} data={weatherState.data} />);
            const more = items
              .filter((item) => item.tier === "more")
              .map(({ component: Item, group }, i) => ({
                group,
                node: <Item key={`more-${i}`} data={weatherState.data} />,
              }));
            return (
              <CategoryGroup
                key={category}
                title={category}
                defaultOpen={categoryIndex === 0}
                onOpenChange={handleCategoryOpenChange}
                bulkToggle={bulkToggle}
                summaryValue={categorySummaryValue(category, weatherState.data)}
                pinned={pinnedCategories.has(category)}
                onTogglePin={handleTogglePin}
              >
                <ExpandableItems storageKey={category} primary={primary} more={more} />
              </CategoryGroup>
            );
          })}
        </div>
      )}

      {state.status === "loading" && <p>読み込み中…</p>}
      {state.status === "error" && (
        <p style={{ color: "#c00" }}>読み込みに失敗しました: {state.message}</p>
      )}
      {state.status === "ready" && (
        <>
          <Suspense fallback={<p>グラフを読み込み中…</p>}>
            <TemperatureChart data={state.data} isDay={effectiveIsDay} />
          </Suspense>
          <HourlyConditions data={state.data} />
        </>
      )}
      {/* どの気象データを使っているか出典が分からないという声を受け、画面の
          一番下に小さく出典を表示する（Issue #688）。 */}
      <p style={{ color: "var(--text-tertiary)", fontSize: 12, marginTop: 24 }}>
        気象データ:{" "}
        <a href="https://open-meteo.com/" style={{ color: "inherit" }}>
          Open-Meteo
        </a>
      </p>
      <BackToTopButton />
      <BackToBottomButton />
    </main>
  );
}
