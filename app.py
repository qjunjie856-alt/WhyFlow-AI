from engine import parse, investigate, demo
import streamlit as st
import pandas as pd
import datetime
from report import pdf
import altair as alt

st.set_page_config(
    page_title="WhyFlow | Delivery intelligence", page_icon="🧭", layout="wide"
)
s = st.session_state
with st.sidebar:
    st.markdown("## ◈  WhyFlow AI")
    st.caption("DELIVERY INTELLIGENCE   /   02")
    page = st.radio(
        "Workspace",
        ["Overview", "Investigate", "Orders", "History"],
        label_visibility="collapsed",
    )
    st.divider()
    if "data" not in s:
        s.update(data=demo(), history=[], context={}, active=None, question="")
    sample = s.data.to_csv(index=False).encode()
    st.caption("Portfolio demo · 2,400 simulated orders")
    st.download_button("Download sample CSV", sample, "orders.csv", width="stretch")
    dark = st.toggle("深色模式")
    mode = "Offline"
    st.caption("本地会话 · 刷新将清除调查历史")
bg, fg, panel, stroke = (
    ("#101d2b", "#e2f4f1", "#182e42", "#34465a")
    if dark
    else ("#f3f7f9", "#112e40", "#ffffff", "#dae6e9")
)
st.markdown(
    f"""<style>
.block-container{{padding-top:3.6rem;max-width:1340px}}
.stApp,header[data-testid=stHeader]{{background:{bg};color:{fg}}}
[data-testid=stSidebar],[data-testid=stMetric],[data-testid=stVerticalBlockBorderWrapper]{{background:{panel};color:{fg}}}
[data-testid=stMetric]{{border:1px solid {stroke};padding:16px;border-radius:16px}}
h1,h2,h3,h4,[data-testid=stWidgetLabel] p,[data-testid=stCaptionContainer] p,.stRadio p, [data-testid=stMetricValue]{{color:{fg}!important}}
.stButton button p, .stDownloadButton button p{{color:inherit}}
.hero{{background:linear-gradient(112deg,#102b41,#075f63);border-radius:20px;color:white;padding:26px 32px;margin:4px 0 16px}}
.hero strong{{font-size:30px;letter-spacing:-.7px}}.hero small{{color:#87ead9;letter-spacing:2px}}
</style>""",
    unsafe_allow_html=True,
)
df = s.data
source = "Simulation"
cur = df[df.week == "current"]
prev = df[df.week == "previous"]
rate = cur.delayed.mean()
gap = rate - prev.delayed.mean()
titles = {
    "Overview": ("Delivery overview", "两周配送表现与风险监测"),
    "Investigate": ("Investigate delays", "输入中英文问题，查看每一步调查依据。"),
    "Orders": ("Order explorer", "筛选订单，导出当前结果。"),
    "History": ("Investigation history", "回看本次会话最近 20 次调查。"),
}
title, sub = titles[page]
st.markdown(
    f'<div class="hero"><small>{source.upper()} &nbsp; / &nbsp; {len(df):,} ORDERS</small><br><strong>{title}</strong><br>{sub}</div>',
    unsafe_allow_html=True,
)


def chart(k):
    g = df.groupby(["week", k], as_index=False).delayed.mean()
    plot = (
        alt.Chart(g)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            y=alt.Y(k + ":N", title=None),
            x=alt.X("delayed:Q", title=None, axis=alt.Axis(format=".0%")),
            yOffset="week:N",
            color=alt.Color(
                "week:N",
                scale=alt.Scale(
                    domain=["current", "previous"], range=["#0fa793", "#8ba7c2"]
                ),
                title=None,
            ),
            tooltip=[k, "week", alt.Tooltip("delayed:Q", format=".1%")],
        )
        .properties(height=max(180, 44 * g[k].nunique()))
        .configure_axis(labelColor=fg)
        .configure_legend(labelColor=fg)
        .configure_view(stroke=None)
    )
    st.altair_chart(plot, width="stretch", theme=None)


def show(item):
    r = item["result"]
    st.caption(item["date"] + "  /  " + r["scope"])
    st.text(item["q"])
    for line in r["lines"]:
        st.text(line)
    with st.expander("调查过程 · Analysis steps"):
        for i, v in enumerate(r["trace"], 1):
            st.text(f"{i:02}   {v}")
    if r["actions"]:
        st.subheader("建议优先核查")
        for a in r["actions"]:
            st.text("→ " + a)
    st.caption("组间差异仅提供调查线索，不能确定因果关系。pp 为百分点。")
    for label, table in r["tables"].items():
        with st.expander(label + "  ·  " + str(len(table))):
            view = table.copy()
            for col in ["延误率", "对照周", "weight", "comparison_rate"]:
                if col in view:
                    view[col] = view[col].apply(
                        lambda x: f"{x:.1%}" if pd.notna(x) else "—"
                    )
            st.dataframe(view, hide_index=True, width="stretch")
    a, b = st.columns(2)
    a.download_button(
        "导出 PDF 报告",
        pdf(item),
        "WhyFlow-report.pdf",
        "application/pdf",
        width="stretch",
    )
    body = [item["q"], r["scope"], *r["lines"], *r["actions"], *r["trace"]] + [
        k + "\n" + v.to_csv(index=False) for k, v in r["tables"].items()
    ]
    b.download_button(
        "下载完整 TXT 证据",
        "\n".join(body).encode("utf-8-sig"),
        "WhyFlow-evidence.txt",
        width="stretch",
    )


if page == "Overview":
    a, b, c, d = st.columns(4)
    a.metric("本周订单", f"{len(cur):,}")
    b.metric("本周延误", int(cur.delayed.sum()))
    c.metric("本周延误率", f"{rate:.1%}", f"{100*gap:+.1f} pp", delta_color="inverse")
    d.metric("平均处理时间", f"{cur.processing_hours.mean():.2f} h")
    if min(len(prev), len(cur)) < 30:
        st.warning("样本较少，请谨慎解读。")
    elif gap >= 0.05:
        st.warning(
            "高风险 · 本周延误率上升至少 5 个百分点，建议进入 Investigate 核查。"
        )
    elif gap > 0:
        st.info("关注 · 延误率略有上升。")
    else:
        st.success("本周延误率未上升。")
    a, b = st.columns(2)
    for col, k, title in [(a, "warehouse", "按仓库比较"), (b, "weather", "按天气比较")]:
        with col:
            st.subheader(title)
            chart(k)
    st.caption("风险提示采用演示阈值。蓝灰为上周，绿色为本周。")
    st.subheader("处理时长与配送时长 · 小时")
    st.dataframe(
        df.groupby(["week", "delayed"])[["processing_hours", "delivery_hours"]]
        .mean()
        .round(2),
        width="stretch",
    )
elif page == "Orders":
    a, b, c = st.columns(3)
    view = df
    for col, k in [(a, "week"), (b, "warehouse"), (c, "weather")]:
        choice = col.multiselect(k, sorted(df[k].unique()))
        if choice:
            view = view[view[k].isin(choice)]
    term = st.text_input("搜索订单号")
    if term:
        view = view[view.order_id.str.contains(term, regex=False, case=False)]
    if st.checkbox("仅显示延误订单"):
        view = view[view.delayed == 1]
    st.caption(f"{len(view):,} orders")
    st.dataframe(view, hide_index=True, width="stretch")
    st.download_button(
        "导出筛选结果", view.to_csv(index=False).encode("utf-8-sig"), "filtered.csv"
    )
elif page == "History":
    if not s.history:
        st.info("还没有调查记录。请先进入 Investigate。")
    else:
        if st.button("清空历史与上下文"):
            s.update(history=[], context={}, active=None)
            st.rerun()
        choices = [
            str(i + 1) + " · " + v["date"] + " · " + v["q"][:48]
            for i, v in enumerate(s.history)
        ]
        ix = choices.index(st.selectbox("查看调查", choices))
        show(s.history[ix])
else:
    if st.button("新调查 · 重置筛选"):
        s.update(context={}, active=None, question="")
        st.rerun()
    scope_box = st.empty()
    examples = [
        "为什么本周配送延误率上升？",
        "只看 North 仓库",
        "排除天气因素后呢？",
        "上周哪些订单延误了？",
        "查看订单" + str(df.order_id.iloc[0]),
        "Compare processing times",
    ]
    ex = st.selectbox(
        "试试这些问题",
        [None] + examples,
        format_func=lambda x: x or "选择示例",
        index=0,
        key="example",
        on_change=lambda: s.update(question=s.example or ""),
    )
    q = st.text_input("输入问题或追问 · Ask a question", key="question", max_chars=180)
    if st.button("Start Investigation", type="primary"):
        s.active = None
        with st.status("正在识别问题…", expanded=True) as status:
            try:
                ctx, topics = parse(df, q, s.context)
                st.text(" → ".join(topics))
                r = investigate(df, q, ctx, topics, progress=st.text)
                item = dict(
                    q=q,
                    result=r,
                    source=source,
                    date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    mode=mode,
                )
                s.active = item
                s.history = ([item] + s.history)[:20]
                s.context = {} if "id" in ctx else ctx
                status.update(label="调查完成", state="complete", expanded=False)
            except ValueError as e:
                status.update(label=str(e), state="error")
            except Exception:
                status.update(label="未能完成查询，请检查输入", state="error")

    if s.context:
        scope_box.caption(
            "当前筛选  /  " + "  ·  ".join(f"{k} = {v}" for k, v in s.context.items())
        )
    else:
        scope_box.empty()
    if s.active:
        show(s.active)
