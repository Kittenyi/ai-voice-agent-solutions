# 语音 Agent 解决方案｜从海外电话试点到智能硬件采购

**海外市场 · AI 解决方案商务拓展**　｜　[试点手册](售前方法论与POC交付手册.md) · [模型与录音复盘](模型选型盲测与线索治理复盘.md) · [成本工具](docs/economics.md) · [硬件案例](docs/toy-pilot.md)

客户说了一句“嗯，你继续”。对话系统应该继续讲，销售系统却不能据此把客户标成高意向。这是我在海外电话项目里遇到的两个问题。前一个要看音频和播放时间线，后一个要看客户原话、跟进授权和销售签收。

本仓库提供我用来组织这两类验证的材料。**电话外呼来自脱敏经历，AI 玩具为独立设计的模拟方案**。脚本使用 Python 标准库，网页离线运行，无需 API 密钥。

## 三分钟看一个项目

| 阶段 | 我推进的工作 | 结果及边界 |
|---|---|---|
| 找客户 | 按坐席规模、获客成本、扩招信号筛选拉美及东南亚企业 | 80+ 家目标账户，4 个有效商机。首客由团队引荐，我推进后续验证 |
| 定范围 | 和业务方约定由 AI 确认需求与 WhatsApp 跟进意愿，人工完成后续办理 | 把销售签收作为成本分母，单独记录授权、拒绝和退回 |
| 选技术 | 协调母语者听评、供应商沟通与问题复现，比较原生语音和级联 | 本地音色与报号可控性影响选型。一次级联交互复测有 3 人 × 5 轮，不能代替两种架构的同条件 A/B |
| 推进生产 | 协调试点验收、用量预估和商务测算 | 支持 55 路并发、单批 4,000–5,000 个号码。容量、接通数、计费分钟分别记录 |
| 查线索质量 | 联合复核通话和事后意向标签，推动修改规则 | 27 通中 9 通被高估，原因包括礼貌附和、短对话和转写噪声。未据此推算总体错误率或改版收益 |

**职责边界**　我负责商务推进、需求确认、听评协调、验收与复盘。系统开发和训练由研发团队承担。本仓库是独立撰写的售前作品集，不提供生产拨号器、私有模型或客户原始数据。

## 按你要做的决定选择材料

| 你遇到的问题 | 可以直接拿走的材料 |
|---|---|
| 客户想免费试一个月，如何限定投入？ | [7 天试点对齐单、角色与商务异议](售前方法论与POC交付手册.md) |
| 用户说“等一下”，为什么一秒后才停？ | [实时链路、时间戳与复现清单](模型选型盲测与线索治理复盘.md) · [双语测试卡](examples/dialogue-cases.csv) |
| 打断没问题，为什么模型还在执行旧任务？ | [全双工训练数据、偏好对与上线检查](docs/duplex.md) |
| 上线后名单被销售退回，怎么追查？ | [意向分级与复核量尺](数据与测算沙盘/lead_quality_audit_rubric.md) · [盲测表](数据与测算沙盘/pt_br_blind_eval_summary.csv) |
| 客户付多少、供应商收多少、自建多久回本？ | [两套账本与自建临界量](docs/economics.md) · [8 条模拟话单](examples/calls.csv) |
| 有了开源模型，为什么还要付费？ | [国内客户开发、企业服务与 90 天推进](docs/enterprise.md) |
| 语音报价贵 30%，如何证明值得切换？ | [AI 玩具试点与报价](docs/toy-pilot.md) · [客户评审模板](docs/review.md) |

## 交互演示｜20 万台设备，换 5% 流量要多花多少钱？

[下载离线测算器](https://github.com/Kittenyi/ai-voice-agent-solutions/raw/refs/heads/main/toy.html) 后用浏览器打开，或在本地双击 [toy.html](toy.html)。所有输入留在浏览器，可切换小流量和全量、打印比较结果。示例中每月语音增量为 1,350 元，加上接入费摊销后为 2,350 元。若每次增量续费贡献 100 元，至少需要 24 次净新增续费。

[![设备存量与语音成本比较，默认试点占比 5%](docs/toy-preview.png)](docs/toy-pilot.md)

## 运行外呼工具

从仓库根目录运行，建议 Python 3.9 或以上。所有默认金额、样本和目标只用于演练。

```bash
python3 数据与测算沙盘/poc_roi_calculator.py
python3 数据与测算沙盘/poc_roi_calculator.py --qualified-leads 0
python3 数据与测算沙盘/call_ledger.py examples/calls.csv
python3 数据与测算沙盘/call_ledger.py examples/calls.csv --charge-voicemail
python3 -m unittest discover -s tests -v
```

默认场景的成本为 970.21 BRL，销售签收 60 条，CPL 为 16.17 BRL。即使成本低于人工基线，仍会显示 **ITERATE**，因为没有提供人工质量复核确认。零签收时 CPL 不可计算，结果为 **NO-GO**。详见[输入口径和复算公式](docs/economics.md)。

网页公式还有独立回归用例，安装 Node.js 后运行 `node tests/toy.test.cjs`。

## 配套资源

- [Voice Agent PoC Gate Skill](skills/voice-agent-poc-gate/SKILL.md) · [Sales Discovery Skill](https://github.com/Kittenyi/sales-discovery)
- [在线销售需求分析](https://royi.one/tools/sales-discovery/) · [MaaS 成本测算器](https://royi.one/tools/maas-calculator/)
- [仓库许可](LICENSE) 仅覆盖本项目可授权材料。引用研究、品牌及第三方模型各有自己的使用条件。请勿提交原始录音、设备标识、联系人、密钥、内部配置或非公开合同价格。
