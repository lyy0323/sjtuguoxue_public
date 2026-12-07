---
name: wechat-mp-html-gen
description: |
  生成微信公众号兼容的 HTML 排版。将 Markdown、纯文本、结构化数据或业务内容转为
  公众号可用的内联样式 HTML，统一采用简洁克制的单主色排版（guoxue + 按期定制 accent 主色）。
  当用户需要生成公众号文章排版、公众号 HTML、微信排版、WeChat MP HTML 时触发。
  即使用户只说"帮我排版一篇公众号文章"或"转成公众号格式"也应该触发。
---

# WeChat MP HTML Generator

将任意内容转换为微信公众号兼容的 HTML，所有样式均为内联写法，统一采用 `guoxue` 排版规范 + 按期定制的主题色（`--accent`）。

## Input Modes

本 skill 支持多种输入方式，不局限于 Markdown：

| Mode | When to use | How |
|------|-------------|-----|
| **Markdown 文件** | 用户提供 .md 文件 | 脚本 `--format markdown` |
| **纯文本** | 用户粘贴普通文本、业务内容 | 脚本 `--format text` 或 `auto` |
| **JSON 结构化** | 用户提供结构化数据（标题+段落+列表等） | 脚本 `--format json` |
| **HTML 注入样式** | 用户已有 HTML，需要加内联样式 | 脚本 `--format html` |
| **直接撰写** | 用户描述需求，直接构造 HTML | 不调脚本，直接按样式表构造 HTML |

**「直接撰写」是最常用的模式** — 用户提供文章内容或需求（社课回顾、活动通知、作品展示等），
根据当期主题色与样式规范直接构造公众号 HTML。只有当输入已经是成型的 Markdown/文本文件时才需要调用脚本。

## Workflow

### Path A: 脚本转换（输入已是文件/文本）

1. 用户提供文件或文本内容，确定当期主题色（`--accent`，如 `#021eaa`）
2. 写入临时文件（如果是文本而非文件路径）
3. 调用转换脚本：
   ```bash
   python3 <skill_dir>/scripts/md2mp.py --input <file> --accent "<hex>" --format <auto|markdown|text|json|html> --output /tmp/wechat-mp-<timestamp>.html
   ```
4. 读取输出文件，展示给用户

### Path B: 直接撰写（用户描述需求）

1. 根据当期内容主题选定 1 个主题色（`<ACCENT>`，默认 `#021eaa`）
2. 获取样式表（可选）：
   ```bash
   python3 <skill_dir>/scripts/md2mp.py --export-theme --accent "<hex>"
   ```
3. 参照样式表与下方规范直接构造 HTML
4. 输出格式：`<section>` 包裹的 HTML 片段，所有样式内联
5. 写入文件 + 在对话中展示源码

### Path C: JSON 结构化输入

用户提供或构造如下 JSON，再调脚本转换：

```json
{
  "title": "文章标题",
  "sections": [
    {"type": "heading", "level": 2, "text": "章节/作者名"},
    {"type": "heading", "level": 3, "text": "作品/子标题"},
    {"type": "paragraph", "text": "正文内容..."},
    {"type": "quote", "items": ["评注一", "评注二"]},
    {"type": "list", "ordered": false, "items": ["项目一", "项目二"]},
    {"type": "image", "src": "url", "alt": "描述", "caption": "图片说明"},
    {"type": "table", "headers": ["列A","列B"], "rows": [["1","2"]]},
    {"type": "divider"},
    {"type": "html", "content": "<p style='...'>自定义HTML</p>"}
  ]
}
```

## Script Reference

```bash
# 自动检测格式并转换（默认 guoxue，自定义当期主色）
python3 <skill_dir>/scripts/md2mp.py -i content.md --accent "#8b2635" -o /tmp/out.html

# 指定纯文本格式
python3 <skill_dir>/scripts/md2mp.py -i article.txt -f text --accent "#1f6f54" -o /tmp/out.html

# 从 stdin 读入
echo "内容" | python3 <skill_dir>/scripts/md2mp.py --accent "#021eaa" -o /tmp/out.html

# 为已有 HTML 注入内联样式
python3 <skill_dir>/scripts/md2mp.py -i raw.html -f html --accent "#021eaa" -o /tmp/out.html

# 导出样式 JSON（用于直接撰写时参考）
python3 <skill_dir>/scripts/md2mp.py --export-theme --accent "#021eaa"
```

## Supported Tags & Constraints

微信公众号对 HTML 过滤严格：

- **`<style>` 标签会被移除** — 所有样式必须写成 `style="..."` 内联属性
- **不支持 `<script>`**
- **不支持 `class` / `id`** — 只能用 `style`
- **禁止使用楷体（`STKaiti`/`KaiTi`）等非系统默认字体** — 微信平台不支持楷体渲染，易出现回退错乱；正文统一使用系统默认无衬线体
- **单个 `<blockquote>` 不得超过 200 字** — 否则会被微信平台判定为违规引用；超过 200 字的内容必须拆分，或改用 `<section>`/`<p>` 排版而不用 `<blockquote>`
- **图片必须已上传到微信素材库** — 外链图片无法显示
- **`<div>` 内不能直接放裸文字** — 文字必须用 `<p>` 或 `<span>` 包裹，否则复制到编辑器后样式（尤其对齐）会丢失
- **不要用空标签（如 `<h2><br></h2>`）撑开段距** — 统一用 `margin` 控制垂直间距

### 可用标签速查

| 类别 | 标签 |
|------|------|
| 文本 | `<p>`, `<br>`, `<strong>`, `<em>`, `<u>`, `<s>`, `<span>` |
| 标题 | `<h1>` ~ `<h6>` |
| 列表 | `<ul>`, `<ol>`, `<li>` |
| 链接/图片 | `<a>`, `<img>` |
| 表格 | `<table>`, `<tr>`, `<td>`, `<th>` |
| 块级 | `<div>`, `<section>` |
| 其他 | `<blockquote>`, `<pre>`, `<code>`, `<hr>` |

### 安全 CSS 属性

```
color, background-color, font-size, font-weight, font-style, font-family
line-height, letter-spacing, text-align, text-decoration, text-indent
margin, margin-top/right/bottom/left, padding, padding-top/right/bottom/left
border, border-radius, border-bottom, border-left, border-top, border-right
display, width, max-width, min-width, box-sizing
overflow, word-break, white-space
```

## Direct Composition Patterns

### 排版审美原则
- **单色克制**：全篇仅使用 **1 个当期主题色**（`<ACCENT>`）配合黑白灰中性色，不混用多种彩色强调
- **去装饰化**：**禁止**使用彩色提示框/警告框（如黄底警示盒）、渐变色文字/分割线、卡片阴影、通栏色带、多余圆角
- **靠层级与留白说话**：用字号、字重、颜色深浅与规范 `margin` 建立层次，保持编辑部/书刊式的干净观感

### 常用模块（将 `#021eaa` 替换为当期 `<ACCENT>`）

#### 1. 一级分节 / 作者名（贴字宽主题色底色 + 白字加粗）
```html
<h2 style="text-align:left;margin:28px 0 12px;line-height:1.4;">
  <span style="font-size:20px;background-color:#021eaa;color:#ffffff;font-weight:bold;padding:2px 8px;border-radius:2px;display:inline-block;">分节或作者名</span>
</h2>
```

#### 2. 二级标题 / 作品名（主题色加粗字）
```html
<h3 style="font-size:18px;font-weight:bold;color:#021eaa;text-align:left;margin:16px 0 10px;line-height:1.5;">作品标题或小节名</h3>
```

#### 3. 标签强调 & 正文重点字高亮
```html
<!-- 信息标签（如题目、时间、地点、命题人） -->
<p style="margin:10px 0;text-align:justify;line-height:1.8;"><strong style="color:#021eaa;font-weight:bold;">时间：</strong>2026 年某月某日</p>

<!-- 正文内个别讨论字眼高亮（仅在必要时克制使用） -->
<span style="background-color:rgba(255,246,122,0.8);">失</span>
```

#### 4. 评注 / 附注 / 说明文字（灰色普通文字，不用 `<blockquote>`）
```html
<section style="margin:12px 0;">
  <p style="margin:6px 0;text-align:justify;line-height:1.75;font-size:14px;color:#666666;">说明或评注内容，保持与正文清晰的灰度层次。</p>
</section>
```

#### 5. 细分割线
```html
<hr style="border:none;border-top:1px solid rgba(0,0,0,0.1);margin:20px 0;">
```

#### 6. 图片 + 图注
```html
<img src="..." alt="..." style="max-width:100%;margin:16px auto 8px;display:block;">
<p style="font-size:12px;color:#888888;text-align:center;margin:0 0 16px;line-height:1.6;">图片说明文字</p>
```

#### 7. 文末署名 / 来源
```html
<p style="font-size:13px;color:#888888;margin:12px 0 0;line-height:1.6;text-align:left;">整理：xxx</p>
```

## Output Contract

- HTML 片段以 `<section>` 包裹，不含 `<html>/<head>/<body>`
- 所有样式内联，无 `class`/`id`/`<style>` 标签
- 输出文件路径告知用户，同时在对话中以代码块展示 HTML 源码
- 提示用户复制后粘贴到公众号编辑器的"代码编辑"模式

### 编辑器元数据（非 HTML 字段）

以下字段无法通过 HTML 复制，需要在公众号编辑器内手动填写。生成 HTML 时一并输出供用户审阅：

| 字段 | 要求 | 说明 |
|------|------|------|
| **标题** | 必填 | 简洁有力，建议 15-25 字；社课回顾常用 `社课·<主题>｜作品展示与点评` |
| **作者** | 选填 | 可留空；社课合集/多人作品展示常用 `国学社诸君` |
| **摘要** | 必填，≤120 字 | 需博眼球，出现在分享卡片和消息列表 |
| **封面图** | 必填，2.35:1 + 1:1 | 见下方封面图生成流程 |

### 封面图生成流程

公众号封面需要两张图：**2.35:1**（大图卡片）和 **1:1**（小图/列表），建议等高拼接为一张提供给用户。

**当有图片生成工具可用时（gpt-image-2 等）：**
1. 先根据文章主题生成 **21:9 横向图**
2. 以该图为参考，I2I（图生图）改为 **1:1** 正方形构图
3. 将两张图**横向等高拼接**为一张图，发给用户
4. 用户在编辑器中分别裁剪上传

**当无图片生成工具可用时：**
1. 根据文章内容撰写**生图提示词**（中英文各一版）
2. 注明建议尺寸（21:9 和 1:1）
3. 提示用户使用 Midjourney / DALL-E / GPT-image-2 等工具自行生成

### 协调转推流程

当文章需要推送到其他公众号（如兄弟社团账号、校级平台等），引导用户按以下步骤操作：

1. 在公众号编辑器中将文章**存为草稿**
2. 打开**秀米编辑器**，新建一个图文
3. 点击 **更多 > 导入公众号文章 > 草稿箱**，导入刚才的草稿
4. 如果发现排版有问题，点击 **设置** ， **取消勾选** “粘贴时清除格式”，点击空白灰色处，按下 **Ctrl+A** 全选、 **Del** 删除；然后在 **微信公众号编辑器** 中，按下 **Ctrl+A** 全选、确保选中 **编辑器内部** 的全部内容后按下 **Ctrl+C** 复制；回到 **秀米** ，点击空白灰色处，按下 **Ctrl+V** 粘贴。这样基本没有格式问题。
5. 检查排版无误后，点击 **另存给其他用户**
6. 选择需要协助转推的目标账号
7. 通知对方账号管理员审核发布

## 国学社公众号专用规则

### 诗词排版通用规范

公众号中的诗词排版需适配移动端小屏与微信默认渲染：

- **禁止使用楷体**（`STKaiti`/`KaiTi` 等非系统字体）— 微信平台不支持楷体，统一使用平台默认无衬线体，不强设特殊中文字体
- **对齐方式**：作者名（`<h2>`）、作品标题（`<h3>`）、组诗子题（`<h4>`）一律**左对齐**（`text-align:left`），不要居中；诗词正文与评语段落一律**两端对齐**（`text-align:justify`）；头图与文内配图居中
- **诗（律诗/绝句/古体/乐府）**：一段写到底，不分行，句间用标点自然分隔即可。**例外**：宝塔诗（如《一七令》）等依赖逐行字数呈现阶梯形态的体式，按句分行（每句独立 `<p>`）
- **词**：一段写到底，不换行，上下阕之间用全角同心圆 **`◎`**（`U+25CE`）分隔，**前后不加空格**（如 `……向夜盈盈。◎总归词笔多情……`）
- **同一作者的组稿**：作者名只在开头出现一次，每首作品下方不重复署名
- **文字包裹与段距**：文字必须用 `<p>` 或 `<span>` 包裹，不要在 `<div>` 内直接放裸文字；用 `margin` 控制段距，不要插入空 `<h2/h3><br></h2>`
- **重点字高亮（可选）**：评语讨论到作品中某个具体字眼时，可在正文中用淡黄底色标注该字：`<span style="background-color:rgba(255,246,122,0.8);">字</span>`

### 社课回顾 / 诗作展示规范（`guoxue` 主题）

面向社课作品展示与点评类推文，采用「**每期单一主题色 + 作者色块底色 + 标题色字 + 默认正文 + 灰色普通文字评注**」的视觉规范：

#### 1. 每期主题色（`ACCENT`）
- 每期根据当期主题/意象选定 **1 个主色**（不写死为同一颜色），例如：
  - 月夜 / 中秋 / 夜咏：靛蓝 `#021eaa`（参考《月其望矣》）
  - 秋枫 / 登高 / 咏史：绛褐 `#8b2635` 或 赭石 `#9e472a`
  - 春日 / 踏青 / 咏物：松绿 `#1f6f54` 或 黛青 `#2b5b6c`
  - 岁暮 / 梅雪 / 咏怀：墨蓝 `#1d3557` 或 檀紫 `#5c2d5e`
- 所选主色须保证与纯白文字（`#ffffff`）搭配具备高对比度，且在白底正文上作为标题字色清晰醒目。

#### 2. 篇章结构与视觉层级

| 模块 | 标签 | 样式规则 |
|------|------|----------|
| **顶部头图** | `<section>` + `<img>` | 居中展示，宽幅横图 |
| **开篇信息** | `<p>` + `<strong>` | `题目一`、`题目二`、`命题人：`、`评诗人：` 标签用**主题色加粗**；人员后以括号标注社团来源 |
| **正文字段分隔** | `<hr>` | 浅灰细分割线（`1px solid rgba(0,0,0,0.1)`），分隔题面与作品区 |
| **作者名** | `<h2>` 内嵌 `<span>` | 左对齐；内层 `<span>` 使用**主题色底色 + 白色加粗 `20px`**（贴文字宽度，非通栏），加轻量内边距 `padding:2px 8px;border-radius:2px;` |
| **作品标题** | `<h3>` | 左对齐；**主题色加粗 `18px`**，无底色 |
| **组诗子题（可选）** | `<h4>` | 左对齐；常规深色加粗 `16px`（如《长相思三首》下的 `其一`、`其二`、`其三`） |
| **词序 / 题记（可选）** | `<p>`（灰色普通文字） | 置于 `<h3>` 与正文 `<p>` 之间（如 `序：……`），**不用 `<blockquote>`** |
| **诗词正文** | `<p>` | 平台默认无衬线体、`16px`、`color:#333333`、`line-height:1.8`、`text-align:justify`，遵循上方诗词排版规则 |
| **作者附注 / 关联作品（可选）** | `<section>` + `<p>`（灰色普通文字） | 置于正文 `<p>` 与点评之间，独立分组；前缀加下划线（`<u>作者注</u>：` / `<u>关联作品</u>：`），**不用 `<blockquote>`** |
| **评诗人书面点评** | `<section>` + `<p>`（灰色普通文字） | 正文后以灰色普通文字展示（`font-size:14px;color:#666666;line-height:1.75;text-align:justify;`），**禁止使用 `<blockquote>`**（避免触发 200 字违规引用）；每人一段 `<p>`，评者名统一加下划线、**冒号在 `<u>` 外**（如 `<u>椰评</u>：……`、`<u>黄鸭斋评</u>：……`） |
| **作者自述 & 现场讨论** | 独立 `<section>` + `<p>`（灰色普通文字） | 与书面点评以独立 `<section>` 拉开间距；每人一段 `<p>`，**不加下划线**；作者标注 `名字（作者）：`，社员标注 `名字：` |

#### 3. 参考 HTML 模板（以当期主题色 `#021eaa` 为例）

```html
<section style="padding:16px;max-width:100%;box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,'Helvetica Neue','PingFang SC','Microsoft YaHei',sans-serif;font-size:16px;color:#333333;line-height:1.8;" data-tool="wechat-mp-html-gen">
  <!-- 顶部头图（可选） -->
  <section style="text-align:center;margin:0 0 16px;">
    <img src="<头图微信CDN地址>" style="max-width:100%;display:block;margin:0 auto;">
  </section>

  <!-- 社课题目与人员 -->
  <p style="margin:10px 0;text-align:justify;line-height:1.8;"><strong style="color:#021eaa;font-weight:bold;">题目一</strong></p>
  <p style="margin:10px 0;text-align:justify;line-height:1.8;">时其秋矣，月其望矣，何不“愬皓月而长歌”？请以月为主题，各自发明，诗体不限（限古诗词）。</p>
  <p style="margin:10px 0;text-align:justify;line-height:1.8;"><strong style="color:#021eaa;font-weight:bold;">命题人：</strong>欧阳里山（上海交大国学社）</p>
  <p style="margin:10px 0;text-align:justify;line-height:1.8;"><strong style="color:#021eaa;font-weight:bold;">评诗人：</strong>椰（上海交大国学社）、黄鸭斋（璜社）</p>

  <hr style="border:none;border-top:1px solid rgba(0,0,0,0.1);margin:20px 0;">

  <!-- 作者（贴字宽主题色底色 + 白字加粗） -->
  <h2 style="text-align:left;margin:28px 0 12px;line-height:1.4;">
    <span style="font-size:20px;background-color:#021eaa;color:#ffffff;font-weight:bold;padding:2px 8px;border-radius:2px;display:inline-block;">溪烟</span>
  </h2>

  <!-- 作品标题（主题色字加粗） -->
  <h3 style="font-size:18px;font-weight:bold;color:#021eaa;text-align:left;margin:16px 0 10px;line-height:1.5;">沁园春·戏赠依前韵</h3>

  <!-- 词正文（不分行，◎ 无空格分隔上下阕，禁用楷体） -->
  <p style="margin:10px 0;text-align:justify;line-height:1.8;font-size:16px;color:#333333;">
    来自凡间：地卫一号，久仰大名！有繁花盏尽，交由你饮；思乡者切，邀你垂听。再长些年，跻身此列，我也殷勤学比兴。称他作，我心头朗月，向夜盈盈。◎总归词笔多情，经过你、才将碧血倾。恰今宵圆满，为谁喜乐；一朝寥落，你也孤清。世路风萍，浮生芥子，万种愁肠万点星。都非你，你澄凉如镜，直到天明。
  </p>

  <!-- 评诗人书面点评（灰色普通文字，不用 blockquote；评者名加下划线，冒号在外） -->
  <section style="margin:12px 0;">
    <p style="margin:6px 0;text-align:justify;line-height:1.75;font-size:14px;color:#666666;"><u>黄鸭斋评</u>：活泼俏皮，清新可喜。虽然戏作但不失巧妙，虽然亲切但不落俚俗。</p>
    <p style="margin:6px 0;text-align:justify;line-height:1.75;font-size:14px;color:#666666;"><u>滋评</u>：有些具体字句处理略青涩，但确实是很有趣的灵感，全篇神完气足，尾结格调很高。</p>
  </section>

  <!-- 作者自述与社课现场讨论（灰色普通文字，独立分组，不加下划线） -->
  <section style="margin:12px 0;">
    <p style="margin:6px 0;text-align:justify;line-height:1.75;font-size:14px;color:#666666;">溪烟（作者）：咏月诗自古常见，而“月”本身仅是地球卫星，并无情感。</p>
    <p style="margin:6px 0;text-align:justify;line-height:1.75;font-size:14px;color:#666666;">龟家：章法极好。布局上：月本体->他人与“我”眼中之月->回归月本体。</p>
  </section>

  <!-- 文章底部必放名片 -->
  <img src="https://mmbiz.qpic.cn/sz_mmbiz_png/CA1DSgOCkZWNZ41xc6368aqnreOYPcFvl6klJl9U6sicJRV7jwfDNjv3ia9GveIgTpNBtkQiaVdkkGQoiaRoY9m6HhBo1JZP4U92oCRlcbC1ziaQ/640?wx_fmt=png" style="max-width:100%;display:block;margin:20px auto 0;">
</section>
```

### 名片

> **必须遵守**：为上海交通大学国学社公众号制作推文时，文章底部必须放置社团名片图片。
> 名片素材地址见 `sjtuguoxue_vi` skill，当前使用「国学社名片 2026」。
>
> ```html
> <!-- 文章底部必放名片 -->
> <img src="https://mmbiz.qpic.cn/sz_mmbiz_png/CA1DSgOCkZWNZ41xc6368aqnreOYPcFvl6klJl9U6sicJRV7jwfDNjv3ia9GveIgTpNBtkQiaVdkkGQoiaRoY9m6HhBo1JZP4U92oCRlcbC1ziaQ/640?wx_fmt=png"
>      style="max-width:100%;display:block;margin:20px auto 0;">
> ```

## Failure Handling

- 格式检测失败 → 回退为纯文本模式
- `--accent` 未指定 → 使用默认主题色 `#021eaa`
- Python 依赖 → 脚本纯 Python 实现，无外部依赖

## Examples

**Example 1: 国学社社课回顾 / 诗作展示**
```
用户：帮我排一期“秋枫”主题的社课作品展示与点评推文
→ 选定当期主题色（如 #8b2635），按 guoxue 规范直接构造或运行 --accent "#8b2635"：
  作者名色块白字、标题主题色字、诗词正文默认无衬线两端对齐不分行（词用 ◎ 无空格分隔上下阕，禁用楷体）、
  评诗人点评与现场讨论用灰色普通文字排布（不用 <blockquote>）、文末附国学社名片 2026
```

**Example 2: 用户提供 Markdown 文件**
```
用户：把 article.md 转成公众号排版，主色用松绿
→ python3 <skill_dir>/scripts/md2mp.py -i article.md --accent "#1f6f54" -o /tmp/wechat-mp.html
```

**Example 3: 用户粘贴活动通知文案**
```
用户：帮我排版一段社团招新/讲座预告文案
→ 选定契合主题的单主色，使用「色块分节 + 主题色信息标签 + 两端对齐正文 + 灰色附注 + 文末名片」直接构造 HTML
```

**Example 4: 用户有现成 HTML 要加样式**
```
用户：给这段 HTML 加上公众号兼容的样式
→ python3 <skill_dir>/scripts/md2mp.py -f html --accent "#021eaa" -o /tmp/out.html
```

## v1.1 更新说明（2026-12-07）

本版本保留 guoxue 主题、主色参数和既有诗词排版规则，针对公众号复制粘贴及 Markdown 转义修复以下问题。本节兼容性规则优先于前文使用 `<strong>`、`<ul>`、`<ol>` 的相关示例。

### 1. 冒号与列表的微信兼容性

- Markdown 加粗使用内联 `<span style="color:主题色;font-weight:bold;display:inline;">`，紧跟加粗文字的全角或半角冒号并入同一个 span，正文紧接其后，不插入换行。
- Markdown / JSON 列表输出为带实际圆点（•）或数字序号的段落，避免原生列表在复制时被编辑器重新组织。段落使用内联缩进、行距和字号。
- 例如（主色可按期替换）：

```html
<p style="margin:10px 0;padding-left:12px;text-indent:-12px;line-height:1.75;text-align:left;font-size:16px;color:#333333;">• <span style="color:#8b2635;font-weight:bold;display:inline;">主题一（秋日）：</span>咏秋感怀。</p>
```

### 2. Markdown 反斜杠转义

- 在识别行内格式之前保护 Markdown 的 ASCII 标点转义及行内代码；格式解析完成后恢复文字。
- 正确显示 `复旦\-同济`、`T\.Y`、`1\.`、`\(注\)`、`\&`，不将转义用反斜杠带入正文。
- 保留行内代码、代码块以及非转义反斜杠（如 Windows 路径）；纯文本、JSON 和原始 HTML 不按 Markdown 转义规则全局清洗。
