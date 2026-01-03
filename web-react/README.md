# AI Raider Web - React 版本

基于 React + Vite + Tailwind CSS 构建的现代化 AI 知识抓取器前端界面。

## 技术栈

- **React 18** - 现代化 UI 框架
- **TypeScript** - 类型安全
- **Vite 5** - 极速开发服务器和构建工具
- **Tailwind CSS 3** - 原子化 CSS 框架
- **玻璃态设计 (Glassmorphism)** - 现代化视觉风格

## 特性

- 🎨 **玻璃态 + 扁平化设计** - 采用半透明毛玻璃效果和霓虹色彩
- 🌙 **深色主题** - 护眼的宇宙深蓝配色
- ✨ **流畅动画** - 精心设计的交互动画
- 📱 **响应式布局** - 适配多种屏幕尺寸
- 🔄 **实时状态更新** - 抓取任务进度实时显示

## 快速开始

### 开发模式

```bash
cd web-react
npm install
npm run dev
```

开发服务器启动后访问 http://localhost:3000

### 生产构建

```bash
npm run build
```

构建产物将输出到 `dist/` 目录。

## 开发配置

开发模式下，Vite 会自动代理 API 请求到后端服务器：

- `/api/*` → `http://localhost:8000`
- `/knowledge/*` → `http://localhost:8000`

确保后端 FastAPI 服务在 8000 端口运行：

```bash
# 在项目根目录
uvicorn ai_raider.api:app --reload --port 8000
```

## 项目结构

```
web-react/
├── src/
│   ├── components/      # React 组件
│   │   ├── Header.tsx         # 页面头部
│   │   ├── SourceSelector.tsx # 来源选择器
│   │   ├── CrawlOptions.tsx   # 抓取选项
│   │   ├── JobStatus.tsx      # 任务状态显示
│   │   ├── ItemList.tsx       # 文章列表
│   │   ├── DetailPanel.tsx    # 文章详情
│   │   └── SearchBar.tsx      # 搜索栏
│   ├── hooks/           # 自定义 Hooks
│   │   └── useApi.ts          # API 相关 hooks
│   ├── services/        # 服务层
│   │   └── api.ts             # API 请求封装
│   ├── types/           # TypeScript 类型定义
│   │   └── index.ts
│   ├── App.tsx          # 主应用组件
│   ├── main.tsx         # 入口文件
│   └── index.css        # 全局样式
├── public/              # 静态资源
├── index.html           # HTML 模板
├── vite.config.ts       # Vite 配置
├── tailwind.config.js   # Tailwind 配置
├── tsconfig.json        # TypeScript 配置
└── package.json
```

## 设计系统

### 颜色变量

- **cosmic-900 ~ 500** - 深蓝宇宙背景色系
- **neon-blue** - 霓虹蓝 (#00d4ff)
- **neon-purple** - 霓虹紫 (#8b5cf6)
- **neon-pink** - 霓虹粉 (#ec4899)
- **neon-cyan** - 霓虹青 (#22d3ee)
- **neon-green** - 霓虹绿 (#10b981)

### 组件类

- `.glass-panel` - 大型玻璃态面板
- `.glass-card` - 玻璃态卡片
- `.glass-input` - 玻璃态输入框
- `.glass-button` - 玻璃态按钮
- `.glass-button-primary` - 主要操作按钮
- `.neon-text` - 霓虹渐变文字
- `.badge` / `.badge-glow` - 标签样式


