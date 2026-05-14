# hanzi-lib 汉字拆解工具

将汉字按结构拆解为部件，生成包含笔画 SVG 数据的 JSON 文件，并提供网页可视化展示。

## 数据来源

- [hanzi-writer-data](https://github.com/chanind/hanzi-writer-data) — 汉字笔画 SVG path 数据（9575 字）
- [cjkvi-ids](https://github.com/cjkvi/cjkvi-ids) — IDS 表意文字描述序列（结构拆解）+ 笔画数
- [pypinyin](https://github.com/mozillazg/python-pinyin) — 拼音标注

## 目录结构

```
hanzi-lib/
├── hanzi_split.py      # 主工具：拆解汉字，生成部件 JSON
├── build_js.py         # 打包工具：将 JSON 合并为 JS 供网页使用
├── index.html          # 可视化展示网页
├── chars.txt           # 输入文件：要处理的汉字（无空格连写）
├── overrides.json      # 手动校准配置
├── ids.txt             # IDS 拆解数据（本地）
├── ucs-strokes.txt     # 笔画数数据（本地）
├── writer_data/        # [git submodule] hanzi-writer-data 笔画 JSON
│   └── data/           # 汉字 JSON 文件（如 树.json）
├── output/             # 输出目录（.gitignore）
│   ├── hanzi_dict.json     # 汉字字典（拼音、结构、部件）
│   ├── hanzi_dict.js       # 字典 JS 版本
│   ├── components_all.js   # 所有部件数据打包
│   └── 树-left.json        # 各汉字部件文件
└── venv/               # Python 虚拟环境（.gitignore）
```

## 快速开始

```bash
# 克隆仓库（含 submodule）
git clone --recursive https://github.com/yourname/hanzi-lib.git
cd hanzi-lib

# 如果已经 clone 但没拉 submodule
git submodule update --init --depth 1

# 创建虚拟环境并安装依赖
python -m venv venv
venv\Scripts\activate
pip install pypinyin

# 编辑输入文件（汉字连写，无空格）
echo 树释想明 > chars.txt

# 运行拆解
python hanzi_split.py chars.txt

# 打包为网页可用的 JS
python build_js.py

# 浏览器打开 index.html 查看结果
```

## 输出格式

### hanzi_dict.json

```json
{
  "树": {
    "pinyin": "shù",
    "structure": "⿰",
    "components": [
      { "char": "木", "name": "木字", "position": "left" },
      { "char": "对", "name": "对部", "position": "right" }
    ]
  }
}
```

### 部件文件（如 树-left.json）

```json
{
  "character": "树",
  "component": "木",
  "position": "left",
  "strokes": ["M 100 200 Q ..."],
  "medians": [[[100, 200], [300, 400]]]
}
```

## 手动校准（overrides.json）

当自动笔画分配不准确时，可在 `overrides.json` 中手动指定。

### 格式 1：按顺序指定各部件笔画数

```json
{
  "阻": [2, 5]
}
```

### 格式 2：指定具体笔画索引（适用于书写顺序与部件顺序不一致的字）

```json
{
  "匠": {
    "outer": [0, 5],
    "inner": [1, 2, 3, 4]
  }
}
```

### 内置自动规则（无需手动配置）

- **走之底（⿺辶X）**：辶 自动取最后 3 笔
- **左耳旁（⿰阝X）**：阝 自动取前 2 笔

## 网页展示

`index.html` 提供逐字浏览功能：

- 点击「上一个」「下一个」或键盘 ← → / 空格翻页
- URL hash 定位：`index.html#逼` 直接跳转到指定汉字
- 每个部件用不同颜色的 SVG 笔画展示
- 完整字用部件颜色区分显示

## 结构类型

| 符号 | 结构 | 位置 |
|------|------|------|
| ⿰ | 左右 | left, right |
| ⿱ | 上下 | top, bottom |
| ⿲ | 左中右 | left, center, right |
| ⿳ | 上中下 | top, center, bottom |
| ⿴ | 全包围 | outer, inner |
| ⿵ | 上三包围 | outer, inner |
| ⿶ | 下三包围 | outer, inner |
| ⿷ | 左三包围 | outer, inner |
| ⿸ | 左上包围 | outer, inner |
| ⿹ | 右上包围 | outer, inner |
| ⿺ | 左下包围 | outer, inner |
| ⿻ | 重叠（跳过） | — |

## 许可证

- hanzi-writer-data: [Arphic Public License](https://raw.githubusercontent.com/chanind/hanzi-writer-data/master/ARPHICPL.TXT)
- cjkvi-ids: GPLv2
- 本工具代码: MIT
