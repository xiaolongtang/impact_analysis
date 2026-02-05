# Backend（FastAPI + Neo4j + Ollama）

## 1. 环境要求

- Python >= 3.11
- Neo4j 5.x（本地或 Docker）
- Ollama（本地服务，OpenAI-compatible endpoint）
- 可选：Graphviz（用于生成 SVG 图）

## 2. 安装依赖

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. 配置环境变量

新建 `.env`（或用系统环境变量）：

- `NEO4J_URI=bolt://localhost:7687`
- `NEO4J_USER=neo4j`
- `NEO4J_PASSWORD=your_password`
- `OLLAMA_BASE_URL=http://localhost:11434`
- `OLLAMA_MODEL=qwen2.5:latest`
- `MAX_DEPTH=4`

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

- POST `http://localhost:8000/api/chat/events`
- GET  `http://localhost:8000/api/impact-analysis/{conversation_id}/graph.svg`

## 6. 常见问题

- 若 Neo4j 为空/没导入数据：候选列表会为空，请先导入 seed。
- 若图太大：调小 `MAX_DEPTH` 或在服务端做边数上限截断。
