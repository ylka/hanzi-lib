"""
将 output 目录中的 hanzi_dict.json 和所有部件 JSON 打包成内联 JS 文件，
供 index.html 直接引用，实现零网络请求的即时展示。

用法：
  python build_js.py
"""

import json
import os
import glob


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.join(base_dir, 'output')

    # 打包所有部件数据
    all_components = {}
    for f in glob.glob(os.path.join(output_dir, '*-*.json')):
        name = os.path.basename(f).replace('.json', '')
        with open(f, 'r', encoding='utf-8') as fp:
            all_components[name] = json.load(fp)

    js_path = os.path.join(output_dir, 'components_all.js')
    with open(js_path, 'w', encoding='utf-8') as fp:
        fp.write('const COMPONENTS_DATA = ')
        json.dump(all_components, fp, ensure_ascii=False)
        fp.write(';\n')

    # 打包汉字字典
    dict_path = os.path.join(output_dir, 'hanzi_dict.json')
    with open(dict_path, 'r', encoding='utf-8') as fp:
        hanzi_dict = json.load(fp)

    js_dict_path = os.path.join(output_dir, 'hanzi_dict.js')
    with open(js_dict_path, 'w', encoding='utf-8') as fp:
        fp.write('const HANZI_DICT = ')
        json.dump(hanzi_dict, fp, ensure_ascii=False)
        fp.write(';\n')

    print(f'完成: {len(all_components)} 个部件, {len(hanzi_dict)} 个汉字')
    print(f'  -> {js_path}')
    print(f'  -> {js_dict_path}')


if __name__ == '__main__':
    main()
