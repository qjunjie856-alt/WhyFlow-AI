import re, math
from collections import Counter

import pandas as pd

EXAMPLES = {
    "warehouse": [
        "Which warehouse has the highest delay rate",
        "compare depots",
        "which hub is worst",
        "distribution center performance",
        "哪个仓库延误率最高",
        "各仓表现如何",
        "配送中心对比",
    ],
    "weather": [
        "Does rain affect deliveries",
        "weather impact",
        "compare rainy and clear days",
        "天气对配送有什么影响",
        "下雨会导致延误吗",
        "雨天和晴天对比",
    ],
    "processing": [
        "compare processing times",
        "how long did handling take",
        "processing hours of delayed orders",
        "处理时间和延误有关吗",
        "平均处理时长",
        "分拣耗时",
    ],
    "orders": [
        "list delayed orders",
        "show late shipments",
        "which orders were late",
        "查看延误订单",
        "哪些订单迟到了",
        "列出超时单号",
    ],
    "overview": [
        "why did delivery delays increase this week",
        "what caused the change",
        "compare weekly delay rates",
        "why are deliveries late",
        "本周延误率为什么上升",
        "为什么配送延迟了",
        "这周和上周的延误率对比",
        "延误原因分析",
    ],
}


def features(s):
    s = " ".join(re.findall(r"[a-z0-9]+|[一-鿿]+", s.lower()))
    return Counter(s[i : i + n] for n in (2, 3, 4) for i in range(len(s) - n + 1))


def cosine(a, b):
    return sum(v * b[k] for k, v in a.items()) / max(
        1, math.sqrt(sum(v * v for v in a.values()) * sum(v * v for v in b.values()))
    )


def route(q):
    s = q.lower()
    if re.search(r"\b\d{4,}\b", q):
        return ["orders"]
    tags = [
        k
        for k, pat in [
            ("warehouse", "warehouse|depot|hub|仓|配送中心"),
            ("weather", "weather|rain|clear day|天气|雨|晴"),
            ("processing", "processing|handling|处理|分拣|耗时"),
        ]
        if re.search(pat, s)
    ]
    if tags:
        return tags
    a = features(s)
    score, k = max(
        (cosine(a, features(ex)), k)
        for k, examples in EXAMPLES.items()
        for ex in examples
    )
    if score >= 0.25:
        return [k]
    return ["overview"] if re.search("delay|延误|延迟|迟到|超时", s) else []
