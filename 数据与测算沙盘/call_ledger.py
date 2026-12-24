"""合成 CDR 对账示例。线路按秒，客户逐通 60+60，语音合成按输出秒。"""
import argparse
import csv
from decimal import Decimal as D
from pathlib import Path


def ledger(rows, charge_voicemail=False):
    ids = set()
    seconds = minutes = tts = accepted = 0
    billable = {'answered', 'dropped'}
    if charge_voicemail:
        billable.add('voicemail')
    for line, row in enumerate(rows, 2):
        try:
            key, status = row['call_id'], row['status']
            s, voice = int(row['seconds']), int(row['tts_seconds'])
            demand, consent, signed, stop = [int(row[k]) for k in
                                              ('demand', 'permission', 'accepted', 'dnc')]
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError(f'第 {line} 行缺字段或数值错误') from exc
        if not key or key in ids or status not in {'unanswered','answered','dropped','voicemail'}:
            raise ValueError(f'第 {line} 行编号缺失、重复或状态错误')
        if min(s, voice) < 0 or ((status == 'unanswered') != (s == 0)):
            raise ValueError(f'第 {line} 行时长与状态不符')
        if not {demand, consent, signed, stop} <= {0, 1}:
            raise ValueError(f'第 {line} 行布尔标记必须为 0/1')
        if signed and (not demand or not consent or stop or status != 'answered'):
            raise ValueError(f'第 {line} 行签收缺少证据、许可或触发拒联')
        ids.add(key)
        seconds += s
        tts += voice
        accepted += signed
        if status in billable:
            minutes += (s + 59) // 60
    if not ids:
        raise ValueError('无话单')
    # 买方不重复加已含在线路包中的费用。卖方示例不含运维及固定成本。
    revenue = minutes * D('0.15')
    cost = D(seconds) / 60 * D('0.025') + D(tts) * D('0.0008')
    return dict(calls=len(ids), seconds=seconds, billed_min=minutes, tts_sec=tts,
                accepted=accepted, revenue=revenue, direct_cost=cost,
                contribution=revenue-cost, buyer_service_cpl=revenue/accepted if accepted else None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--charge-voicemail', action='store_true')
    args = parser.parse_args()
    try:
        with args.file.open(encoding='utf-8-sig', newline='') as f:
            result = ledger(csv.DictReader(f), args.charge_voicemail)
        print('模拟账本 · USD · 仅含示例列明的直接费用')
        for k, v in result.items():
            print(k, round(v, 4) if isinstance(v, D) else v)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
