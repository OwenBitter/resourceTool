#!/usr/bin/env python3
"""批量打标签 — 根据演员名匹配属性标签。

基于 ACTRESS_TAGS 字典（女优→属性标签映射），为所有影片自动补全演员属性标签。

用法:
    cd e:/tools/_dev/resourceTool
    python scripts/tag_actresses.py              # 预览模式
    python scripts/tag_actresses.py --apply       # 写入 Excel
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from web.shared import get_excel, invalidate_excel_cache
from web.server_state import invalidate_state


# --- Actress -> Tags Knowledge Base ---
# 女优→属性标签映射。key=演员名, value=英文逗号分隔的标签
ACTRESS_TAGS = {
    '河北彩花': '美乳,清纯,美少女',
    '深田咏美': '巨乳,痴女,Gcup+',
    '枫富爱': '巨乳,美腿,美少女,Fcup',
    '三上悠亚': '巨乳,偶像,美少女,Gcup+',
    '桃乃木香奈': '美乳,美少女,清纯',
    '石川澪': '美乳,美少女,清纯',
    '大桥未久': '美乳,熟女,引退',
    '凪光': '巨乳,丰满,Gcup+',
    '高桥圣子': '巨乳,写真偶像,Gcup+',
    '新有菜': '美腿,美少女,清纯,苗条',
    '枫花恋': '美乳,美少女,清纯',
    '樱空桃': '巨乳,美少女,Gcup+',
    'JULIA': '巨乳,熟女,Gcup+',
    '天使萌': '美乳,美少女,清纯',
    '梦实香苗': '巨乳,痴女,丰满',
    '七森莉莉': '巨乳,美少女,偶像',
    '希岛爱理': '美乳,清纯,苗条',
    '松下纱荣子': '巨乳,熟女,OL,Fcup',
    '金松季歩': '美腿,清纯,美少女',
    '小宵虎南': '巨乳,丰满,Gcup+',
    '明里䌷': '美乳,美少女,清纯',
    '橘玛丽': '美乳,清纯,美少女',
    '森泽佳奈': '美乳,清纯,苗条',
    '相泽南': '美乳,美少女,清纯',
    '七海蒂娜': '美乳,美少女,清纯',
    '清野咲': '美乳,美少女',
    '东云美玲': '巨乳,丰满,熟女',
    '安斋拉拉': '巨乳,丰满,Gcup+',
    '佐山爱': '巨乳,熟女,丰满',
    '藤浦惠': '巨乳,熟女,丰满',
    '篠田优': '巨乳,熟女,丰满',
    '天海翼': '美乳,美少女,偶像',
    '白峰美羽': '美腿,巨乳,美少女',
    '五日市芽依': '美乳,清纯,美少女',
    '新妻优香': '美乳,清纯,美少女',
    '多人': '合集',
    '本庄铃': '美乳,清纯,美少女',
    '实滨瑞希': '美乳,清纯,美少女',
    '星宫一花': '巨乳,美少女,Fcup',
    '星宮一花': '巨乳,美少女,Fcup',
    '桃谷绘里香': '美乳,美少女,引退',
    '森日向子': '美乳,美少女,清纯',
    '楪可怜': '巨乳,美少女,Fcup',
    '水野朝陽': '巨乳,熟女,丰满',
    '神木丽': '美乳,美少女,清纯',
    '北岡果林': '美乳,美少女',
    '香水纯': '美乳,美少女,清纯',
    '佐佐木咲': '美乳,美少女',
    '七泽美亚': '美乳,美少女,清纯',
    '七濑爱丽丝': '巨乳,美少女,Fcup',
    '八蜜凛': '巨乳,美少女,Fcup',
    '北野未奈': '美乳,美少女,清纯',
    '白桃花': '美乳,美少女',
    '小仓由菜': '美乳,美少女,清纯',
    '小凑四叶': '美乳,美少女,清纯',
    '山岸爱香': '巨乳,美少女,Fcup',
    '岬奈奈美': '美乳,美少女,清纯',
    '恋渊桃奈': '美乳,清纯,美少女',
    '濑户环奈': '美乳,美少女,苗条',
    '爱乃娜美': '巨乳,美少女,Fcup',
    '美乃雀': '美乳,美少女,清纯',
    '美园和花': '巨乳,丰满,Fcup',
    '美谷朱里': '美乳,美少女,清纯',
    '广濑成美': '美腿,美少女,苗条',
    '惠理': '巨乳,熟女,丰满',
    '静河': '美乳,清纯',
    '黒島玲衣': '美乳,美少女',
    '戸田真琴': '美乳,美少女,清纯',
    '枫可怜': '美乳,美少女,清纯',
    '坂井美樱': '美乳,美少女',
    '山田鈴奈': '美乳,清纯',
    '宮下華奈': '美乳,清纯',
    '水卜樱': '巨乳,美少女,Gcup+',
    '幸村泉希': '美乳,清纯',
    '斋藤亚美里': '美乳,清纯',
    '白川柚子': '美乳,美少女',
    '百永纱里奈': '美腿,美少女,苗条',
    '篠真有': '美乳,清纯',
    '宇野美玲': '美乳,美少女',
    '渚恋生': '美乳,美少女',
    '夏目响': '巨乳,丰满',
    '宫岛芽衣': '美乳,美少女,清纯',
    '爱弓凉': '美乳,美少女,清纯',
    '一心绘里香': '巨乳,美少女,Fcup',
    '七岛舞': '美乳,美少女',
    '三叶千春': '美乳,清纯',
    '三宫椿': '美乳,美少女,清纯',
    '仁藤沙耶香': '巨乳,美少女,Fcup',
    '仓木华': '美乳,清纯',
    '伊藤彩': '美乳,美少女',
    '佐野由真': '美乳,清纯',
    '佳澄果穗': '巨乳,熟女,丰满',
    '儿玉七海': '美乳,美少女,清纯',
    '八挂海': '美乳,美少女',
    '冬月枫': '美乳,美少女,清纯',
    '凉森玲梦': '巨乳,Fcup,美少女',
    '北野望': '美乳,美少女,清纯',
    '友田彩也香': '美乳,美少女,辣妹',
    '叶月桃': '巨乳,丰满,Fcup',
    '吉田志织': '美乳,清纯',
    '园田美樱': '巨乳,美少女,Fcup',
    '坂口美穗乃': '美乳,美少女,清纯',
    '浜崎真緒': '巨乳,丰满,Fcup',
    '篠原いよ': '美乳,清纯',
    '鷲尾芽衣': '巨乳,丰满,Gcup+',
    '香椎花乃': '美乳,清纯',
    '本乡爱': '美乳,美少女',
    '宮本留衣': '美乳,清纯',
    '小川阿佐美': '美乳,熟女',
    '小沢菜穂': '美乳,清纯',
    '小野夕子': '巨乳,美少女,Fcup',
    '广濑百合': '美乳,美少女',
    '广濑里绪菜': '美腿,美少女,苗条',
    '彩月七绪': '美乳,美少女,清纯',
    '彩美旬果': '美乳,美少女,清纯',
    '早野诗': '美乳,清纯',
    '有原步美': '美乳,清纯',
    '有坂深雪': '美乳,清纯,苗条',
    '朝田日葵': '美乳,美少女',
    '松村芽久未': '美乳,清纯',
    '神宫寺奈绪': '美乳,美少女,清纯',
    '樱木凛': '美乳,美少女,清纯',
    '樱羽和佳': '巨乳,美少女,Fcup',
    '水户香奈': '巨乳,熟女,丰满',
    '希崎杰西卡': '美乳,美少女,OL',
    '波多野结衣': '美乳,熟女,清纯',
    '浅野心': '美乳,清纯',
    '白上咲花': '美乳,美少女,清纯',
    '仁美まどか': '美乳,美少女',
    '河北恵美': '美乳,熟女,丰满',
    '结城莉乃': '美乳,清纯',
    '美竹铃': '美乳,美少女,清纯',
    '苍山爱奈': '美乳,清纯',
    '菫美香': '美乳,清纯',
    '華嶋れい菜': '美腿,美少女,苗条',
    '蒂亚': '美乳,美少女,清纯',
    '藤井一夜': '美乳,清纯',
    '藤森里穂': '巨乳,Fcup,美少女',
    '蜜美杏': '巨乳,美少女,Fcup',
    '里美尤利娅': '美乳,美少女,清纯',
    '铃音真由': '美乳,清纯',
    '铃音麻友': '美乳,美少女',
    '新妻ゆうか': '美乳,清纯,美少女',
    '素人': '素人',
}


def main():
    parser = argparse.ArgumentParser(description='根据演员名批量打属性标签')
    parser.add_argument('--apply', action='store_true', help='写入 Excel')
    args = parser.parse_args()

    excel = get_excel('movies')
    records = excel.get_all_records()

    tag_col = excel._get_column_index('tags')
    matched = 0
    no_actor = 0
    not_found = 0
    tag_counts: dict[str, int] = {}

    for r in records:
        movie_id = r.get('movie_id', '')
        actor = (r.get('actor', '') or '').strip()
        if not actor:
            no_actor += 1
            continue

        actress_tags = ACTRESS_TAGS.get(actor)
        if not actress_tags:
            not_found += 1
            continue

        existing = (r.get('tags', '') or '').strip()
        existing_set = set(t.strip() for t in existing.split(',') if t.strip())
        new_set = set(t.strip() for t in actress_tags.split(',') if t.strip())

        # 新标签在前，保留已有标签（去重后保留原始顺序）
        merged_list = list(dict.fromkeys(list(new_set) | existing_set))
        merged = ','.join(merged_list)

        matched += 1
        for t in new_set:
            tag_counts[t] = tag_counts.get(t, 0) + 1

        if args.apply:
            row = excel.find_row_by_id(movie_id)
            if row:
                row[tag_col].value = merged

    if args.apply:
        excel.save()
        invalidate_excel_cache('movies')
        invalidate_state('movies')

    print(f'=== 演员属性标签分析 ===')
    print(f'总影片数:   {len(records)}')
    print(f'匹配成功:   {matched}')
    print(f'无演员字段: {no_actor}')
    print(f'演员未收录: {not_found}')
    print()

    if tag_counts:
        print(f'标签分布:')
        for tag, cnt in sorted(tag_counts.items(), key=lambda x: -x[1]):
            print(f'  {tag:20s} {cnt}')

    print()
    if args.apply:
        print(f'✅ 已写入 Excel')
    else:
        print(f'💡 预览模式。使用 --apply 实际写入。')


if __name__ == '__main__':
    main()
