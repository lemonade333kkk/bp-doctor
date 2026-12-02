# -*- coding: utf-8 -*-
"""BP Doctor 财务一致性校验器
用法:
  python finance_check.py <json>            # 人类可读报告
  python finance_check.py <json> --json out.json
纯标准库，无需安装依赖。
"""
import argparse
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

INDUSTRY = {
    "consumer_hardware": {"name": "消费硬件", "gm": (0.20, 0.40), "nm": (0.05, 0.12), "payback": 12},
    "fmcg": {"name": "快消/食品", "gm": (0.30, 0.50), "nm": (0.05, 0.10), "payback": 12},
    "saas": {"name": "软件/SaaS", "gm": (0.70, 0.85), "nm": (-0.20, 0.15), "payback": 18},
    "platform": {"name": "平台/抽佣", "gm": (0.60, 0.80), "nm": (0.08, 0.25), "payback": 12},
    "ecommerce": {"name": "自营电商", "gm": (0.15, 0.30), "nm": (0.02, 0.05), "payback": 9},
    "content_edu": {"name": "内容/教育", "gm": (0.40, 0.60), "nm": (0.08, 0.15), "payback": 15},
}

RESULT = []


def rec(check, verdict, expected, actual, gap, note):
    RESULT.append({
        "check": check, "verdict": verdict, "expected": expected,
        "actual": actual, "gap": gap, "note": note,
    })


def pct(x):
    return "NA" if x is None else f"{x*100:.1f}%"


def check_tie(data):
    years = data.get("years") or []
    if not years:
        rec("三表勾稽", "NA", "缺 year 数据", "-", None, "未提供年度净利润与经营现金流")
        return
    for y in years:
        np_ = y.get("net_profit")
        ocf = y.get("ocf")
        if np_ is None or ocf is None:
            rec("三表勾稽", "NA", "缺 net_profit / ocf", "-", None, f"{y.get('year','?')} 年数据不全")
            continue
        exp = (np_ + (y.get("depreciation") or 0)
               - (y.get("receivable_change") or 0)
               - (y.get("inventory_change") or 0)
               + (y.get("advance_receipt_change") or 0)
               + (y.get("payable_change") or 0))
        gap = round(ocf - exp, 2)
        tol = max(abs(np_) * 0.15, 1.0)
        verdict = "PASS" if abs(gap) <= tol else "FAIL"
        rec("三表勾稽", verdict,
            f"{y.get('year','?')} 年期望经营现金流 ≈ {exp:.1f}",
            f"实际 {ocf}", gap,
            "差额可被非现金项与营运资金变动解释" if verdict == "PASS"
            else "差额无解释，通常缺应收/存货/预收测算")


def check_margin(data):
    ind = data.get("industry")
    spec = INDUSTRY.get(ind)
    if not spec:
        rec("比率区间", "NA", f"未知行业 {ind}", "-", None, "请填 industry: " + "/".join(INDUSTRY))
        return
    gm = data.get("gross_margin")
    nm = data.get("net_margin")
    if gm is not None:
        lo, hi = spec["gm"]
        ok = (lo - 0.05) <= gm <= (hi + 0.05)
        rec("比率区间", "PASS" if ok else "FAIL",
            f"{spec['name']}毛利率 {lo*100:.0f}-{hi*100:.0f}%（±5pct 容忍）",
            pct(gm), round(gm - (lo + hi) / 2, 3),
            "落在行业区间" if ok else "超出行业区间，需结构性解释（自有工厂/抽佣/授权）")
    if nm is not None:
        lo, hi = spec["nm"]
        ok = (lo - 0.05) <= nm <= (hi + 0.05)
        note = "落在行业区间" if ok else "超出行业区间"
        if nm < 0:
            note = "早期亏损" + ("，已说明亏损换什么" if data.get("loss_reason") else "，且未说明亏损换什么")
            ok = bool(data.get("loss_reason")) or (lo - 0.05) <= nm
        rec("比率区间", "PASS" if ok else "FAIL",
            f"{spec['name']}净利率 {lo*100:.0f}-{hi*100:.0f}%", pct(nm), None, note)


def check_unit(data):
    u = data.get("unit_economics") or {}
    arpu, gm, cac = u.get("arpu"), u.get("gross_margin"), u.get("cac")
    freq, yrs = u.get("repurchase_per_year"), u.get("retention_years")
    if None in (arpu, gm, cac, freq, yrs):
        rec("单位经济", "NA", "缺 arpu / gross_margin / cac / repurchase_per_year / retention_years",
            "-", None, "四项缺一不可")
        return
    ind = INDUSTRY.get(data.get("industry") or "ecommerce")
    limit = ind["payback"] if ind else 12
    ltv = arpu * gm * freq * yrs
    ratio = round(ltv / cac, 2)
    payback = round(cac / (arpu * gm * freq / 12), 1)
    if ratio >= 3 and payback <= limit:
        v = "PASS"
    elif ratio >= 2 or payback <= limit * 1.5:
        v = "WARN"
    else:
        v = "FAIL"
    rec("单位经济", v,
        f"LTV/CAC ≥ 3 且回本期 ≤ {limit} 个月",
        f"LTV {ltv:.1f} / CAC {cac:.1f} = {ratio}；回本期 {payback} 个月",
        None,
        "健康" if v == "PASS" else "LTV 或回本期不达标，需压 CAC 或提客单/复购")


def check_dilution(data):
    v = data.get("valuation") or {}
    pre, raise_ = v.get("pre_money"), v.get("raise")
    if pre is None or raise_ is None:
        rec("稀释比例", "NA", "缺 pre_money / raise", "-", None, "投前估值与融资额都要给")
        return
    d = raise_ / (pre + raise_)
    if 0.10 <= d <= 0.25:
        vd = "PASS"
    elif 0.05 <= d < 0.10 or 0.25 < d <= 0.35:
        vd = "WARN"
    else:
        vd = "FAIL"
    rec("稀释比例", vd, "单轮稀释 10%-25%", pct(d), None,
        "合理" if vd == "PASS" else "偏离常规区间，需说明条款为何特殊")


def check_growth(data):
    g = data.get("growth") or {}
    rg, ig, nwc_ratio = g.get("revenue_growth"), g.get("industry_growth"), g.get("nwc_to_revenue")
    if rg is None:
        rec("增长-现金流", "NA", "缺 revenue_growth", "-", None, "需要收入增速")
        return
    if rg < 0.2:
        rec("增长-现金流", "NA", "增速 < 20%，不判此项", pct(rg), None, "低增速不构成营运资金压力")
        return
    if nwc_ratio is None:
        rec("增长-现金流", "FAIL", f"增速 {pct(rg)} 但无 NWC 占收入比", "-", None,
            "高增长必然吃现金，缺 NWC 测算")
        return
    delta = rg * nwc_ratio
    vd = "PASS" if delta > 0 else "FAIL"
    rec("增长-现金流", vd, "营运资金占用增量 ≈ 收入增速 × NWC 占收入比",
        pct(delta), None,
        "已计入增长对现金的消耗" if vd == "PASS" else "未计入")


def check_sensitivity(data):
    s = data.get("sensitivity") or {}
    base, stress, key = s.get("base_outcome"), s.get("stressed_outcome"), s.get("assumption")
    if base is None or stress is None:
        rec("敏感性", "NA", "缺 base_outcome / stressed_outcome", "-", None,
            "至少两个关键假设做 ±20%")
        return
    flipped = (base > 0 >= stress) or (base < 0 <= stress)
    rec("敏感性", "WARN" if flipped else "PASS",
        "关键假设 ±20% 后结论不翻转",
        f"{key or '关键假设'}：{base} → {stress}",
        round(stress - base, 2),
        "结论翻转，需补'如果翻转怎么办'" if flipped else "结论稳健")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json", dest="json_out", default=None)
    args = ap.parse_args()

    with open(args.file, "r", encoding="utf-8") as f:
        data = json.load(f)

    check_tie(data)
    check_margin(data)
    check_unit(data)
    check_dilution(data)
    check_growth(data)
    check_sensitivity(data)

    print("=" * 64)
    print("BP Doctor 财务一致性校验")
    print("=" * 64)
    names = {"PASS": "[PASS]", "FAIL": "[FAIL]", "WARN": "[WARN]", "NA": "[ NA ]"}
    for r in RESULT:
        print(f"{names.get(r['verdict'], r['verdict'])} {r['check']}")
        print(f"  期望：{r['expected']}")
        print(f"  实际：{r['actual']}")
        if r["gap"] is not None:
            print(f"  差额：{r['gap']}")
        print(f"  说明：{r['note']}")
        print()

    bad = [r["check"] for r in RESULT if r["verdict"] in ("FAIL", "WARN")]
    print("需要处理：" + ("、".join(bad) if bad else "无"))

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump({"checks": RESULT}, f, ensure_ascii=False, indent=2)
        print(f"\nJSON 已写入 {args.json_out}")


if __name__ == "__main__":
    main()
