#!/usr/bin/env python3
"""
AI 语音外呼售前 POC 单位经济（TCO / CPL）与 Go-NoGo 验收测算沙盘
说明：默认单价与基线参数均为基于公开市场价格的【模拟算账沙盘数据】，不含任何企业非公开底价。
"""

import argparse
from dataclasses import dataclass


@dataclass
class PilotInputs:
    calls: int = 2000                     # 试点总拨打通数
    answer_rate: float = 0.30             # 真人有效接通率
    avg_billable_min: float = 1.6         # 接通后按 60+60 折算的平均计费分钟数
    qualified_leads: int = 60             # 经后端销售确认接收的合格线索条数
    human_baseline_total_cost: float = 2400.0  # 同等拨打规模下人工/外包组历史总成本（原币种，如 BRL / USD）
    human_baseline_leads: int = 60        # 人工/外包组同期产出的合格线索条数
    # AI 全链路成本项（原币种模拟值）
    sip_cost_per_attempt: float = 0.08    # 每次外呼尝试综合线路与信令摊销
    voice_llm_cost_per_min: float = 0.58  # STT + 轻量 LLM + 克隆音 TTS + 平台服务每计费分钟报价
    retry_overhead_ratio: float = 0.06    # 并发重试与上下文膨胀损耗系数
    qa_review_total_cost: float = 220.0   # 试点期人工抽检与名单清洗固定成本
    # 验收红线参数
    target_cpl_reduction: float = 0.15    # 试点约定单条合格线索成本至少降低 15%
    p95_latency_sec: float = 1.55         # 实测端到端响应延迟 P95（红线 < 1.8s）
    avg_engaged_sec: float = 68.0         # 实测有效接通对话平均时长（红线 >= 60s）
    dnc_violations: int = 0               # 违规复拨明确拒联客户次数（红线 == 0）
    currency: str = "BRL"


def evaluate_pilot(inp: PilotInputs) -> str:
    answered_calls = round(inp.calls * inp.answer_rate)
    billable_minutes = answered_calls * inp.avg_billable_min

    sip_total = inp.calls * inp.sip_cost_per_attempt
    ai_runtime_base = billable_minutes * inp.voice_llm_cost_per_min
    retry_overhead = ai_runtime_base * inp.retry_overhead_ratio
    ai_total_cost = sip_total + ai_runtime_base + retry_overhead + inp.qa_review_total_cost

    human_cpl = inp.human_baseline_total_cost / max(1, inp.human_baseline_leads)
    ai_cpl = ai_total_cost / max(1, inp.qualified_leads)
    cpl_saving_ratio = (human_cpl - ai_cpl) / human_cpl

    gates = [
        ("经济性门槛 (CPL 降幅 >= %.0f%%)" % (inp.target_cpl_reduction * 100),
         cpl_saving_ratio >= inp.target_cpl_reduction,
         f"实测降幅 {cpl_saving_ratio * 100:.1f}% ({human_cpl:.2f} -> {ai_cpl:.2f} {inp.currency}/条)"),
        ("体验延迟红线 (P95 < 1.80s)",
         inp.p95_latency_sec < 1.80,
         f"实测 P95 = {inp.p95_latency_sec:.2f}s"),
        ("有效交互时长 (均值 >= 60s)",
         inp.avg_engaged_sec >= 60.0,
         f"实测均值 = {inp.avg_engaged_sec:.0f}s"),
        ("合规零容忍红线 (DNC 违规复拨 == 0)",
         inp.dnc_violations == 0,
         f"违规次数 = {inp.dnc_violations}"),
    ]

    all_passed = all(ok for _, ok, _ in gates)
    if inp.dnc_violations > 0:
        verdict = "NO-GO / 暂停转产（触发拒联 DNC 合规红线，须先修复黑名单状态机）"
    elif all_passed:
        verdict = "GO / 试点验收通过（建议推进首月付费生产包，逐步放开至 55 路并发）"
    elif cpl_saving_ratio > 0:
        verdict = "ITERATE / 定向补测（单位成本已优于基线，建议针对未达标项锁定 3 天唯一补测）"
    else:
        verdict = "NO-GO / 暂缓扩量（当前接通率或合格线索转化算不平 TCO，建议先排查号码源或量尺）"

    lines = [
        "=" * 72,
        "  AI 语音外呼 7 天有界试点（Bounded PoC）TCO 与验收复盘报告 [模拟沙盘]",
        "=" * 72,
        f"  拨打总规模      : {inp.calls:,} 通  |  有效接通: {answered_calls:,} 通 ({inp.answer_rate*100:.1f}%)",
        f"  计费总分钟 (60+60): {billable_minutes:,.1f} 分钟",
        "-" * 72,
        "  [1] 全链路总拥有成本（TCO）拆解",
        f"      - SIP 线路与呼叫尝试摊销 : {sip_total:8.2f} {inp.currency}",
        f"      - 语音+推理平台计费分钟  : {ai_runtime_base:8.2f} {inp.currency}",
        f"      - 重试与上下文膨胀缓冲   : {retry_overhead:8.2f} {inp.currency}",
        f"      - 人工抽检与名单治理成本 : {inp.qa_review_total_cost:8.2f} {inp.currency}",
        f"      => AI 试点全链路总成本   : {ai_total_cost:8.2f} {inp.currency}  (人工基线: {inp.human_baseline_total_cost:.2f} {inp.currency})",
        "-" * 72,
        "  [2] 核心商业北极星：单条销售签收合格线索成本（CPL）",
        f"      - 人工/外包组基线 : {human_cpl:6.2f} {inp.currency} / 条  (合格线索 {inp.human_baseline_leads} 条)",
        f"      - AI 语音方案实测 : {ai_cpl:6.2f} {inp.currency} / 条  (合格线索 {inp.qualified_leads} 条)",
        f"      - 单位获客成本变化: {-cpl_saving_ratio*100:+.1f}%",
        "-" * 72,
        "  [3] 四维验收闸门（Go / No-Go Gates）",
    ]
    for name, ok, detail in gates:
        badge = "PASS" if ok else "FAIL"
        lines.append(f"      [{badge}] {name:<32} -> {detail}")
    lines.extend([
        "-" * 72,
        f"  最终售前推进建议: {verdict}",
        "=" * 72,
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="AI 语音外呼售前 POC 单位经济与验收判定沙盘")
    parser.add_argument("--calls", type=int, default=2000)
    parser.add_argument("--answer-rate", type=float, default=0.30)
    parser.add_argument("--qualified-leads", type=int, default=60)
    parser.add_argument("--p95-latency", type=float, default=1.55)
    parser.add_argument("--dnc-violations", type=int, default=0)
    parser.add_argument("--currency", type=str, default="BRL")
    args = parser.parse_args()

    inp = PilotInputs(
        calls=args.calls,
        answer_rate=args.answer_rate,
        qualified_leads=args.qualified_leads,
        p95_latency_sec=args.p95_latency,
        dnc_violations=args.dnc_violations,
        currency=args.currency,
    )
    print(evaluate_pilot(inp))


if __name__ == "__main__":
    main()
