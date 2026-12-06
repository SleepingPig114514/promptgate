# 条款清单 · h3-prompt-writing 写法节（C 档精读）

| 项 | 值 |
|---|---|
| 源文件 | `视频生成/tools/promptgate/skills/h3-prompt-writing/SKILL.md`（1525 行） |
| 精读范围 | 11 个写法节（见下「覆盖范围」），逐节读完含子节，未用关键词检索替代 |
| 产出日期 | 2026-12-07 |
| 状态 | **候选清单，不入库**。未写入 `rulesets/**`，未改 `skills/**` |
| 对照规则集 | `rulesets/v0.1_antidestroy`（L1–L8 共 86 条，META.yaml 声明 A32/B43/C11） |

## 覆盖范围（11 节及实际行号）

| # | 节 | 行号 |
|---|---|---|
| 1 | `### 单拍骨架（五句填满，照这个写）` | 176–186 |
| 2 | `## 看不清的东西怎么描述` 及六子节 | 280–321 |
| 3 | `## 控制粒度：哪些写死，哪些放手` | 337–351 |
| 4 | `## 沙暴：写「尘雾」，不写「沙带／层／高度」` 及子节 | 353–424 |
| 5 | `### 天空也要交代，否则特写段会补出蓝天白云` | 426–437 |
| 6 | `## 让稿子经得住二次润色` | 481–492 |
| 7 | `## 开工第 0 步：先反问「画面里只会出现什么」` | 559–636 |
| 8 | `## 同一画面多台同型主体：五件事每段写死` | 763–902 |
| 9 | `## 环境介质（沙暴／雨／雾／烟）：三件事` 及子节 | 993–1166 |
| 10 | `## 镜头内的动作分配与飞行姿态` | 1168–1343 |
| 11 | `## 失效模式（写之前先避开）` | 1400–1424 |

## 读法约定

**四门槛**（全过才进主表）：
1. 指得出出处，行号真实且相关（可多引 1–2 行上下文）；
2. 删掉它模型输出会变差；
3. 不是约束「人怎么操作」——提卡、检索、装脚本、调参数、排障、记账、交付流程一律不过；
4. 能对着提示词正文判「有／无」，且归得到某一层。

**归层口径**（同一句可能跨层，按「判的是哪一类事实」归，不按它在文件哪一节）：
- L1 空间：谁在画内、位置、数量、方位映射、遮挡、露出、轴
- L2 演出：身体动作、受力、姿态、步态、错峰
- L3 声音：声源、声画同步、音量距离
- L4 拍摄：机位数值、景别、焦段、画幅、切点、运镜
- L5 可见：能见度、介质形态、可见度台阶、画面占比、参考图可见一致性
- L6 写法：措辞、禁词、句法、数值书写
- L8 分段：段／拍结构、全局层与镜头层分工、定义块承载

**可判性档**：`正则`（词表／数值可机检）· `逐句可判`（人工或模型判有／无）· `结构可数`（N 项、N 段、N 句可数）· `跨块一致`（同一事实须在多处一致）。

**出处写法**：`h3-prompt-writing/SKILL.md:<行号>`；多行用 `、` 分隔。行号已逐条回读核过。

## 主表（87 条）

| # | 建议 id | 一句话判据（只写“做什么”） | 出处 | 归层 | 防废/提质 | 可判性 | 与现有 86 条的重复？ |
|---|---|---|---|---|---|---|---|
| 1 | beat_white_list | 每拍写「画面里只有 N 样东西」并逐项给位置与占画幅比例，用封闭清单不用否定 | h3-prompt-writing/SKILL.md:179 | L1 空间 | 防废 | 结构可数 | 近似 sp_frame_declare（差异：那条只要求在／不在画框，不要求封闭清单与占比） |
| 2 | beat_occlusion | 每拍写一句「某前景物件挡住画面某一段视线」，且遮挡几何上成立 | h3-prompt-writing/SKILL.md:180 | L1 空间 | 防废 | 逐句可判 | 不重复 |
| 3 | beat_reveal_limit | 每拍写露出限制：只从 X 露到 Y，或被画框下沿切断 | h3-prompt-writing/SKILL.md:181 | L1 空间 | 防废 | 逐句可判 | 不重复 |
| 4 | vg_qualify_first | 写朦胧主体按「先定性是什么→再降清晰度→最后写运动」三句排序 | h3-prompt-writing/SKILL.md:282-286 | L5 可见 | 防废 | 结构可数 | 不重复 |
| 5 | vg_occlusion_not_negation | 「看不清」写成「主体＋前面的挡物」，禁「没有轮廓／没有细节／认不出形状」三连否定 | h3-prompt-writing/SKILL.md:288-291 | L5 可见 | 防废 | 正则 | 不重复 |
| 6 | vg_no_deform | 要主体稳定就写「一整块、形状固定、不散开不变形」，运动只用位移写不用形变写 | h3-prompt-writing/SKILL.md:293-298 | L5 可见 | 防废 | 正则 | 不重复 |
| 7 | vg_same_entity | 跨段同一朦胧主体必须写「就是上一段那团」的同一性声明 | h3-prompt-writing/SKILL.md:300-302 | L8 分段 | 防废 | 逐句可判 | 近似 seg_boundary_carry（差异：四件套只管承接句／机位／状态／只做承接，不含同一主体声明） |
| 8 | vg_screen_ratio | 近大远小写画面占比变化（占上三分之一→越来越大），不写「越来越近」 | h3-prompt-writing/SKILL.md:304-310 | L5 可见 | 提质 | 逐句可判 | 不重复 |
| 9 | vg_clarity_ladder | 每段声明本段清晰度台阶并给驱动原因；近景段不许再写「朦胧黑影」 | h3-prompt-writing/SKILL.md:312-321 | L5 可见 | 防废 | 结构可数 | 不重复 |
| 10 | cg_wide_no_parts | 远景／航拍段只写「轮廓＋顶上几点硬光」，禁写斗轮／桁架／履带等构件名 | h3-prompt-writing/SKILL.md:349 | L4 拍摄 | 防废 | 正则 | 不重复 |
| 11 | cg_giant_unframe | 大物特写写一件「爬出画框上沿、装不进画面」＋一个前景尺度锚 | h3-prompt-writing/SKILL.md:351 | L4 拍摄 | 提质 | 逐句可判 | 不重复 |
| 12 | du_no_thickness_words | 沙暴禁「沙带／分层／三到八米／卷起」这组厚度词 | h3-prompt-writing/SKILL.md:355-362 | L6 写法 | 防废 | 正则 | 不重复 |
| 13 | du_visibility_only | 沙暴句只写能见度与方向（近清／中淡／远灰＋流向），不描述那团东西长什么样 | h3-prompt-writing/SKILL.md:364-368 | L5 可见 | 防废 | 逐句可判 | 近似 du_no_thickness_words（差异：一条禁词、一条要求必写要素；可合并为一条双向判据） |
| 14 | du_particle_wind_subject | 灰／尘／雪的主语写「风」，形态写「流动的一片＋高度上限」，再给方向与横截面 | h3-prompt-writing/SKILL.md:379-383 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 15 | du_density_four_phases | 介质遮满写浓度四段（起／密／满／退），且退时先露谁写死 | h3-prompt-writing/SKILL.md:387-394 | L5 可见 | 提质 | 结构可数 | 不重复 |
| 16 | du_air_not_clean | 用过介质后整场空气不干净：远景薄烟＋浊色、近景细灰＋光晕、「不清爽但不挡视线」三句各写一次 | h3-prompt-writing/SKILL.md:396-402 | L5 可见 | 防废 | 结构可数 | 不重复 |
| 17 | du_env_skeleton | 环境句按四段骨架写：介质是什么→风扬起的方向→能见度三档→光与暗部，跨段只换参照物 | h3-prompt-writing/SKILL.md:422 | L5 可见 | 防废 | 结构可数 | 近似 du_visibility_only（差异：本条给四段顺序与跨段同构要求） |
| 18 | sky_pair | 画面上部成对写「看不见天空、看不见云」＋「只有一片浑浊的土黄」 | h3-prompt-writing/SKILL.md:430-435 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 19 | po_numeric_or_list | 承重约束写成带数值的事实句，或点名到具体物的清单 | h3-prompt-writing/SKILL.md:485-488 | L6 写法 | 防废 | 逐句可判 | 不重复 |
| 20 | po_no_explanation | 正文禁解释性从句（「这是为了……」）、无数值形容词堆叠、文件路径与内部引用 | h3-prompt-writing/SKILL.md:490 | L6 写法 | 提质 | 正则 | 不重复 |
| 21 | q0_every_element | 每段按五项各写一句：有哪些主体、各做什么、各发什么声、相互位置距离、镜头拍到哪一部分 | h3-prompt-writing/SKILL.md:561-568 | L1 空间 | 防废 | 结构可数 | 近似 sp_frame_declare（差异：本条含动作／声音／可见部分三项覆盖，不止画内外） |
| 22 | q0_visible_equivalent | 每句「事情」改写成可见等价物：世界方位→画框方位，高度比→「只到腰以上肩以下」这类刻度 | h3-prompt-writing/SKILL.md:572-585 | L6 写法 | 防废 | 逐句可判 | 近似 act_action_quantified（差异：那条判动作可量化，本条判空间方位换成画框方位） |
| 23 | q0_priority_clause | 全局层写一句裁决：画面元素完整性与机位角度冲突时保画幅与机位 | h3-prompt-writing/SKILL.md:609-618 | L4 拍摄 | 防废 | 逐句可判 | 不重复 |
| 24 | q0_no_fill_words | 删掉 full body／entire／whole／整车／全身 这类「装全」限定词 | h3-prompt-writing/SKILL.md:616-618、636 | L6 写法 | 防废 | 正则 | 不重复 |
| 25 | q0_neg_for_values_only | 否定只用于排除数值／形态偏差（不是 45 度、不是 3/4），禁否定动作句 | h3-prompt-writing/SKILL.md:619-628 | L6 写法 | 防废 | 正则 | 不重复 |
| 26 | q0_permission_no_content | 禁「允许／若…任其被切」这类许可句，一律改成陈述画面里有什么 | h3-prompt-writing/SKILL.md:630 | L6 写法 | 防废 | 正则 | 不重复 |
| 27 | gx_count_sealed | 同型主体写死台数＋封口句「就这 N 台，一台不多」，禁 several／a group of／「3–5 辆」这类范围 | h3-prompt-writing/SKILL.md:769、777 | L1 空间 | 防废 | 逐句可判 | 近似 vis_subject_count（差异：那条判主体数不超声明，本条判封口句与范围词） |
| 28 | gx_config_positions | 写死谁在近景、谁在哪个方位、是否允许穿插；护送写四角并行（左前／左后／右前／右后） | h3-prompt-writing/SKILL.md:770 | L1 空间 | 防废 | 逐句可判 | 不重复 |
| 29 | gx_column_no_offset | 车队写「只有前后关系，第二辆在第一辆正后方、不左右错开」 | h3-prompt-writing/SKILL.md:770 | L1 空间 | 防废 | 逐句可判 | 不重复 |
| 30 | gx_gait_axes | 步态写「上下起伏正常」＋「腰不扭转、上身不晃、肩不随步子摆」 | h3-prompt-writing/SKILL.md:771 | L2 演出 | 提质 | 逐句可判 | 不重复 |
| 31 | gx_stagger_three | 错峰只写步幅／步频／相位三项不同，不追加「不许同步」 | h3-prompt-writing/SKILL.md:772 | L2 演出 | 防废 | 结构可数 | 不重复 |
| 32 | gx_footfall_reaction | 落地写脚掌下沉、砂石外挤、压出坑、抬脚后坑还在 | h3-prompt-writing/SKILL.md:773 | L2 演出 | 提质 | 逐句可判 | 不重复 |
| 33 | gx_five_each_segment | 群像五件每段正文各写一次，不进 prompt_prefix | h3-prompt-writing/SKILL.md:778 | L8 分段 | 防废 | 跨块一致 | 近似 seg_style（差异：那条管画风／环境／光源，不管群像五件） |
| 34 | gx_table_equals_text | 约束表写的台数等于正文逐台点名的台数 | h3-prompt-writing/SKILL.md:780 | L1 空间 | 防废 | 跨块一致 | 不重复 |
| 35 | gx_actor_named_where | 要某台做动作必须点名「哪一台」＋写死去处＋其余机台写「不做动作」 | h3-prompt-writing/SKILL.md:781、783 | L2 演出 | 防废 | 逐句可判 | 不重复 |
| 36 | gx_dual_anchor | 指认主体用双锚：世界方位与画框位置写在同一句、指同一台 | h3-prompt-writing/SKILL.md:782 | L1 空间 | 防废 | 逐句可判 | 不重复 |
| 37 | gx_axis_sentence | 轴句只回答「队伍朝画面哪边走」（前＝画右／画面上方），不写远近释义 | h3-prompt-writing/SKILL.md:838 | L1 空间 | 防废 | 逐句可判 | 近似 sp_model_consistent（差异：那条判摆位自洽，本条要求前后映射到画面哪根轴） |
| 38 | gx_back_shot_edges | 背面机位纵深写两头边界：下沿有车被切断＋队首之前是空地 | h3-prompt-writing/SKILL.md:806-812 | L1 空间 | 防废 | 逐句可判 | 不重复 |
| 39 | gx_cut_relay_list | 切点两侧各写一句点名到画面位置的对位清单，不写「空间位置保持不变」 | h3-prompt-writing/SKILL.md:814 | L4 拍摄 | 防废 | 逐句可判 | 近似 cut_landing（差异：那条判切点落点声明，本条判切前切后的可见项对位） |
| 40 | gx_fleet_height_ratio | 车队机位高度与占比一起写死（与车顶齐平略高半个车头、占画面高度三分之一到一半） | h3-prompt-writing/SKILL.md:820 | L4 拍摄 | 防废 | 正则 | 不重复 |
| 41 | gx_fleet_end_object | 队列终点写成画面里看得见的具体物件（两台机甲＋第一辆车＋前面的空地），不写「看不清」 | h3-prompt-writing/SKILL.md:822 | L1 空间 | 防废 | 逐句可判 | 不重复 |
| 42 | gx_size_reference | 体量关系写比例参照（车顶只到机甲腰以上肩以下），不写「略高／稍大」 | h3-prompt-writing/SKILL.md:860 | L1 空间 | 提质 | 逐句可判 | 不重复 |
| 43 | gx_same_azimuth | 同场同方向的镜写「与 N-N 同一条方位线」，不每镜各起一个方位词 | h3-prompt-writing/SKILL.md:864 | L4 拍摄 | 防废 | 跨块一致 | 不重复 |
| 44 | gx_side_shot_four | 侧拍被锁成正面时四处一起改：主词放句首带换算、只有该视角成立的露出限制、删「朝镜头」、三轴写全 | h3-prompt-writing/SKILL.md:868-873 | L4 拍摄 | 防废 | 结构可数 | 近似 sb_camera_five（差异：那条判五数齐不齐，不判主词位置与「朝镜头」字样） |
| 45 | gx_camera_consistency | 机位口径全场一致：正文、summary、airlock、分拍、轴线表五处不得一处写侧一处写 right-front | h3-prompt-writing/SKILL.md:879-881 | L4 拍摄 | 防废 | 跨块一致 | 不重复 |
| 46 | gx_aspect_independent | 构图用遮挡而非画框宽度锁死，并写一句「机位与画幅比例无关」 | h3-prompt-writing/SKILL.md:885-890 | L4 拍摄 | 防废 | 逐句可判 | 不重复 |
| 47 | gx_number_plus_words | 机位句写「数字＋一句人话方位」，改数值时保留那句人话 | h3-prompt-writing/SKILL.md:896 | L4 拍摄 | 防废 | 逐句可判 | 近似 sb_camera_five（差异：那条判五数齐，本条要求数值后必须带自然语言方位） |
| 48 | gx_follow_three | 跟拍不够近写三件：距离给可比单位＋短焦广角＋可见的透视畸变结果 | h3-prompt-writing/SKILL.md:877 | L4 拍摄 | 提质 | 结构可数 | 近似 sb_camera_five（差异：五数含距离与焦段，本条另要畸变这一可见结果） |
| 49 | gx_perspective_feature | 极陡／极平机位追加一句只有该机位画得出的透视特征 | h3-prompt-writing/SKILL.md:900 | L4 拍摄 | 提质 | 逐句可判 | 不重复 |
| 50 | md_flow_cross | 介质整体横向流过、风向与主体行进交叉、速度不匀，不写「高于地面 N 米／分层」 | h3-prompt-writing/SKILL.md:999 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 51 | md_occlusion_intermittent | 要藏的东西写成「露一段—被盖掉—再露一段」，边缘一直被吃掉 | h3-prompt-writing/SKILL.md:1001 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 52 | md_wind_constant | 同一场介质流向是常量，转场也必须同向，全稿方向词逐处一致 | h3-prompt-writing/SKILL.md:1005 | L5 可见 | 防废 | 跨块一致 | 不重复 |
| 53 | md_wind_from_camera | 迎面风方向按机位与行进方向推导后再写，不得与「人朝画右顶风走」矛盾 | h3-prompt-writing/SKILL.md:1007 | L1 空间 | 防废 | 逐句可判 | 近似 sp_model_consistent（差异：那条判摆位与朝向，不含风向与行进方向的一致性） |
| 54 | mg_six_facts | 藏在介质里的巨物写六条可量事实：尺度、位置锚、色阶差、有限可见、轮廓分段＋下部没入、局部错动＋比例锚 | h3-prompt-writing/SKILL.md:1013-1026 | L5 可见 | 防废 | 结构可数 | 不重复 |
| 55 | mg_fast_vs_far | 「快」与「接近不了」分开写：前景介质飞掠给速度，首尾两个画面占比给距离 | h3-prompt-writing/SKILL.md:1032-1039 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 56 | mg_effect_not_action | 巨物优先写它对环境的影向（沙面顶起→越过空地→盖掉镜头），不写拱起低头张口这套动作链 | h3-prompt-writing/SKILL.md:1045 | L2 演出 | 提质 | 逐句可判 | 不重复 |
| 57 | mg_far_has_content | 不显形的段画面上方也要给内容：沙尘更浓更暗、浓淡一直在变 | h3-prompt-writing/SKILL.md:1047 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 58 | mg_shape_frame_coords | 「给整体」要把拱顶、两端、下垂高度三点钉在画框坐标上 | h3-prompt-writing/SKILL.md:1051 | L5 可见 | 防废 | 结构可数 | 不重复 |
| 59 | mg_blur_inside | 朦胧放在内部：轮廓写清楚的连续圆弧，内部全暗无细节；不写边缘被抹糊 | h3-prompt-writing/SKILL.md:1053 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 60 | mg_own_direction | 巨物在背景「自顾自」三件：头朝画框一侧、头压低贴介质、动线横穿画面与视线垂直 | h3-prompt-writing/SKILL.md:1061-1067 | L1 空间 | 防废 | 结构可数 | 不重复 |
| 61 | mg_def_block_authority | 巨物朝向与接触面写进 subject_definitions，且定义块不得与正文相反 | h3-prompt-writing/SKILL.md:1076 | L8 分段 | 防废 | 跨块一致 | 不重复 |
| 62 | mg_face_vs_lens | 「给一眼正脸」与「不朝镜头」同段只能留一个 | h3-prompt-writing/SKILL.md:1078 | L2 演出 | 防废 | 逐句可判 | 不重复 |
| 63 | mg_sound_same_source | 巨物声音与动作同源：不给发声器官、声随轮廓错动、远近分档，禁「听不清／细节被磨掉」 | h3-prompt-writing/SKILL.md:1080-1085 | L3 声音 | 提质 | 结构可数 | 近似 sound_three_layers（差异：那条判三层分句，本条判声画同源与不写器官） |
| 64 | mt_thin_default | 转场默认写贴地薄沙（高不过膝、先淹镜头、主体留上半身），要抹掉主体才写沙墙 | h3-prompt-writing/SKILL.md:1090 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 65 | mt_no_single_source | 转场介质来源写「环境整体运动推来」，并明写禁止从地面炸开 | h3-prompt-writing/SKILL.md:1094、1097 | L5 可见 | 防废 | 正则 | 不重复 |
| 66 | mt_fill_and_hold | 遮满时间写死 1–2 秒，遮满后静停约半秒才切 | h3-prompt-writing/SKILL.md:1096 | L8 分段 | 防废 | 结构可数 | 不重复 |
| 67 | mt_causal_chain | 转场由主体动作带起（起身→沙落地→砸起沙尘→扑镜头），沙只在地上滚，配贴地仰拍 30–45 度 | h3-prompt-writing/SKILL.md:1099-1104 | L4 拍摄 | 防废 | 结构可数 | 不重复 |
| 68 | mt_mix_not_relay | 换介质要「掺」不能「接力」：遮满期间背景读不出任何东西，旧介质不许先退 | h3-prompt-writing/SKILL.md:1141-1152 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 69 | ac_action_in_beat | 动作在触发它的那一拍内做完：上一拍末帧状态＝下一拍首句状态 | h3-prompt-writing/SKILL.md:1170 | L2 演出 | 防废 | 跨块一致 | 近似 act_beat_link（差异：那条判因果／回应，不判末帧状态承接） |
| 70 | ac_head_22f | 小动作排到段内 1.0 秒之后，该拍时长≥重叠量＋1.5 秒，段首只写承接 | h3-prompt-writing/SKILL.md:1172-1178 | L8 分段 | 防废 | 结构可数 | 不重复 |
| 71 | ac_flight_three | 飞行写三件：机身前倾约 30 度、腿后收脚拖、火焰朝斜后下，并写「推力方向与前进方向同线」 | h3-prompt-writing/SKILL.md:1182-1186 | L2 演出 | 防废 | 结构可数 | 近似 speed_five（差异：速度五件套不含前倾与推力图） |
| 72 | ac_landing_order | 落地写两个先后动作：刃先停死→身体才顺刃下行→收腿；只锁顺序不给时长 | h3-prompt-writing/SKILL.md:1205 | L2 演出 | 防废 | 结构可数 | 不重复 |
| 73 | ac_word_budget | 按「8 秒÷动作数」数动作，一拍超过两个就合并或挪拍；一瞬拍禁展开类描写 | h3-prompt-writing/SKILL.md:1209-1217 | L2 演出 | 防废 | 结构可数 | 不重复 |
| 74 | ac_attacker_recoil | 打击写进攻方反震四件：刃弯一点、手臂肩头反震、入刃点凹陷、身体塌上并顿住 | h3-prompt-writing/SKILL.md:1225-1232 | L2 演出 | 提质 | 结构可数 | 近似 fight_hit_reaction（差异：那条只判受击方反应，本条判进攻方受力形变） |
| 75 | ac_one_beat_chain | 一瞬拍把细节压成四句链：刃埋住只露剑柄、两具合成一件、撞面骤停、静止后重新可读 | h3-prompt-writing/SKILL.md:1238-1245 | L2 演出 | 防废 | 结构可数 | 不重复 |
| 76 | ac_fact_to_visible | 三条事实句替换：动量传递→间距整段不变；一起坠→一具被上沿切掉；落地后散开→Only on the plane | h3-prompt-writing/SKILL.md:1247-1255 | L2 演出 | 防废 | 逐句可判 | 不重复 |
| 77 | ac_ground_from_def | 开场不该有地面就删定义块里的地面物件，改由撞击动作生成；plane／ground／underfoot／floor 四处全清 | h3-prompt-writing/SKILL.md:1257-1265 | L5 可见 | 防废 | 跨块一致 | 不重复 |
| 78 | ac_no_result_words | 禁结果词 motion blur／blurry／blur，改写成相对量拖影长度＋指定什么保持锐利 | h3-prompt-writing/SKILL.md:1298-1319 | L6 写法 | 防废 | 正则 | 不重复 |
| 79 | ac_no_exposure_seconds | 正文禁绝对曝光秒数（quarter second／half a second），改用长度量（拖影跨满整个行程） | h3-prompt-writing/SKILL.md:1310 | L6 写法 | 防废 | 正则 | 不重复（现有 86 条无秒数类条款；本条只针对曝光时间这一类） |
| 80 | ac_empty_scene | 空场景不用「背景流动」表示速度，改主体在画框里穿行＋自造可数参照＋主体模糊带 | h3-prompt-writing/SKILL.md:1327-1333 | L5 可见 | 防废 | 逐句可判 | 不重复 |
| 81 | ac_travel_distance | 轨迹看不出就改机位：起始主体贴画框上沿外冲进来＋按行程退远＋写穿越大半幅 | h3-prompt-writing/SKILL.md:1321 | L4 拍摄 | 防废 | 逐句可判 | 不重复 |
| 82 | fm_work_face | 工业场景只让机器咬未开垦岩体、站在开垦区外缘，已开垦平地只停机不作业 | h3-prompt-writing/SKILL.md:1404 | L1 空间 | 防废 | 逐句可判 | 不重复 |
| 83 | fm_visible_replacement | 「其实是别的东西」写成三段可见替换序列（颗粒扬起→边缘露出牌背→整团变牌爆开） | h3-prompt-writing/SKILL.md:1405 | L2 演出 | 防废 | 结构可数 | 不重复 |
| 84 | fm_burst_vs_scatter | 「爆开」写向四面八方同时炸开不堆积，「散落」写向下堆一层，二选一不得混 | h3-prompt-writing/SKILL.md:1406 | L2 演出 | 防废 | 逐句可判 | 不重复 |
| 85 | fm_size_not_height | 一句里不许把景别写成机位高度（「中景膝上」＋「knee height, eye level」＝自相矛盾） | h3-prompt-writing/SKILL.md:1415 | L4 拍摄 | 防废 | 逐句可判 | 近似 sb_camera_five（差异：五数判齐不齐，本条判同句两种高度定位的矛盾） |
| 86 | fm_move_path | 运镜写路径＋景别变化（arcs around at a constant distance keeping the whole figure in frame），不靠贴近身体制造张力 | h3-prompt-writing/SKILL.md:1417 | L4 拍摄 | 防废 | 逐句可判 | 近似 cam_motion（差异：那条判方式／方向／起终点，本条判贴近身体导致主体被局部吃满） |
| 87 | fm_ref_no_rewrite | 参考图已定的场景道具不重写，只写「as shown in <Picture 1>」＋必须被强制的变量 | h3-prompt-writing/SKILL.md:1416 | L5 可见 | 防废 | 逐句可判 | 近似 vis_asset_bind（差异：那条判绑定与映射，本条判对已定内容的重复描写） |

## 不合格候选（没过门槛）

| 出处 | 候选内容 | 没过哪条门槛 |
|---|---|---|
| SKILL.md:176-178 | 一记硬切＋机位三数作单拍第一句 | 门槛 2 的反面：零增量，与 sb_camera_five 同义（重复，非质量不合格） |
| SKILL.md:182 | 「这一拍只做一件事」 | 重复 shot_one_thing，零增量 |
| SKILL.md:184 | 缺第 2／3／4 句的后果说明 | 门槛 4：是解释，不是可判条款（后果已并入 1／2／3） |
| SKILL.md:186 | 先查分镜事实再定画面里写什么 | 门槛 3（开工动作）＋门槛 4（须跨文件读分镜，正文判不出） |
| SKILL.md:339 | 可数可量可指认的写死，连续渐变的交给模型 | 门槛 4：原则句，无法对正文判有／无 |
| SKILL.md:343-345 | 机位／数量／站位、拍数／切点写死 | 重复 sb_camera_five ＋ vis_subject_count |
| SKILL.md:347 | 「写多了变差」的真相是写错对象 | 门槛 4：归因解释，不是判据 |
| SKILL.md:404 | 局部遮扰用浓度忽浓忽淡 | 门槛 4：子例，已由 13／15 覆盖 |
| SKILL.md:406-418 | 沙暴体量靠能见度、四件版边界 | 门槛 2 的反面：与 13 同结论，无新判据 |
| SKILL.md:420 | 画面太清晰时加「纹理被沙磨掉」 | 门槛 3：应答式修法（等用户报症状才用），不是写稿判据 |
| SKILL.md:424 | 需要巨物顶出时才给介质厚度 | 门槛 4：例外条款，不可二值 |
| SKILL.md:428 | 能见度全片同档、逐段各写一次 | 重复 seg_style（每段自足已含环境） |
| SKILL.md:492 | 润色后逐项核五项 | 门槛 3：验收操作，不是正文判据 |
| SKILL.md:591-595 | 开工三句反问（画框里只有什么→删清单外→会不会被误解） | 门槛 3：开工动作；其产物判据已由 21／22 覆盖 |
| SKILL.md:632 | 规则层不许写例外 | 门槛 3／4：讲规则怎么定，不是讲正文怎么写 |
| SKILL.md:633 | 越具体的东西越往镜头里放 | 门槛 4：判的是文件结构分工，落不到某一层的一句 |
| SKILL.md:634 | 边缘多出的东西两句成对（陈述＋机位不变） | 门槛 2 的反面：与 1＋26 同义 |
| SKILL.md:636 | 裁切别切在关节上 | 门槛 4：取景审美细则，非有／无 |
| SKILL.md:892 | 段内切镜次数不限，限制在切点 | 门槛 4：与 727 行「段内切镜≤1」正面冲突，原文未裁决，标待核 |
| SKILL.md:944 | 其余否定句只进提示清单不阻断 | 门槛 3：讲机检分级，不是写法 |
| SKILL.md:980-987 | 机检分两级（硬拦／提示） | 门槛 3：工具配置 |
| SKILL.md:1402-1403 | 外部体系只搬判据不搬格式；按标题判适用性 | 门槛 3：路由与取材动作 |
| SKILL.md:1407 | 规则要落进产出格式才有格子 | 门槛 3／4：模板设计 |
| SKILL.md:1409 | 禁写 drawn on threes | 门槛 2：删掉不影响画面（原文自认「只当风格暗示」） |
| SKILL.md:1410、1414、1418-1423 | 冲突双写／先量原帧／先分流瑕疵／机制未定只给可测下一步／对照须原图 | 门槛 3：全部是诊断与实验方法 |

## 重复剔除（门槛全过，但与现有 86 条同义，建议不新增）

| 出处 | 候选内容 | 与哪条重复 |
|---|---|---|
| SKILL.md:176-178 | 一记硬切＋机位三数 | sb_camera_five |
| SKILL.md:182 | 这一拍只做一件事 | shot_one_thing |
| SKILL.md:816 | 「白名单＋遮挡」两句替代「这里没有 X」 | 已拆进 1／2，本条是同一手的车队版 |
| SKILL.md:1188-1197 | 一镜内身体朝向写成全程不变项 | vis_posture_constant（逐字同源） |
| SKILL.md:1275 | 四样受力可见物（下摆上翻／头发上飘／一腿屈一腿伸／双臂锁直） | speed_five 第 ④ 项（逐字同源） |
| SKILL.md:1003 | 暗部是灰不是黑 | 与 12／13 同节同判据，且原文在 416 行已出现一次 |

## 合并项（门槛通过，判据并入主表）

| 出处 | 候选内容 | 并入 |
|---|---|---|
| SKILL.md:898 | 英文写阿拉伯数字（90 degrees 不写 ninety） | 并入 47（数字＋人话）；可单列为 L6 正则项 |
| SKILL.md:779 | 步态与错峰在定义块与正文二选一 | 并入 30／31（同一承载面，重复会取平均） |
| SKILL.md:791 | 会动的主体全放同一侧，避免对称把机位拽回正中 | 并入 28（配置与方位） |
| SKILL.md:793 | 稍后入画三件（边界排除／时点绑动作／入画顺序） | 并入 41（终点与边界） |
| SKILL.md:1108-1115 | 单色场景遮幅靠「对比度塌零」四段 | 并入 66（遮满与静停） |

## 汇总

- **合格 87 条**：防废 75 ／ 提质 12。
- 按层分布：L1 空间 16 ／ L2 演出 15 ／ L3 声音 1 ／ L4 拍摄 16 ／ L5 可见 25 ／ L6 写法 9 ／ L8 分段 5（合计 87）。
- 不合格候选 25 条：门槛 3（操作／工具类）10 条、门槛 4（不可二值或判不到句）7 条、零增量或原文自认无效 3 条、与现有 86 条重复 4 条、原文自相冲突待核 1 条。
- 重复剔除 6 条，合并项 5 条。
- **建议首批优先复核的 10 条**（防废、可正则或结构可数、现有 86 条未覆盖）：
  `ac_head_22f`、`ac_word_budget`、`ac_ground_from_def`、`ac_no_result_words`、`gx_count_sealed`、`gx_camera_consistency`、`sky_pair`、`du_no_thickness_words`、`mt_mix_not_relay`、`fm_size_not_height`。

## 风险与待核

| 项 | 说明 |
|---|---|
| 892 vs 727 | 同一文件对「段内切镜次数」给两个相反结论（≤1 ／不限），原文未标哪条生效。**标待核**，不入库。 |
| 1045「影向」 | 原文如此（疑为「影响」笔误），引用时保留原字，不改写。 |
| 769 与 780 | 769 说「禁写范围」，780 说「数量偶多偶少用户可接受」——不矛盾（前者禁提示词写范围，后者是对成片的容忍度），但易被误读，入库时须写清判的是正文。 |
| 现有 86 条自身 | sb_camera_five 的 source 引 `SKILL.md:131`／`:164`，与当前文件 178／211 行不对位（文件已改版），本次未修，只记录。 |
