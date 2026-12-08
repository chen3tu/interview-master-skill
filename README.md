# Interview Master · 面试工具箱

从工作资料里找到有证据的项目亮点，把经历讲清楚，再用真实作答练习面试。可以用 `interview-master` 串起整个流程，也可以单独使用各个 Skill。简历诊断、逐段合稿和可编辑 Word 输出可通过 v5.1.0-alpha.1 预发布使用。

[English](README.en.md) · [在线试用](https://socialistic.ai/zh/skill/interview-master-skill-6f4937?utm_source=github&utm_medium=readme&utm_campaign=20261204-niche-ai-sim-tools&utm_content=hyperlink) · [下载 v5 正式版](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0) · [下载简历功能预发布](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.1.0-alpha.1) · [使用场景与提示词](#使用场景与提示词) · [使用指南](docs/toolkit-usage.md) · [v4 下载](https://github.com/chen3tu/interview-master-skill/releases/tag/v4.0.0-rc.2)

## 快速开始

1. 在 [v5.0.0](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0) 下载完整包 `interview-master-v5.0.0.zip`，或按下表选一个独立包。已安装 v4 时，先阅读[迁移和回退说明](docs/migration-v5.md)。
2. **Codex** 在面试准备项目的 `.agents/skills/` 解压所选 ZIP，保留整个目录。完整包的入口是 `.agents/skills/interview-master/SKILL.md`。从该项目开新会话，选择项目版 Skill。
3. 输入一个请求。没有 JD 也可以从资料出发。需要改简历时，从 [v5.1.0-alpha.1](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.1.0-alpha.1) 下载新版完整包或 interview-resume 独立包。

```text
用 interview-master 整理我提供的 Word 需求文档和 Excel 活动数据。
找出最值得讲的两个项目，写清我的具体贡献、实际结果和证据位置。
我还没确定下一份工作方向，请给出可验证的方向和一个低成本试做任务。
```

已有 JD 可以直接说「用 interview-master 按这份 JD 备面。把我已有的项目整理成 30 秒和 90 秒讲法，然后开始模拟，每次问一道。」WorkBuddy、Claude 与其他宿主的导入方式和实测范围见[安装与兼容性](docs/compatibility.md)。

## 选择 Skill

| 我想做什么 | 入口 | 产物 |
|---|---|---|
| 从 PRD、活动数据、简历找项目亮点 | [`interview-experience`](skills/interview-experience/SKILL.md) | 项目卡、个人贡献、可查原件的证据 |
| 探索求职或转岗方向 | [`interview-direction`](skills/interview-direction/SKILL.md) | 方向、经验证据、差距和验证任务 |
| 改简历、分段合稿或排成可编辑 Word | [`interview-resume`](skills/interview-resume/SKILL.md) | 通用或岗位简历稿、修改记录、可编辑 DOCX |
| 按 JD 准备，讲清项目 | [`interview-preparation`](skills/interview-preparation/SKILL.md) | 岗位映射、30／90 秒稿、手机速查、追问 |
| 模拟或补练一项能力 | [`interview-practice`](skills/interview-practice/SKILL.md) | 实际作答、反馈和可续接的复测题 |
| 复盘长实录，准备下一轮 | [`interview-review`](skills/interview-review/SKILL.md) | 逐题复盘、原文出处、改答与行动 |
| 比较 Offer 或练习谈薪 | [`interview-offer`](skills/interview-offer/SKILL.md) | 多年收益情景、条款待核项和谈判练习 |

完整流程可以从工作资料或明确的目标岗位进入。各环节可复用同一面试工作区，来源修订后可查看受影响的事实和讲稿。完整准备、冲刺、教练、模拟四种节奏可按需切换，讲解、示例答案和模拟语言可分别设置。[阶段和续接说明](docs/toolkit-usage.md)

## 使用场景与提示词

以下是可直接复制的请求。把其中的资料、岗位或条款换成你手头的内容。

| 场景 | 可以这样说 | 你会得到 |
|---|---|---|
| 资料很多，挑不出值得讲的项目 | 用 `interview-experience` 看我提供的需求文档和活动数据。挑两个最值得讲的项目，分清团队成果、我的贡献和待核实的数字，标出原文位置。 | 项目卡、贡献和结果的证据、优先补问项 |
| 想转岗，还没选定方向 | 用 `interview-direction` 基于已有项目比较增长产品和产品运营。分别说明日常任务、我已有的证据、最大的经验缺口，再给每个方向安排一个一小时内能完成的试做任务。 | 两张可对照的方向卡和试做任务 |
| 想先逐段改简历，再合成可投递版 | 用 `interview-resume` 先和我讨论项目经历，再改个人简介。保留我确认过的段落，合成完整稿并按提供的样式导出 Word。 | 可编辑整稿、重点改动和 DOCX |
| 拿到海外证券增长 JD，得把项目讲清楚 | 用 `interview-preparation` 对照这份 JD，从已有经历选一个项目，写出 30 秒开场和 90 秒主讲。重点讲清我的判断、取舍、结果，以及哪些数据需要核实。 | 两种长度的项目稿、证据位置和岗位追问 |
| 面试官追问首入金 A/B 实验 | 用 `interview-practice` 模拟增长产品面试。围绕获批页入金奖励，一次只问一道，追问随机分组、主指标、护栏和扩量条件。我回答后再反馈，最后换一个约束让我独立重答。 | 逐题追问、实际回答反馈、一道独立复测题 |
| 面完只有转写稿，下一轮不知道先补什么 | 用 `interview-review` 按时间戳整理这份转写。逐题标出我实际说了什么、哪里没回答完整，再安排下一轮优先补练的两题。说话人不清楚时保留待确认。 | 原话对应的复盘、改答建议和练习优先级 |
| 两个 Offer 的奖金和股权口径不同 | 用 `interview-offer` 比较这两个 Offer 的首年与三年现金，区分固定薪酬、目标奖金、支付时间和签字费追回条款。股权条款缺失就列待核，再帮我练一轮奖金谈判。 | 可对照的现金情景、待确认条款和异议陪练 |

### 用完整工具包串起流程

- **有资料，方向未定。** 对 `interview-master` 说「先从我提供的 PRD 和 Excel 提取有证据的项目和能力，再给两个方向与试做任务。等我选定方向后，用同一批证据准备该岗位的项目稿。」
- **已有 JD，马上要面试。** 对 `interview-master` 说「按这份海外证券增长 JD 准备面试。先出 90 秒项目稿，再围绕首入金 A/B 做逐题模拟。等我作答后复盘，把最需要补的那题留到下一次继续。」

- **准备投递，然后备面。** 用 `interview-master` 按 JD 改简历。用户选定或确认实际投递的版本后，以该版本的项目条目做备面和逐题练习。临近面试时，也可以直接拿已有材料冲刺。

## 看实际交付

- **项目表达** · 同一经历按两个岗位拆成不同重点，附 30／90 秒讲稿与追问。 [项目稿](references/examples/preparation_project.md) · [手机速查](references/examples/preparation_phone.md) · [证据索引](references/examples/preparation_evidence.md)
- **专业实操** · 证券首入金案例说明人群、样本量、护栏和扩量条件；后端数据迁移样例可运行。 [首入金 A/B 实验](references/examples/securities_growth.md) · [后端迁移](references/examples/backend_migration.md) · [岗位总览](references/role_catalog.md)
- **面试后续** · 逐题复盘一份带时间戳的长实录，或在新会话里继续原来的复测题。 [实录复盘](references/examples/review_long_transcript_debrief.md) · [跨会话复测](references/examples/practice_first_funding_retest.md)

## 版本、验证与反馈

`v5.0.0` 的七个安装包与 alpha.3 验收包内容逐字节一致。验收覆盖 69 项单测、6 项合成 CLI 检查、13 个 v5 Codex 场景和 3 个 v4 同题对照。WorkBuddy 和 Claude 的客户端运行、真实岗位检索质量及真实作答效果仍需各自验证。工作资料仅在用户指定的范围内读取，模型或宿主如何处理数据取决于其配置。请将个人材料留在自己的面试工作区。 [逐项验收](evals/toolkit/iteration-acceptance.md) · [变更记录](CHANGELOG.md)

[反馈问题或建议](https://github.com/chen3tu/interview-master-skill/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [发布流程](RELEASING.md) · [安全与隐私](SECURITY.md) · [MIT 许可证](LICENSE)
