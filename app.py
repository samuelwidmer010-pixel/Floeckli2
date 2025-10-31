import re
from pathlib import Path
import pandas as pd
from dash import Dash, html, dcc, Input, Output, dash_table
import plotly.graph_objects as go


CSV_PATH = Path(r"C:\Users\Samuel Schule\OneDrive\Gymi\Religion Gymi\Freifach Advanced Data analysis\Files\bestSelling_games.csv")


def to_float_safe(x):
    if pd.isna(x):
        return pd.NA
    x = str(x).strip()
    x = re.sub(r"[^\d\.\-]", "", x)
    try:
        return float(x) if x != "" else pd.NA
    except Exception:
        return pd.NA


def load_and_prepare(path: Path):
    df = pd.read_csv(path, dtype=str)

    # numeric conversions
    df["reviews_like_rate"] = pd.to_numeric(df.get("reviews_like_rate"), errors="coerce")
    df["all_reviews_number"] = pd.to_numeric(df.get("all_reviews_number"), errors="coerce")
    df["rating"] = pd.to_numeric(df.get("rating"), errors="coerce")
    df["price"] = df.get("price").apply(to_float_safe) if "price" in df.columns else pd.Series(dtype=float)
    df["estimated_downloads"] = pd.to_numeric(df.get("estimated_downloads"), errors="coerce")

    # pretty formatted columns used in the UI
    df["estimated_downloads_fmt"] = df["estimated_downloads"].apply(lambda x: f"{int(x):,}" if pd.notna(x) else "")
    df["price_fmt"] = df["price"].apply(lambda x: f"${x:.2f}" if pd.notna(x) else "Free")
    df["rating_fmt"] = df["rating"].apply(lambda x: f"{x:.2f}" if pd.notna(x) else "")

    return df


def make_bar_figure(df: pd.DataFrame, title="Top games by estimated downloads"):
    # keep order: largest on top
    x = df["estimated_downloads"].fillna(0).astype(float)
    y = df["game_name"]

    ann = [f"{int(v)}% • {p}" if pd.notna(v) and v!="" else p for v, p in zip(df.get("reviews_like_rate", pd.Series()), df.get("price_fmt", pd.Series()))]

    fig = go.Figure()
    fig.add_trace(go.Bar(x=x, y=y, orientation="h", marker=dict(color=x, colorscale="Viridis"), text=ann, hovertemplate="<b>%{y}</b><br>Downloads: %{x:,}<br>%{text}<extra></extra>"))
    fig.update_layout(height=700, template="plotly_white", title=title, margin=dict(l=220, r=40, t=50, b=40))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(tickformat=",")
    return fig


# --- load data once at startup ---
if not CSV_PATH.exists():
    raise FileNotFoundError(f"CSV not found at {CSV_PATH}. Please ensure the file exists.")

df_full = load_and_prepare(CSV_PATH)

# default top N to show
DEFAULT_TOP_N = 200

app = Dash(__name__)

app.layout = html.Div([
    html.H2("Games — Interactive Dashboard (Dash)"),
    html.Div([
        html.Label("Search (game name):"),
        dcc.Input(id="search-input", type="text", placeholder="Type to filter by game name", style={"width": "60%"}),
        html.Label(" Top N:" , style={"margin-left":"12px"}),
        dcc.Input(id="top-n", type="number", value=DEFAULT_TOP_N, min=10, max=5000, step=10, style={"width":"100px", "margin-left":"6px"})
    ], style={"margin-bottom":"12px"}),

    dcc.Graph(id="bar-graph"),

    html.H3("Table"),
    dash_table.DataTable(
        id="games-table",
        # column ids must match the keys returned by the callback (see `table_df.columns = [...]`)
        columns=[{"name": i, "id": i} for i in df_full.columns],
        page_size=20,
        style_table={"overflowX": "auto", "maxWidth": "1100px"},
        style_cell={"textAlign": "left", "padding": "6px"},
        style_header={"backgroundColor": "#f2f2f2", "fontWeight": "bold"}
    ),
    html.Div(id="status", style={"margin-top": "8px", "color": "#666"})
], style={"font-family": "Arial, Helvetica, sans-serif", "padding": "12px"})


@app.callback(
    Output("bar-graph", "figure"),
    Output("games-table", "data"),
    Output("status", "children"),
    Input("search-input", "value"),
    Input("top-n", "value")
)
def update_search(search, top_n):
    df = df_full.copy()
    if top_n is None:
        top_n = DEFAULT_TOP_N
    try:
        top_n = int(top_n)
    except Exception:
        top_n = DEFAULT_TOP_N

    # optional filtering
    if search and str(search).strip():
        q = str(search).strip().lower()
        mask = df["game_name"].str.lower().str.contains(q, na=False)
        df = df[mask]

    df = df.sort_values(by="estimated_downloads", ascending=False).head(top_n)

    # make outputs
    fig = make_bar_figure(df, title=f"Top {len(df)} games by estimated downloads")

    #table_df = df[["game_name", "rating_fmt", "price_fmt", "estimated_downloads_fmt", "reviews_like_rate"]].copy()
    #table_df.columns = ["Game", "Rating", "Price", "Downloads", "Like%"]

    status = f"Showing {len(df)} rows (filtered from {len(df_full)})."

    return fig, df.to_dict(orient="records"), status


if __name__ == "__main__":
    # On Windows pwsh, run: python .\"Freifach Advanced Data analysis\"\app.py
    app.run(debug=True)
