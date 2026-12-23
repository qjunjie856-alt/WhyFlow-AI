import random, re
import pandas as pd
from router import route

COLS = "order_id week warehouse processing_hours delivery_hours delayed weather".split()


def demo():
    rng = random.Random(41)
    rows = []
    for i in range(2400):
        now = i >= 1200
        w = rng.choice(["North", "South", "East", "West"])
        rain = rng.random() < (0.3 if now else 0.21)
        p = max(0.5, rng.gauss(3.5 + 3.4 * (now and w == "North"), 1.4))
        d = round(max(p, p + rng.gauss(16, 3) + 3 * rain), 1)
        rows.append(
            [
                1001 + i,
                "current" if now else "previous",
                w,
                round(p, 1),
                d,
                int(d > 24),
                "Rain" if rain else "Clear",
            ]
        )
    return pd.DataFrame(rows, columns=COLS).astype({"order_id": str})


def parse(df, q, last=None):
    s = q.lower().strip()
    if not s:
        raise ValueError("请输入问题")
    ctx = dict(last or {})
    if re.search("重新|重置|reset|全部数据", s):
        ctx = {}

    def matches(k):
        return [
            x
            for x in df[k].unique()
            if re.search(r"(?<![a-z0-9])" + re.escape(x.lower()) + r"(?![a-z0-9])", s)
        ]

    wh = matches("warehouse")
    if len(wh) > 1:
        raise ValueError("每次请选择一个仓库，或输入“所有仓库”")
    if wh:
        ctx["warehouse"] = wh[0]
    elif re.search("所有仓|全部仓|哪个仓|各仓|all warehouses|which warehouse", s):
        ctx.pop("warehouse", None)
    elif re.search(r"[a-z]+\s*仓库|warehouse\s+[a-z]+$", s) and not re.search(
        "warehouse (performance|comparison|delays|stats|analysis)", s
    ):
        raise ValueError("未识别仓库名称，请按数据表中的名称输入")
    if re.search("上周|last week|previous", s) and not re.search(
        "本周|这周|current|this week", s
    ):
        ctx["week"] = "previous"
    elif re.search("本周|这周|current|this week", s):
        ctx["week"] = "current"
    ctx.setdefault("week", "current")
    if re.search("排除天气|控制天气|adjust for weather|exclude weather", s):
        ctx["adjust"] = True
        ctx.pop("weather", None)
    elif re.search("全部天气|所有天气|all weather|恢复天气", s):
        ctx.pop("weather", None)
        ctx.pop("adjust", None)
    elif re.search("只看|仅看|only|仅限", s):
        wx = matches("weather") or [
            x
            for x in df.weather.unique()
            if (x.lower() == "rain" and "雨" in s)
            or (x.lower() == "clear" and "晴" in s)
        ]
        if len(wx) == 1:
            ctx["weather"] = wx[0]
            ctx.pop("adjust", None)
    m = re.search(
        r"(?:订单|单号|order\b)\s*(?:号|id|no\.)?\s*[#：:]?\s*([a-z0-9_-]*\d[a-z0-9_-]*)",
        s,
    )
    code = re.sub(
        r"^(?:查看|查询|查找|show |find )?(?:订单号?|单号|order(?: id)?)\s*[#：:]?\s*",
        "",
        s,
    ).strip()
    if code in set(df.order_id.str.lower()):
        return {"id": code}, ["orders"]
    if m:
        return {"id": m[1]}, ["orders"]
    if re.search(r"20\d\d年|\b20\d\d\b", s):
        raise ValueError("数据只有两个相对周期，无法按年份查询")
    if re.search(
        "明细|哪些订单|哪些单|列出|list|show .*orders|延误订单|延误单$|late orders", s
    ):
        return ctx, ["orders"]
    if re.search("为什么|原因|why|调查|排除天气|adjust for weather|exclude weather", s):
        return ctx, ["overview"]
    topics = route(q)
    if not topics and (
        wh or last and re.search("上周|本周|呢|only|last week|重置|reset|天气", s)
    ):
        topics = ["overview"]
    if not topics:
        raise ValueError("可询问配送延误、仓库、处理时间、天气或具体订单号")
    return ctx, topics


def stats(d, k):
    return (
        d.groupby(k)
        .delayed.agg(["size", "sum", "mean"])
        .rename(columns={"size": "订单", "sum": "延误", "mean": "延误率"})
        .sort_values(["延误率", "订单"], ascending=False)
    )


def investigate(df, q, ctx, topics, progress=None):
    zh = bool(re.search("[一-鿿]", q))

    def t(c, e):
        return c if zh else e

    traces = []
    lines = []
    actions = []
    tables = {}

    def step(msg):
        traces.append(msg)
        if progress:
            progress(msg)

    if "id" in ctx:
        step("Order lookup")
        a = df[df.order_id.str.lower() == ctx["id"]]
        if a.empty:
            raise ValueError("没有找到该订单号")
        scope = (
            str(a.iloc[0].order_id)
            + " / "
            + a.iloc[0].week
            + " / "
            + a.iloc[0].warehouse
        )
        lines = [
            t("订单状态", "Status")
            + " · "
            + (t("已延误", "Delayed") if a.delayed.iloc[0] else t("准时", "On time"))
            + f"  ·  {a.delivery_hours.iloc[0]:g} h"
        ]
        return dict(
            scope=scope,
            lines=lines,
            actions=[],
            tables={"Orders": a},
            trace=["Order lookup"],
            chart=None,
        )
    week = ctx["week"]
    d = df
    for k in ["warehouse", "weather"]:
        if k in ctx:
            d = d[d[k] == ctx[k]]
    a = d[d.week == week]
    b = d[d.week != week]
    if a.empty:
        raise ValueError("该范围没有订单，请重置筛选")
    scope = " / ".join(
        [
            week,
            ctx.get("warehouse", "All warehouses"),
            ctx.get("weather", "All weather"),
        ]
    )
    rate = a.delayed.mean()
    delta = rate - b.delayed.mean()
    text = f"{a.delayed.sum()} / {len(a)}  ·  {rate:.1%}"
    if len(b):
        text += (
            t("  对比另一周", "  vs other week")
            + f" {b.delayed.mean():.1%} ({100*delta:+.1f} pp)"
        )
    lines.append(t("延误", "Delayed") + "  " + text)
    step(t("筛选订单", "Filter orders") + f" · {len(a)}")
    overview = "overview" in topics
    chart = None
    for k, label in [
        ("warehouse", t("仓库", "Warehouse")),
        ("weather", t("天气", "Weather")),
    ]:
        if not overview and k not in topics:
            continue
        g = stats(a, k)
        g["对照周"] = stats(b, k)["延误率"]
        if chart is None and len(g) > 1:
            chart = g["延误率"].head(6)
        tables[label] = g.reset_index()
        step(label + f" · {len(g)}")
        top = g.iloc[0]
        lines.append(
            label
            + " · "
            + str(g.index[0])
            + f"   {int(top['延误'])}/{int(top['订单'])} ({top['延误率']:.1%})"
        )
        if len(g) > 1 and top["订单"] >= 10 and top["延误率"] - rate >= 0.05:
            actions.append(
                str(g.index[0])
                + " · "
                + (
                    t(
                        "对照排班记录和出库队列，复核高峰时段积压。",
                        "Review staffing and dispatch queues at peak hours.",
                    )
                    if k == "warehouse"
                    else t(
                        "核对同线路的行车时长和天气预警，再调整预计送达时间。",
                        "Compare travel times on matched routes before changing ETAs.",
                    )
                )
            )
    if overview or "processing" in topics:
        p = a.groupby("delayed").processing_hours.agg(["size", "mean", "median"])
        tables["Processing (h)"] = p.reset_index()
        step(t("核对处理时长", "Check processing times"))
        if len(p) == 2:
            gap = p.loc[1, "mean"] - p.loc[0, "mean"]
            lines.append(
                t("平均处理时长 · 延误 / 准时", "Processing · late / on time")
                + f"  {p.loc[1,'mean']:.2f} h / {p.loc[0,'mean']:.2f} h"
            )
            if gap >= 1 and p["size"].min() >= 5:
                actions.append(
                    t(
                        "抽查处理最慢的订单，分别核对拣货、打包和出库时间。",
                        "Audit the slowest orders across picking, packing and dispatch.",
                    )
                )
        else:
            lines.append(t("缺少准时或延误对照组。", "No matched status group."))
    if (ctx.get("adjust") and topics != ["orders"]) or (
        overview and len(b) and abs(delta) >= 0.02
    ):
        step(t("按相同天气构成复核", "Match weather mix"))
        x = stats(a, "weather")
        y = stats(b, "weather")
        common = x.index.intersection(y.index)
        if len(common) and len(common) == len(x):
            expected = (y.loc[x.index, "延误率"] * x["订单"]).sum() / len(a)
            lines.append(
                t("按所选周天气占比重算两周差异", "Gap using selected week weather mix")
                + f"  {(rate-expected)*100:+.1f} pp"
            )
            tables["Weather weights"] = pd.DataFrame(
                {
                    "weather": x.index,
                    "weight": x["订单"].values / len(a),
                    "comparison_rate": y.loc[x.index, "延误率"].values,
                }
            )
        else:
            lines.append(
                t(
                    "另一周缺少对应天气，无法调整。",
                    "Insufficient comparable weather groups.",
                )
            )
    ev = a[a.delayed == 1].sort_values("processing_hours", ascending=False)
    tables["Delayed orders"] = ev
    if topics == ["orders"]:
        step(t("提取延误订单", "Retrieve delayed orders"))
    if not actions:
        actions.append(
            t(
                "先核对订单记录和样本量，再决定是否调整排班。",
                "Check order records and sample size before changing shifts.",
            )
        )
    return dict(
        scope=scope,
        lines=lines,
        actions=actions,
        tables=tables,
        trace=traces,
        chart=chart,
    )
