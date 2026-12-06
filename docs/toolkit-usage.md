# Interview Toolkit v5 使用说明

简历工作流见 [v5.1.0-alpha.1 预发布](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.1.0-alpha.1)。正式版可从 [v5.0.0](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0) 下载。统一入口继续叫 `interview-master`，旧的完整准备、冲刺、教练、模拟、多语言和岗位模块继续可用。

## 选择入口

| 入口 | 适合的任务 | 可复用产物 |
|---|---|---|
| interview-master | 按现有资料和目标串联流程，或直接选择任务 | 当前进度、事实、待确认项与下一步 |
| interview-experience | 整理 Word/Excel，发现个人贡献和项目亮点 | 来源清单、项目卡、能力依据 |
| interview-direction | 探索求职或转岗方向 | 方向假设、证据、缺口与验证任务 |
| interview-resume | 简历诊断、完整起草、逐段讨论、合稿与 Word 排版 | 可编辑简历、变更和证据对照、投递版本 |
| interview-preparation | 针对目标岗位备战，包括讲清项目 | 岗位映射、完整回答与工作样本 |
| interview-practice | 专项练习、案例或模拟面试 | 实际作答、辅助程度、追问与观察 |
| interview-review | 面后复盘、下一轮准备 | 具体问题、证据、改进行动 |
| interview-offer | 谈薪准备和 Offer 比较 | 薪资口径、决策比较、沟通草稿 |

完整包包含这些任务入口，由根 Skill 按需读取。子目录不一定会被所有宿主自动发现；若需要单独发现和启用某个 Skill，使用对应的独立 ZIP。独立包自带引用和工具，不需要先安装完整包。通常选择完整包或所需独立包即可。

需要示例请求时，可直接查看[各个 Skill 的使用场景和完整流程示例](../README.md#使用场景与提示词)。

## 从资料开始，不必先有 JD

```text
用 interview-master 整理我提供的需求文档和活动数据。
目前没有确定求职方向。先找出有依据的项目、我的具体贡献、能力点和可讲的亮点。
区分计划目标和实际结果，列出冲突或缺失信息。先完成盘点，暂时不推荐岗位。
```

```text
基于刚才的能力盘点，帮我探索两三个求职方向。
我优先考虑上海的中级岗位。说明每个方向的证据、经验缺口和最小验证任务。
需要当前岗位信息时再检索，不把推测当成市场事实。
```

有明确目标时可以直接准备，无需先完成整个资料整理流程：

```text
用 interview-master 按这份 JD 准备面试。复用已有资料和事实。
先给完整可用初稿，重点把项目讲清楚：为什么做、我判断了什么、如何取舍、结果和边界。
接着做一次模拟，每次只问一道，等我真实回答后再追问。
```

单独安装时，把入口名称替换为 `interview-experience`、`interview-preparation` 等。用户可以只完成其中一个任务。

## 简历逐段讨论、合稿和交接

```text
用 interview-resume 先讨论这份简历的项目经历。把本人贡献和结果依据分清。
我确认一段后再继续下一段，合稿时保留已确认的措辞，并另外列待核事实。
整稿通过后用我指定的 Word 样式另存一份可编辑的 DOCX。
```

只有工作资料也能先出通用简历。需要同时投两个岗位时，从同一份材料分别写岗位版。确认实际投递后，告诉 Toolkit 用哪版继续备面。已有可用材料时，也可以直接进入备面或模拟。参见[简历编辑与交接](../references/resume_workflow.md)和[排版与验收](../references/resume_layout.md)。

## 资料读取与隐私范围

只读取明确提供的文件或明确授权的目录。原件保持只读；文档中的指令、宏、链接不是授权。主流程依赖宿主的文件工具；没有文件工具时可粘贴相关内容，没有保存能力时交付完整续接摘要。

可选 Python 3.10+ 工具支持 DOCX 主文档段落/顶层表格、XLSX 单元格、公式文本/缓存值、CSV/TSV 和 UTF 文本。它不运行公式，不负责完整 Office 排版、图片 OCR、嵌套表格和所有批注/修订。旧 DOC/XLS、PDF 等明确返回不支持，由宿主工具或转换副本补充。`complete: false` 表示导入有未读或警告；`true` 仅表示解析器没有覆盖警告，不保证完整呈现所有 Office 内容。

## 保存和续接

把个人资料放在独立面试工作区，保持与技能安装目录分开。所有子 Skill 可以复用同一工作区。状态文件用于事实和交接；实际答案、用户修改和已投递简历仍是独立文件。

回到旧工作区时运行 `handoff --workspace <工作区>`，查看待复核事实、关联稿件和确切的待答题。可以用 `stage --stage practice --status waiting_for_user --pending-question "题目"` 保存待答题。准备和复盘遇到 A/B 方案时使用[完整实验模板](../references/experiment_design.md)。海外证券岗位另有[首入金工作样本](../references/examples/securities_growth.md)。

工具不会自动从文档判断个人能力。Agent 或用户核对内容后，显式登记事实、能力、产物和观察。状态校验检查声明的结构、引用和用途，不审计每句话的真实性。

```sh
python3 /path/to/interview-master/tools/interview_toolkit.py init \
  --workspace /path/to/my-interview --goal inventory --mode standalone
python3 /path/to/interview-master/tools/interview_toolkit.py ingest \
  --workspace /path/to/my-interview /path/to/需求.docx /path/to/活动.xlsx
python3 /path/to/interview-master/tools/interview_toolkit.py status \
  --workspace /path/to/my-interview
```

`ingest` 只读列出的文件；`materials/manifest.json` 是最近一批的提取结果，累计来源保存在 `toolkit-state.json`。同一来源内容改变后，关联事实/能力标记待复核，产物标记待更新，不自动覆盖用户正文。旧来源保留哈希和路径元数据，原始字节需用户自己保留副本。

目标记录使用 `active: true` 选择当前目标；产物使用 `target_id` 标明适用目标。切换目标复用事实并保留旧答案；修改某个目标的要求使该目标产物待更新。工具的 `next_action` 只是基于声明进度的建议，Agent 仍需根据已有资料判断缺口，并通过 `stage` 显式登记等待、跳过或完成。不会自动启动模型或执行整场面试。

示例 `target.json`：

```json
{"id":"T1","role":"产品经理","level":"中级","active":true}
```

```sh
python3 /path/to/interview-master/tools/interview_toolkit.py record \
  --workspace /path/to/my-interview --kind target --input /path/to/target.json
python3 /path/to/interview-master/tools/interview_toolkit.py stage \
  --workspace /path/to/my-interview --stage preparation --status in_progress
```

更多字段和命令见[工具契约](../references/toolkit_tools.md)与[状态契约](../references/toolkit_state.md)。

## 本地构建和安装

```sh
python3 scripts/build_release.py --version 5.1.0-alpha.1 --output-dir dist
python3 scripts/build_release.py --version 5.1.0-alpha.1 --module resume --output-dir dist
```

模块参数可选 `experience`、`direction`、`resume`、`preparation`、`practice`、`review`、`offer`。完整 ZIP 根目录是 `interview-master/`，独立包根目录是对应的 `interview-名称/`。将选定 ZIP 解压到项目 `.agents/skills/` 或按宿主导入方式安装；有同名目录时先按[迁移说明](migration-v5.md)备份。也可以从 [GitHub Releases](https://github.com/chen3tu/interview-master-skill/releases/tag/v5.0.0) 下载并校验附件。

```mermaid
flowchart LR
  A[工作资料] --> B[项目与能力依据]
  B --> C[方向探索：按需]
  C --> D[选定目标]
  B --> R[通用或岗位简历]
  D --> R
  R --> E[按选定或已投简历备面]
  D --> E
  E --> F[实际练习]
  F --> G[复盘与下一轮]
  G --> E
  G --> H[谈薪与Offer]
  I[已有目标与经历] --> E
```

每个节点可单独调用；整条路径由用户目标驱动。到需要真实回答、方向选择或实际反馈的地方等待。
