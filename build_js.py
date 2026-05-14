"""
将 output 目录中的 hanzi_dict.json 和所有部件 JSON 打包成内联 JS 文件和 TS 文件，
供 index.html 直接引用（JS），或供 TypeScript 项目导入（TS）。

用法：
  python build_js.py
"""

import json
import os
import glob


COMPONENTS_TS_TYPES = """\
export interface ComponentData {
  character: string;
  component: string;
  position: string;
  strokes: string[];
  medians: number[][][];
}

export type ComponentsMap = Record<string, ComponentData>;
"""

HANZI_DICT_TS_TYPES = """\
export interface HanziComponent {
  char: string;
  name: string;
  position: string;
}

export interface HanziEntry {
  pinyin: string;
  structure: string;
  components: HanziComponent[];
}

export type HanziDict = Record<string, HanziEntry>;
"""


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.join(base_dir, 'output')
    js_dir = os.path.join(base_dir, 'js')
    os.makedirs(js_dir, exist_ok=True)

    # ── 打包所有部件数据 ──────────────────────────────────────────
    all_components = {}
    for f in glob.glob(os.path.join(output_dir, '*-*.json')):
        name = os.path.basename(f).replace('.json', '')
        with open(f, 'r', encoding='utf-8') as fp:
            all_components[name] = json.load(fp)

    # JS
    js_path = os.path.join(js_dir, 'components_all.js')
    with open(js_path, 'w', encoding='utf-8') as fp:
        fp.write('const COMPONENTS_DATA = ')
        json.dump(all_components, fp, ensure_ascii=False)
        fp.write(';\n')

    # TS
    ts_path = os.path.join(js_dir, 'components_all.ts')
    with open(ts_path, 'w', encoding='utf-8') as fp:
        fp.write(COMPONENTS_TS_TYPES)
        fp.write('\n')
        fp.write('export const COMPONENTS_DATA: ComponentsMap = ')
        json.dump(all_components, fp, ensure_ascii=False)
        fp.write(';\n')

    # ── 打包汉字字典 ──────────────────────────────────────────────
    dict_path = os.path.join(output_dir, 'hanzi_dict.json')
    with open(dict_path, 'r', encoding='utf-8') as fp:
        hanzi_dict = json.load(fp)

    # JS
    js_dict_path = os.path.join(js_dir, 'hanzi_dict.js')
    with open(js_dict_path, 'w', encoding='utf-8') as fp:
        fp.write('const HANZI_DICT = ')
        json.dump(hanzi_dict, fp, ensure_ascii=False)
        fp.write(';\n')

    # TS
    ts_dict_path = os.path.join(js_dir, 'hanzi_dict.ts')
    with open(ts_dict_path, 'w', encoding='utf-8') as fp:
        fp.write(HANZI_DICT_TS_TYPES)
        fp.write('\n')
        fp.write('export const HANZI_DICT: HanziDict = ')
        json.dump(hanzi_dict, fp, ensure_ascii=False)
        fp.write(';\n')

    print(f'完成: {len(all_components)} 个部件, {len(hanzi_dict)} 个汉字')
    print(f'  -> {js_path}')
    print(f'  -> {ts_path}')
    print(f'  -> {js_dict_path}')
    print(f'  -> {ts_dict_path}')


if __name__ == '__main__':
    main()
