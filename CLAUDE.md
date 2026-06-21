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

## WSL/Windows 路径自动兼容

Excel 中存储的路径可能是 WSL 格式（`/mnt/e/...`），后端在 Windows 上运行时需要自动转换。

**机制**：`ResourceExcelManager` 接受 `path_resolver` 参数，在 `_row_to_record()` 方法中自动将每条记录的 `file_path` 做格式转换。由 `web/shared.py` 的 `get_excel()` 传入 `_resolve_path` 函数。

```python
excel = ResourceExcelManager(
    ...,
    path_resolver=_resolve_path,  # WSL → Windows 自动转换
)
```

`_resolve_path` 逻辑（`web/shared.py`）：
- Windows 上：`/mnt/e/xxx` → `E:\xxx`
- Linux/WSL 上：原样返回

> ⚠️ `config.json` 中的路径应写为当前 OS 格式（Windows 用 `E:/...`，WSL 用 `/mnt/e/...`）

## 项目结构

```
resourceTool/
├── core/                  # 核心模块
│   ├── resource_excel_manager.py  # 泛化 Excel CRUD（支持多类型）
│   ├── config_manager.py          # JSON 配置
│   ├── app_context.py             # 共享上下文
│   ├── scanner.py                 # 文件扫描器 — 自动发现新文件入库
│   ├── code_tagging.py            # 番号前缀 → 厂商/类型标签（101 条映射）
│   └── utils.py / tag_utils.py    # 工具函数
├── books/                 # 图书模块
│   ├── filename_parser.py         # 文件名智能解析引擎
│   └── cross_folder_searcher.py   # 跨文件夹搜索与归集
├── images/                # 图片模块
│   ├── exif_reader.py             # EXIF 元数据提取（Pillow + exifread）
│   ├── thumbnail.py               # 缩略图生成（Pillow，300px 最大边）
│   └── deduplicator.py            # MD5 精确去重 + 感知哈希相似去重
├── scripts/               # 命令行工具
│   └── tag_by_code.py             # 番号前缀批量自动打标签
├── web/                   # Flask REST API
│   ├── app.py                     # Flask 工厂
│   ├── shared.py                  # 共享工具（Excel 缓存、筛选）
│   ├── server_state.py            # 服务器端缓存
│   └── routes/                    # API 蓝图
│       ├── books.py               # /api/books
│       ├── movies.py              # /api/movies + 番号标签
│       ├── batch.py               # /api/batch（标签/删除/状态/移动/复制）
│       ├── scanner.py             # /api/scanner（文件发现扫描）
│       ├── metadata.py            # /api/metadata（ffprobe 视频分析）
│       ├── tags.py                # /api/tags
│       ├── files.py               # /api/files
│       └── stats.py               # /api/stats
├── frontend/              # React SPA
│   └── src/
│       ├── App.tsx                # 路由入口
│       ├── types.ts               # 类型定义
│       ├── api.ts                 # API 客户端
│       ├── components/            # 共享组件
│       │   ├── BatchActionsBar.tsx # 批量操作栏（含移动/复制）
│       │   └── ...
│       ├── store/                 # Zustand 状态管理
│       ├── styles/                # 主题配置 (animal-island-ui 风格)
│       ├── layouts/               # 统一布局
│       └── pages/                 # 页面组件
│           ├── Dashboard.tsx
│           ├── Movies/
│           │   ├── MovieList.tsx   # 电影列表（含扫描/标签/批量操作）
│           │   └── MovieDetail.tsx
│           └── Books/ / Images/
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
| GET | /api/movies | 影片列表（分页、筛选、排序） |
| GET | /api/movies/:id | 影片详情 |
| PATCH | /api/movies/:id | 更新影片（评分、标签、状态等） |
| POST | /api/movies/:id/play | 系统播放器打开 |
| POST | /api/movies/:id/open-folder | 定位文件 |
| POST | /api/movies/:id/cover | 封面图片 |
| POST | /api/movies/tag-by-code | 番号前缀自动打标签 |
| GET | /api/movies/actors | 演员列表 |
| GET | /api/movies/actress/:name | 演员详情（统计 + 影片列表） |
| GET | /api/movies/stats | 影片统计 |
| GET | /api/movies/quick-rate | 随机未评分影片 |
| GET | /api/movies/export | CSV 导出 |
| POST | /api/movies/validate-paths | 路径验证 |
| POST | /api/movies/repair-path | 路径修复 |
| POST | /api/batch/tags | 批量标签（添加/移除） |
| POST | /api/batch/delete | 批量删除 |
| POST | /api/batch/status | 批量更新状态 |
| POST | /api/batch/move | 批量移动文件（更新路径） |
| POST | /api/batch/copy | 批量复制文件 |
| POST | /api/scanner/scan | 扫描目录发现新文件（异步） |
| GET | /api/scanner/status | 扫描任务状态查询 |
| POST | /api/metadata/scan | ffprobe 视频元数据扫描（异步） |
| GET | /api/metadata/status | 元数据扫描状态 |
| GET | /api/progress/:task_id | SSE 进度推送 |
| GET | /api/tags | 标签列表和使用计数 |
| POST | /api/tags/batch | 批量打标签 |
| GET | /api/stats/overview | 所有资源的概览统计 |
| POST | /api/files/open | 在文件管理器中打开 |
| POST | /api/files/browse | 浏览文件目录 |
| GET | /api/backups | 备份列表 |
| POST | /api/backups/create | 创建备份 |
| POST | /api/backups/restore/:filename | 恢复备份 |
| GET | /api/search | 跨类型搜索 |

## 新增模块（从 movieTool 移植）

### Scanner — 文件发现扫描
- `core/scanner.py` — 扫描 movie_dirs 配置目录，自动发现新视频文件入库
- `web/routes/scanner.py` — 异步扫描 API + 进度查询
- 支持批量扫描，自动去重（基于 file_path）
- 使用 TaskTracker SSE 推送进度

### Code Tagging — 番号自动标签
- `core/code_tagging.py` — 101 条番号前缀 → 厂商/类型标签映射
- 覆盖 S1、IdeaPocket、MOODYZ、Madonna、SOD 等主要厂商
- `POST /api/movies/tag-by-code` — 触发全量或指定影片的标签匹配
- `scripts/tag_by_code.py` — 命令行 CLI（支持 --apply 写入）

### Batch Move/Copy — 批量文件操作
- `POST /api/batch/move` — 移动文件 + 自动更新 Excel 路径
- `POST /api/batch/copy` — 复制文件（不修改 Excel）
- 前端 BatchActionsBar 新增移动/复制按钮 + 目标目录输入

### 前端增强
- 电影列表顶部新增「扫描文件」「自动标签」「元数据扫描」「验证路径」按钮组
- 批量操作栏支持标签/状态/移动/复制/删除

## 配置说明 (config.json)
```json
{
  "path_config": {
    "movie_dirs": ["E:\\Downloads\\Movies"],    // 扫描目录列表
    "movie_covers_dir": "./covers"
  },
  "format_config": {
    "supported_formats": [".mp4", ".mkv", ".avi", ".mov", ...]
  }
}
```
