下面是一份“可执行工程级”的 PRD（含 Neo4j 图模型设计、Cypher 种子数据、FastAPI + neomodel OGM 方案、Impact Analysis 对话与渲染方案、Intent Registry/Orchestrator 规则、以及 backend/frontend 目录与各自 README）。

---

# PRD：Data Model Impact Analysis（Chat + Hybrid UI + Neo4j）

## 0. 摘要

用户在前端 **Ant Design X** 聊天界面中输入“想查找 data model 的 impact analysis”，系统以 **Hybrid UI（XMarkdown 自定义组件）** 分两步收集参数：

1. 输入 `fieldName`（文本框）
2. 由于同一 `fieldName` 可能对应多个 Data Model，返回候选列表（下拉/列表），用户选择具体 `modelId`
   随后系统从 Neo4j 拉取该 Data Model 的上下游影响图（lineage subgraph），在前端展示“图（SVG/图片）+ 表格/列表 + LLM 总结”。

后端：Python >3.10 + FastAPI，Neo4j OGM 使用 **neomodel**（Python 3.10+，支持 Neo4j 5.x/4.4 等）。 ([PyPI][1])
LLM：使用 **Ollama 最新 OpenAI-Compatible HTTP API** 做意图路由与总结（禁止 OpenAI SDK，必须直接 HTTP 请求，便于未来替换 LLM Provider）。

---

## 1. 背景与目标

### 1.1 背景问题

* 传统页面查询能查“data model 列表”，但 impact analysis（影响分析）更适合用图结构表达：某个 data model 改动会影响哪些下游/上游 model、路径、指令（directive）等。
* 用户希望用自然语言触发分析，而不是手动拼查询。

### 1.2 目标（Goals）

* **G1**：聊天触发 impact analysis，2 步收集参数并返回可视化图 + 总结。
* **G2**：Neo4j 中建模 DataModel 与 Transformation，支持图查询与路径遍历。
* **G3**：LLM 只做（1）意图路由（2）基于图数据的总结；业务规则与 UI 流程由后端状态机驱动。
* **G4**：工程可启动、可扩展，支持后续替换 LLM API、扩展更多意图。

### 1.3 非目标（Non-Goals）

* v1 不做复杂权限体系/多租户
* v1 不做自然语言自动推断 `modelId`（仍按“fieldName -> 列表 -> 选择”）
* v1 不做 Neo4j Bloom 的导出集成（用后端渲染 SVG/前端图组件展示）

---

## 2. 用户流程（User Flow）

### 2.1 主流程：Impact Analysis

1. 用户输入：**“想查找一下 data model 的 impact analysis”**
2. Assistant 返回：**fieldName 输入框（XMarkdown -> `<x-input>`）**
3. 用户提交 fieldName，例如 `customer_id`
4. 后端查询 Neo4j：按 fieldName 找到多个 DataModel 候选
5. Assistant 返回：候选列表（XMarkdown -> `<x-select>` / `<x-list>`），展示 `modelId + name + fieldName`
6. 用户选择具体 `modelId`
7. 后端：

   * 查询 Neo4j：拉取该 model 的影响子图（下游为主，可选上游）
   * 生成 SVG（或返回 nodes/edges 由前端绘制）
   * 把图结构数据整理成精简 JSON 给 LLM 总结
8. Assistant 返回：

   * 图：`<x-graph data-src="/api/impact-analysis/{id}/graph.svg" />`
   * 表格/列表：下游影响清单
   * LLM 总结：影响范围、关键路径、directive 分布等

---

## 3. Neo4j 图模型设计（可落地）

### 3.1 节点（Nodes）

#### `:DataModel`

* `model_id`（string，唯一标识，强约束）
* `field_name`（string，可重复）
* `name`（string）

#### `:Transformation`

* `transformation_id`（string，唯一标识）
* `directive`（boolean）
* `source_model_id`（string，用于冗余记录/排查，真实关系仍以图边为准）
* `target_model_id`（string）

> 说明：你要求 Transformation 节点“有 source model id / target model id，并连接到 DataModel 节点”，这里同时满足“属性记录 + 关系连接”。

### 3.2 关系（Relationships）

* `(source:DataModel)-[:HAS_SOURCE]->(t:Transformation)`
* `(t:Transformation)-[:HAS_TARGET]->(target:DataModel)`

#### 可选优化（强烈建议）：派生一条直连关系便于路径遍历

* `(source)-[:TRANSFORMS_TO {transformation_id, directive}]->(target)`

理由：

* Impact analysis 通常要做 *N 跳* 下游/上游遍历，Cypher 对“节点-节点直连关系”更友好；
* Transformation 节点保留满足你的建模要求，`TRANSFORMS_TO` 用于查询优化与渲染简化（写入时同步创建，避免查询时复杂拼接）。

---

## 4. Neo4j 约束/索引与建库 Cypher

### 4.1 约束与索引

```cypher
// 唯一约束
CREATE CONSTRAINT data_model_model_id_unique IF NOT EXISTS
FOR (m:DataModel) REQUIRE m.model_id IS UNIQUE;

CREATE CONSTRAINT transformation_id_unique IF NOT EXISTS
FOR (t:Transformation) REQUIRE t.transformation_id IS UNIQUE;

// 常用索引：按 field_name 查候选
CREATE INDEX data_model_field_name_idx IF NOT EXISTS
FOR (m:DataModel) ON (m.field_name);
```

### 4.2 生成“几百条”种子数据（可直接执行的 Cypher）

> 下面示例：创建 300 个 DataModel、600 条 Transformation（含直连 `TRANSFORMS_TO`）。你可以按需改范围。

```cypher
// ---------- 1) DataModel ----------
UNWIND range(1, 300) AS i
CREATE (:DataModel {
  model_id: "DM" + toString(i),
  field_name: "field_" + toString(i % 40),   // 制造重复 field_name
  name: "Data Model " + toString(i)
});

// ---------- 2) Transformation + 关系 ----------
UNWIND range(1, 600) AS i
WITH i,
     1 + (i % 300) AS sIdx,
     1 + ((i * 7) % 300) AS tIdx,
     (i % 2 = 0) AS directive
WITH i, sIdx,
     CASE WHEN tIdx = sIdx THEN (1 + ((i * 11) % 300)) ELSE tIdx END AS tIdx,
     directive
WITH i,
     "TR" + toString(i) AS tr_id,
     "DM" + toString(sIdx) AS source_id,
     "DM" + toString(tIdx) AS target_id,
     directive
MATCH (s:DataModel {model_id: source_id})
MATCH (t:DataModel {model_id: target_id})
CREATE (tr:Transformation {
  transformation_id: tr_id,
  directive: directive,
  source_model_id: source_id,
  target_model_id: target_id
})
CREATE (s)-[:HAS_SOURCE]->(tr)
CREATE (tr)-[:HAS_TARGET]->(t)
CREATE (s)-[:TRANSFORMS_TO {transformation_id: tr_id, directive: directive}]->(t);
```

---

## 5. Impact Analysis 图查询（Neo4j Cypher）

### 5.1 按 fieldName 查候选 DataModel 列表

```cypher
MATCH (m:DataModel)
WHERE toLower(m.field_name) = toLower($field_name)
RETURN m.model_id AS model_id, m.field_name AS field_name, m.name AS name
ORDER BY m.model_id
LIMIT $limit;
```

### 5.2 下游影响子图（推荐用 `TRANSFORMS_TO`）

**返回 nodes + edges（便于后端渲染 & LLM 总结）**

```cypher
MATCH (start:DataModel {model_id: $model_id})
CALL {
  WITH start
  MATCH p=(start)-[:TRANSFORMS_TO*1..$max_depth]->(n:DataModel)
  RETURN collect(p) AS paths
}
WITH start, paths
UNWIND paths AS p
UNWIND nodes(p) AS ns
WITH start, collect(DISTINCT ns) AS nodes, paths
UNWIND paths AS p
UNWIND relationships(p) AS rs
WITH start, nodes, collect(DISTINCT rs) AS rels
RETURN
  start.model_id AS start_model_id,
  [n IN nodes | {model_id: n.model_id, field_name: n.field_name, name: n.name}] AS nodes,
  [r IN rels | {from: startNode(r).model_id, to: endNode(r).model_id, directive: r.directive, transformation_id: r.transformation_id}] AS edges;
```

### 5.3 上游影响（可选）

把方向改为 `<-[:TRANSFORMS_TO*..]-` 即可；也可以同时取 upstream/downstream 两张图。

---

## 6. 图“图片”的展示方案（满足“从 Neo4j 拿图并展示”）

Neo4j 本身不把“图片”存成数据；“从 Neo4j 拿出来展示”在工程上通常做成：

* 从 Neo4j 查询 **子图数据（nodes/edges）**
* 后端生成 **SVG/PNG** 或前端根据 nodes/edges 渲染

### 6.1 推荐方案：后端渲染 SVG（Graphviz）

* 后端把 nodes/edges 转成 DOT
* 使用 `graphviz` 生成 SVG（Graphviz 支持 SVG 输出格式） ([Graphviz][2])
* 前端 `<x-graph>` 组件用 `<img src="...svg">` 或直接 inline svg 显示

> 优点：前端实现简单、无需额外图引擎；输出稳定，可缓存。

### 6.2 备选方案：前端渲染图（React Flow / Vis 等）

* 后端直接返回 nodes/edges JSON
* 前端 `<x-graph>` 内部用图组件库绘制

> 优点：交互更强（拖拽、hover、过滤）；缺点：引入图形库和布局算法。

本 PRD v1 默认走 **6.1 后端 SVG**（简单可落地）。

---

## 7. LLM：Intent Registry + Orchestrator（工程级补全）

### 7.1 Intent Registry（配置驱动）

建议存为 `backend/app/orchestrator/intent_registry.yaml`：

```yaml
intents:
  - id: impact_analysis_data_model
    match_phrases:
      - "impact analysis"
      - "影响分析"
      - "影响范围"
      - "血缘"
      - "lineage"
    slots:
      - name: field_name
        type: string
        required: true
        ui:
          component: x-input
          label: "Data Model fieldName"
          placeholder: "例如：customer_id"
      - name: model_id
        type: string
        required: true
        ui:
          component: x-select
          label: "请选择具体 Data Model"
          options_source: "neo4j:data_model_by_field_name"  # 表示由后端查询生成
    action:
      type: neo4j_impact_analysis
      max_depth_default: 4
    summary:
      llm: true
```

（你之前的“data model 列表查询”intent 也可以保留在同一 registry 里）

### 7.2 Orchestrator 规则（状态机，强制两步向导）

每个会话保存：

* `conversation_id`
* `intent_id`
* `step`：`ASK_FIELD_NAME` → `ASK_MODEL_ID` → `DONE`
* `slots`：`field_name`, `model_id`
* `last_candidates`：候选列表（用于 UI 提交校验、避免越权/注入）

**规则：**

1. **用户消息**进入 → 先做“路由”

2. 命中 `impact_analysis_data_model`：

   * 若 `field_name` 未填：返回 `<x-input>`（ASK_FIELD_NAME）
   * 若已填但 `model_id` 未选：

     * Neo4j 查候选列表
     * 返回 `<x-select>`（ASK_MODEL_ID）
   * 若两者都有：执行 impact analysis action

3. **UI 提交事件**进入：

   * `key=field_name`：写入 slots，step→ASK_MODEL_ID，并立即返回候选 `<x-select>`
   * `key=model_id`：校验是否在候选内，通过则执行 action

### 7.3 LLM 在哪里用（最小可靠闭环）

* **LLM 路由**：把用户自然语言归类到 intent（impact analysis / 其他）
* **LLM 总结**：把图数据摘要给 LLM 生成可读总结（Markdown）

> 注意：UI 和状态机不要交给 LLM 生成，避免不稳定；xmarkdown 由后端模板生成。

### 7.4 LLM HTTP 调用（Ollama OpenAI-Compatible，禁止 SDK）

后端统一封装一个 `OllamaClient`：

* `POST {OLLAMA_BASE_URL}/v1/chat/completions`
* JSON mode：要求严格输出（路由用 JSON；总结用 Markdown 也可）

**路由 Prompt（示例）**
System：

* “你是意图路由器，只输出 JSON：{intent, confidence} …”
  User：
* 用户原话

**总结 Prompt（示例）**
System：

* “你是数据血缘分析师，请基于输入的图结构，输出：影响范围概览、下游分层（按 hop）、directive true/false 说明、潜在风险点。用 Markdown。”

输入给 LLM 的图结构建议压缩：

* root model
* downstream nodes（含 hop）
* edges（from/to/directive）
* stats（节点数、边数、最大深度、directive 分布）

---

## 8. 后端（FastAPI + Neo4j OGM）设计

### 8.1 技术栈

* Python > 3.10
* FastAPI
* Neo4j + neomodel（OGM，支持 Python 3.10+） ([PyPI][1])
* （可选）Graphviz：用于生成 SVG（建议）

### 8.2 neomodel 对象模型（OGM）

> neomodel 支持用 `StructuredNode` 建模节点；关系属性可用 `StructuredRel`（本项目把 directive 放在节点/直连关系上即可）。 ([neomodel.readthedocs.io][3])

示例（建议放 `backend/app/neo4j/models.py`）：

```python
from neomodel import (
    StructuredNode, StructuredRel,
    StringProperty, BooleanProperty,
    RelationshipTo, RelationshipFrom
)

class DataModel(StructuredNode):
    model_id = StringProperty(unique_index=True, required=True)
    field_name = StringProperty(index=True, required=True)
    name = StringProperty(required=True)

    # 可选：直连关系便于遍历
    transforms_to = RelationshipTo("DataModel", "TRANSFORMS_TO", model=None)

    has_source = RelationshipTo("Transformation", "HAS_SOURCE")

class Transformation(StructuredNode):
    transformation_id = StringProperty(unique_index=True, required=True)
    directive = BooleanProperty(required=True)
    source_model_id = StringProperty(required=True)
    target_model_id = StringProperty(required=True)

    has_target = RelationshipTo("DataModel", "HAS_TARGET")
```

> 说明：如果你希望 `TRANSFORMS_TO` 也带属性（directive / transformation_id），可以用 `StructuredRel` 建关系模型，这就是 neomodel 的标准做法。 ([neomodel.readthedocs.io][3])

### 8.3 后端 API（建议）

* `POST /api/chat/events`

  * type = `user_message` | `ui_submit`
* `GET /api/impact-analysis/{conversation_id}/graph.svg`

  * 返回 SVG（image/svg+xml），内部从缓存/临时存储取上一次生成的 SVG
* （可选）`GET /api/impact-analysis/{conversation_id}/graph.json`

  * 返回 nodes/edges 给前端做交互图

---

## 9. 前端（Ant Design X）设计

### 9.1 XMarkdown 自定义组件清单

* `<x-input>`：文本输入 + 提交按钮（提交后发送 ui_submit）
* `<x-select>`：候选列表选择 + 提交按钮（提交后发送 ui_submit）
* `<x-graph>`：展示后端 SVG（img 或 inline）
* `<x-table>`（可选）：展示下游列表/统计

### 9.2 对话消息契约（示例）

**消息 1：fieldName 输入**

```md
请输入要分析的 Data Model fieldName：

<x-input
  data-key="field_name"
  data-label="fieldName"
  data-placeholder="例如：customer_id"
  data-submit-text="下一步">
</x-input>
```

**消息 2：候选列表**

```md
找到多个同名 fieldName 的 Data Model，请选择一个：

<x-select
  data-key="model_id"
  data-label="DataModel"
  data-options='[
    {"label":"DM12 | Data Model 12 | field_12","value":"DM12"},
    {"label":"DM52 | Data Model 52 | field_12","value":"DM52"}
  ]'
  data-submit-text="开始分析">
</x-select>
```

**消息 3：图 + 总结**

```md
下游影响分析图（深度 4）：

<x-graph data-src="/api/impact-analysis/{{conversation_id}}/graph.svg"></x-graph>

下游影响清单（示例）：
| model_id | field_name | name |
|---|---|---|
| DM88 | field_8 | Data Model 88 |
| DM102 | field_22 | Data Model 102 |

**总结：**
- ...
```

---

## 10. 数据生成与导入策略

### 10.1 交付要求

* 提供一份可执行的 `seed.cypher`（上面第 4.2 已给）
* 提供一个 Python 脚本生成/覆盖 `seed.cypher`（可选参数：数量、field_name 分布、边密度）

### 10.2 推荐做法

* `backend/scripts/generate_seed.py` 输出 `backend/scripts/seed.cypher`
* README 中提供：

  * neo4j-shell / cypher-shell 导入方式
  * 或在后端启动时检测为空库自动导入（v1 可选）

---

## 11. 工程目录结构（必须满足 backend / frontend 两个文件夹）

建议目录（你可以直接照此初始化仓库）：

```
project-root/
  backend/
    app/
      main.py
      config.py
      orchestrator/
        intent_registry.yaml
        registry.py
        state_machine.py
        handlers.py
      llm/
        ollama_client.py
        prompts.py
      neo4j/
        models.py
        repositories.py
      services/
        impact_analysis.py
        graph_render.py
      templates/
        xmd.py
    scripts/
      seed.cypher
      generate_seed.py
    requirements.txt
    README.md

  frontend/
    src/
      app.tsx
      api/client.ts
      chat/
        ChatPage.tsx
        xmarkdown/
          renderer.tsx
          components/
            XInput.tsx
            XSelect.tsx
            XGraph.tsx
            XTable.tsx
    package.json
    README.md
```

---

## 12. README（分别放到 backend / frontend 文件夹）

下面两段内容你可以直接保存为对应文件。

### backend/README.md

先给一份可直接复制的版本：

# Backend（FastAPI + Neo4j + Ollama）

## 1. 环境要求

* Python >= 3.11（满足 “>3.10”）
* Neo4j 5.x（本地或 Docker）
* Ollama（本地服务，OpenAI-compatible endpoint）
* 可选：Graphviz（用于生成 SVG 图）

## 2. 安装依赖

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. 配置环境变量

新建 `.env`（或用系统环境变量）：

* `NEO4J_URI=bolt://localhost:7687`
* `NEO4J_USER=neo4j`
* `NEO4J_PASSWORD=your_password`
* `OLLAMA_BASE_URL=http://localhost:11434`
* `OLLAMA_MODEL=qwen2.5:latest`（示例，可换）
* `MAX_DEPTH=4`

## 4. 初始化 Neo4j 数据（种子数据）

### 方式 A：用 cypher-shell 导入

把 `backend/scripts/seed.cypher` 导入：

```bash
cypher-shell -a bolt://localhost:7687 -u neo4j -p your_password -f scripts/seed.cypher
```

### 方式 B：生成 seed.cypher（可选脚本）

```bash
python scripts/generate_seed.py --models 300 --transformations 600 --field-mod 40
```

## 5. 启动服务

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

启动后：

* POST `http://localhost:8000/api/chat/events`
* GET  `http://localhost:8000/api/impact-analysis/{conversation_id}/graph.svg`

## 6. 常见问题

* 若 Neo4j 为空/没导入数据：候选列表会为空，请先导入 seed。
* 若图太大：调小 MAX_DEPTH 或在服务端做边数上限截断。

### frontend/README.md

# Frontend（Ant Design X）

## 1. 环境要求

* Node.js >= 18
* pnpm（推荐）或 npm/yarn

## 2. 安装依赖并启动

```bash
cd frontend
pnpm install
pnpm dev
```

## 3. 配置后端地址

在 `src/api/client.ts`（或 `.env`）配置：

* `VITE_BACKEND_BASE_URL=http://localhost:8000`

## 4. 功能说明

* 进入聊天页后，输入：`想查找一下 data model 的 impact analysis`
* 系统会弹出：

  1. fieldName 输入框
  2. 候选 DataModel 选择列表
  3. 影响分析图（SVG）+ 清单 + 总结

## 5. 开发要点

* XMarkdown 渲染器注册自定义组件：

  * `x-input`, `x-select`, `x-graph`, `x-table`
* 组件提交时统一调用后端：

  * POST `/api/chat/events`

---

## 13. 你要的“可执行工程级”补全：核心实现清单（落地优先级）

### P0（必须）

* Neo4j schema + seed.cypher 可导入
* FastAPI `/api/chat/events` + 对话状态机
* Neo4j 查询：fieldName 候选、impact 子图
* Graphviz 生成 SVG + `/graph.svg` 返回
* 前端 XMarkdown 自定义组件：x-input / x-select / x-graph
* LLM：路由 + 总结（HTTP 直连 Ollama）

### P1（建议）

* 缓存：同一 model_id 的图与总结结果缓存（按 max_depth）
* 下游/上游切换（UI 给 toggle）
* 图过大自动截断：限制边数/节点数，提示用户缩小深度

---

## 14. 我已经按你的需求做了关键取舍（避免踩坑）

* **两步向导**不交给 LLM：由后端状态机保证稳定（你要求先 fieldName 再选择 model）。
* “从 Neo4j 拿图图片”用 **后端渲染 SVG** 实现：Neo4j 负责数据，图片由服务生成更可控。
* 仍保留 Transformation 节点满足你的图模型要求，同时加 `TRANSFORMS_TO` 直连边让 impact analysis 查询/遍历更简单更快。

---

如果你希望我进一步把“backend/app 下每个文件的代码骨架（可直接跑通）”也写出来（包括：FastAPI 路由、neomodel 初始化、Cypher 查询封装、Graphviz 渲染函数、Ollama HTTP client 以及 prompts），我可以在下一条消息里按你上面的目录把关键文件逐个给出最小可运行版本。

[1]: https://pypi.org/project/neomodel/?utm_source=chatgpt.com "neomodel"
[2]: https://graphviz.org/docs/outputs/svg/?utm_source=chatgpt.com "SVG"
[3]: https://neomodel.readthedocs.io/en/latest/relationships.html?utm_source=chatgpt.com "Relationships — neomodel 6.0.1 documentation"

