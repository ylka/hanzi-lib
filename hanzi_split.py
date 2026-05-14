"""
汉字拆解工具
输入：一批汉字（空格隔开）
输出：
  1. hanzi_dict.json - 汉字字典，包含拼音、部件、位置信息
  2. 每个汉字的部件 JSON 文件（如 树-left.json, 树-center.json, 树-right.json）
     包含该部件对应的笔画 SVG path 数据

依赖数据源：
  - cjkvi-ids: IDS 拆解数据 + 笔画数
  - hanzi-writer-data: 笔画 SVG path 数据（从 CDN 获取）

用法：
  python hanzi_split.py 树 释 想 明
"""

import json
import os
import sys

# ============================================================
# IDS 结构符号 → 位置映射
# ============================================================
# ⿰ 左右结构: left, right
# ⿱ 上下结构: top, bottom
# ⿲ 左中右结构: left, center, right
# ⿳ 上中下结构: top, center, bottom
# ⿴ 全包围: outer, inner
# ⿵ 上三包围(缺下): outer, inner
# ⿶ 下三包围(缺上): outer, inner
# ⿷ 左三包围(缺右): outer, inner
# ⿸ 左上包围: outer, inner
# ⿹ 右上包围: outer, inner
# ⿺ 左下包围: outer, inner
# ⿻ 重叠: back, front

IDC_INFO = {
    '⿰': {'count': 2, 'positions': ['left', 'right']},
    '⿱': {'count': 2, 'positions': ['top', 'bottom']},
    '⿲': {'count': 3, 'positions': ['left', 'center', 'right']},
    '⿳': {'count': 3, 'positions': ['top', 'center', 'bottom']},
    '⿴': {'count': 2, 'positions': ['outer', 'inner']},
    '⿵': {'count': 2, 'positions': ['outer', 'inner']},
    '⿶': {'count': 2, 'positions': ['outer', 'inner']},
    '⿷': {'count': 2, 'positions': ['outer', 'inner']},
    '⿸': {'count': 2, 'positions': ['outer', 'inner']},
    '⿹': {'count': 2, 'positions': ['outer', 'inner']},
    '⿺': {'count': 2, 'positions': ['outer', 'inner']},
    '⿻': {'count': 2, 'positions': ['back', 'front']},
}

# ============================================================
# 常见部件名称表（可扩展）
# ============================================================
COMPONENT_NAMES = {
    '木': '木字旁', '氵': '三点水', '亻': '单人旁', '口': '口字',
    '日': '日字', '月': '月字', '心': '心字底', '忄': '竖心旁',
    '手': '手字', '扌': '提手旁', '火': '火字', '灬': '四点底',
    '土': '土字旁', '女': '女字旁', '金': '金字旁', '钅': '金字旁',
    '言': '言字旁', '讠': '言字旁', '人': '人字', '大': '大字',
    '小': '小字', '山': '山字', '石': '石字旁', '目': '目字',
    '田': '田字', '禾': '禾字旁', '米': '米字', '竹': '竹字头',
    '艹': '草字头', '宀': '宝盖头', '广': '广字头', '门': '门字框',
    '辶': '走之底', '又': '又字', '寸': '寸字', '刂': '立刀旁',
    '力': '力字', '十': '十字', '八': '八字', '厂': '厂字头',
    '尸': '尸字头', '弓': '弓字旁', '马': '马字', '鸟': '鸟字',
    '鱼': '鱼字', '虫': '虫字旁', '贝': '贝字底', '车': '车字旁',
    '王': '王字旁', '犭': '反犬旁', '纟': '绞丝旁', '食': '食字旁',
    '饣': '食字旁', '衤': '衣字旁', '礻': '示字旁', '采': '采字',
    '釆': '采字旁', '尺': '尺字', '相': '相字', '想': '想字',
    '木': '木字', '林': '林字', '休': '休字', '寺': '寺字',
    '里': '里字', '明': '明字', '思': '思字', '冖': '秃宝盖',
    '穴': '穴字头', '雨': '雨字头', '页': '页字', '见': '见字',
    '足': '足字旁', '身': '身字旁', '耳': '耳字旁', '舌': '舌字',
}


def get_component_name(char):
    """获取部件的名称"""
    if char in COMPONENT_NAMES:
        return COMPONENT_NAMES[char]
    return f'{char}部'


# ============================================================
# 数据加载
# ============================================================

def get_base_dir():
    """获取脚本所在目录"""
    return os.path.dirname(os.path.abspath(__file__))


def load_overrides():
    """加载手动校准配置"""
    override_path = os.path.join(get_base_dir(), 'overrides.json')
    if not os.path.isfile(override_path):
        return {}
    with open(override_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    # 过滤掉说明字段
    return {k: v for k, v in data.items() if not k.startswith('_')}


def load_ids_data():
    """从本地 ids.txt 加载 IDS 拆解数据"""
    local_path = os.path.join(get_base_dir(), 'ids.txt')
    if not os.path.isfile(local_path):
        print(f'  [错误] 本地文件不存在: ids.txt')
        print(f'  请先下载: https://raw.githubusercontent.com/cjkvi/cjkvi-ids/master/ids.txt')
        return {}

    print(f'  加载本地 IDS 数据: ids.txt')
    with open(local_path, 'r', encoding='utf-8') as f:
        content = f.read()

    ids_map = {}
    for line in content.split('\n'):
        if line.startswith('#') or not line.strip():
            continue
        parts = line.split('\t')
        if len(parts) >= 3:
            char = parts[1]
            # 取第一个 IDS（可能有多个变体用 [] 标注）
            ids_str = parts[2].split('[')[0].strip()
            ids_map[char] = ids_str
    return ids_map


def load_strokes_data():
    """从本地 ucs-strokes.txt 加载笔画数数据"""
    local_path = os.path.join(get_base_dir(), 'ucs-strokes.txt')
    if not os.path.isfile(local_path):
        print(f'  [错误] 本地文件不存在: ucs-strokes.txt')
        print(f'  请先下载: https://raw.githubusercontent.com/cjkvi/cjkvi-ids/master/ucs-strokes.txt')
        return {}

    print(f'  加载本地笔画数据: ucs-strokes.txt')
    with open(local_path, 'r', encoding='utf-8') as f:
        content = f.read()

    strokes_map = {}
    for line in content.split('\n'):
        if line.startswith('#') or not line.strip():
            continue
        parts = line.split('\t')
        if len(parts) >= 3:
            char = parts[1]
            # 笔画数可能有多个值（如 "4,5"），取第一个
            stroke_str = parts[2].split(',')[0].strip()
            try:
                strokes_map[char] = int(stroke_str)
            except ValueError:
                pass
    return strokes_map


def fetch_hanzi_writer_data(char):
    """从本地 writer_data 目录读取汉字笔画数据"""
    data_dir = os.path.join(get_base_dir(), 'writer_data', 'data')
    local_file = os.path.join(data_dir, f'{char}.json')

    if os.path.isfile(local_file):
        with open(local_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    print(f'  [警告] 本地无 "{char}" 的笔画数据: writer_data/data/{char}.json')
    return None


# ============================================================
# 拼音（简易方案，使用 Unicode 名称提取）
# ============================================================

# 内置常用字拼音表（可扩展，或接入 pypinyin 库）
PINYIN_TABLE = {}


def load_pinyin_from_unihan():
    """尝试从 Unihan 数据获取拼音，这里用简易内置表"""
    # 如果安装了 pypinyin 则使用它
    try:
        from pypinyin import pinyin, Style
        return None  # 标记使用 pypinyin
    except ImportError:
        return PINYIN_TABLE


def get_pinyin(char):
    """获取汉字拼音"""
    try:
        from pypinyin import pinyin, Style
        result = pinyin(char, style=Style.TONE)
        if result:
            return result[0][0]
    except ImportError:
        pass

    # 回退：返回空
    return ''


# ============================================================
# IDS 解析
# ============================================================

def parse_ids(ids_str):
    """
    解析 IDS 字符串，返回结构信息
    返回: (idc_char, [component1, component2, ...]) 或 None
    只解析第一层结构
    """
    if not ids_str:
        return None

    # 第一个字符应该是 IDC
    first = ids_str[0]
    if first not in IDC_INFO:
        return None

    info = IDC_INFO[first]
    count = info['count']

    # 提取部件（需要递归处理嵌套 IDS）
    components = []
    pos = 1
    chars = list(ids_str)

    for _ in range(count):
        if pos >= len(chars):
            break
        comp, end_pos = extract_component(chars, pos)
        components.append(comp)
        pos = end_pos

    if len(components) == count:
        return (first, components)
    return None


def extract_component(chars, start):
    """
    从 chars[start] 开始提取一个完整的部件
    如果是 IDC 开头则递归提取整个子树，否则就是单个字符
    返回: (component_string, end_position)
    """
    if start >= len(chars):
        return ('', start)

    ch = chars[start]
    if ch in IDC_INFO:
        # 这是一个嵌套结构，需要提取整个子树
        count = IDC_INFO[ch]['count']
        end = start + 1
        result = ch
        for _ in range(count):
            sub, end = extract_component(chars, end)
            result += sub
        return (result, end)
    else:
        return (ch, start + 1)


def get_top_level_component_char(comp_str):
    """
    获取部件的显示字符
    如果部件本身是单字符就直接返回
    如果是嵌套 IDS，返回整个字符串（后续可以尝试查找对应的单字）
    """
    if len(comp_str) == 1:
        return comp_str
    return comp_str


# ============================================================
# 笔画分配
# ============================================================

def allocate_strokes(char, components, strokes_map, writer_data, overrides, ids_str=None):
    """
    根据部件笔画数，将 hanzi-writer-data 的笔画分配给各部件
    返回: [(component_char, stroke_indices), ...]
    """
    if not writer_data:
        return None

    total_strokes = len(writer_data['strokes'])

    # 优先使用手动校准
    if char in overrides:
        manual = overrides[char]

        # 格式2: 对象 {position: [索引数组]}
        if isinstance(manual, dict):
            positions = IDC_INFO[ids_str[0]]['positions'] if ids_str and ids_str[0] in IDC_INFO else []
            allocations = []
            for i, comp in enumerate(components):
                pos = positions[i] if i < len(positions) else f'part{i}'
                if pos in manual:
                    indices = manual[pos]
                    if all(0 <= idx < total_strokes for idx in indices):
                        allocations.append((comp, indices))
                    else:
                        print(f'  [警告] "{char}" overrides 中 "{pos}" 索引越界')
                        allocations = None
                        break
                else:
                    print(f'  [警告] "{char}" overrides 缺少位置 "{pos}"')
                    allocations = None
                    break
            if allocations:
                return allocations

        # 格式1: 数组 [n1, n2, ...]
        elif isinstance(manual, list):
            if len(manual) == len(components) and sum(manual) == total_strokes:
                allocations = []
                idx = 0
                for i, count in enumerate(manual):
                    allocations.append((components[i], list(range(idx, idx + count))))
                    idx += count
                return allocations
            else:
                print(f'  [警告] "{char}" 的 overrides 配置无效: {manual}, 部件数={len(components)}, 总笔画={total_strokes}')

    # 自动规则：走之底（⿺辶X）- 辶 是最后3笔
    if (ids_str and ids_str[0] == '⿺' and len(components) == 2
            and get_top_level_component_char(components[0]) == '辶'):
        outer_count = 3
        inner_count = total_strokes - outer_count
        if inner_count > 0:
            allocations = [
                (components[0], list(range(inner_count, total_strokes))),  # 辶在最后
                (components[1], list(range(0, inner_count))),              # 内部在前
            ]
            return allocations

    # 自动规则：左耳旁（⿰阝X）- 阝 是前2笔
    if (ids_str and ids_str[0] == '⿰' and len(components) == 2
            and get_top_level_component_char(components[0]) == '阝'):
        left_count = 2
        right_count = total_strokes - left_count
        if right_count > 0:
            allocations = [
                (components[0], list(range(0, left_count))),
                (components[1], list(range(left_count, total_strokes))),
            ]
            return allocations

    # 获取每个部件的笔画数
    comp_stroke_counts = []
    for comp in components:
        comp_char = get_top_level_component_char(comp)
        if comp_char in strokes_map:
            comp_stroke_counts.append(strokes_map[comp_char])
        else:
            # 尝试计算嵌套部件的笔画数之和
            count = estimate_strokes_from_ids(comp, strokes_map)
            if count > 0:
                comp_stroke_counts.append(count)
            else:
                comp_stroke_counts.append(0)

    # 检查笔画数之和是否匹配
    total_comp_strokes = sum(comp_stroke_counts)

    if total_comp_strokes == total_strokes and all(c > 0 for c in comp_stroke_counts):
        # 完美匹配，按顺序分配
        allocations = []
        idx = 0
        for i, count in enumerate(comp_stroke_counts):
            allocations.append((components[i], list(range(idx, idx + count))))
            idx += count
        return allocations

    # 不完全匹配的情况
    if all(c > 0 for c in comp_stroke_counts):
        # 所有部件笔画数已知但总和不等于实际笔画数
        # 按比例分配实际笔画数
        ratio_total = sum(comp_stroke_counts)
        adjusted = []
        remaining = total_strokes
        for i, count in enumerate(comp_stroke_counts):
            if i == len(comp_stroke_counts) - 1:
                adjusted.append(remaining)
            else:
                alloc = round(count / ratio_total * total_strokes)
                alloc = max(1, min(alloc, remaining - (len(comp_stroke_counts) - i - 1)))
                adjusted.append(alloc)
                remaining -= alloc

        if all(a > 0 for a in adjusted) and sum(adjusted) == total_strokes:
            allocations = []
            idx = 0
            for i, count in enumerate(adjusted):
                allocations.append((components[i], list(range(idx, idx + count))))
                idx += count
            return allocations

    # 只有一个未知部件
    if comp_stroke_counts.count(0) == 1:
        known_total = sum(c for c in comp_stroke_counts if c > 0)
        if known_total < total_strokes:
            remaining = total_strokes - known_total
            comp_stroke_counts = [c if c > 0 else remaining for c in comp_stroke_counts]
            allocations = []
            idx = 0
            for i, count in enumerate(comp_stroke_counts):
                allocations.append((components[i], list(range(idx, idx + count))))
                idx += count
            return allocations

    # 无法精确分配
    print(f'  [提示] "{char}" 笔画分配不精确: 部件笔画={comp_stroke_counts}, 总笔画={total_strokes}')
    return None


def estimate_strokes_from_ids(ids_str, strokes_map):
    """估算嵌套 IDS 的总笔画数"""
    total = 0
    for ch in ids_str:
        if ch in IDC_INFO:
            continue  # 跳过 IDC 符号
        if ch in strokes_map:
            total += strokes_map[ch]
        else:
            return 0  # 有未知部件，无法估算
    return total


# ============================================================
# 主流程
# ============================================================

def process_characters(chars, output_dir):
    """处理一批汉字"""
    print('加载数据源...')
    ids_map = load_ids_data()
    strokes_map = load_strokes_data()
    overrides = load_overrides()

    if not ids_map:
        print('[错误] 无法加载 IDS 数据，退出')
        return

    if overrides:
        print(f'  已加载 {len(overrides)} 条手动校准')

    os.makedirs(output_dir, exist_ok=True)

    hanzi_dict = {}

    for char in chars:
        print(f'\n处理: {char}')

        # 1. 获取 IDS 拆解
        ids_str = ids_map.get(char)
        if not ids_str:
            print(f'  [跳过] 未找到 "{char}" 的 IDS 数据')
            continue

        print(f'  IDS: {ids_str}')

        # 2. 解析第一层结构
        parsed = parse_ids(ids_str)
        if not parsed:
            print(f'  [跳过] 无法解析 "{char}" 的 IDS: {ids_str}')
            continue

        idc, components = parsed

        # 跳过重叠结构（⿻），无法可靠拆分笔画
        if idc == '⿻':
            print(f'  [跳过] "{char}" 为重叠结构(⿻)，忽略')
            continue

        positions = IDC_INFO[idc]['positions']
        print(f'  结构: {idc} -> {components} -> 位置: {positions}')

        # 3. 获取拼音
        py = get_pinyin(char)

        # 4. 获取 hanzi-writer-data
        writer_data = fetch_hanzi_writer_data(char)

        # 5. 分配笔画
        allocations = None
        if writer_data:
            allocations = allocate_strokes(char, components, strokes_map, writer_data, overrides, ids_str)

        # 6. 构建字典条目
        comp_list = []
        for i, comp in enumerate(components):
            comp_char = get_top_level_component_char(comp)
            position = positions[i] if i < len(positions) else f'part{i}'
            comp_list.append({
                'char': comp_char,
                'name': get_component_name(comp_char),
                'position': position,
            })

        hanzi_dict[char] = {
            'pinyin': py,
            'structure': idc,
            'components': comp_list,
        }

        # 7. 生成部件 JSON 文件
        if allocations and writer_data:
            for i, (comp, indices) in enumerate(allocations):
                position = positions[i] if i < len(positions) else f'part{i}'
                comp_data = {
                    'character': char,
                    'component': get_top_level_component_char(comp),
                    'position': position,
                    'strokes': [writer_data['strokes'][j] for j in indices],
                    'medians': [writer_data['medians'][j] for j in indices],
                }
                filename = f'{char}-{position}.json'
                filepath = os.path.join(output_dir, filename)
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(comp_data, f, ensure_ascii=False, indent=2)
                print(f'  生成: {filename} ({len(indices)} 笔)')
        else:
            print(f'  [提示] 无法为 "{char}" 生成部件文件（笔画数据不可用或分配失败）')

    # 8. 输出汉字字典
    dict_path = os.path.join(output_dir, 'hanzi_dict.json')
    with open(dict_path, 'w', encoding='utf-8') as f:
        json.dump(hanzi_dict, f, ensure_ascii=False, indent=2)
    print(f'\n完成! 字典已保存到: {dict_path}')
    print(f'共处理 {len(hanzi_dict)} 个汉字')


def main():
    if len(sys.argv) < 2:
        print('用法: python hanzi_split.py <输入文件>')
        print('示例: python hanzi_split.py chars.txt')
        print('')
        print('输入文件格式: 每个汉字紧挨着，无空格，如: 树释想明')
        sys.exit(1)

    input_file = sys.argv[1]
    if not os.path.isfile(input_file):
        print(f'[错误] 文件不存在: {input_file}')
        sys.exit(1)

    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read().strip()

    # 提取所有汉字字符（过滤空白和非汉字）
    all_chars = [c for c in content if '\u4e00' <= c <= '\u9fff' or '\u3400' <= c <= '\u4dbf' or '\U00020000' <= c <= '\U0002a6df']

    # 去重保持顺序
    seen = set()
    unique_chars = []
    for c in all_chars:
        if c not in seen:
            seen.add(c)
            unique_chars.append(c)

    print(f'从文件读取到 {len(unique_chars)} 个汉字')

    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
    process_characters(unique_chars, output_dir)


if __name__ == '__main__':
    main()
