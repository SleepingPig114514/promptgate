# -*- coding: utf-8 -*-
"""校验一幕分镜稿的镜数是否落在剧本页头定下的区间内。

剧本全文版（渲染 html）每一场标题旁写着「镜 3 · 落地遇袭，立『开疆＝战斗』」。
那是作者定的上游约束：成稿镜数必须落在各场镜数之和的区间里。
实测过一次失败：剧本给 11–13 镜，稿子写成 8 镜，整幕节奏因此偏平。

用法：
  python check_shotcount_vs_script.py --html 剧本视图.html --sb 12_分镜/第01幕.md --act 1
  （锚点默认「第N幕」；文件里是「第 2 幕 一年之内」这类写法时用 --start/--end 显式指定）

退出码：0 = 落在区间内；1 = 偏离（这就是闸门）。
"""
import argparse
import html as htmllib
import re
import sys


def scenes_in(seg):
    out = []
    pat = r'<span class="sc-name">(.*?)</span><span class="sc-meta">(.*?)</span>'
    for m in re.finditer(pat, seg, re.S):
        name = htmllib.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
        meta = htmllib.unescape(re.sub(r'<[^>]+>', '', m.group(2))).replace('\\u3000', ' ').strip()
        nums = re.findall(r'镜\s*([0-9]+)(?:\s*[–-]\s*([0-9]+))?', meta)
        if not nums:
            continue
        lo = sum(int(x) for x, _ in nums)
        hi = sum(int(y or x) for x, y in nums)
        out.append((name, meta.split('·')[0].strip(), lo, hi))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--html', required=True)
    ap.add_argument('--sb', required=True)
    ap.add_argument('--act', type=int, required=True)
    ap.add_argument('--start', default=None)
    ap.add_argument('--end', default=None)
    a = ap.parse_args()

    s = open(a.html, encoding='utf-8').read()
    start_txt = a.start or ('第%d幕' % a.act)
    i = s.find(start_txt)
    if i < 0:
        i = s.find('第 %d 幕' % a.act)
    if i < 0:
        sys.exit('找不到该幕起始锚点：%s（用 --start 指定）' % start_txt)

    if a.end:
        j = s.find(a.end, i)
    else:
        m = re.search(r'第\s*%d\s*幕' % (a.act + 1), s[i + len(start_txt):])
        j = (i + len(start_txt) + m.start()) if m else len(s)
    if j < 0:
        j = len(s)

    scenes = scenes_in(s[i:j])
    if not scenes:
        sys.exit('该幕里一个场都没解析到——锚点可能取错了')
    lo = sum(x[2] for x in scenes)
    hi = sum(x[3] for x in scenes)

    sb = open(a.sb, encoding='utf-8').read()
    seen = {}
    for n, sec in re.findall(r'镜 %d-(\d+)\s*\|\s*(\d+)\s*\|' % a.act, sb):
        seen.setdefault(int(n), int(sec))

    print('剧本第%d幕：' % a.act)
    for name, mk, l, h in scenes:
        print('  %-22s %-8s (%d–%d)' % (name[:22], mk, l, h))
    print('剧本合计：%d–%d 镜' % (lo, hi))
    print('分镜实有：%d 镜（%d 秒）  %s' % (len(seen), sum(seen.values()),
                                         '/'.join(str(seen[k]) for k in sorted(seen))))

    ok = lo <= len(seen) <= hi
    print('判定：' + ('✅ 落在区间内' if ok else '❌ 偏离（差 %+d 镜）' % (lo - len(seen))))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
