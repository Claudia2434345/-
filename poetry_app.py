
import csv
import html
import hashlib
import re
from pathlib import Path

import pandas as pd
import streamlit as st


# =========================================================
# 1. 基本设置
# =========================================================

st.set_page_config(
    page_title="诗意相逢｜李白与杜甫",
    page_icon="📜",
    layout="wide",
    initial_sidebar_state="collapsed",
)

FILE_PATH = Path("/Users/maoluxuan/Desktop/李白-杜甫.csv")
PAGE_SIZE = 20


# =========================================================
# 2. 页面样式
# =========================================================

st.markdown("""
<style>
    .stApp {
        background-color: #F6F2E9;
        color: #302E29;
    }

    .block-container {
        max-width: 1180px;
        padding-top: 2.2rem;
        padding-bottom: 4rem;
    }

    h1, h2, h3 {
        color: #302E29 !important;
        font-family: "Songti SC", "STSong", "Noto Serif CJK SC", serif;
    }

    p, label, span, div {
        font-family: "PingFang SC", "Microsoft YaHei", sans-serif;
    }

    .hero {
        text-align: center;
        padding: 28px 10px 24px 10px;
        border-bottom: 1px solid #D9CEBA;
        margin-bottom: 25px;
    }

    .hero-title {
        font-family: "Songti SC", "STSong", serif;
        font-size: 38px;
        letter-spacing: 9px;
        color: #34372F;
        font-weight: 600;
    }

    .hero-subtitle {
        color: #887B67;
        font-size: 14px;
        letter-spacing: 3px;
        margin-top: 12px;
    }

    .section-title {
        font-family: "Songti SC", "STSong", serif;
        font-size: 20px;
        color: #494638;
        margin-top: 12px;
        margin-bottom: 14px;
    }

    .poet-label {
        font-size: 13px;
        letter-spacing: 2px;
        margin-bottom: 10px;
        font-weight: 600;
    }

    .libai-label {
        color: #587B78;
    }

    .dufu-label {
        color: #A36F4D;
    }

    .poem-title {
        font-family: "Songti SC", "STSong", serif;
        font-size: 17px;
        color: #4B493F;
        margin-bottom: 13px;
        font-weight: 600;
    }

    .poem-verse {
        font-family: "Songti SC", "STSong", "Noto Serif CJK SC", serif;
        font-size: 21px;
        line-height: 1.9;
        color: #292923;
        word-break: break-word;
    }

    .score-line {
        text-align: center;
        color: #967B4E;
        font-size: 13px;
        letter-spacing: 1px;
        padding: 5px 0 12px 0;
    }

    .score-number {
        font-family: Georgia, serif;
        font-size: 24px;
        font-weight: 600;
        color: #987744;
    }

    .result-number {
        color: #887B67;
        font-size: 13px;
        margin-bottom: 14px;
    }

    div[data-testid="stMetric"] {
        background: #EEE8DC;
        border: 1px solid #E1D8C8;
        border-radius: 8px;
        padding: 13px 16px;
    }

    div[data-testid="stMetricLabel"] {
        color: #887B67;
    }

    div[data-testid="stMetricValue"] {
        color: #48483E;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-color: #DED5C6 !important;
        background-color: rgba(255, 253, 248, 0.65);
        border-radius: 9px;
    }

    div.stButton > button {
        background-color: #EEE8DC;
        color: #514B3E;
        border: 1px solid #D9CEBA;
        border-radius: 6px;
    }

    div.stButton > button:hover {
        border-color: #A58A5C;
        color: #6D5838;
    }

    div[data-baseweb="input"] input,
    div[data-baseweb="select"] {
        background-color: #FFFCF6;
    }

    hr {
        border-color: #E2D9CB;
    }

    .footer {
        text-align: center;
        color: #A69A87;
        font-size: 12px;
        padding-top: 35px;
        letter-spacing: 2px;
    }
</style>
""", unsafe_allow_html=True)


# =========================================================
# 3. 读取和整理数据
# =========================================================

@st.cache_data
def load_data(file_path, modified_time):

    if not Path(file_path).exists():
        raise FileNotFoundError(f"找不到数据文件：{file_path}")

    raw = None
    last_error = None

    # 尝试不同编码
    for encoding in ["utf-8-sig", "utf-8", "gb18030"]:

        try:
            with open(file_path, "r", encoding=encoding, newline="") as f:
                sample = f.read(10000)

            # 优先使用逗号分隔；如果明显不是逗号分隔，再尝试自动识别
            delimiter = ","

            if sample.count(",") == 0:
                try:
                    delimiter = csv.Sniffer().sniff(
                        sample[:5000],
                        delimiters="\t;"
                    ).delimiter
                except csv.Error:
                    delimiter = ","

            raw = pd.read_csv(
                file_path,
                header=None,
                sep=delimiter,
                dtype=str,
                encoding=encoding,
                keep_default_na=False,
                engine="python",
            )

            break

        except Exception as e:
            last_error = e

    if raw is None:
        raise ValueError(f"无法读取 CSV 文件：{last_error}")

    # 删除完全空白的行
    raw = raw.replace(r"^\s*$", "", regex=True)
    raw = raw.loc[~raw.eq("").all(axis=1)].reset_index(drop=True)

    # 检查是否误把表头当作数据
    if len(raw.columns) >= 7 and len(raw) > 0:
        possible_header = str(raw.iloc[0, 6]).lower()

        if any(word in possible_header for word in ["相似度", "similarity", "score"]):
            raw = raw.iloc[1:].reset_index(drop=True)

    n = len(raw.columns)

    if n >= 11:
        # 标准 11 列格式
        raw = raw.iloc[:, :11]
        raw.columns = [
            "libai_author",
            "libai_title",
            "libai_verse",
            "dufu_author",
            "dufu_title",
            "dufu_verse",
            "similarity_raw",
            "libai_poem_id",
            "libai_verse_id",
            "dufu_poem_id",
            "dufu_verse_id",
        ]

    elif n == 10:
        # 兼容缺少李白句 ID 的 10 列格式
        raw.columns = [
            "libai_author",
            "libai_title",
            "libai_verse",
            "dufu_author",
            "dufu_title",
            "dufu_verse",
            "similarity_raw",
            "libai_poem_id",
            "dufu_poem_id",
            "dufu_verse_id",
        ]

        raw.insert(8, "libai_verse_id", "")

    else:
        raise ValueError(
            f"数据列数不正确：当前识别到 {n} 列，"
            "需要 10 列或 11 列。请检查 CSV 文件的分隔符和格式。"
        )

    # 清理文本
    text_columns = [
        "libai_author", "libai_title", "libai_verse",
        "dufu_author", "dufu_title", "dufu_verse",
        "libai_poem_id", "libai_verse_id",
        "dufu_poem_id", "dufu_verse_id",
    ]

    for col in text_columns:
        raw[col] = raw[col].astype(str).str.strip()

    # 转换相似度
    raw["similarity_raw"] = (
        raw["similarity_raw"]
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.strip()
    )

    raw["similarity_raw"] = pd.to_numeric(
        raw["similarity_raw"],
        errors="coerce"
    )

    # 删除没有有效相似度的记录
    raw = raw.dropna(subset=["similarity_raw"]).copy()

    if raw.empty:
        raise ValueError("没有读取到有效的相似度数据，请检查 G 列。")

    # 根据原始分数的量纲统一转换为 0—1
    max_score = raw["similarity_raw"].max()

    if max_score <= 1:
        raw["similarity"] = raw["similarity_raw"]
    elif max_score <= 100:
        raw["similarity"] = raw["similarity_raw"] / 100
    else:
        raw["similarity"] = raw["similarity_raw"] / 10000

    raw["similarity"] = raw["similarity"].clip(0, 1)

    # 添加匹配编号
    raw = raw.reset_index(drop=True)
    raw["match_id"] = [
        f"M{i:05d}" for i in range(1, len(raw) + 1)
    ]

    return raw


# =========================================================
# 4. 载入数据
# =========================================================

try:
    if not FILE_PATH.exists():
        st.error(
            "没有找到 CSV 文件。请确认文件位于桌面，"
            "且文件名为：李白-杜甫.csv"
        )
        st.code(str(FILE_PATH))
        st.stop()

    data = load_data(
        str(FILE_PATH),
        FILE_PATH.stat().st_mtime
    )

except Exception as e:
    st.error("数据读取失败")
    st.exception(e)
    st.stop()


# =========================================================
# 5. 页面标题
# =========================================================

st.markdown("""
<div class="hero">
    <div class="hero-title">诗 意 相 逢</div>
    <div class="hero-subtitle">
        李白 · 杜甫 · 诗句关联交互展
    </div>
</div>
""", unsafe_allow_html=True)


# =========================================================
# 6. 数据统计
# =========================================================

total_matches = len(data)

libai_poems = data["libai_title"].replace("", pd.NA).nunique()
dufu_poems = data["dufu_title"].replace("", pd.NA).nunique()

average_score = data["similarity"].mean()

c1, c2, c3, c4 = st.columns(4)

c1.metric("诗句匹配总数", f"{total_matches:,}")
c2.metric("李白作品数", f"{libai_poems:,}")
c3.metric("杜甫作品数", f"{dufu_poems:,}")
c4.metric("平均相似度", f"{average_score:.2%}")

st.markdown("---")


# =========================================================
# 7. 搜索与筛选
# =========================================================

st.markdown(
    '<div class="section-title">诗句检索</div>',
    unsafe_allow_html=True
)

search_col, sort_col = st.columns([3, 1])

with search_col:
    keyword = st.text_input(
        "关键词搜索",
        placeholder="输入诗句……",
        key="search_keyword",
    )

sort_option = "从高到低"

min_similarity = st.slider(
    "最低相似度",
    min_value=70,
    max_value=100,
    value=70,
    step=1,
    format="%d%%",
)

# =========================================================
# 8. 执行搜索、筛选和排序
# =========================================================

filtered = data.copy()

# 关键词只搜索李白和杜甫的诗句，不搜索诗名及其他字段
if keyword.strip():

    libai_verse = filtered["libai_verse"].fillna("").astype(str)
    dufu_verse = filtered["dufu_verse"].fillna("").astype(str)

    filtered = filtered[
        libai_verse.str.contains(
            re.escape(keyword.strip()),
            case=False,
            regex=True,
            na=False,
        )
        |
        dufu_verse.str.contains(
            re.escape(keyword.strip()),
            case=False,
            regex=True,
            na=False,
        )
    ].copy()

# 最低相似度筛选
filtered = filtered[
    filtered["similarity"] >= min_similarity / 100
].copy()

# 相似度排序
ascending = sort_option == "从低到高"

filtered = filtered.sort_values(
    by="similarity",
    ascending=ascending,
    kind="stable",
).reset_index(drop=True)


# =========================================================
# 9. 搜索结果与分页
# =========================================================

result_count = len(filtered)

st.markdown(
    f'<div class="result-number">找到 '
    f'<b>{result_count:,}</b> 条匹配记录</div>',
    unsafe_allow_html=True,
)

if result_count == 0:

    st.info("没有找到符合条件的诗句。请尝试更换关键词或降低相似度门槛。")
    st.stop()

total_pages = (result_count + PAGE_SIZE - 1) // PAGE_SIZE

# 根据筛选条件生成独立分页 key，筛选变化时自动回到第一页
page_signature = hashlib.md5(
    f"{keyword}|{sort_option}|{min_similarity}".encode("utf-8")
).hexdigest()[:10]

page = st.selectbox(
    "选择页码",
    options=list(range(1, total_pages + 1)),
    format_func=lambda x: f"第 {x} 页 / 共 {total_pages} 页",
    key=f"page_{page_signature}",
)

start = (page - 1) * PAGE_SIZE
end = min(start + PAGE_SIZE, result_count)

page_data = filtered.iloc[start:end]


# =========================================================
# 10. 诗句双栏展示
# =========================================================

st.markdown(
    '<div class="section-title">诗句匹配</div>',
    unsafe_allow_html=True
)


def safe_text(value):
    """防止诗句中的特殊字符破坏 HTML。"""
    if pd.isna(value):
        return ""
    return html.escape(str(value))


def show_poem_card(poet, title, verse, style_class, poet_class):
    """展示单首诗的卡片。"""

    poet_name = safe_text(poet)
    poem_title = safe_text(title) or "作品名称未提供"
    poem_verse = safe_text(verse) or "诗句内容未提供"

    st.markdown(
        f"""
        <div class="poet-label {poet_class}">
            {poet_name}
        </div>
        <div class="poem-title">
            {poem_title}
        </div>
        <div class="poem-verse">
            {poem_verse}
        </div>
        """,
        unsafe_allow_html=True,
    )


for _, row in page_data.iterrows():

    with st.container(border=True):

        # 匹配编号
        st.caption(row["match_id"])

        # 左右诗句
        left, right = st.columns(2, gap="large")

        with left:
            show_poem_card(
                row["libai_author"] or "李白",
                row["libai_title"],
                row["libai_verse"],
                "libai",
                "libai-label",
            )

        with right:
            show_poem_card(
                row["dufu_author"] or "杜甫",
                row["dufu_title"],
                row["dufu_verse"],
                "dufu",
                "dufu-label",
            )

        # 相似度
        st.markdown(
            f"""
            <div class="score-line">
                相似度
                <span class="score-number">
                    {row["similarity"]:.2%}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ID 信息折叠显示
        with st.expander("查看诗句 ID"):

            id1, id2 = st.columns(2)

            with id1:
                st.markdown("**李白**")
                st.write(f"诗 ID：{row['libai_poem_id'] or '—'}")
                st.write(f"句 ID：{row['libai_verse_id'] or '—'}")

            with id2:
                st.markdown("**杜甫**")
                st.write(f"诗 ID：{row['dufu_poem_id'] or '—'}")
                st.write(f"句 ID：{row['dufu_verse_id'] or '—'}")


# =========================================================
# 11. 页脚
# =========================================================

st.markdown("---")

st.markdown(
    """
    <div class="footer">
        诗意相逢 · 李白与杜甫诗句关联研究
    </div>
    """,
    unsafe_allow_html=True,
)
