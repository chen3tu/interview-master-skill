# Changelog

## v5.1.0-alpha.1 (2026-12-06) — prerelease

- Add Interview Resume to the combined workflow and as a standalone download. Diagnose or edit a résumé, assemble confirmed sections, and create role-specific drafts from shared evidence.
- Export editable Word files with a built-in single-column layout or supported settings from a simple DOCX template.
- Preserve submitted snapshots and use a selected résumé revision for preparation. Keep each target and round's pending retest independently resumable.
- See the [candidate acceptance report](evals/toolkit/resume-acceptance.md) for package, Codex, and document verification.

## v5.0.0 (2026-12-05)

- Publish the v5 workflow and six standalone Skills for experience, direction, preparation, practice, review, and offers.
- Add copyable prompts for all six Skills and two end-to-end workflows to both READMEs.
- The seven release ZIPs match the tested alpha.3 ZIPs byte for byte. See the [acceptance report](evals/toolkit/iteration-acceptance.md) for Codex coverage and verification limits.

## v5.0.0-alpha.3 — prerelease

- Audit consequential historical claims against source positions and the exact text version. Keep unaudited legacy history available for review.
- Group sources by project, register renamed revisions explicitly, and preview affected records without overwriting candidate artifacts.
- Add aligned A/B enrollment, sample and rollout decisions, a source-linked backend exercise, role-specific project narratives, and research cards.
- Add timestamped long-interview debriefs, resumable independent retests, three preparation views, evidence-based direction choices, and multi-year offer comparisons with negotiation practice.
- Freeze a synthetic host regression suite covering standalone and full workflow entry points.

## v5.0.0-alpha.2 (2026-11-26) — local candidate

- Require complete A/B designs in worked answers, including aligned baselines, enrollment and maturity, measurable guardrails, economics and a rollout decision.
- Add a securities growth role guide and a worked onboarding, funding and platform sample.
- Add changed-constraint retests after coaching. Preserve an exact pending question and read-only correction context across sessions.
- Clarify evidence wording for observational differences, career-direction trial tasks and first-year versus recurring compensation decisions.

## v5.0.0-alpha.1 (2026-11-06) — local candidate, unreleased

- Kept the interview-master entry and v4 modes, languages, role samples, pause/resume and offer guidance.
- Added six independent task entries and a shared workflow for experience inventory, direction, preparation, practice, review and offers.
- Added work-document provenance, contribution/metric boundaries, capability evidence and project-expression guidance, without requiring a target JD for inventory.
- Added optional Python standard-library DOCX/XLSX/CSV/text extraction, declared metric checks, versioned records, scoped target outputs and resumable stage tracking.
- Source/fact/target corrections flag affected records or outputs; actual independent observations remain separate from demonstrations.
- Added deterministic full/standalone ZIP builds, package dependency checks, synthetic integration and migration/usage documents.
- Structural/script validation is separate from new model-behavior validation. See the candidate report; no remote publication or global installation occurred.

## v4.0.0-rc.2 (2026-10-20) — maintainer-accepted prerelease

- Clarified host-neutral Agent Skills packaging and reference resolution across Codex, WorkBuddy and Claude.
- Replaced the Claude-only release gate with user-requested live Codex acceptance; other hosts retain explicit untested status.
- Added platform installation guidance, capability-change explanation and evidence-linked Chinese/English README redesign.
- Maintainer accepted the Codex-tested candidate and authorized GitHub publication on 2026-10-20. Runtime payload is unchanged from the accepted ZIP.
- Added fixed-version installation/download links, real output previews, live CI status, and a cross-agent repository description.

## v4.0.0-rc.1 (Unreleased)

- Configurable sprint, complete, coaching and mock modes; usable drafts before consolidated fact checks.
- Evidence states, résumé-version boundaries and incremental continuation.
- JD-to-task-to-question mapping with spoken answers, teaching and follow-ups.
- Six professional directions with backend, frontend, mobile and AI application specialties and original synthetic work samples.
- Adaptive pressure, immediate pause, observation coverage and non-duplicated evidence.
- Multilingual coaching, answers and mocks; separate language preferences from hiring market.
- English and Chinese documentation; additional-language scenarios with explicit validation limits.
- Runtime reference reachability and release-boundary checks; retained reproducible ZIP packaging.
- Corrected the legacy salary example: 18,000 × (16 + 2) = 324,000, with conditional bonus separated from guaranteed pay.

The rc.1 section records development history. The accepted rc.2 remains a prerelease; see the validation report for actual execution and host coverage.

## v3.0.0 (2026-04-06) — 公司调研 + 面经搜索 + 遗漏项审查 + 深度答案 + 模拟面试

### 新增

- **阶段一：公司全景调研** — 拿到公司名称后必须用 web_search 做七维度调研（基本面→战略定位→目标部门→产品与用户→竞争格局→企业文化→近期动态），输出结构化调研报告，跳阶段用户获得精简版调研
- **3.0 面经搜索与真题采集** — 在能力域拆解之前，先搜索小红书/牛客/脉脉/知乎等渠道的真实面经，面经真题纳入题目池标注"真题"，搜不到明确标注"预测题"
- **3.1 能力域拆解** — 基于 JD + 公司调研动态识别 4-6 个核心能力域，每域 2-3 道高概率题，标注考察能力、出题理由、匹配经历
- **3.2 能力-经历匹配矩阵** — 弹药盘点：每个能力域评匹配强度（★1-5），弱项给出四种应对策略（迁移/方法论补位/坦诚+学习路径/引导转移）
- **3.2.5 故事弹药库** — 盘点 3-5 个核心故事，多面体拆解（同一故事从增长/数据/协作/困难等角度讲），生成故事-问题映射矩阵，多轮面试分配建议
- **3.3 深度答案稿** — 每题输出完整答案稿含时间标注（开场15秒→背景20秒→核心行动60-90秒→结果20秒→升华15秒）+ 具体话术 + 追问预判 3-5 个方向
- **Step 5.5 遗漏项审查** — 答案准备后自动触发面试官挑刺模式，五维审查：数据口径、业务逻辑、指标计算、角色边界、业务细节，产出风险评级和面试前必做清单
- **3.5 自我介绍独立模块** — 三版本（30秒/1分钟/3分钟），结合 JD 定制，教"埋钩子"技巧引导面试官追问
- **模拟面试模式** — Claude 扮演面试官完整模拟一场面试，退出后进入教练复盘（评分+风险点+改进建议）
- **面试当天实战指南** — 四大临场场景应对：不会的题、压力面、时间失控、冷场沉默

### 新增文件

- `references/company_research_guide.md` — 公司全景调研七维度指南 + 输出格式 + 精简版调研
- `references/competency_answer_template.md` — 能力域拆解参考 + 匹配矩阵模板 + 深度答案稿模板 + 质量检查清单
- `references/interview_advanced_guide.md` — 面经搜索策略 + 遗漏项审查框架 + 故事弹药库 + 自我介绍准备 + 面试当天实战

### 变更

- 阶段一从"目标岗位分析"升级为"目标岗位分析 + 公司全景调研"
- 阶段三从通用题库模式重构为"能力域映射 + 面经真题 + 深度答案稿 + 遗漏项审查"完整链路
- 快速补课机制新增：跳阶段用户也必须获得精简版公司调研
- 文档沉淀新增"故事弹药库"交付物，速查卡新增"面试前必做清单"
- 阶段入口新增"模拟面试"和"面试当天"两个快捷入口
- 主动提醒时机新增故事弹药库和模拟面试提议

## v2.1.0 (2026-03-27) — 业务判断 + 面试官审查 + 方法论复用

### 新增

- **贯穿机制A：面试官审查** — 每阶段完成后自动切换面试官人格审查准备内容，输出候选人排位、风险点（含出现概率）、追问模拟、通过判定
- **贯穿机制B：方法论复用引导** — 检测到跨行业/跨场景经历时，在阶段一/二/三贯穿引导用户提炼可迁移方法论
- **贯穿机制C：Web研究辅助** — "先问再搜"策略，先了解用户对目标公司的认知深度，不足时再用搜索补充
- **阶段四：业务判断与数据实战准备** — 新增独立阶段，覆盖业务判断题（增长机会、第一个月做什么）和数据概念实战题（指标归因、AB测试实战、监控体系搭建、增长方案设计）
- **转型叙事模板** — 条件触发，检测到乙方→甲方、子公司→平台方等场景时自动引导准备转型叙事

### 变更

- 阶段重编号：原四→五，原五→六，原六→七
- 文档沉淀新增"业务判断与数据速查卡"文档类型
- description 增加"业务判断题""数据拆解"触发关键词

## v2.0.0 (2025-03) — 全面重构

- 从零重写 SKILL.md，建立七阶段完整流程
- 新增岗位识别机制和角色分化参考文件
- 新增 AI 面试专项准备
- 新增文档沉淀机制
- 新增灵活阶段选择和快速补课机制
