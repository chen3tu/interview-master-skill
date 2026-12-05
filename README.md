# Interview Master · 面试工具箱

从工作资料里找到有证据的项目亮点，把经历讲清楚，再用真实作答练习面试。可以用 `interview-master` 串起整个流程，也可以单独使用六个 Skill 中的任意一个。

[English](README.en.md) · [v5 预发布下载](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0-alpha.3) · [使用指南](docs/toolkit-usage.md) · [v4 下载](https://github.com/chen3tu/interview-master-skill/releases/tag/v4.0.0-rc.2)

## 快速开始

1. 在 [v5.0.0-alpha.3](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0-alpha.3) 下载完整包 `interview-master-v5.0.0-alpha.3.zip`，或按下表选一个独立包。已安装 v4 时，先阅读[迁移和回退说明](docs/migration-v5.md)。
2. **Codex** 在面试准备项目的 `.agents/skills/` 解压所选 ZIP，保留整个目录。完整包的入口是 `.agents/skills/interview-master/SKILL.md`。从该项目开新会话，选择项目版 Skill。
3. 输入一个请求。没有 JD 也可以从资料出发。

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
| 按 JD 准备，讲清项目 | [`interview-preparation`](skills/interview-preparation/SKILL.md) | 岗位映射、30／90 秒稿、手机速查、追问 |
| 模拟或补练一项能力 | [`interview-practice`](skills/interview-practice/SKILL.md) | 实际作答、反馈和可续接的复测题 |
| 复盘长实录，准备下一轮 | [`interview-review`](skills/interview-review/SKILL.md) | 逐题复盘、原文出处、改答与行动 |
| 比较 Offer 或练习谈薪 | [`interview-offer`](skills/interview-offer/SKILL.md) | 多年收益情景、条款待核项和谈判练习 |

完整流程可以从工作资料或明确的目标岗位进入。各环节可复用同一面试工作区，来源修订后可查看受影响的事实和讲稿。完整准备、冲刺、教练、模拟四种节奏可按需切换，讲解、示例答案和模拟语言可分别设置。[阶段和续接说明](docs/toolkit-usage.md)

## 看实际交付

- **项目表达** · 同一经历按两个岗位拆成不同重点，附 30／90 秒讲稿与追问。 [项目稿](references/examples/preparation_project.md) · [手机速查](references/examples/preparation_phone.md) · [证据索引](references/examples/preparation_evidence.md)
- **专业实操** · 证券首入金案例说明人群、样本量、护栏和扩量条件；后端数据迁移样例可运行。 [首入金 A/B 实验](references/examples/securities_growth.md) · [后端迁移](references/examples/backend_migration.md) · [岗位总览](references/role_catalog.md)
- **面试后续** · 逐题复盘一份带时间戳的长实录，或在新会话里继续原来的复测题。 [实录复盘](references/examples/review_long_transcript_debrief.md) · [跨会话复测](references/examples/practice_first_funding_retest.md)

## 版本、验证与反馈

`v5.0.0-alpha.3` 是预发布。验收覆盖 69 项单测、6 项合成 CLI 检查、13 个 v5 Codex 场景和 3 个 v4 同题对照。WorkBuddy 和 Claude 的客户端运行、真实岗位检索质量及真实作答效果仍需各自验证。工作资料仅在用户指定的范围内读取，模型或宿主如何处理数据取决于其配置。请将个人材料留在自己的面试工作区。 [逐项验收](evals/toolkit/iteration-acceptance.md) · [变更记录](CHANGELOG.md)

[反馈问题或建议](https://github.com/chen3tu/interview-master-skill/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [发布流程](RELEASING.md) · [安全与隐私](SECURITY.md) · [MIT 许可证](LICENSE)
