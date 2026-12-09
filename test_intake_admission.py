# -*- coding: utf-8 -*-
"""离线准入回归（自足：自己在临时目录搭运行根，正式集只读）。

跑法（在 promptgate 内或任意副本内都行，**不需要**先手工准备 out/requests）：
    python -B test_intake_admission.py

夹具全在 tests/fixtures/intake_admission/（见该目录 README）：
  · requests/    17 个 camera_language 归档原件，与 out/requests 同名同字节
  · frozen_v0.2/ camera 归档当时 v0.2 的 64 个 YAML 快照（主库 241 ／ 条件 46 ＝ 284）

setUpClass 用它们搭两个运行根，所有子进程只在副本里跑：
  · live    当前库（现 302 条）＋夹具 —— 一般准入/闸门用例
  · frozen  284 快照＋夹具 —— 只给 --camera-archive-replay 与历史回放：
            归档摘要与旧库快照逐字节绑定，现库已经变过，拿现库重放必然被拒（设计如此）。
跑完核正式件指纹（rulesets、两个 source md、out/requests 的 camera 件）没变，
即「不得对正式集直接写」由构造保证，不靠人记得先拷副本。

唯一前提：运行根要能自举完整（README/specs/rules/_zt 在）。残拷贝上实写用例会 skip
并说明缺什么 —— 它走 apply 的 build_packs + selfcheck 真路径，那两步要读这些文件。
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import skill_intake as si


HERE = Path(__file__).resolve().parent
FIX = HERE / 'tests/fixtures/intake_admission'
REQ_FIX = FIX / 'requests'
FROZEN_V2 = FIX / 'frozen_v0.2'
SET = 'rulesets/v0.2_promptwriting'
# 旧集（0.1.0，86 条）2026-12-09 起归档：作为「不含新判据的旧库」用于授权边界测试
OLD_RS = 'archive/rulesets/v0.1_antidestroy_20261209'
STAGE_SKILLS = ('ksrsdv7', 'cinema-director')
CLAUSES_NAME = 'camera_language_02_条款.yaml'
TAGS_NAME = 'camera_language_05_标签_结果.md'
BASELINE_NAME = 'camera_language_基线.json'
REVIEW_NAMES = ('camera_language_04_复核_结果_01.md', 'camera_language_04_复核_结果_02.md')
T03_NAMES = (('camera_language_03_裁决_01.md', 'camera_language_03_裁决结果_01.md'),
             ('camera_language_03_裁决_02.md', 'camera_language_03_裁决结果_02.md'))
COLS = ('#', 'id', '可判性', '防废性', '改法可执行', '同判法', '包含方向', '结论', '理由', *si.T04_EVIDENCE)
FILL_REASON = '离线夹具：该对是现库新增候选（归档里没有这一对），按不同判法留底。'


def table(columns, rows):
    def line(cells):
        return '| ' + ' | '.join(str(c).replace('|', r'\|') for c in cells) + ' |\n'
    return line(columns) + line(['---'] * len(columns)) + ''.join(line(row) for row in rows)


def groups(out, status):
    return set(re.findall(rf'^  \[{status}\] (\S+) ·', out, re.M))


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def formal_hashes():
    """正式集指纹：规则集全部 yaml ＋ 两个引用原文 ＋ out/requests 里的 camera 归档件。"""
    files = [HERE / 'skills/ksrsdv7/references/camera_language.md',
             HERE / 'skills/cinema-director/references/21_渲染域总开关_写实×动漫×3DCG.md']
    files += sorted((HERE / 'rulesets').rglob('*.yaml'))
    requests = HERE / 'out/requests'
    if requests.is_dir():
        files += sorted(requests.glob('camera_language_*'))
    return {str(p.relative_to(HERE)): sha256(p) for p in files if p.is_file()}


def fixtures(root):
    """某个运行根里的夹具路径（都落在该根的 out/requests/）。"""
    d = Path(root) / 'out/requests'
    return {'clauses': d / CLAUSES_NAME,
            'tags': d / TAGS_NAME,
            'baseline': d / BASELINE_NAME,
            'reviews': [d / n for n in REVIEW_NAMES],
            't03': [(d / a, d / b) for a, b in T03_NAMES]}


def stage(frozen=False):
    """在系统临时目录搭一个最小运行根（代码＋小目录＋规则集＋两个技能＋夹具）。

    只跳过出片产物/存档/大目录；README、specs、rules 要带 —— 实写路径里的
    selfcheck.py 会读它们。frozen=True 时把 v0.2 换成归档当时的 284 快照（其它集不动）。
    """
    base = Path(tempfile.mkdtemp(prefix='admission-root-'))
    root = base / '视频生成/tools/promptgate'   # 与真库同构：selfcheck 按 ../../projects 找真稿样本
    root.mkdir(parents=True)
    assert not root.resolve().is_relative_to(HERE.resolve()), '运行根落在仓库里：%s' % root
    sample = HERE.parents[1] / 'projects/餐桌抢肉_20261205/01_参考/提示词/对坐吃饭_原话重生成_v1.md'
    if sample.is_file():
        dst = base / '视频生成/projects/餐桌抢肉_20261205/01_参考/提示词' / sample.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sample, dst)
    skip = {'out', 'local', 'skills', 'rulesets', 'tests', 'docs', 'reports',
            'coverage', '_archive', '_exp', '__pycache__', '.git'}
    for entry in HERE.iterdir():
        if entry.name in skip:
            continue
        if entry.is_dir():
            shutil.copytree(entry, root / entry.name)
        else:
            shutil.copy2(entry, root / entry.name)
    shutil.copytree(HERE / 'rulesets', root / 'rulesets')
    for name in STAGE_SKILLS:
        shutil.copytree(HERE / 'skills' / name, root / 'skills' / name)
    if frozen:
        shutil.rmtree(root / SET)
        shutil.copytree(FROZEN_V2, root / SET)
    requests = root / 'out/requests'
    requests.mkdir(parents=True)
    for p in REQ_FIX.iterdir():
        if p.is_file():
            shutil.copy2(p, requests / p.name)
    return root


class CitationAdmission(unittest.TestCase):
    SOURCE = 'skills/cinema-director/references/21_渲染域总开关_写实×动漫×3DCG.md'
    QUOTE = '动机光——每束光说得出来源'

    def test_real_multiplication_sign_path_reaches_t04(self):
        source = f'{self.SOURCE}:42「{self.QUOTE}」'
        cs = si.check_sources_mod()
        self.assertEqual(Path(cs.resolve(self.SOURCE)).resolve(), HERE / self.SOURCE)
        cite, = si.scan_source(source)[0]
        self.assertEqual((cite['path'], cite['lineno'], cite['status']), (self.SOURCE, 42, 'ok'))
        line = (HERE / self.SOURCE).read_text(encoding='utf-8').splitlines()[41]
        self.assertEqual(si.t04_sources({'source': source}), [(self.SOURCE, 42, 42, line)])

    def test_normal_path_and_invalid_citations_keep_original_checks(self):
        # 夹具是 out/requests 的同字节只读副本，不依赖正式目录
        normal = si.clause_index(si.load_fragment(str(REQ_FIX / CLAUSES_NAME))[0])['sp_walking_direction']['source']
        self.assertTrue(si.gate1(si.scan_source(normal)[0])[0])
        self.assertTrue(si.t04_sources({'source': normal}))
        missing = self.SOURCE.replace('21_渲染域', '21_不存在的渲染域')
        cases = (
            ('错名', f'{missing}:42「{self.QUOTE}」', 'missing', False),
            ('越界', f'{self.SOURCE}:9999「{self.QUOTE}」', 'drift', True),
            ('错引文', f'{self.SOURCE}:42「冰川海豹沿着极地浮冰潜游并追逐磷虾直到破晓」', 'drift', False),
        )
        for label, source, status, over in cases:
            with self.subTest(label=label):
                cite, = si.scan_source(source)[0]
                self.assertEqual((cite['status'], bool(cite['over'])), (status, over))
                self.assertFalse(si.gate1([cite])[0])
                if label != '错引文':
                    self.assertEqual(si.t04_sources({'source': source}), [])

    def test_t04_accepts_bound_evidence_and_rejects_wrong_quote_or_key(self):
        ident = 'vis_a_motivated_light'
        item = {'id': ident, 'source': f'{self.SOURCE}:42「{self.QUOTE}」',
                'ask': '若为A写实域，提示词里的每一束光是否都能指出物理来源（动机光），不存在无源光？'}
        existing = '- id: `vis_motivated_light_fixture`\n  ask: 画面有没有说清主光方向？'
        keys, sources = si.t04_fingerprints({ident: item}, existing)
        self.assertEqual(len(sources[ident]), 1)
        tag = '画风域/realistic'
        fields = dict(zip(COLS, [1, ident, '✓', '✓', '✓', '✓ —', '—', '收', '离线夹具',
                                     keys[ident], self.QUOTE, '每一束光是否都能指出物理来源',
                                     '写实列要求每束光能说出来源。', '标签', tag, '限定在写实域。',
                                     'vis_motivated_light_fixture', '旧条要求方向，新条要求来源。',
                                     '主光从画左打来。', '通过', '不通过']))

        def check(**changes):
            row = {'accept': True, 'reason': '离线夹具', 'fields': {**fields, **changes}}
            return si.review_evidence(row, item, keys[ident], sources[ident],
                                      {'vis_motivated_light_fixture'}, tag)

        self.assertIsNone(check())
        self.assertIn('缺可定位原文', check(原文片段='冰川海豹沿着极地浮冰潜游并追逐磷虾直到破晓'))
        wrong_keys, _ = si.t04_fingerprints({ident: item}, existing + '（已变）')
        self.assertNotEqual(keys[ident], wrong_keys[ident])
        self.assertIn('指纹不符', check(复核指纹=wrong_keys[ident]))


class IntakeAdmission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.live, cls.frozen = stage(), stage(frozen=True)
        cls.addClassCleanup(cls.clean)
        cls.formal = formal_hashes()
        cls.live_fx, cls.frozen_fx = fixtures(cls.live), fixtures(cls.frozen)
        # 本批 38 条的比对底是 238 条（frozen）；现库 302 已含 voice_footstep_gait 等，
        # 拿现库重放同一批只会撞「重复」，所以主套用 frozen 根，现库另有一条独立用例。
        cls.items = si.clause_index(si.load_fragment(str(cls.frozen_fx['clauses']))[0])
        cls.legacy_review = {i: row for p in cls.frozen_fx['reviews']
                             for i, row in si.load_verdict(str(p))[0].items()}
        cls.tmp = Path(tempfile.mkdtemp(prefix='admission-fixtures-'))
        cls.addClassCleanup(shutil.rmtree, str(cls.tmp), True)

    @classmethod
    def clean(cls):
        """拆根前核正式集指纹：本测试不许对正式集写任何一个字节。"""
        after = formal_hashes()
        changed = sorted(k for k in after.keys() | cls.formal.keys() if after.get(k) != cls.formal.get(k))
        try:
            if changed:
                raise AssertionError('测试改动了正式集：%s' % '、'.join(changed))
        finally:
            for root in (cls.live, cls.frozen):
                shutil.rmtree(root.parents[2], True)

    # ---------- 运行与夹具 ----------

    def intake(self, *args, root=None):
        """跑一次 skill_intake.py 子进程。

        不能叫 run —— unittest.TestCase.run 是执行入口，覆盖它会让整套用例静默不跑。
        """
        return subprocess.run([sys.executable, '-B', 'skill_intake.py', *map(str, args)],
                              cwd=root or self.frozen, text=True, encoding='utf-8', errors='replace',
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONDONTWRITEBYTECODE': '1'})

    def save(self, path, text):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
        return path

    def results(self, pairs):
        return [part for req, result in pairs for part in ('--t03', req, result)]

    def apply(self, reviews, pairs, *args, dry=True, rs=SET, fx=None, root=None,
              tags=None, clauses=None):
        fx = fx or self.frozen_fx
        options = [part for p in reviews for part in ('--verdict', p)]
        return self.intake('apply', clauses or fx['clauses'], '--ruleset', rs, '--tag-plan', tags or fx['tags'], *options,
                        *self.results(pairs), *args, *(['--dry-run'] if dry else []), root=root)

    def request_keys(self, directory, *ids, rs=SET, clauses=None, root=None):
        directory = Path(directory)
        prefix = directory / 't04'
        p = self.intake('t04plan', clauses or self.frozen_fx['clauses'], '--out', prefix, '--ruleset', rs,
                     *(['--only', *ids] if ids else []), root=root)
        self.assertEqual(p.returncode, 0, p.stdout)
        keys = {}
        for f in sorted(directory.glob('t04_*.md')):
            body = f.read_text(encoding='utf-8')
            self.assertNotIn('{{出处原文}}', body)
            for m in re.finditer(r'^- id: (\S+)$(?:(?!^- id: ).)*?^  _review_key: ([a-f0-9]{64})$', body, re.M | re.S):
                self.assertNotIn(m[1], keys)
                keys[m[1]] = m[2]
        self.assertEqual(set(keys), set(ids or self.items))
        return keys

    def archived_rows(self, fx):
        """旧 t03 裁决行按 (新条 id, 旧判据 id) 建索引 —— 正文原样复用，不重新判。"""
        rows = {}
        for _req, result in fx['t03']:
            for row in si.read_rate_rows(str(result)):
                rows[(row['new'], row['old'])] = row
        return rows

    def verdict_answer(self, request, archived):
        """按**本轮需求单**的候选对重建裁决表：旧对沿用归档正文，新出现的对补一条兜底。

        不能整份抄旧答：现库 302 后候选对会漂移（本次 缺 10、多 10），整份抄会被
        「送审/裁决对不符」拒掉，测试就变成在验证拒写而不是准入。
        """
        request = Path(request)
        lines = ['| # | 新条 id | 旧条 id | 同套/跨套 | 判定 | 疑似专属 | 理由 |',
                 '|---|---|---|---|---|---|---|']
        for i, pair in enumerate(si.read_rate_rows(str(request)), 1):
            hit = archived.get((pair['new'], pair['old']))
            kept = bool(hit) and hit['verdict'] in si.VERDICT_VALUES
            lines.append('| %d | %s | %s | %s | %s | %s | %s |'
                         % (i, pair['new'], pair['old'], pair['group'],
                            hit['verdict'] if kept else '不同判法',
                            hit['suspected'] if hit else '',
                            hit['reason'] if kept else FILL_REASON))
        head = '<!-- 送审 SHA256：%s -->\n\n' % si.text_sha(request.read_text(encoding='utf-8'))
        return head + '\n'.join(lines) + '\n'

    def prepare_t03(self, directory, *, rs=SET, fx=None, tags=None, clauses=None, replay=True, root=None):
        fx = fx or self.frozen_fx
        directory = Path(directory)
        p = self.intake('dups', clauses or fx['clauses'], '--ruleset', rs, '--tag-plan', tags or fx['tags'],
                     '--out-dir', directory, root=root)
        self.assertEqual(p.returncode, 0, p.stdout)
        paths = sorted(directory.glob('*_03_裁决*.md'))
        if not replay:
            self.assertEqual(len(paths), 1, p.stdout)
            self.assertIn('候选对：0 对', p.stdout)
            return [(paths[0], '-')]
        self.assertEqual(len(paths), 2, p.stdout)
        archived = self.archived_rows(fx)
        pairs = []
        for req, (_old_req, historical) in zip(paths, fx['t03']):
            # 有意标记为夹具：只复用归档里的逐对裁决正文，候选对以本轮需求单为准（无 AI 调用）。
            answer = self.verdict_answer(req, archived)
            pairs.append((req, self.save(directory / Path(historical).name, answer)))
        return pairs

    # ---------- 期望值一律从夹具推算 ----------

    def t03_rows(self, pairs):
        return [row for _req, answer in pairs for row in si.read_rate_rows(str(answer))]

    def shard_notes(self, pairs):
        """每份裁决的「N 对，同判法 h/d」期望串（只计同组对，按新条 id 去重）。"""
        notes = []
        for i, (_req, answer) in enumerate(pairs, 1):
            rows = si.read_rate_rows(str(answer))
            live = [r for r in rows if not r['cross']]
            hits = {r['new'] for r in live if r['verdict'] == '同判法'}
            covered = {r['new'] for r in live}
            rate = len(hits) / len(covered) if covered else 0.0
            notes.append('分片 %d：%d 对，同判法 %d/%d%s'
                         % (i, len(rows), len(hits), len(covered),
                            '，分片超线' if rate > si.SAME_RATE_LIMIT else ''))
        return notes

    def whole_rate(self, pairs):
        rows = [r for r in self.t03_rows(pairs) if not r['cross']]
        hits = {r['new'] for r in rows if r['verdict'] == '同判法'}
        covered = {r['new'] for r in rows}
        rate = len(hits) / len(covered) * 100 if covered else 0.0
        return len(hits), len(covered), '整篇 t03 同判法率：%d/%d = %.2f%%' % (len(hits), len(covered), rate)

    def excluded_ids(self, pairs):
        """明确排除 = t03 同判法 ∪ 旧 t04 有据不收；其余由调用方推。"""
        return ({r['new'] for r in self.t03_rows(pairs) if r['verdict'] == '同判法'} |
                {ident for ident, row in self.legacy_review.items()
                 if not row['accept'] and si.evidence_text(row['reason'])})

    # ---------- 用例 ----------

    def test_old_t04_cannot_authorize_v02(self):
        fx = self.frozen_fx
        for target in (SET, Path(SET).name, self.frozen / SET):
            p = self.intake('apply', fx['clauses'], '--ruleset', target, '--dry-run',
                         '--verdict', fx['reviews'][0], '--tag-plan', fx['tags'])
            self.assertEqual(p.returncode, 7, p.stdout)
            self.assertIn('整篇 t03', p.stdout)
        p = self.intake('apply', fx['clauses'], '--ruleset', OLD_RS, '--dry-run',
                     '--verdict', fx['reviews'][0])
        self.assertNotIn('整篇 t03', p.stdout)
        self.assertIn('复核表：', p.stdout)

    def test_historical_batch_is_replay_not_authorization(self):
        fx, pairs = self.frozen_fx, self.frozen_fx['t03']
        p = self.apply(fx['reviews'], pairs, fx=fx, root=self.frozen)
        self.assertEqual(p.returncode, 9, p.stdout)
        self.assertIn('旧 t03 仅供离线复算', p.stdout)
        rows = self.t03_rows(pairs)
        pair_keys = {(r['new'], r['old'], r['group']) for req, _ans in pairs
                     for r in si.read_rate_rows(str(req))}
        self.assertIn('%d/%d 对' % (len(rows), len(pair_keys)), p.stdout)
        for note in self.shard_notes(pairs):
            self.assertIn(note, p.stdout)
        _hits, _covered, line = self.whole_rate(pairs)
        self.assertIn(line, p.stdout)
        self.assertEqual(groups(p.stdout, '可新增'), set())
        excluded = self.excluded_ids(pairs)
        self.assertEqual(groups(p.stdout, '明确排除'), excluded)
        self.assertEqual(groups(p.stdout, '待补'), set(self.items) - excluded)
        print('历史回放 exit=9：%d/%d 对；%s；可新增 0 / 排除 %d / 待补 %d'
              % (len(rows), len(pair_keys), line, len(excluded), len(self.items) - len(excluded)))

    def test_camera_archive_opt_in_and_tamper_rejected(self):
        """284 归档只在 frozen 根上核：归档摘要与旧库快照逐字节绑定，串批/篡改一律 exit 7。"""
        flag = '--camera-archive-replay'
        fx, root = self.frozen_fx, self.frozen
        directory = self.tmp / 'camera_archive'
        directory.mkdir()
        key = self.request_keys(directory, 'voice_footstep_gait', clauses=fx['clauses'],
                                root=root)['voice_footstep_gait']
        evidence = [key, '脚步声写步态特征（重踩/轻踩/碎步拖拽/稳健步）',
                    '是否写出步态特征（重踩、轻踩、碎步拖拽、稳健步）',
                    '原文列出可听步态，ask 核对有脚步的镜。', '通用', '—',
                    '声源的具体步态与风格无关。', 'sound_three_layers',
                    '旧条核分层，新条核有脚步声时的步态。',
                    '环境：风声。动作：脚步声。台词：等等。', '通过', '不通过']
        supplemental = self.save(directory / 'review.md', table(COLS, [[1, 'voice_footstep_gait',
                                 '✓', '✓', '✓', '✓ —', '—', '收', '离线正例。', *evidence]]))
        opts = ('--supplement', 'voice_footstep_gait', supplemental)
        p = self.apply(fx['reviews'], fx['t03'], *opts, fx=fx, root=root)
        self.assertEqual(p.returncode, 9, p.stdout)
        p = self.apply(fx['reviews'], fx['t03'], flag, fx=fx, root=root)
        self.assertEqual(p.returncode, 9, p.stdout)
        p = self.apply(fx['reviews'], fx['t03'], flag, *opts, fx=fx, root=root)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual(groups(p.stdout, '可新增'), {'voice_footstep_gait'})
        p = self.apply(fx['reviews'], fx['t03'], flag, *opts, fx=fx, root=root, rs=OLD_RS)
        self.assertEqual(p.returncode, 7, p.stdout)
        original = self.prepare_t03(directory / 'modern', fx=fx, root=root)
        p = self.apply(fx['reviews'], original, flag, *opts, fx=fx, root=root)
        self.assertEqual(p.returncode, 7, p.stdout)
        fingerprint = supplemental.read_text(encoding='utf8')
        changed = self.save(directory / 'review_bad.md', fingerprint.replace(key, '0' * 64))
        p = self.apply(fx['reviews'], fx['t03'], flag, '--supplement', 'voice_footstep_gait',
                       changed, fx=fx, root=root)
        self.assertEqual(p.returncode, 7, p.stdout)
        self.assertIn('t04 补判指纹不符', p.stdout)
        altered = [fx['t03'][0][0], fx['t03'][0][1], fx['clauses'], fx['tags'], fx['reviews'][0],
                   *(root / 'out/requests').glob('camera_language_prompt_03_裁决_01*'),
                   fx['baseline'],
                   root / 'skills/ksrsdv7/references/camera_language.md', root / SET / 'META.yaml']
        for path in altered:
            with self.subTest(path=path.name):
                b = path.read_bytes()
                if path == fx['t03'][0][1]:  # 保持对集不变，故意改一个仍具合法形状的结论
                    token = '| 不同判法 |'.encode()
                    self.assertIn(token, b)
                    bad = b.replace(token, '| 同判法 |'.encode(), 1)
                else:
                    bad = b + b'\n'
                try:
                    path.write_bytes(bad)
                    p = self.apply(fx['reviews'], fx['t03'], flag, *opts, fx=fx, root=root, dry=False)
                    self.assertEqual(p.returncode, 7, p.stdout)
                    self.assertNotIn('== apply 实写 ==', p.stdout)
                finally:
                    path.write_bytes(b)
        print('定点归档（frozen 284）：无开关/无补判 exit=9；有效补判 exit=0；串用新单、旧集、篡改证据/库/指纹 exit=7')

    def test_partial_admission_and_patch_keep_previous(self):
        directory, reviews, pairs, supp = self.fixture('partial')
        p = self.apply(reviews, pairs)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual(groups(p.stdout, '可新增'), {'sp_walking_direction'})
        for note in self.shard_notes(pairs):
            self.assertIn(note, p.stdout)
        for ident, reason in [('sp_looking_room', '缺可定位原文'), ('cam_shot_lens', '缺 ask 数值'),
                              ('wri_no_table_copy', '与 t05 落位'), ('voice_vo_pure', 't03 包含')]:
            self.assertRegex(p.stdout, rf'\[待补\] {ident} · [^\n]*{reason}')
        self.assertRegex(p.stdout, r'\[明确排除\] act_four_layers · t03 同判法')
        q = self.apply(reviews, pairs, '--supplement', 'voice_footstep_gait', supp)
        self.assertEqual(q.returncode, 0, q.stdout)
        self.assertEqual(groups(q.stdout, '可新增'), {'sp_walking_direction', 'voice_footstep_gait'})
        self.assertEqual(groups(q.stdout, '待补'), groups(p.stdout, '待补') - {'voice_footstep_gait'})
        self.assertEqual(groups(q.stdout, '明确排除'), groups(p.stdout, '明确排除'))
        self.assertIn('仅更新待补 ID：voice_footstep_gait', q.stdout)
        print('隔离干跑 exit=0：' + ','.join(sorted(groups(p.stdout, '可新增'))) +
              ' → ' + ','.join(sorted(groups(q.stdout, '可新增'))))
        for ids in ('sp_walking_direction', 'voice_footstep_gait,sp_walking_direction',
                    'voice_footstep_gait,voice_footstep_gait'):
            q = self.apply(reviews, pairs, '--supplement', ids, supp)
            self.assertEqual(q.returncode, 7, q.stdout)
        for bad_id in ('sp_walking_direction', 'act_four_layers'):
            modified = self.save(supp.with_name('patch_already_decided.md'), supp.read_text(encoding='utf8').replace(
                '| voice_footstep_gait |', f'| {bad_id} |'))
            q = self.apply(reviews, pairs, '--supplement', bad_id, modified)
            self.assertEqual(q.returncode, 7, q.stdout)
            self.assertIn('不能覆盖已定 ID', q.stdout)
        q = self.apply([*reviews, reviews[0]], pairs)
        self.assertEqual(q.returncode, 7, q.stdout)
        self.assertIn('初始分片有重复', q.stdout)
        q = self.apply(reviews[:1], pairs)
        self.assertEqual(q.returncode, 7, q.stdout)
        self.assertIn('初始分片漏项', q.stdout)

    def fixture(self, name, *, rs=SET, fx=None, root=None):
        directory = self.tmp / name
        directory.mkdir()
        pairs = self.prepare_t03(directory / 't03', rs=rs, fx=fx, root=root)
        keys = self.request_keys(directory, rs=rs, root=root)
        walking = dict(zip(si.T04_EVIDENCE, (
            keys['sp_walking_direction'], '行进方向全程同向连续（穿门/对话/走去不反向掉头）',
            '行进方向是否全程同向', '原文限定同一连续行进不反向，ask 判相邻镜穿门及走去的行进方向。',
            '通用', '—', '只判断同一连续动作的画面方向，未引用专属字段或格式。',
            'sp_position_handoff', '旧条查跨段末态与接续开头站位，新条同段查行进画面方向。',
            '段首站位与上一段末尾一致；同一段后面，角色过门上一镜向左，下一镜无转身却向右。',
            '通过', '不通过')))
        footstep = dict(zip(si.T04_EVIDENCE, (
            keys['voice_footstep_gait'], '脚步声写步态特征（重踩/轻踩/碎步拖拽/稳健步）',
            '是否写出步态特征（重踩、轻踩、碎步拖拽、稳健步）',
            '原文逐项列出声音可以指认的步态质地，ask 只在有脚步时核该项。',
            '通用', '—', '脚步声可听质地不依赖镜头模板或风格。', 'sound_three_layers',
            '旧条要三层声音分开写，新条要脚步声有具体步态。',
            '环境音：窗外的风。动作音：传来脚步声。台词：站住。三层分别成句但没写步态。',
            '通过', '不通过')))
        look = {**walking, '复核指纹': keys['sp_looking_room'], '原文片段': '—',
                'ask 要求': '那一侧是否留出了可容纳视线的空白'}
        table_copy = {**walking, '复核指纹': keys['wri_no_table_copy'],
                      '原文片段': '禁止整行照抄进正文', 'ask 要求': '情绪→镜头速查表的整行原样堆进去',
                      '适用范围': '标签', '建议标签': '画风域/realistic', '范围依据': '只适用于随来源提供该速查表时。'}
        lens = {**walking, '复核指纹': keys['cam_shot_lens'],
                '原文片段': 'Medium Shot (MS) | 对话/动作主体 | 50mm', 'ask 要求': '是否配了对应焦段'}
        test_rows = {'sp_walking_direction': walking, 'sp_looking_room': look, 'wri_no_table_copy': table_copy,
                     'cam_shot_lens': lens, 'act_four_layers': {}, 'voice_vo_pure': {}}

        def cells(ident, row, i):
            verdict = self.legacy_review[ident]
            base = ['✓', '✓', '✓', '✓ —', '—', '收', verdict['reason']] if row is not None else [
                '?', '?', '?', '?', '—', verdict['verdict'], verdict['reason']]
            return [i, ident, *base, *[(row or {}).get(k, keys[ident] if k == '复核指纹' else '—') for k in si.T04_EVIDENCE]]

        ordered = list(self.items)
        reviews = [self.save(directory / f't04_fixture_{i:02}.md',
                             '<!-- 离线夹具：正例依据试跑报告的行进方向／脚步声两条；其余含故意构造的反例 -->\n\n' +
                             table(COLS, [cells(ident, test_rows.get(ident), n) for n, ident in enumerate(ids, 1)]))
                   for i, ids in enumerate((ordered[:20], ordered[20:]), 1)]
        new_keys = self.request_keys(directory / 'supplement_request', 'voice_footstep_gait', rs=rs)
        self.assertEqual(new_keys['voice_footstep_gait'], keys['voice_footstep_gait'])
        supp = self.save(directory / 'supplement_result.md', '<!-- 离线夹具：来自试跑报告，不是 AI 产物 -->\n\n' +
                         table(COLS, [cells('voice_footstep_gait', footstep, 1)]))
        return directory, reviews, pairs, supp

    def test_live_library_rejects_readding_archived_ids(self):
        """现库（302）已含 voice_footstep_gait：同一批重放必须撞「重复」而不是悄悄再写一遍。"""
        directory = self.tmp / 'live_duplicate'
        directory.mkdir()
        pairs = self.prepare_t03(directory / 't03', fx=self.live_fx, root=self.live)
        key = self.request_keys(directory, 'voice_footstep_gait', clauses=self.live_fx['clauses'],
                                root=self.live)['voice_footstep_gait']
        evidence = [key, '脚步声写步态特征（重踩/轻踩/碎步拖拽/稳健步）',
                    '是否写出步态特征（重踩、轻踩、碎步拖拽、稳健步）',
                    '原文列出可听步态，ask 核对有脚步的镜。', '通用', '—',
                    '声源的具体步态与风格无关。', 'sound_three_layers',
                    '旧条核分层，新条核有脚步声时的步态。',
                    '环境：风声。动作：脚步声。台词：等等。', '通过', '不通过']
        supp = self.save(directory / 'review.md', table(COLS, [[1, 'voice_footstep_gait',
                         '✓', '✓', '✓', '✓ —', '—', '收', '离线正例。', *evidence]]))
        p = self.apply(self.live_fx['reviews'], pairs, '--supplement', 'voice_footstep_gait', supp,
                       fx=self.live_fx, root=self.live, dry=False)
        self.assertEqual(p.returncode, 7, p.stdout)
        self.assertIn('重复', p.stdout)
        self.assertNotIn('== apply 实写 ==', p.stdout)
        print('现库 302 重放同一批：voice_footstep_gait 撞「重复」拒写 exit=7')

    def test_t03_old_ask_with_escaped_crlf_reaches_missing_verdict(self):
        directory = self.tmp / 'request_newlines'
        directory.mkdir()
        old = next(item for item in si.load_ruleset(str(self.frozen / SET)) if item['id'] == 'voice_timbre_7')
        ident = 'voice_timbre_newline_fixture'
        clauses = self.save(directory / 't02.yaml', si.yaml.safe_dump([
            {'id': ident, 'layer': 'L3', 'name': old['name'], 'ask': old['ask']}
        ], allow_unicode=True))
        plan = self.save(directory / 't05.md', table(('id', '落位', 'tag_reason'),
                         [(ident, 'always', '离线换行回归')]))
        p = self.intake('dups', clauses, '--ruleset', SET, '--tag-plan', plan, '--out-dir', directory)
        self.assertEqual(p.returncode, 0, p.stdout)
        req, = directory.glob('*_03_裁决*.md')
        self.assertIn('④ 音高\r ⑤'.encode(), req.read_bytes())

        p = self.apply(self.frozen_fx['reviews'], [(req, '-')], tags=plan, clauses=clauses)
        self.assertEqual(p.returncode, 7, p.stdout)
        self.assertIn('缺裁决（送审 5 对）', p.stdout)

        modified = self.save(directory / 'request_edited.md', req.read_text(encoding='utf-8').replace(
            '④ 音高\n ⑤', '④ 音高\n  ⑤', 1))
        p = self.apply(self.frozen_fx['reviews'], [(modified, '-')], tags=plan, clauses=clauses)
        self.assertEqual(p.returncode, 7, p.stdout)
        self.assertIn('候选正文不符', p.stdout)

    def test_missing_pair_wrong_round_and_global_threshold_reject(self):
        directory, reviews, pairs, _ = self.fixture('fail_batch')
        p = self.apply(reviews, pairs[:1], dry=False)
        self.assertEqual(p.returncode, 7, p.stdout)
        self.assertIn('应有 2 份，实际 1 份', p.stdout)
        self.assertNotIn('同判法率：', p.stdout)
        req, first = pairs[0]
        old = Path(first).read_text(encoding='utf-8')
        for label, modified in (('missing_pair', re.sub(r'^\| 1 \|[^\n]*\n', '', old, count=1, flags=re.M)),
                                ('duplicate_pair', re.sub(r'^(\| 1 \|[^\n]*\n)', r'\1\1', old, count=1, flags=re.M)),
                                ('unjudged_pair', old.replace('| 不同判法 |', '|  |', 1))):
            p = self.apply(reviews, [(req, self.save(directory / f'{label}.md', modified)), pairs[1]])
            self.assertEqual(p.returncode, 7, p.stdout)
            self.assertNotIn('同判法率：', p.stdout)
        rerun = self.prepare_t03(directory / 'another_round')
        p = self.apply(reviews, [pairs[0], rerun[1]])
        self.assertEqual(p.returncode, 7, p.stdout)
        self.assertIn('不属于同一轮', p.stdout)
        p = self.apply(reviews, [(rerun[0][0], first), pairs[1]])
        self.assertEqual(p.returncode, 7, p.stdout)
        self.assertIn('未绑定本份送审内容', p.stdout)
        altered_ask = '同一场景里角色穿门、走动、走去的连续镜，行进方向是否全程同向'
        changed = self.save(directory / self.frozen_fx['clauses'].name, self.frozen_fx['clauses'].read_text(
            encoding='utf-8').replace(altered_ask, altered_ask + '且不能回头', 1))
        p = self.apply(reviews, pairs, clauses=changed)
        self.assertEqual(p.returncode, 7, p.stdout)
        self.assertIn('候选正文不符', p.stdout)
        hits = {r['new'] for r in self.t03_rows(pairs) if r['verdict'] == '同判法' and not r['cross']}
        for ident in ('sp_walking_direction', 'sp_distance_specify'):
            old, n = re.subn(rf'(^\| \d+ \| {ident} \| [^\n]*? \| 同套 \| )不同判法', r'\1同判法',
                             old, count=1, flags=re.M)
            self.assertEqual(n, 1, '第 1 份里找不到 %s 的「同套 | 不同判法」行' % ident)
            hits.add(ident)
        p = self.apply(reviews, [(req, self.save(directory / 'over_limit.md', old)), pairs[1]], dry=False)
        self.assertEqual(p.returncode, 3, p.stdout)
        self.assertIn('%d/%d = %.2f%%' % (len(hits), len(self.items), len(hits) / len(self.items) * 100),
                      p.stdout)
        self.assertNotIn('== apply 实写 ==', p.stdout)
        print('整批缺片/串批/漏对/重对/未判 exit=7；全篇 %d/%d 实写拒绝 exit=3'
              % (len(hits), len(self.items)))

    def test_new_tag_zero_pairs_and_t06_never_falls_back(self):
        directory = self.tmp / 'zero'
        directory.mkdir()
        ident, tag = 'wri_no_table_copy', '画风域/offline_source_format'
        item = self.items[ident]
        clauses = self.save(directory / 'offline_02_条款.yaml', si.yaml.safe_dump([item], allow_unicode=True))
        plan = self.save(directory / 'tagplan.md', table(('id', '落位', 'tag_reason'),
                    [(ident, tag, '仅有本来源速查表的格式才适用')]))
        pairs = self.prepare_t03(directory / 't03', tags=plan, clauses=clauses, replay=False)
        keys = self.request_keys(directory, ident, clauses=clauses)
        evidence = [keys[ident], '禁止整行照抄进正文', '情绪→镜头速查表的整行原样堆进去',
                    '就该速查表禁止复制整行，不能以表内速记代替正文物理句。', '标签', tag,
                    '依赖该来源随附的速查表条目，换套不适用。', 'wri_visible_audible_only',
                    '旧判可见可听；新判来源表整行照抄。', '将表中一条可见可拍的条目原封不动复制进正文。',
                    '通过', '不通过']
        review = self.save(directory / 'review.md', table(COLS, [[1, ident, '✓', '✓', '✓', '✓ —', '—', '收',
                           '用同一来源时才检查。', *evidence]]))
        for status, expected in [('驳回', 9), ('', 9), ('通过', 0)]:
            verify = self.save(directory / 'verify.md', table(('轴/值', '判定', '理由'),
                               [(tag, status, '离线标签复核反例')]))
            p = self.apply([review], pairs, '--tag-verify', verify, tags=plan, clauses=clauses)
            self.assertEqual(p.returncode, expected, p.stdout)
            self.assertIn('合法 0 候选 ID：' + ident, p.stdout)
            if expected:
                self.assertIn('不转 always', p.stdout)
                self.assertNotIn('== apply 干跑', p.stdout)
            else:
                self.assertIn('条件 ' + tag + '（新建）', p.stdout)
        print('合法 0 候选：t06 驳回/空判 exit=9，明确通过 exit=0（条件落位，不转 always）')

    def test_real_write_in_independent_copy(self):
        # 现库已含 voice_footstep_gait（重复会撞写前自检），实写只加现库还没有的那一条；
        # 目标集是临时副本，写完还要过 build_packs + selfcheck（都跑在副本根里）。
        missing = [n for n in ('README.md', 'specs', 'rules', '_zt') if not (self.live / n).exists()]
        if missing:
            self.skipTest('这份副本缺 %s（selfcheck.py 要读），实写用例只能在完整检出上跑' % '、'.join(missing))
        rs = self.tmp / 'write_target'
        shutil.copytree(self.live / SET, rs)
        before = {x['id'] for x in si.load_ruleset(str(rs))}
        _, reviews, pairs, _supp = self.fixture('write', rs=rs, fx=self.live_fx, root=self.live)
        p = self.apply(reviews, pairs, dry=False, rs=rs, fx=self.live_fx, root=self.live)
        self.assertEqual(p.returncode, 0, p.stdout)
        after = {x['id'] for x in si.load_ruleset(str(rs))}
        self.assertEqual(after - before, {'sp_walking_direction'})
        self.assertEqual(before - after, set())
        counts = si.yaml.safe_load((rs / 'META.yaml').read_text(encoding='utf-8'))['counts']
        self.assertEqual(counts['total'], len(after))
        print('隔离副本实写 exit=0（build_packs + selfcheck 均过），回读新增：' +
              ','.join(sorted(after - before)) + '，META 主库=' + str(counts['total']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
