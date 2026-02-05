# Frontend（Ant Design X）

## 1. 环境要求

- Node.js >= 18
- pnpm（推荐）或 npm/yarn

## 2. 安装依赖并启动

```bash
cd frontend
pnpm install
pnpm dev
```

## 3. 配置后端地址

在 `.env` 或系统环境变量配置：

- `VITE_BACKEND_BASE_URL=http://localhost:8000`

## 4. 功能说明

- 进入聊天页后，输入：`想查找一下 data model 的 impact analysis`
- 系统会弹出：

  1. fieldName 输入框
  2. 候选 DataModel 选择列表
  3. 影响分析图（SVG）+ 清单 + 总结

## 5. 开发要点

- XMarkdown 渲染器注册自定义组件：

  - `x-input`, `x-select`, `x-graph`, `x-table`
- 组件提交时统一调用后端：

  - POST `/api/chat/events`
