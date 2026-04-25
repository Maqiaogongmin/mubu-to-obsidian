# 幕布 → Obsidian 批量转换工具

将幕布（mubu.com）导出的 HTML 文件批量转换为 Obsidian 可用的 Markdown 格式，支持图片自动下载、重命名和目录层级保持。

## 功能特性

- ✅ 递归处理整个文件夹，目录层级完全保留
- ✅ 幕布大纲层级 → Markdown 标题 / 缩进列表
- ✅ 外链图片自动下载到本地 `attachment/图片/`
- ✅ 图片按日期+序号自动重命名（如 `20230905_001.jpg`）
- ✅ 自动清理多余空行
- ✅ 支持 Obsidian Wiki 链接格式 `![[...]]`

## 使用方法

### 1. 安装依赖

```bash
pip install beautifulsoup4
```

### 2. 从幕布导出 HTML

在幕布中：文档右上角菜单 → 导出 → **导出为 HTML**

将导出的 HTML 文件按原有层级整理好文件夹，例如：

```
读研期间/
├── 研一上/
│   ├── 传播学理论.html
│   └── 社会研究方法.html
├── 研二下/
│   └── 论文写作.html
└── diary.html
```

### 3. 运行转换

```bash
python convert.py <输入目录> <输出目录>
```

**示例（Windows）：**
```bash
python convert.py "C:\Users\用户名\Desktop\读研期间" "C:\Users\用户名\Desktop\读研期间_Obsidian"
```

**示例（macOS / Linux）：**
```bash
python3 convert.py ~/Desktop/读研期间 ~/Desktop/读研期间_Obsidian
```

### 4. 导入 Obsidian

将输出目录直接作为 Vault 在 Obsidian 中打开即可。

---

## 输出结构

```
读研期间_Obsidian/
├── 研一上/
│   ├── 传播学理论.md
│   ├── 社会研究方法.md
│   └── attachment/
│       └── 图片/
│           ├── 20230302_001.jpg
│           └── 20230302_002.jpg
├── 研二下/
│   ├── 论文写作.md
│   └── attachment/
│       └── 图片/
└── diary.md
```

---

## 标题层级映射

| 幕布层级 | Markdown |
|---------|----------|
| 顶层节点 | `##` |
| 二级节点 | `###` |
| 三级节点 | `####` |
| 四级及以下 | 缩进列表 `- ` |

---

## Obsidian CSS Snippet（可选）

项目附带 `heading-hierarchy.css`，可优化 Obsidian 中各级标题的字号和缩进视觉效果。

**安装方法：**
1. 将 `heading-hierarchy.css` 复制到 Vault 的 `.obsidian/snippets/` 目录
2. Obsidian → 设置 → 外观 → CSS 代码片段 → 启用 `heading-hierarchy`

---

## 注意事项

- 图片下载依赖网络，幕布 CDN 图片**无需登录**即可访问，但需保证网络畅通
- 图片较多时（如 50+ 张）下载耗时较长，请耐心等待
- 路径含空格时，命令行中需用引号包裹

## License

MIT
