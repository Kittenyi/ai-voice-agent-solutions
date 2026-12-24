"""外呼试点的买方成本和验收预检。默认数据全部为教学假设。"""

import argparse
from dataclasses import dataclass, fields
import math


@dataclass
class PilotInputs:
    calls: int = 2000
    answer_rate: float = .30
    avg_billable_min: float = 1.6
    qualified_leads: int = 60
    human_baseline_total_cost: float = 2400.
    human_baseline_leads: int = 60
    sip_cost_per_attempt: float = .08
    voice_llm_cost_per_min: float = .58
    retry_overhead_ratio: float = .06
    qa_review_total_cost: float = 220.
    target_cpl_reduction: float = .15
    p95_latency_sec: float = 1.55
    avg_engaged_sec: float = 68.
    dnc_violations: int = 0
    currency: str = 'BRL'
    failure_rate: float = .005
    unsafe_events: int = 0
    # 未提供时不允许自动假设已完成线索抽检、DNC 写入核验和版本验收。
    review_confirmed: bool = False


def calculate(inp):
    for field in fields(inp):
        value = getattr(inp, field.name)
        if field.type in (int, float):
            if not math.isfinite(value) or value < 0:
                raise ValueError(f'{field.name} 须为有限非负数')
            if field.type is int and type(value) is not int:
                raise ValueError(f'{field.name} 须为整数')
    if max(inp.answer_rate, inp.target_cpl_reduction, inp.failure_rate) > 1:
        raise ValueError('比率需在 0 到 1 之间')
    if not inp.calls or not inp.human_baseline_leads or not inp.human_baseline_total_cost:
        raise ValueError('须提供正数拨打量、人工成本与人工签收量')
    answered = round(inp.calls * inp.answer_rate)
    if inp.qualified_leads > answered:
        raise ValueError('签收线索不能多于接通数')
    if answered and (inp.avg_billable_min < 1 or not inp.p95_latency_sec):
        raise ValueError('60+60 模式下计费均值至少 1 分钟，接通后 P95 须大于零')
    minutes = answered * inp.avg_billable_min
    sip = inp.calls * inp.sip_cost_per_attempt
    runtime = minutes * inp.voice_llm_cost_per_min
    retry = runtime * inp.retry_overhead_ratio
    total = sip + runtime + retry + inp.qa_review_total_cost
    human = inp.human_baseline_total_cost / inp.human_baseline_leads
    ai = total / inp.qualified_leads if inp.qualified_leads else None
    saving = 1 - ai / human if ai is not None else None
    checks = {
        '销售签收量 > 0': ai is not None,
        f'CPL 降幅 ≥ {inp.target_cpl_reduction:.1%}':
            ai is not None and ai <= human * (1 - inp.target_cpl_reduction),
        'P95 < 1.8 秒': inp.p95_latency_sec < 1.8,
        '平均有效对话 ≥ 60 秒': inp.avg_engaged_sec >= 60,
        '异常中断率 < 1%': inp.failure_rate < .01,
        '拒联后复拨为零': inp.dnc_violations == 0,
        '工具泄漏、编造号码等严重事件为零': inp.unsafe_events == 0,
        '人工已核验质量、拒联写入及版本': inp.review_confirmed,
    }
    if inp.dnc_violations or inp.unsafe_events or ai is None or ai >= human:
        verdict = 'NO-GO'
    elif all(checks.values()):
        verdict = 'GO'
    else:
        verdict = 'ITERATE'
    return dict(answered=answered, minutes=minutes, sip=sip, runtime=runtime,
                retry=retry, total=total, human_cpl=human, ai_cpl=ai,
                saving=saving, checks=checks, verdict=verdict)


def evaluate_pilot(inp):
    r = calculate(inp)
    lines = [
        f'外呼试点预检 · {inp.currency} · 默认值为模拟数据，币种标签不做换汇',
        f"拨打 {inp.calls}｜估计接通 {r['answered']}｜计费 {r['minutes']:.2f} 分钟｜签收 {inp.qualified_leads}",
        f"线路 {r['sip']:.2f} + 平台 {r['runtime']:.2f} + 重试 {r['retry']:.2f} + 复核 {inp.qa_review_total_cost:.2f} = {r['total']:.2f}",
        f"人工 CPL {r['human_cpl']:.2f}",
        'AI CPL 与降幅不可计算（零签收）' if r['ai_cpl'] is None else
        f"AI CPL {r['ai_cpl']:.2f}｜下降 {r['saving']:.2%}",
        f'P95 {inp.p95_latency_sec:g}s｜有效对话 {inp.avg_engaged_sec:g}s｜异常中断 {inp.failure_rate:.2%}',
    ]
    lines += [('✓ ' if ok else '× ') + key for key, ok in r['checks'].items()]
    lines.append('预检建议 ' + r['verdict'] + '｜实际转产须双方确认，不自动触发拨号')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    for f in fields(PilotInputs):
        name = '--' + f.name.replace('_', '-')
        if f.type is bool:
            parser.add_argument(name, action='store_true', help='仅在完成独立人工核验后设置')
        else:
            aliases = [name, '--p95-latency'] if f.name == 'p95_latency_sec' else [name]
            parser.add_argument(*aliases, type=f.type, default=f.default, help=f.name)
    try:
        print(evaluate_pilot(PilotInputs(**vars(parser.parse_args()))))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
