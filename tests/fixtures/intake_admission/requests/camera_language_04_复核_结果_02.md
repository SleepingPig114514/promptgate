<!-- 来源需求单：out/requests/camera_language_04_复核_需求单_02.md -->
<!-- 时间：2026-12-08 00:23:54 -->
<!-- tokens：in 29321 / out 23429 / total 52750（reasoning medium） -->

| # | id | 可判性 | 防废性 | 改法可执行 | 同判法 | 包含方向 | 结论 | 理由 |
|---|---|---|---|---|---|---|---|---|
| 1 | cam_no_pure_profile | ✓ | ✓ | ✓ | ✗ cam_no_profile_90 | — | 不收 | cam_no_profile_90 已逐镜判机位纯侧面90°→不通过、3/4合格，与本条同一禁区，同判法。 |
| 2 | cam_dutch_disorder_only | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判倾斜构图是否越界进秩序场景，可判；comp_design 只举荷兰角为例谈叙事，非同一判法。 |
| 3 | sb_shot_function | ✓ | ✓ | ✓ | ✓ — | — | 收 | 逐镜分配建立/推进/爆点/收束查重复，可判；shot_change_two 只查相邻变两项，非同一判法。 |
| 4 | vis_mirror_write | ✓ | ✓ | ✓ | ✓ — | — | 收 | 镜面内容逐项写死可判；现库无镜像反射条，未见同判法。 |
| 5 | vis_light_physical | ✓ | ✓ | ✓ | ✓ — | — | 收 | 物理句vs术语速记可判；wri_texture_by_light 禁的是cinematic/8K，非照明术语，未见同判法。 |
| 6 | vis_practical_light | ✓ | ✓ | ✓ | ✓ — | — | 收 | 逐镜可见光源可判；vis_practical_light_list 为realistic域清单+声明句式，域与写法不同，非同一判法。 |
| 7 | wri_no_emotion_words | ✓ | ✓ | ✓ | ✗ act_emotion_physical | 旧⊃新 | 不收 | act_emotion_physical 已禁紧张/生气等情绪词并要求落物理事实，含本条且更全。 |
| 8 | wri_no_table_copy | ✓ | ✓ | ✓ | ✓ — | — | 收 | 整行照抄速查表可判；现库无整行照抄禁令，wri_texture_by_light 只管质感形容词，非同一判法。 |
| 9 | wri_no_temperament_words | ✓ | ✓ | ✓ | ✓ — | — | 收 | 气质词举例可判；wri_visible_audible_only 禁抽象情感，气质≠情感且本条给替换，非同一判法。 |
| 10 | voice_bgm_sources | ✓ | ✓ | ✓ | ✓ — | — | 收 | 具体声源vs音乐情绪词可判；sound_three_layers 只查三层是否成句，非同一判法。 |
| 11 | voice_footstep_gait | ✓ | ✓ | ✓ | ✓ — | — | 收 | 步态特征可判；现库无脚步声条，未见同判法。 |
| 12 | voice_vo_pure | ✓ | ✓ | ✓ | ✗ voice_voiceover | 旧⊃新 | 不收 | voice_voiceover 已要求VO全程、嘴唇不动、零环境音零BGM，含本条。 |
| 13 | voice_dialogue_clip | ✓ | ✓ | ✓ | ✗ sound_three_layers | 新⊃旧 | 不收 | 三层音即 sound_three_layers、气口即 voice_breath，本条只是两条合并，无新判法。 |
| 14 | voice_jcut_cross | ✓ | ✓ | ✓ | ✗ cut_jcut | — | 不收 | cut_jcut 已判声音跨切点+切点设开口瞬间词音跨点，与本条一字不差，同判法。 |
| 15 | seg_shots_per_prompt | ✓ | ✓ | ✓ | ✓ — | — | 收 | 1-4镜+每镜3.5-8s可判；seg_split_rule 只判>4镜拆条，非同一判法。 |
| 16 | seg_split_over_4 | ✓ | ✓ | ✓ | ✗ seg_split_rule | 旧⊃新 | 不收 | seg_split_rule 已判>4镜且每镜独立事件须拆，含本条且更具体。 |
| 17 | seg_max_30s | ✓ | ✓ | ✓ | ✗ seg_30s_limit | — | 不收 | seg_30s_limit 即「单条CLIP不超过30秒」，完全同判法。 |
| 18 | seg_shot_block | ✓ | ✓ | ✓ | ✓ — | — | 收 | 【镜头N】块+机位/背景/动作/微表演子块可判；现库无镜头块结构条，未见同判法。 |

收 11 ／ 不收 7

【下一步】结果需人审；确认后转成 yaml 片段交 apply（--dry-run 先看）。
