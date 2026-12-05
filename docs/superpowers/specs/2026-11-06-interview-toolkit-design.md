# Interview Toolkit v5 — 升级设计
日期：2026-11-06。基线：bdd624716b2eadac1c23af525eb0140e7d180ed7。
状态：根据用户已确认的需求实施；候选版本，不代表正式发布。

## 用户目标与本次交付
用户要求各 Skill 可独立使用，也能串成 workflow。资料以 Word、Excel、活动数据与需求文档为主。目标明确时直接准备；目标不明确时先盘点能力、再探索方向。核心产物是可溯源的项目、个人贡献、能力依据、讲述和实际训练观察。
交付兼容 interview-master 的完整包，以及六个可单独安装的子 Skill 包；共享规则在源码中只维护一份。保留现有四种模式、多语言、专业模块、即时暂停、谈薪和 Offer。
本轮包括可运行的可选标准库工具、模块指令、共享数据契约、workflow、测试、合成演示、候选 ZIP 和迁移说明。不会自动推送、发布、替用户投递或改变全局已安装 Skill。

## 设计选择
统一入口负责选路、交接和续接；六个任务入口分别是经历盘点、方向探索、完整准备、专项/模拟训练、复盘与继续训练、Offer/谈薪。
源码置于 skills/interview-{experience,direction,preparation,practice,review,offer}/SKILL.md，引用 ../../references/ 的公共规则。
完整包保留 interview-master 根目录；独立包将同一参考树和可选工具复制进各自根目录，并改写入口相对引用，不要求安装其他包。
与增加大量独立仓库相比，这便于共享事实与测试；与继续堆叠单一入口相比，任务边界可单独交付。模块数是本次实现选择，后续可据使用调整。

## 共享状态与证明边界
schema_version=1。JSON 中 sources、projects、facts、capabilities、targets、artifacts、observations 为以稳定 id 为键的对象，workflow 保存 mode、goal、target、stages、current_stage 和更新记录。
事实沿用 confirmed、resume_claim、inference、hypothetical、unknown、conflict 六状态；未知和冲突不默默升级。
来源、个人历史、教学示例、派生答案和实际观察分别存储。确认不等于独立审计，指标计算不证明因果。
事实至少包含 id、text、status、source_ids；confirmed/resume_claim 的历史用途必须有来源。可选 metric 记录分子分母或基线/结果/变化类型，不补造。
能力包含 id、name、fact_ids、scope、assessment（provisional/observed）；observed 必须指向独立实际观察。练过或看到示范不等于独立掌握。
产物包含 id、kind、fact_ids、source_ids、path、status；已完成历史简历/回答只允许使用有依据的 confirmed/resume_claim，未经确认的简历说法保持归属。教学产物可引用显式 hypothetical。
实际观察包含 id、kind、capability_ids、assistance（independent/prompted/demonstrated）、excerpt；不从材料或改进稿伪造实际作答。
源版本或事实变化后，关联产物标 stale，能力标 needs_review；保留用户编辑，不自动重写。工具检查结构、引用、声明用途和算术，不验证未声明文本的语义真伪。

## 可选工具与稳定 API
全部仅用 Python 标准库；宿主仍可自行读写或在聊天交付。
tools/toolkit/materials.py 暴露 extract_material(path, *, source_id=None) -> dict：
path、source_id、sha256、format、status(read/unsupported/error)、segments、warnings、metadata。
segment 至少有 locator、text；XLSX cell 另保留 value、formula、cached_value、cell_type/number_format 等可得字段。源内容只读。
支持 docx 段落/表格、xlsx 工作表/单元格/公式与缓存、UTF-8 CSV/Markdown/TXT；旧 doc/xls/PDF 返回明确 unsupported，由宿主降级。不执行公式、宏、外部链接，不下载内容。ZIP/XML 资源有上限，拒绝危险实体声明；不解压到磁盘。
tools/toolkit/state.py 暴露 new_state(goal='prepare', target=None, mode='workflow')、validate_state(state)->list[str]、load_state(path)、save_state(path,state)、upsert_record(state,kind,record)、register_source(state,source)、set_stage(state,stage,status,reason='')、next_action(state)。
kind 使用 source/project/fact/capability/target/artifact/observation，对应复数容器。修改先验证，失败不污染原状态；原子写入，明确拒绝输入/输出越界及恶意路径。工具不自动推断能力或批准个人主张。
workflow 阶段 inventory/direction/target/preparation/practice/review/offer，状态 pending/in_progress/waiting_for_user/completed/skipped；任意阶段可进入，跳过给理由。已有目标不会强制前置盘点，无目标可独立 inventory，不因缺 JD 阻断。
tools/toolkit/metrics.py 提供 validate_metric(metric)->list[str]，只检查字段齐全的比例和相对/百分点变化，零分母失败、字段不足返回可解释缺口。
tools/interview_toolkit.py 提供 init、ingest、record、stage、status、validate、metrics 命令。工作区在安装包外，用户明确指定；不覆盖已有初始化状态，输入文件永不作为输出。

## workflow 行为
独立调用只完成请求任务并输出可继续用的底稿；完整 workflow 读取已有进度，自动衔接资料充分的步骤。
未知目标：inventory → direction → target → preparation → practice → review → offer；这是建议路径，不是锁定顺序。
明确目标：直接 target/preparation；直接 mock、复盘、谈薪不重启问卷。
缺事实仅暂停受影响主张，其他产物继续。真实用户回答、方向选择和外部面试结果处等待；不会假装全流程自动完成。
交接说明输入来源/版本、已完成与待核、实际观察、当前问题及下一动作。只读环境导出完整摘要，不声称保存。

## 验收与范围
有意义的测试覆盖真实 Office ZIP/XML、位置/公式/缓存保留、非执行与资源限制、原子状态更新、无依据主张、辅助观察、源变更失效、任意阶段进入、CLI 端到端、独立解压包运行和确定性构建。
提示词静态检查仅证明可达性；合成示例与真实子会话行为检查分别记录，未运行的大模型对照和其他宿主不写通过。
旧 v4 测试继续通过。候选版暂定 5.0.0-alpha.1，不宣称已安装或发布。

## 留给实现者的选择
在上述 API 和行为内选择函数拆分、错误文案与合成 fixture。用户未要求 UI、数据库、语音、外部同步或额外第三方依赖，本次不引入。
