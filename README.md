# Data Model Impact Analysis

本项目实现基于 Neo4j 的 Data Model 影响分析系统，前端以 Ant Design X 聊天交互收集参数，后端用 FastAPI + neomodel 查询血缘图并生成 SVG，同时调用 Ollama OpenAI-Compatible API 输出总结。

## 设计稿

![Impact Analysis UI](./design.jpg)

## 功能概览

- 聊天触发 impact analysis，两步收集参数（fieldName → modelId）
- Neo4j 图查询下游影响子图并渲染 SVG
- 前端 XMarkdown 自定义组件展示输入框、候选列表与图
- LLM 仅用于意图路由与总结

## 快速开始

1. 启动后端：

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

2. 启动前端：

```bash
cd frontend
pnpm install
pnpm dev
```

## 目录结构

```
backend/   FastAPI + Neo4j + Ollama
frontend/  Ant Design X 前端与 XMarkdown 组件
PRD.md     需求说明
```
