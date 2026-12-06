# IdeaNavigator 设计方案 v3

> 代号仍是 IRNS。这份文档取代 v2 档案，按仓库里已经能跑的代码来定边界。
> 产品一句话：把一句模糊的想法收成可验证命题 `(P ∧ A) → Q`，再拆成任务图，并用链式思维标出价值转化卡在哪一态。

v2 把 PostgreSQL、pgvector、Redis、Celery、Docker 写成了当前架构。仓库里没有这些东西。正在跑的产品是单用户的三页签应用：分析对话、任务清单、链式诊断，外加一份 JSON 存档。规则引擎、贝叶斯评估、蒙特卡洛模拟都写在根目录，FastAPI 只在 `/api/ideas` 上接了其中一条内存流水线，页面没有调用它。

v3 的工作是把这两条轨道收成一个 `Project` 聚合，让规则引擎成为 LLM 结果上的确定性交验，让执行数据能回写链式诊断。

---

## 1. 产品范围

一个本地用户，同时只编辑一个项目，可以保存多个项目。

主路径固定为六步，每一步都有落盘后的对象，刷新页面可以回到同一步：

```
录入 → 命题澄清 → 规则校验 → 任务规划 → 执行回写 → 链式诊断
```

三个页签保持不变：分析、任务、诊断。它们读同一个 `Project`，不再各持一份 React state。

适合继续服务的人：要决定一个想法做不做、并把它拆到能动手的人。创业者、独立开发者、给自己排计划的人。

## 2. 代码里已经成立的事实

这些是设计必须接着用的，不另起一套。

| 事实 | 位置 | v3 里的角色 |
|---|---|---|
| 命题对话：阶段 `initial → proposition → variables → verification → complete`，输出 `(P ∧ A) → Q` | `backend/app/core/llm_service.py` 的 `deep_analyze` | 澄清阶段的唯一对话引擎 |
| OpenAI 兼容 LLM 客户端，页面可切换智谱 / DeepSeek / OpenAI / Moonshot / 通义 / 自定义 | 同文件 + `routes.py` 的 `/api/llm/config` | 唯一的出站 LLM 客户端 |
| 链式五态与五操作，以及从命题完成度推导路径状态 | `backend/app/core/chain_thinking.py` | 诊断的事实层；LLM 只写叙述 |
| 六维规则校验：结构、类型、完整、可解、信息、自洽 | `navigator.py` 的 `ValidationEngine` | 规划前的第二道门，不依赖 LLM |
| 关键路径、最早/最晚时间 | `navigator.py` 的 `PathOptimizer` | 吃规范化之后的任务图 |
| 蒙特卡洛工期分布 | `ml_engine.py` 的 `MonteCarloProgressSimulator` | 规划结果上的可选模拟 |
| 三页签界面、设置弹层、PDF 导出 | `frontend/src/components/IdeaNavigator/index.jsx` | 保留交互，改为读写 `Project` |
| 开发代理 `/api` → `localhost:8000`，超时 180 秒 | `frontend/vite.config.js` | 保持 |
| 桌面壳：pywebview + uvicorn `127.0.0.1:18900` | `desktop.py` | 保持，数据文件跟随后端目录 |

根目录的 `llm_service.py` 与 `llm_*_engine.py` 面向 Claude / OpenAI 两个专用客户端，`requirements.txt` 没有对应 SDK，FastAPI 没有引用它们。v3 不把这条线接进请求路径。其中有价值的提示词（六维语义验证、MECE 分解、执行建议、经验提取）在第 4 阶段迁进 `backend/app/core/llm_service.py`，迁完后根目录这些文件退出运行时。

`/api/ideas` 使用进程内的 `IdeaNavigator()`。任务分解是写死的四段模板（验证、准备、交付、迭代），和页面上 LLM 生成的任务不是同一种形状。这条路由在第 1 阶段标为兼容层，页面切到 `/api/projects` 之后删除。

## 3. 必须先合上的断裂

| # | 断裂 | 后果 | v3 的合拢方式 |
|---|---|---|---|
| 1 | 内存中的 `Idea` 与前端 state + JSON 快照各存一份 | 规则引擎的进度和页面进度对不上 | 只有 `Project` |
| 2 | 两套 LLM 客户端 | 根目录引擎无法被当前后端调用 | 只保留 `app.core.llm_service.LLMService` |
| 3 | 规则分解产出固定四任务，LLM 分解产出另一套字段 | `PathOptimizer` 吃不到页面上的任务 | LLM 负责拆解，归一化成 `TaskNode` 后再做关键路径 |
| 4 | 进度只活在组件 state，手动保存才写 JSON | 刷新丢失未保存进度 | 每次回合和进度变更后自动保存 |
| 5 | `pledge` / `identify` 在映射函数里恒为 `not_done` | 诊断在执行之后仍显示没有沉淀 | 事实层读取已完成任务、实际工时和「下一资源」 |
| 6 | `/api/llm/answer-followup` 没有调用方，回答仍走整段 `deep-analyze` | 追问接口是死代码 | 收成 `POST /projects/{id}/turns` |
| 7 | API Key 只写在进程内存 | 重启后端就要重新配置 | 写入 `backend/data/settings.json`，接口不回传明文 |
| 8 | `frontend/src/api/client.js` 只封装没人用的 `/api/ideas` | 页面到处直接 `fetch` | 客户端只谈 `Project` |
| 9 | `IdeaStatus` 没有命题阶段和诊断阶段 | 状态机描述的不是用户看到的流程 | 换成下面的 `ProjectStatus` |

## 4. 聚合根

一个项目是一次想法从录入到执行的全部状态。消息、命题、校验、任务、路径、诊断都挂在它下面。

```text
Project
  id                  8 位短 id，与现有 JSON 兼容
  name                展示名，默认识别自 raw_idea 前 24 字
  raw_idea            用户第一句想法，后续追问不覆盖它
  status              ProjectStatus
  proposition         Proposition | null
  validation          ValidationReport | null
  tasks               TaskNode[]          扁平列表，用 parent_id 表示子任务
  path                ExecutionPath | null
  chain               ChainView | null
  messages            Message[]
  created_at / updated_at
```

LLM 配置不属于项目。项目 JSON 和数据库行里不出现 API Key。

### 4.1 状态

```text
intake → clarifying → proposition_ready → planned → executing → completed
                 ↘ dissolved
        任意非终态 → paused → 回到 paused 之前的状态
```

| 状态 | 进入条件 |
|---|---|
| `intake` | 刚创建，还没有模型回复 |
| `clarifying` | 至少一轮命题分析，`stage != complete` |
| `proposition_ready` | 模型给出 `stage=complete` 且 `is_verifiable=true`，并且规则校验不是 `fail` |
| `dissolved` | 规则校验命题类型为 `unsolvable`，或用户明确放弃 |
| `planned` | 已生成规范化任务图和关键路径 |
| `executing` | 任一任务 `progress > 0` |
| `completed` | 全部叶子任务完成 |
| `paused` | 用户暂停；恢复时回到进入暂停前的状态 |

生成计划的门有两道，两道都过才从 `clarifying` 进入可规划：

1. 模型自称 `stage=complete` 且 `is_verifiable=true`（现有按钮条件）。
2. `ValidationEngine` 对 `formal_proposition`（没有则用 `raw_idea`）的总结果不是 `fail`。

总结果为 `warning` 时允许规划，界面标出警告项。总结果为 `fail` 时默认停住，提供一次显式覆盖「仍要规划」，覆盖写入 `validation.overridden=true`。

### 4.2 命题

沿用 `deep_analyze` 已经稳定的 JSON，收成类型，解析失败时不推进状态。

```text
Proposition
  stage                 initial | proposition | variables | verification | complete
  stage_name            中文阶段名
  progress              0–100
  core_intent
  P, A, Q               string[]
  variables             { name, current_value, target_value, measurable }[]
  verification_method
  formal_proposition
  missing_elements      string[]
  next_question         { question, purpose, expected_type } | null
  is_computable
  is_verifiable
  guidance_message
```

`expected_type` 保持：`condition | action | outcome | metric | verification`。

### 4.3 任务节点

LLM 可以返回宽松字段。写入 `Project` 之前必须经过 `normalize_tasks`：

- `id` 赋为 `T1…Tn`；子任务为 `T3.1`。
- `estimated_hours` 缺失时记 4，并在任务上标 `estimate_defaulted`。
- `risk_level` 缺失时记 0.4。
- `dependencies` 里的名字解析成 id；解析失败的边丢掉，记入 `path.warnings`。
- 出现环时删掉形成环的最后一条边，记入 `path.warnings`。
- 没有任何依赖且任务数大于 1 时，按返回顺序串成链，避免关键路径退化为全并行。

```text
TaskNode
  id, parent_id
  name, description
  phase                  可选，LLM 给了就留
  estimated_hours, actual_hours
  progress               0–1
  status                 pending | in_progress | completed | cancelled
  dependencies           string[]     同级任务 id
  risk_level             0–1
  criteria, outputs      string
  estimate_defaulted     bool
```

`ExecutionPath` 由 `PathOptimizer` 计算：`critical_path`、`total_duration`、`earliest_start/finish`、`latest_start/finish`、`slack`、`risks`、`warnings`。蒙特卡洛在同一响应里给出 `p10 / p50 / p90` 工期，模拟次数 500，与现在 `/api/ideas/{id}/decompose` 的做法一致。输入用规范化后的 `estimated_hours` 和 `risk_level`。

### 4.4 链式诊断：事实与叙述分开

现在的 `map_navigator_to_chain` 在命题层面推断确权、定价、变现，然后把质押和识别写成 `not_done`。LLM 诊断又可以返回另一个 `current_state`，两边会打架。

v3 把链式视图拆成两层：

```text
ChainView
  facts        ChainFacts     纯函数，可单测，LLM 不得改写
  narrative    ChainNarrative | null    模型写的诊断、权力归因、处方
```

`derive_chain_facts(project)` 的判定：

| 操作 | not_done | partial | done |
|---|---|---|---|
| 确权 certify | P、Q 都空 | P / A / Q 至少一项非空，但三项未齐 | P、A、Q 都非空 |
| 定价 price | 没有变量 | 有变量，可衡量的少于 2 个，或缺少目标值 | 至少 2 个变量 `measurable=true` 且有 `target_value` |
| 变现 monetize | 不可验证 | 可验证或可计算，但没有开工任务 | `is_verifiable` 且 `verification_method` 非空，并且至少一个任务 `progress>0` |
| 质押 pledge | 没有已完成任务 | 有完成任务，但没有实际工时或复盘笔记 | 至少一个完成任务带 `actual_hours>0`，且项目有一条 `lesson` |
| 识别 identify | 质押未完成 | 质押为 partial，或 `next_resource` 为空 | 质押为 done，且 `next_resource` 非空 |

`current_state` 取第一条尚未 `done` 的操作的起点态：确权未完成停在资源，定价未完成停在资产，以此类推。五态都 done 时停在资质。跳步检测沿用 `detect_skips`：前面的操作不是 `done`，后面的操作却是 `done` 或 `partial`。

`ChainNarrative` 保持现有提示词的 JSON：`diagnosis`、`power_map`、`skips_analysis`、`prescription`、`risks`、`verification`。提示词里增加一句硬约束：当前态、路径状态、跳步、第一卡点以传入的 `facts` 为准，叙述只解释它们。若模型返回了与 facts 冲突的 `current_state`，服务端丢弃模型的那几个字段。

项目上另外两个与识别有关的字段：

```text
lesson          string    用户在完成任务或诊断页写下的复盘
next_resource   string    下一轮要识别的新资源；空着则识别保持未完成
```

### 4.5 消息

```text
Message
  id, role          user | assistant
  kind              text | proposition | tasks | error
  content           纯文本；结构化消息可为空
  payload           命题或任务快照，便于重绘历史气泡
  created_at
```

## 5. 引擎契约

每个引擎是纯函数或无共享可变状态的对象。编排在 `ProjectService`，路由不直接拼提示词。

| 引擎 | 输入 | 输出 | 是否调用模型 | 失败时 |
|---|---|---|---|---|
| `PropositionEngine` | raw_idea + 历史问答 | `Proposition` | 是，temperature 0.4 | JSON 解析失败则不写 proposition，消息记为 error |
| `ValidationEngine` | formal_proposition 或 raw_idea | 六维报告 | 否 | 无网络依赖 |
| `TaskNormalizer` | LLM 任务数组 | `TaskNode[]` + warnings | 否 | 空数组视为规划失败 |
| `PathOptimizer` | `TaskNode[]` | `ExecutionPath` | 否 | 环已在归一化阶段拆掉 |
| `MonteCarloProgressSimulator` | 任务工时与风险 | p10/p50/p90 | 否 | 模拟失败不影响任务本身 |
| `ChainFacts` | 整个 Project | `ChainFacts` | 否 | 总是可算 |
| `ChainNarrative` | idea 文本 + facts + 任务摘要 | `ChainNarrative` | 是 | facts 仍返回，narrative 标 error |
| `AdviceEngine` | 单个任务 + 可选 blocker + facts | 建议文本 | 是 | 第 4 阶段才接到页面 |

规划的一次调用顺序：`decompose`（现有提示词）→ `normalize_tasks` → `PathOptimizer.optimize` → 蒙特卡洛。三步在同一个请求里完成，只落盘一次。

## 6. HTTP API

前缀 `/api`。新资源是 `/projects`。旧的 `/api/project/save|list|load|delete` 在第 1 阶段改成这些方法的薄包装，请求体字段保持页面现在提交的形状，避免界面和存储一起改。

### 6.1 项目

| 方法 | 路径 | 行为 |
|---|---|---|
| POST | `/projects` | body `{ raw_idea, name? }`，创建 `intake` 项目并返回完整对象 |
| GET | `/projects` | 列表：id、name、status、idea 前 60 字、任务数、是否已有诊断、更新时间 |
| GET | `/projects/{id}` | 完整聚合 |
| PATCH | `/projects/{id}` | 改 name、lesson、next_resource、paused |
| DELETE | `/projects/{id}` | 删除项目及其任务、消息 |

### 6.2 回合与规划

| 方法 | 路径 | 行为 |
|---|---|---|
| POST | `/projects/{id}/turns` | body `{ text }`。第一句写入 `raw_idea`。服务端带历史调用命题引擎，追加两条消息，跑规则校验，更新 status，保存，返回项目 |
| POST | `/projects/{id}/validate` | 只重跑六维校验 |
| POST | `/projects/{id}/plan` | 生成任务图。未就绪且未带 `override=true` 时返回 409 |
| POST | `/projects/{id}/tasks/{taskId}/expand` | 子任务写回，`parent_id` 指向该任务 |
| PATCH | `/projects/{id}/tasks/{taskId}` | body `{ progress, actual_hours?, notes? }`。进度大于 0 且未开始则标 `in_progress`；进度到 1 则完成。随后重算 `ChainFacts` 并保存 |

### 6.3 诊断与建议

| 方法 | 路径 | 行为 |
|---|---|---|
| POST | `/projects/{id}/diagnose` | 先算 facts，再请求叙述。body 可带 `{ mode: "auto" \| "manual", path_status?, current_state?, target_state? }`。manual 时 facts 以用户勾选为准，仍做跳步检测 |
| POST | `/projects/{id}/advice` | 第 4 阶段。body `{ task_id, blocker? }` |

`/llm/providers`、`/llm/status`、`/llm/config`、`/chain-thinking/framework` 保留。

`POST /llm/config` 在连通性探测成功后，把 `api_key`、`base_url`、`model` 写入 `backend/data/settings.json`。`GET /llm/config` 继续只返回 `base_url`、`model`、`has_key`。进程内单例同时更新，当前会话不用重启。

`/llm/deep-analyze`、`/llm/decompose`、`/llm/decompose-task`、`/chain-thinking/*`、`/project/*` 在第 1 阶段保留为包装，响应形状不变。第 2 阶段页面改走 `/projects` 后，这些包装返回 `Deprecation` 响应头，再过一版删除。`/api/ideas` 同样处理。

### 6.4 错误

| 情况 | HTTP | body.detail |
|---|---|---|
| 项目不存在 | 404 | 项目不存在 |
| 未配置 Key | 400 | API Key 未配置 |
| 命题 JSON 无法解析 | 502 | 模型返回无法解析为命题 |
| 规划时命题未就绪且未覆盖 | 409 | 命题尚未通过校验 |
| 上游超时或 4xx/5xx | 502 | 保留上游状态码在 `detail` 里 |

LLM 调用超时与 Vite 代理一致，客户端 180 秒。同步 `httpx` 调用放在线程池里，避免堵住事件循环；这是实现备注，接口形状不变。

## 7. 持久化

单文件 SQLite：`backend/data/ideanavigator.db`。标准库 `sqlite3`，不引入 ORM。WAL 模式。

```sql
CREATE TABLE projects (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  raw_idea TEXT NOT NULL,
  status TEXT NOT NULL,
  lesson TEXT NOT NULL DEFAULT '',
  next_resource TEXT NOT NULL DEFAULT '',
  proposition_json TEXT,
  validation_json TEXT,
  path_json TEXT,
  chain_json TEXT,
  paused_from TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE messages (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  role TEXT NOT NULL,
  kind TEXT NOT NULL,
  content TEXT NOT NULL DEFAULT '',
  payload_json TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE tasks (
  id TEXT NOT NULL,
  project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  parent_id TEXT,
  name TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  estimated_hours REAL NOT NULL,
  actual_hours REAL NOT NULL DEFAULT 0,
  progress REAL NOT NULL DEFAULT 0,
  status TEXT NOT NULL,
  dependencies_json TEXT NOT NULL DEFAULT '[]',
  risk_level REAL NOT NULL DEFAULT 0.4,
  criteria TEXT NOT NULL DEFAULT '',
  sort_order INTEGER NOT NULL,
  PRIMARY KEY (project_id, id)
);
```

启动时如果 `backend/data/projects/*.json` 里的 id 还不在库中，按现有保存格式导入一次：`idea → raw_idea`，`analysis → proposition`，`tasks` 做归一化，`chain_data + llm_diagnosis → chain`。导入成功的文件留在原地，不删除。

`settings.json` 与 `*.db` 加入 `.gitignore`。现有规则已经忽略 `backend/data/projects/*.json`。

桌面模式与开发模式共用这个文件，路径相对 `backend/`。

## 8. 前端

`IdeaNavigatorSystem` 不再用十几份独立 state 拼项目。它持有 `project: Project | null`。三个页签、设置、项目管理都从这里读。

`frontend/src/api/client.js` 成为唯一的 `fetch` 入口，覆盖第 6 节的项目接口和 LLM 配置接口。组件里不再写 URL。

交互差异：

- 发送一句话调用 `POST /projects/{id}/turns`。还没有项目时先 `POST /projects`。
- 回答追问走同一个 turns，不再在浏览器里手工维护 `analysisHistory`。历史以服务端消息为准。
- 任务进度调用 PATCH，返回的项目替换本地项目，诊断页的 facts 跟着变。
- 打开诊断页时，若 `chain.facts` 为空或 `updated_at` 旧于任务变更，自动 `POST .../diagnose`。已有 narrative 时先渲染 facts，叙述区显示上一次结果，用户可重新诊断。
- 项目管理弹层的保存改为给当前项目改名并立即 PATCH；列表来自 `GET /projects`。加载改为 `GET /projects/{id}`。
- 命题卡片上增加六维校验结果。`fail` 时「生成执行计划」改为需要确认的覆盖。
- 任务页在总进度旁边显示关键路径和 p50 工期；没有 path 时只显示任务，不留空图表。

PDF 导出保持在浏览器里用 `html2pdf.js`，不新增服务端渲染。

## 9. 分阶段实施

每一阶段都可以单独合并，前一阶段的接口在下一阶段仍可用。

### 阶段 1 — 一个 Project，自动落盘

- 增加 `Project`、SQLite、`ProjectService`。
- `/api/projects` 可用。
- 旧 `/api/project/*` 改为读写同一张表。
- 设置写入 `settings.json`。
- 启动导入已有 JSON。
- 前端改为持有 `Project`，发送、进度、诊断结果都经保存接口落盘。此阶段可以仍调用现有 LLM 路由，由包装层同步写回 Project。

完成标准：刷新页面后，命题、任务进度、诊断 facts 还在；重启 uvicorn 后 API Key 还在；`GET /llm/config` 看不到 Key。

### 阶段 2 — 规则引擎接到规划结果上

- `POST /plan` 串联归一化、关键路径、蒙特卡洛。
- 每轮 turns 之后跑 `ValidationEngine`。
- 规划门按 4.1 执行。
- 前端客户端切到 `/projects`，页内 `fetch` 移除。
- `/api/ideas` 标废弃。

完成标准：LLM 返回的任务带关键路径；环和缺失工时出现在 `path.warnings`；`fail` 的想法默认不能规划。

### 阶段 3 — 执行回写诊断

- PATCH 任务后重算 facts。
- 复盘笔记和「下一资源」可编辑并参与质押、识别判定。
- 诊断叙述使用 facts，冲突字段丢弃。
- 为 `derive_chain_facts`、`normalize_tasks`、跳步检测补单元测试。

完成标准：完成一个带实际工时的任务并写上 lesson 后，质押从 `not_done` 变为 `done`；填了 `next_resource` 后识别变为 `done`。未执行时这两项保持 `not_done`。

### 阶段 4 — 建议，并收束重复引擎

- `POST /advice` 使用现有 `get_execution_advice` 提示词，任务页对卡住的任务可请求建议。
- 把根目录 LLM 引擎里仍需要的提示词迁入 `app.core.llm_service`。
- 删除 FastAPI 对旧包装路由的注册。根目录 `llm_*.py` 退出导入路径。`navigator.py` 里的 `LLMEnhancedIdeaNavigator` 一并退出，规则类 `ValidationEngine`、`PathOptimizer`、`ExecutionTracker` 留在可导入模块中（可挪到 `backend/app/core/`，对外行为不变）。

完成标准：后端进程不再导入根目录 `llm_service.py`；建议请求走同一把 API Key。

## 10. 范围之外

下面这些出现在 v2 档案里。v3 不设计它们的表、接口和界面，避免方案再次超前于单用户产品：

- 多用户、账号、权限
- PostgreSQL、pgvector、Redis、Celery、Docker Compose 作为运行要求
- 历史项目向量检索、行业基准、相似项目推荐
- 挣值分析、燃尽图、What-if、敏感性龙卷风图
- 甘特图作为独立交付（关键路径的时间字段已经够任务页使用）
- 知识库模板市场、警报状态机的确认/解决流

若以后项目数量多到需要对照历史，再在 `projects` 上加只读统计，而不是先上向量库。

## 11. 验收

从空数据目录开始：

1. 配置一个 OpenAI 兼容 Key，重启后端，`/api/llm/status` 仍为 `connected`，响应体没有 Key。
2. 输入「我想在 6 个月内做出一个有 10 个付费用户的库存工具」，多轮回答直到命题完成。
3. 六维校验展示在命题卡片上。若结果为 `fail`，规划按钮要求确认。
4. 生成计划后能看到任务、关键路径和 p50 工期。把一个任务进度拖到 100% 并填写实际工时，刷新后进度仍在。
5. 打开诊断，确权/定价随命题变化；未完成任务时质押与识别为 `not_done`。补上 lesson 和 next_resource 后，这两项变为 `done`，叙述里的当前态与 facts 一致。
6. 已有的 `backend/data/projects/*.json` 在首次启动后出现在项目列表里。

测试落在 `backend/tests/`：归一化、六维校验对固定例句、链式事实表、JSON 导入。LLM 调用用假的 `LLMService.chat`，不访问外网。

## 12. 文件布局（阶段 4 结束时）

```text
backend/app/core/project.py        Project 及子结构
backend/app/core/store.py          SQLite
backend/app/core/service.py        编排：回合、规划、诊断
backend/app/core/normalize.py      任务归一化
backend/app/core/chain_thinking.py 事实层 + 叙述
backend/app/core/llm_service.py    唯一 LLM 客户端与提示词
backend/app/core/validate.py       从 navigator.ValidationEngine 迁入
backend/app/core/path.py           从 navigator.PathOptimizer 迁入
backend/app/api/routes.py          /projects 与保留的配置路由
backend/data/ideanavigator.db      运行时生成
backend/data/settings.json         运行时生成，git 忽略
frontend/src/api/client.js         唯一 HTTP 客户端
frontend/src/components/IdeaNavigator/index.jsx
```

根目录 `ml_engine.py` 的蒙特卡洛类在阶段 2 由 `service.py` 导入。贝叶斯模型与历史学习器留在文件里，v3 的请求路径不调用它们。
