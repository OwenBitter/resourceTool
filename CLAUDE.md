# resourceTool — 本地资源管理平台

管理图书、图片、电影三种数字资源的统一管理平台。

## 技术栈
- **后端**: Python Flask + openpyxl (Excel 存储)
- **前端**: React 18 + TypeScript + Ant Design 5 + Zustand + Vite
- **主题**: animal-island-ui 风格（主题色 `#19c8b9`，暖白背景，大圆角）

## 快速启动

### 后端
```bash
cd e:/tools/_dev/resourceTool
python web/app.py        # Flask API → http://127.0.0.1:5000
```

### 前端（开发模式）
```bash
cd e:/tools/_dev/resourceTool/frontend
npm run dev              # Vite dev → http://127.0.0.1:5173（代理 API 到 :5000）
```

### 前端（生产构建）
```bash
cd e:/tools/_dev/resourceTool/frontend
npm run build            # 输出到 web/static/dist/
# 然后访问 http://127.0.0.1:5000 即可
```

## 项目结构

```
resourceTool/
├── core/                  # 核心模块
│   ├── resource_excel_manager.py  # 泛化 Excel CRUD（支持多类型）
│   ├── config_manager.py          # JSON 配置
│   ├── app_context.py             # 共享上下文
│   └── utils.py / tag_utils.py    # 工具函数
├── books/                 # 图书模块
│   ├── filename_parser.py         # 文件名智能解析引擎
│   └── cross_folder_searcher.py   # 跨文件夹搜索与归集
├── images/                # 图片模块
│   ├── exif_reader.py             # EXIF 元数据提取（Pillow + exifread）
│   ├── thumbnail.py               # 缩略图生成（Pillow，300px 最大边）
│   └── deduplicator.py            # MD5 精确去重 + 感知哈希相似去重
├── web/                   # Flask REST API
│   ├── app.py                     # Flask 工厂
│   ├── shared.py                  # 共享工具（Excel 缓存、筛选）
│   ├── server_state.py            # 服务器端缓存
│   └── routes/                    # API 蓝图
│       ├── books.py               # /api/books
│       ├── tags.py                # /api/tags
│       ├── files.py               # /api/files
│       └── stats.py               # /api/stats
├── frontend/              # React SPA
│   └── src/
│       ├── App.tsx                # 路由入口
│       ├── types.ts               # 类型定义
│       ├── api.ts                 # API 客户端
│       ├── store/                 # Zustand 状态管理
│       ├── styles/                # 主题配置 (animal-island-ui 风格)
│       ├── layouts/               # 统一布局
│       └── pages/                 # 页面组件
│           ├── Dashboard.tsx
│           └── Books/
│               ├── BookList.tsx
│               ├── BookDetail.tsx
│               └── BookImport.tsx
└── 图书管理.xlsx           # 自动生成的 Excel 数据文件
```

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/books | 图书列表（支持分页、搜索、标签筛选） |
| GET | /api/books/:id | 图书详情 |
| PATCH | /api/books/:id | 更新图书信息 |
| DELETE | /api/books/:id | 删除图书记录 |
| POST | /api/books/import | 批量导入图书文件 |
| POST | /api/books/parse | 智能解析文件名 |
| POST | /api/books/scan | 扫描目录查找图书 |
| GET | /api/books/duplicates | 图书重复检测 |
| GET | /api/images | 图片列表（分页、搜索、标签筛选） |
| GET | /api/images/:id | 图片详情 |
| PATCH | /api/images/:id | 更新图片信息 |
| DELETE | /api/images/:id | 删除图片记录 |
| POST | /api/images/import | 批量导入图片（自动 EXIF + 去重） |
| POST | /api/images/preview | 预览导入效果（不保存） |
| POST | /api/images/scan | 扫描目录查找图片 |
| GET | /api/images/duplicates | 图片去重检测（MD5 + 感知哈希） |
| GET | /api/images/:id/thumbnail | 缩略图文件 |
| GET | /api/images/:id/file | 原始图片文件 |
| GET | /api/tags | 标签列表和使用计数 |
| POST | /api/tags/batch | 批量打标签 |
| GET | /api/stats/overview | 所有资源的概览统计 |
| POST | /api/files/open | 在文件管理器中打开 |
| POST | /api/files/browse | 浏览文件目录 |

## Phase 2 完成（图片模块）
- `images/exif_reader.py` — EXIF 元数据提取（相机、GPS、ISO、焦距等）
- `images/thumbnail.py` — Pillow 缩略图生成（300px，JPEG 缓存）
- `images/deduplicator.py` — MD5 精确去重 + imagehash 感知哈希相似去重
- `web/routes/images.py` — 图片 CRUD、缩略图服务、去重 API
- 前端：ImageGallery（网格/列表双视图）、ImagePreview（大图 + EXIF 面板）、ImageImport（导入 + 去重检测）

## Phase 3 待开发（电影模块集成）
- 对接 movieTool 数据
- 跨类型搜索/操作
- 批量重命名、备份导出

## 参考项目
- movieTool (`e:/tools/_dev/movieTool/`) — 电影管理工具，本文架构的参考来源
