# 同判法裁决表 · camera_language（第 1/2 批）

**覆盖 38/38 条新条款（190/9044 对候选）**
**先分套再查重**：always 38 条 → 主库 238 条；0 个标签组 0 条 → 组内 0 条；新标签 0 个跳过（0 候选）。跨套不比，同套才判同判法/包含。
（本份第 1/2 批，120 对；每份上限 120 对）

> **以下仅为字段法候选，非结论；必须逐对读 ask 全文做语义裁决。**
>
> 候选由字段法生成：**单向覆盖度**（新条 bigram 落进旧条 name+ask 的比例）× 0.6 ＋ 中文字符 bigram Jaccard × 0.25 ＋ id 词根 Jaccard × 0.15。
> 覆盖度那一项是给「新条短句 vs 旧条长段」用的：只用 Jaccard 会把真对子稀释掉。
> **分组比对**（先分套再查重）：always 只比主库 `L*/`；`轴/值` 只比 `_cond/<轴>/<值>.yaml` 组内条；跨套不比、新标签跳过。候选数：always 组 top-5、已有标签组 top-3、新标签 0。
> `同套/跨套` 列：`同套`／`跨套`／`—`（全库模式未分组）。`疑似专属` 只对 always 组的新条填（留空=确实泛用，`轴/值`=其实专属某套，须在理由写依据）。`跨层` 命中（见字段分明细）一律当异常处理，并同时提示「归层可能不一致」。
> 分数只用来决定先读哪一对，不作判定依据。

| 项 | 值 |
|---|---|
| 新条款清单 | `out/requests/camera_language_02_条款.yaml` |
| 新条款 | 38 条（先分套再查重） |
| 现有判据 | 238 条（`rulesets/v0.2_promptwriting`） |
| 候选对 | 190 对（always 组 top-5、已有标签组 top-3、新标签 0） |
| 跨层对 | 73 对 |
| 跨套对 | 0 对（分组模式恒 0：跨套不比） |
| 字段分为 0 的兜底对 | 0 对（本批 0 对） |

## 候选对（待裁决）

| # | 新条 id | 旧条 id | 同套/跨套 | 判定 | 疑似专属 | 理由 |
|---|---|---|---|---|---|---|
| 1 | sp_distance_specify | sp_i2va_spatial_consistency | 同套 |  |  |  |
| 2 | sp_distance_specify | sp_orbit_absolute | 同套 |  |  |  |
| 3 | sp_distance_specify | act_eye_life | 同套 |  |  |  |
| 4 | sp_distance_specify | method_distance | 同套 |  |  |  |
| 5 | sp_distance_specify | sp_position_handoff | 同套 |  |  |  |
| 6 | sp_walking_direction | style_base | 同套 |  |  |  |
| 7 | sp_walking_direction | seg_boundary_carry | 同套 |  |  |  |
| 8 | sp_walking_direction | sp_scheduling | 同套 |  |  |  |
| 9 | sp_walking_direction | vis_hold_continuity | 同套 |  |  |  |
| 10 | sp_walking_direction | vis_no_absent_character | 同套 |  |  |  |
| 11 | sp_geo_block | geo_block | 同套 |  |  |  |
| 12 | sp_geo_block | sp_scheduling | 同套 |  |  |  |
| 13 | sp_geo_block | sp_model_consistent | 同套 |  |  |  |
| 14 | sp_geo_block | seg_cut_offset | 同套 |  |  |  |
| 15 | sp_geo_block | sp_i2va_spatial_consistency | 同套 |  |  |  |
| 16 | sp_looking_room | vis_bokeh_not_statue | 同套 |  |  |  |
| 17 | sp_looking_room | sp_orbit_absolute | 同套 |  |  |  |
| 18 | sp_looking_room | comp_ratio | 同套 |  |  |  |
| 19 | sp_looking_room | sp_scheduling | 同套 |  |  |  |
| 20 | sp_looking_room | act_no_edge_exit | 同套 |  |  |  |
| 21 | act_emotion_chain | act_expression_transition | 同套 |  |  |  |
| 22 | act_emotion_chain | act_beat_link | 同套 |  |  |  |
| 23 | act_emotion_chain | act_emotion_physical | 同套 |  |  |  |
| 24 | act_emotion_chain | act_emotion_arc | 同套 |  |  |  |
| 25 | act_emotion_chain | act_group_stagger | 同套 |  |  |  |
| 26 | act_listener_react | act_listener_reaction | 同套 |  |  |  |
| 27 | act_listener_react | act_reaction_timing | 同套 |  |  |  |
| 28 | act_listener_react | act_group_stagger | 同套 |  |  |  |
| 29 | act_listener_react | act_respond_action | 同套 |  |  |  |
| 30 | act_listener_react | vis_bokeh_not_statue | 同套 |  |  |  |
| 31 | act_no_lip_press | voice_offscreen_lips | 同套 |  |  |  |
| 32 | act_no_lip_press | act_no_standing | 同套 |  |  |  |
| 33 | act_no_lip_press | act_no_edge_exit | 同套 |  |  |  |
| 34 | act_no_lip_press | act_listener_reaction | 同套 |  |  |  |
| 35 | act_no_lip_press | voice_no_theme_line | 同套 |  |  |  |
| 36 | act_no_tears | act_no_static_pose | 同套 |  |  |  |
| 37 | act_no_tears | comp_no_pronouns | 同套 |  |  |  |
| 38 | act_no_tears | voice_no_music_paren | 同套 |  |  |  |
| 39 | act_no_tears | act_no_standing | 同套 |  |  |  |
| 40 | act_no_tears | act_no_pity_signs | 同套 |  |  |  |
| 41 | act_au_split | act_favor_detail_not_stated | 同套 |  |  |  |
| 42 | act_au_split | act_subtext | 同套 |  |  |  |
| 43 | act_au_split | act_hand_prop | 同套 |  |  |  |
| 44 | act_au_split | act_full_arc | 同套 |  |  |  |
| 45 | act_au_split | act_no_frozen_au | 同套 |  |  |  |
| 46 | act_four_layers | act_four_layer_dynamics | 同套 |  |  |  |
| 47 | act_four_layers | act_breath_blink | 同套 |  |  |  |
| 48 | act_four_layers | act_body_weight | 同套 |  |  |  |
| 49 | act_four_layers | act_beat_detail | 同套 |  |  |  |
| 50 | act_four_layers | act_no_lip_press | 同套 |  |  |  |
| 51 | act_youth_clash | act_respond_action | 同套 |  |  |  |
| 52 | act_youth_clash | act_expression_transition | 同套 |  |  |  |
| 53 | act_youth_clash | sp_relation_state | 同套 |  |  |  |
| 54 | act_youth_clash | act_group_stagger | 同套 |  |  |  |
| 55 | act_youth_clash | act_hand_prop | 同套 |  |  |  |
| 56 | cam_shot_lens | shot_size_adjacent_ban | 同套 |  |  |  |
| 57 | cam_shot_lens | sb_shot_spec | 同套 |  |  |  |
| 58 | cam_shot_lens | cam_angle_consistency | 同套 |  |  |  |
| 59 | cam_shot_lens | act_action_density_per_shot | 同套 |  |  |  |
| 60 | cam_shot_lens | sb_camera_five | 同套 |  |  |  |
| 61 | cam_dof_by_shot | cam_topdown_facts | 同套 |  |  |  |
| 62 | cam_dof_by_shot | shot_opening_frame | 同套 |  |  |  |
| 63 | cam_dof_by_shot | sp_light_by_use | 同套 |  |  |  |
| 64 | cam_dof_by_shot | sb_cut_brings_new_info | 同套 |  |  |  |
| 65 | cam_dof_by_shot | shot_size_adjacent_ban | 同套 |  |  |  |
| 66 | cam_optics_physical | cam_angle_content_lock | 同套 |  |  |  |
| 67 | cam_optics_physical | cam_physical_feasible | 同套 |  |  |  |
| 68 | cam_optics_physical | cam_topdown_facts | 同套 |  |  |  |
| 69 | cam_optics_physical | act_emotion_physical | 同套 |  |  |  |
| 70 | cam_optics_physical | comp_three_layers | 同套 |  |  |  |
| 71 | cam_anamorphic_no_repeat | sb_no_comedy_in_key_scene | 同套 |  |  |  |
| 72 | cam_anamorphic_no_repeat | wri_no_costume | 同套 |  |  |  |
| 73 | cam_anamorphic_no_repeat | vis_no_absent_character | 同套 |  |  |  |
| 74 | cam_anamorphic_no_repeat | wri_no_subtitle | 同套 |  |  |  |
| 75 | cam_anamorphic_no_repeat | comp_no_pronouns | 同套 |  |  |  |
| 76 | cam_move_vocab | cam_follow | 同套 |  |  |  |
| 77 | cam_move_vocab | cam_movement_natural_phrase | 同套 |  |  |  |
| 78 | cam_move_vocab | cam_motion | 同套 |  |  |  |
| 79 | cam_move_vocab | sb_standard_cut_phrases | 同套 |  |  |  |
| 80 | cam_move_vocab | wri_ref2va_word_count | 同套 |  |  |  |
| 81 | cam_bezier_arc | cam_movement_natural_phrase | 同套 |  |  |  |
| 82 | cam_bezier_arc | act_expression_transition | 同套 |  |  |  |
| 83 | cam_bezier_arc | cam_motion | 同套 |  |  |  |
| 84 | cam_bezier_arc | voice_no_music_paren | 同套 |  |  |  |
| 85 | cam_bezier_arc | act_no_edge_exit | 同套 |  |  |  |
| 86 | cam_peering_occluder | cam_movement_natural_phrase | 同套 |  |  |  |
| 87 | cam_peering_occluder | act_no_edge_exit | 同套 |  |  |  |
| 88 | cam_peering_occluder | voice_no_music_paren | 同套 |  |  |  |
| 89 | cam_peering_occluder | act_expression_transition | 同套 |  |  |  |
| 90 | cam_peering_occluder | cam_angle_consistency | 同套 |  |  |  |
| 91 | cam_fpv_open_only | sb_no_seconds_in_body | 同套 |  |  |  |
| 92 | cam_fpv_open_only | cam_follow | 同套 |  |  |  |
| 93 | cam_fpv_open_only | seg_assets | 同套 |  |  |  |
| 94 | cam_fpv_open_only | vis_ref_positive_only | 同套 |  |  |  |
| 95 | cam_fpv_open_only | voice_dialogue_once | 同套 |  |  |  |
| 96 | sb_composition_named | comp_design | 同套 |  |  |  |
| 97 | sb_composition_named | sb_shot_spec | 同套 |  |  |  |
| 98 | sb_composition_named | act_action_density_per_shot | 同套 |  |  |  |
| 99 | sb_composition_named | sb_end_state_line | 同套 |  |  |  |
| 100 | sb_composition_named | vis_light_source_type | 同套 |  |  |  |
| 101 | cam_no_pure_profile | cam_no_profile_90 | 同套 |  |  |  |
| 102 | cam_no_pure_profile | wri_ref_no_angle | 同套 |  |  |  |
| 103 | cam_no_pure_profile | vis_crowd_empty_plate | 同套 |  |  |  |
| 104 | cam_no_pure_profile | vis_anchor_facts | 同套 |  |  |  |
| 105 | cam_no_pure_profile | geo_no_teleport | 同套 |  |  |  |
| 106 | cam_dutch_disorder_only | comp_design | 同套 |  |  |  |
| 107 | cam_dutch_disorder_only | sb_no_seconds_in_body | 同套 |  |  |  |
| 108 | cam_dutch_disorder_only | seg_assets | 同套 |  |  |  |
| 109 | cam_dutch_disorder_only | vis_no_absent_character | 同套 |  |  |  |
| 110 | cam_dutch_disorder_only | vis_focus_ref_only | 同套 |  |  |  |
| 111 | sb_shot_function | sb_shot_spec | 同套 |  |  |  |
| 112 | sb_shot_function | act_action_density_per_shot | 同套 |  |  |  |
| 113 | sb_shot_function | vis_light_source_type | 同套 |  |  |  |
| 114 | sb_shot_function | sb_axis | 同套 |  |  |  |
| 115 | sb_shot_function | sb_end_state_line | 同套 |  |  |  |
| 116 | vis_mirror_write | vis_anchor_facts | 同套 |  |  |  |
| 117 | vis_mirror_write | sp_orbit_absolute | 同套 |  |  |  |
| 118 | vis_mirror_write | cam_angle_content_lock | 同套 |  |  |  |
| 119 | vis_mirror_write | vis_face_lock | 同套 |  |  |  |
| 120 | vis_mirror_write | voice_reference_placeholder | 同套 |  |  |  |

## 跨层候选（49 对，一律当异常处理）

跨层命中＝同一内容被分到两层：裁决里除「同/不同判法」外，还要提示「归层可能不一致」。

| 新条款 id | 旧判据 id | 跨层 |
|---|---|---|
| sp_distance_specify | act_eye_life | 旧 L2 / 新 L1 |
| sp_distance_specify | method_distance | 旧 L2 / 新 L1 |
| sp_walking_direction | style_base | 旧 L6 / 新 L1 |
| sp_walking_direction | seg_boundary_carry | 旧 L8 / 新 L1 |
| sp_walking_direction | vis_hold_continuity | 旧 L5 / 新 L1 |
| sp_walking_direction | vis_no_absent_character | 旧 L5 / 新 L1 |
| sp_geo_block | seg_cut_offset | 旧 L8 / 新 L1 |
| sp_looking_room | vis_bokeh_not_statue | 旧 L5 / 新 L1 |
| sp_looking_room | comp_ratio | 旧 L4 / 新 L1 |
| sp_looking_room | act_no_edge_exit | 旧 L2 / 新 L1 |
| act_listener_react | vis_bokeh_not_statue | 旧 L5 / 新 L2 |
| act_no_lip_press | voice_offscreen_lips | 旧 L3 / 新 L2 |
| act_no_lip_press | voice_no_theme_line | 旧 L3 / 新 L2 |
| act_no_tears | comp_no_pronouns | 旧 L6 / 新 L2 |
| act_no_tears | voice_no_music_paren | 旧 L3 / 新 L2 |
| act_youth_clash | sp_relation_state | 旧 L1 / 新 L2 |
| cam_shot_lens | act_action_density_per_shot | 旧 L2 / 新 L4 |
| cam_dof_by_shot | sp_light_by_use | 旧 L1 / 新 L4 |
| cam_optics_physical | act_emotion_physical | 旧 L2 / 新 L4 |
| cam_anamorphic_no_repeat | wri_no_costume | 旧 L6 / 新 L4 |
| cam_anamorphic_no_repeat | vis_no_absent_character | 旧 L5 / 新 L4 |
| cam_anamorphic_no_repeat | wri_no_subtitle | 旧 L6 / 新 L4 |
| cam_anamorphic_no_repeat | comp_no_pronouns | 旧 L6 / 新 L4 |
| cam_move_vocab | cam_motion | 旧 L6 / 新 L4 |
| cam_move_vocab | wri_ref2va_word_count | 旧 L6 / 新 L4 |
| cam_bezier_arc | act_expression_transition | 旧 L2 / 新 L4 |
| cam_bezier_arc | cam_motion | 旧 L6 / 新 L4 |
| cam_bezier_arc | voice_no_music_paren | 旧 L3 / 新 L4 |
| cam_bezier_arc | act_no_edge_exit | 旧 L2 / 新 L4 |
| cam_peering_occluder | act_no_edge_exit | 旧 L2 / 新 L4 |
| cam_peering_occluder | voice_no_music_paren | 旧 L3 / 新 L4 |
| cam_peering_occluder | act_expression_transition | 旧 L2 / 新 L4 |
| cam_fpv_open_only | seg_assets | 旧 L8 / 新 L4 |
| cam_fpv_open_only | vis_ref_positive_only | 旧 L5 / 新 L4 |
| cam_fpv_open_only | voice_dialogue_once | 旧 L3 / 新 L4 |
| sb_composition_named | act_action_density_per_shot | 旧 L2 / 新 L4 |
| sb_composition_named | vis_light_source_type | 旧 L5 / 新 L4 |
| cam_no_pure_profile | wri_ref_no_angle | 旧 L6 / 新 L4 |
| cam_no_pure_profile | vis_crowd_empty_plate | 旧 L5 / 新 L4 |
| cam_no_pure_profile | vis_anchor_facts | 旧 L5 / 新 L4 |
| cam_no_pure_profile | geo_no_teleport | 旧 L1 / 新 L4 |
| cam_dutch_disorder_only | seg_assets | 旧 L8 / 新 L4 |
| cam_dutch_disorder_only | vis_no_absent_character | 旧 L5 / 新 L4 |
| cam_dutch_disorder_only | vis_focus_ref_only | 旧 L5 / 新 L4 |
| sb_shot_function | act_action_density_per_shot | 旧 L2 / 新 L4 |
| sb_shot_function | vis_light_source_type | 旧 L5 / 新 L4 |
| vis_mirror_write | sp_orbit_absolute | 旧 L1 / 新 L5 |
| vis_mirror_write | cam_angle_content_lock | 旧 L4 / 新 L5 |
| vis_mirror_write | voice_reference_placeholder | 旧 L3 / 新 L5 |

## 字段分明细（仅供排序，不作为结论）

| # | 新条 id | 旧条 id | 同套/跨套 | 跨层 | 兜底 | 字段分 | 覆盖 | bigram | id 词根 | 新条判据（截断） | 旧条 name |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | sp_distance_specify | sp_i2va_spatial_consistency | 同套 | — | — | 0.110 | 0.110 | 0.078 | 0.167 | 同框角色写具体距离与朝向 画面里出现两人及以上同框、或关键道具摆在特 | 首帧空间关系全段保持一致 |
| 2 | sp_distance_specify | sp_orbit_absolute | 同套 | — | — | 0.105 | 0.098 | 0.065 | 0.200 | 同框角色写具体距离与朝向 画面里出现两人及以上同框、或关键道具摆在特 | 环绕运镜用绝对几何定位 |
| 3 | sp_distance_specify | act_eye_life | 同套 | 旧 L2 / 新 L1 | — | 0.091 | 0.122 | 0.071 | 0.000 | 同框角色写具体距离与朝向 画面里出现两人及以上同框、或关键道具摆在特 | 眼睛要有任务 |
| 4 | sp_distance_specify | method_distance | 同套 | 旧 L2 / 新 L1 | — | 0.089 | 0.073 | 0.031 | 0.250 | 同框角色写具体距离与朝向 画面里出现两人及以上同框、或关键道具摆在特 | 距离即戏剧（用米写） |
| 5 | sp_distance_specify | sp_position_handoff | 同套 | — | — | 0.087 | 0.073 | 0.052 | 0.200 | 同框角色写具体距离与朝向 画面里出现两人及以上同框、或关键道具摆在特 | 跨条站位声明承接末态 |
| 6 | sp_walking_direction | style_base | 同套 | 旧 L6 / 新 L1 | — | 0.097 | 0.146 | 0.038 | 0.000 | 行进方向全程同向不反向 同一场景里角色穿门、走动、走去的连续镜，行进 | 画风兜底 |
| 7 | sp_walking_direction | seg_boundary_carry | 同套 | 旧 L8 / 新 L1 | — | 0.083 | 0.125 | 0.032 | 0.000 | 行进方向全程同向不反向 同一场景里角色穿门、走动、走去的连续镜，行进 | 段首承接写清（四件套＋动作顺接） |
| 8 | sp_walking_direction | sp_scheduling | 同套 | — | — | 0.079 | 0.062 | 0.017 | 0.250 | 行进方向全程同向不反向 同一场景里角色穿门、走动、走去的连续镜，行进 | 俯视空间演算与调度图 |
| 9 | sp_walking_direction | vis_hold_continuity | 同套 | 旧 L5 / 新 L1 | — | 0.069 | 0.104 | 0.027 | 0.000 | 行进方向全程同向不反向 同一场景里角色穿门、走动、走去的连续镜，行进 | 持物连续性 |
| 10 | sp_walking_direction | vis_no_absent_character | 同套 | 旧 L5 / 新 L1 | — | 0.064 | 0.083 | 0.057 | 0.000 | 行进方向全程同向不反向 同一场景里角色穿门、走动、走去的连续镜，行进 | 不提及画面外角色 |
| 11 | sp_geo_block | geo_block | 同套 | — | — | 0.184 | 0.113 | 0.066 | 0.667 | 地板GEO块每镜同文粘贴 需要交代空间关系的镜，是否每镜都带着同一份 | GEO块只写场所不写人 |
| 12 | sp_geo_block | sp_scheduling | 同套 | — | — | 0.139 | 0.151 | 0.045 | 0.250 | 地板GEO块每镜同文粘贴 需要交代空间关系的镜，是否每镜都带着同一份 | 俯视空间演算与调度图 |
| 13 | sp_geo_block | sp_model_consistent | 同套 | — | — | 0.107 | 0.113 | 0.038 | 0.200 | 地板GEO块每镜同文粘贴 需要交代空间关系的镜，是否每镜都带着同一份 | 空间摆位是否自洽 |
| 14 | sp_geo_block | seg_cut_offset | 同套 | 旧 L8 / 新 L1 | — | 0.099 | 0.151 | 0.035 | 0.000 | 地板GEO块每镜同文粘贴 需要交代空间关系的镜，是否每镜都带着同一份 | 段边界与镜切点错开（动作顺接） |
| 15 | sp_geo_block | sp_i2va_spatial_consistency | 同套 | — | — | 0.095 | 0.094 | 0.055 | 0.167 | 地板GEO块每镜同文粘贴 需要交代空间关系的镜，是否每镜都带着同一份 | 首帧空间关系全段保持一致 |
| 16 | sp_looking_room | vis_bokeh_not_statue | 同套 | 旧 L5 / 新 L1 | — | 0.103 | 0.135 | 0.089 | 0.000 | 主体视线方向留白 人物看向画面某一侧时，那一侧是否留出了可容纳视线的 | 焦外人物不是雕像 |
| 17 | sp_looking_room | sp_orbit_absolute | 同套 | — | — | 0.101 | 0.096 | 0.052 | 0.200 | 主体视线方向留白 人物看向画面某一侧时，那一侧是否留出了可容纳视线的 | 环绕运镜用绝对几何定位 |
| 18 | sp_looking_room | comp_ratio | 同套 | 旧 L4 / 新 L1 | — | 0.096 | 0.135 | 0.061 | 0.000 | 主体视线方向留白 人物看向画面某一侧时，那一侧是否留出了可容纳视线的 | 主体占比与负空间 |
| 19 | sp_looking_room | sp_scheduling | 同套 | — | — | 0.089 | 0.077 | 0.022 | 0.250 | 主体视线方向留白 人物看向画面某一侧时，那一侧是否留出了可容纳视线的 | 俯视空间演算与调度图 |
| 20 | sp_looking_room | act_no_edge_exit | 同套 | 旧 L2 / 新 L1 | — | 0.089 | 0.115 | 0.078 | 0.000 | 主体视线方向留白 人物看向画面某一侧时，那一侧是否留出了可容纳视线的 | 结尾朝镜头走来黑掉 |
| 21 | act_emotion_chain | act_expression_transition | 同套 | — | — | 0.145 | 0.161 | 0.076 | 0.200 | 情绪转折写出过渡动作 情绪转折的每一拍，是否写出了从上一拍延续过来的 | 表情连续过渡 |
| 22 | act_emotion_chain | act_beat_link | 同套 | — | — | 0.140 | 0.161 | 0.056 | 0.200 | 情绪转折写出过渡动作 情绪转折的每一拍，是否写出了从上一拍延续过来的 | 相邻拍要接得上（因果/回应） |
| 23 | act_emotion_chain | act_emotion_physical | 同套 | — | — | 0.126 | 0.071 | 0.033 | 0.500 | 情绪转折写出过渡动作 情绪转折的每一拍，是否写出了从上一拍延续过来的 | 情绪必须物理分解 |
| 24 | act_emotion_chain | act_emotion_arc | 同套 | — | — | 0.112 | 0.054 | 0.019 | 0.500 | 情绪转折写出过渡动作 情绪转折的每一拍，是否写出了从上一拍延续过来的 | 情绪节奏与四味 |
| 25 | act_emotion_chain | act_group_stagger | 同套 | — | — | 0.099 | 0.089 | 0.063 | 0.200 | 情绪转折写出过渡动作 情绪转折的每一拍，是否写出了从上一拍延续过来的 | 群体反应错峰时序 |
| 26 | act_listener_react | act_listener_reaction | 同套 | — | — | 0.248 | 0.240 | 0.118 | 0.500 | 倾听者脸部有反应 对话镜里一方开口时，倾听者的脸是否有可见反应（眼神 | 倾听者要有反应 |
| 27 | act_listener_react | act_reaction_timing | 同套 | — | — | 0.114 | 0.120 | 0.050 | 0.200 | 倾听者脸部有反应 对话镜里一方开口时，倾听者的脸是否有可见反应（眼神 | 反应不早于对方台词后半 |
| 28 | act_listener_react | act_group_stagger | 同套 | — | — | 0.107 | 0.100 | 0.068 | 0.200 | 倾听者脸部有反应 对话镜里一方开口时，倾听者的脸是否有可见反应（眼神 | 群体反应错峰时序 |
| 29 | act_listener_react | act_respond_action | 同套 | — | — | 0.102 | 0.100 | 0.049 | 0.200 | 倾听者脸部有反应 对话镜里一方开口时，倾听者的脸是否有可见反应（眼神 | 旁人搭话主角必给回应动作 |
| 30 | act_listener_react | vis_bokeh_not_statue | 同套 | 旧 L5 / 新 L2 | — | 0.091 | 0.120 | 0.077 | 0.000 | 倾听者脸部有反应 对话镜里一方开口时，倾听者的脸是否有可见反应（眼神 | 焦外人物不是雕像 |
| 31 | act_no_lip_press | voice_offscreen_lips | 同套 | 旧 L3 / 新 L2 | — | 0.096 | 0.143 | 0.040 | 0.000 | 亚洲角色禁抿嘴与唇挤压 亚洲角色忍话、克制的镜，是否避开了「抿嘴」「 | 画外音时画内那张嘴必须保持闭合 |
| 32 | act_no_lip_press | act_no_standing | 同套 | — | — | 0.092 | 0.041 | 0.029 | 0.400 | 亚洲角色禁抿嘴与唇挤压 亚洲角色忍话、克制的镜，是否避开了「抿嘴」「 | 角色无站桩A-pose |
| 33 | act_no_lip_press | act_no_edge_exit | 同套 | — | — | 0.081 | 0.041 | 0.026 | 0.333 | 亚洲角色禁抿嘴与唇挤压 亚洲角色忍话、克制的镜，是否避开了「抿嘴」「 | 结尾朝镜头走来黑掉 |
| 34 | act_no_lip_press | act_listener_reaction | 同套 | — | — | 0.069 | 0.061 | 0.027 | 0.167 | 亚洲角色禁抿嘴与唇挤压 亚洲角色忍话、克制的镜，是否避开了「抿嘴」「 | 倾听者要有反应 |
| 35 | act_no_lip_press | voice_no_theme_line | 同套 | 旧 L3 / 新 L2 | — | 0.067 | 0.061 | 0.034 | 0.143 | 亚洲角色禁抿嘴与唇挤压 亚洲角色忍话、克制的镜，是否避开了「抿嘴」「 | 不许台词直说主题 |
| 36 | act_no_tears | act_no_static_pose | 同套 | — | — | 0.126 | 0.085 | 0.060 | 0.400 | 悲伤默认不落泪 剧本没有明确要求落泪的悲伤镜，是否写成眼里一层湿光带 | 持续姿势不超两秒 |
| 37 | act_no_tears | comp_no_pronouns | 同套 | 旧 L6 / 新 L2 | — | 0.122 | 0.128 | 0.062 | 0.200 | 悲伤默认不落泪 剧本没有明确要求落泪的悲伤镜，是否写成眼里一层湿光带 | 全文禁代词 |
| 38 | act_no_tears | voice_no_music_paren | 同套 | 旧 L3 / 新 L2 | — | 0.109 | 0.106 | 0.079 | 0.167 | 悲伤默认不落泪 剧本没有明确要求落泪的悲伤镜，是否写成眼里一层湿光带 | 抑制音乐写在括号外 |
| 39 | act_no_tears | act_no_standing | 同套 | — | — | 0.108 | 0.043 | 0.030 | 0.500 | 悲伤默认不落泪 剧本没有明确要求落泪的悲伤镜，是否写成眼里一层湿光带 | 角色无站桩A-pose |
| 40 | act_no_tears | act_no_pity_signs | 同套 | — | — | 0.107 | 0.064 | 0.035 | 0.400 | 悲伤默认不落泪 剧本没有明确要求落泪的悲伤镜，是否写成眼里一层湿光带 | 删除心凉类同情符号 |
| 41 | act_au_split | act_favor_detail_not_stated | 同套 | — | — | 0.101 | 0.114 | 0.047 | 0.143 | 台词镜AU只管眉眼颊 带台词的镜里，AU 是否只作用在眉、眼、颊，唇 | 偏爱用微动作不点破 |
| 42 | act_au_split | act_subtext | 同套 | — | — | 0.099 | 0.091 | 0.028 | 0.250 | 台词镜AU只管眉眼颊 带台词的镜里，AU 是否只作用在眉、眼、颊，唇 | 台词与身体要偏离（潜台词） |
| 43 | act_au_split | act_hand_prop | 同套 | — | — | 0.096 | 0.091 | 0.046 | 0.200 | 台词镜AU只管眉眼颊 带台词的镜里，AU 是否只作用在眉、眼、颊，唇 | 双手与持物状态在镜内转换 |
| 44 | act_au_split | act_full_arc | 同套 | — | — | 0.096 | 0.091 | 0.045 | 0.200 | 台词镜AU只管眉眼颊 带台词的镜里，AU 是否只作用在眉、眼、颊，唇 | 完整实现起点动作终点 |
| 45 | act_au_split | act_no_frozen_au | 同套 | — | — | 0.094 | 0.045 | 0.025 | 0.400 | 台词镜AU只管眉眼颊 带台词的镜里，AU 是否只作用在眉、眼、颊，唇 | AU码后接事件去向 |
| 46 | act_four_layers | act_four_layer_dynamics | 同套 | — | — | 0.355 | 0.364 | 0.308 | 0.400 | 每个动作写全四层面 每个表演动作是否写全四层面——主动件（谁做什么） | 全身动力学四层面 |
| 47 | act_four_layers | act_breath_blink | 同套 | — | — | 0.174 | 0.182 | 0.141 | 0.200 | 每个动作写全四层面 每个表演动作是否写全四层面——主动件（谁做什么） | 角色有不自主呼吸眨眼 |
| 48 | act_four_layers | act_body_weight | 同套 | — | — | 0.095 | 0.091 | 0.041 | 0.200 | 每个动作写全四层面 每个表演动作是否写全四层面——主动件（谁做什么） | 身体重心与呼吸 |
| 49 | act_four_layers | act_beat_detail | 同套 | — | — | 0.088 | 0.073 | 0.056 | 0.200 | 每个动作写全四层面 每个表演动作是否写全四层面——主动件（谁做什么） | 动作含触发接触落点 |
| 50 | act_four_layers | act_no_lip_press | 同套 | — | — | 0.085 | 0.091 | 0.021 | 0.167 | 每个动作写全四层面 每个表演动作是否写全四层面——主动件（谁做什么） | 禁抿嘴 |
| 51 | act_youth_clash | act_respond_action | 同套 | — | — | 0.106 | 0.108 | 0.044 | 0.200 | 少年冲撞戏用AU1哭相 少年第一次冲撞长辈的镜，脸是否按 AU1 哭 | 旁人搭话主角必给回应动作 |
| 52 | act_youth_clash | act_expression_transition | 同套 | — | — | 0.104 | 0.108 | 0.038 | 0.200 | 少年冲撞戏用AU1哭相 少年第一次冲撞长辈的镜，脸是否按 AU1 哭 | 表情连续过渡 |
| 53 | act_youth_clash | sp_relation_state | 同套 | 旧 L1 / 新 L2 | — | 0.097 | 0.135 | 0.062 | 0.000 | 少年冲撞戏用AU1哭相 少年第一次冲撞长辈的镜，脸是否按 AU1 哭 | 限制动作空间的关系写成贯穿可见状态 |
| 54 | act_youth_clash | act_group_stagger | 同套 | — | — | 0.091 | 0.081 | 0.048 | 0.200 | 少年冲撞戏用AU1哭相 少年第一次冲撞长辈的镜，脸是否按 AU1 哭 | 群体反应错峰时序 |
| 55 | act_youth_clash | act_hand_prop | 同套 | — | — | 0.088 | 0.081 | 0.037 | 0.200 | 少年冲撞戏用AU1哭相 少年第一次冲撞长辈的镜，脸是否按 AU1 哭 | 双手与持物状态在镜内转换 |
| 56 | cam_shot_lens | shot_size_adjacent_ban | 同套 | — | — | 0.141 | 0.175 | 0.045 | 0.167 | 景别与焦段对应 每个镜头标注的景别是否配了对应焦段（中景 50mm、 | 相邻镜景别禁区 |
| 57 | cam_shot_lens | sb_shot_spec | 同套 | — | — | 0.129 | 0.125 | 0.094 | 0.200 | 景别与焦段对应 每个镜头标注的景别是否配了对应焦段（中景 50mm、 | 每镜写死景别机位运镜 |
| 58 | cam_shot_lens | cam_angle_consistency | 同套 | — | — | 0.120 | 0.125 | 0.060 | 0.200 | 景别与焦段对应 每个镜头标注的景别是否配了对应焦段（中景 50mm、 | 正文细节与所定角度自洽 |
| 59 | cam_shot_lens | act_action_density_per_shot | 同套 | 旧 L2 / 新 L4 | — | 0.111 | 0.125 | 0.060 | 0.143 | 景别与焦段对应 每个镜头标注的景别是否配了对应焦段（中景 50mm、 | 每镜至少两到三个可观测动作 |
| 60 | cam_shot_lens | sb_camera_five | 同套 | — | — | 0.100 | 0.150 | 0.040 | 0.000 | 景别与焦段对应 每个镜头标注的景别是否配了对应焦段（中景 50mm、 | 机位五数写死 |
| 61 | cam_dof_by_shot | cam_topdown_facts | 同套 | — | — | 0.080 | 0.077 | 0.036 | 0.167 | 浅景深与深焦按景别分配 对话与情绪镜是否标了浅景深（F1.4-F2. | 俯拍写平面感物理事实 |
| 62 | cam_dof_by_shot | shot_opening_frame | 同套 | — | — | 0.077 | 0.077 | 0.024 | 0.167 | 浅景深与深焦按景别分配 对话与情绪镜是否标了浅景深（F1.4-F2. | 开场构图避雷 |
| 63 | cam_dof_by_shot | sp_light_by_use | 同套 | 旧 L1 / 新 L4 | — | 0.076 | 0.077 | 0.034 | 0.143 | 浅景深与深焦按景别分配 对话与情绪镜是否标了浅景深（F1.4-F2. | 光线陈设按使用状态写 |
| 64 | cam_dof_by_shot | sb_cut_brings_new_info | 同套 | — | — | 0.074 | 0.103 | 0.050 | 0.000 | 浅景深与深焦按景别分配 对话与情绪镜是否标了浅景深（F1.4-F2. | 每次切镜必须带来新信息 |
| 65 | cam_dof_by_shot | shot_size_adjacent_ban | 同套 | — | — | 0.072 | 0.077 | 0.019 | 0.143 | 浅景深与深焦按景别分配 对话与情绪镜是否标了浅景深（F1.4-F2. | 相邻镜景别禁区 |
| 66 | cam_optics_physical | cam_angle_content_lock | 同套 | — | — | 0.159 | 0.179 | 0.105 | 0.167 | 光学效果落到物理事实句 用了长焦压缩、广角畸变、移轴、鱼眼等光学效果 | 机位由正向物理事实锁定 |
| 67 | cam_optics_physical | cam_physical_feasible | 同套 | — | — | 0.132 | 0.075 | 0.048 | 0.500 | 光学效果落到物理事实句 用了长焦压缩、广角畸变、移轴、鱼眼等光学效果 | 机位物理可行 |
| 68 | cam_optics_physical | cam_topdown_facts | 同套 | — | — | 0.121 | 0.119 | 0.075 | 0.200 | 光学效果落到物理事实句 用了长焦压缩、广角畸变、移轴、鱼眼等光学效果 | 俯拍写平面感物理事实 |
| 69 | cam_optics_physical | act_emotion_physical | 同套 | 旧 L2 / 新 L4 | — | 0.106 | 0.104 | 0.054 | 0.200 | 光学效果落到物理事实句 用了长焦压缩、广角畸变、移轴、鱼眼等光学效果 | 情绪必须物理分解 |
| 70 | cam_optics_physical | comp_three_layers | 同套 | — | — | 0.085 | 0.119 | 0.055 | 0.000 | 光学效果落到物理事实句 用了长焦压缩、广角畸变、移轴、鱼眼等光学效果 | 三层画面是否真的三层 |
| 71 | cam_anamorphic_no_repeat | sb_no_comedy_in_key_scene | 同套 | — | — | 0.122 | 0.147 | 0.069 | 0.111 | anamorphic全局属性不逐镜重述 正文是否没有逐镜重复声明 a | 名场面不加喜剧调味 |
| 72 | cam_anamorphic_no_repeat | wri_no_costume | 同套 | 旧 L6 / 新 L4 | — | 0.114 | 0.118 | 0.075 | 0.167 | anamorphic全局属性不逐镜重述 正文是否没有逐镜重复声明 a | 反衣物重复描写 |
| 73 | cam_anamorphic_no_repeat | vis_no_absent_character | 同套 | 旧 L5 / 新 L4 | — | 0.110 | 0.118 | 0.071 | 0.143 | anamorphic全局属性不逐镜重述 正文是否没有逐镜重复声明 a | 不提及画面外角色 |
| 74 | cam_anamorphic_no_repeat | wri_no_subtitle | 同套 | 旧 L6 / 新 L4 | — | 0.109 | 0.118 | 0.056 | 0.167 | anamorphic全局属性不逐镜重述 正文是否没有逐镜重复声明 a | 正文直白声明不生成非画内字幕 |
| 75 | cam_anamorphic_no_repeat | comp_no_pronouns | 同套 | 旧 L6 / 新 L4 | — | 0.107 | 0.118 | 0.047 | 0.167 | anamorphic全局属性不逐镜重述 正文是否没有逐镜重复声明 a | 全文禁代词 |
| 76 | cam_move_vocab | cam_follow | 同套 | — | — | 0.157 | 0.161 | 0.091 | 0.250 | 运镜用标准英文词表写法 运镜是否用词表里的标准英文写法（Handhe | 运镜照分镜一行 |
| 77 | cam_move_vocab | cam_movement_natural_phrase | 同套 | — | — | 0.116 | 0.129 | 0.055 | 0.167 | 运镜用标准英文词表写法 运镜是否用词表里的标准英文写法（Handhe | 运镜写成自然英文动作 |
| 78 | cam_move_vocab | cam_motion | 同套 | 旧 L6 / 新 L4 | — | 0.101 | 0.097 | 0.022 | 0.250 | 运镜用标准英文词表写法 运镜是否用词表里的标准英文写法（Handhe | 运镜写没写清 |
| 79 | cam_move_vocab | sb_standard_cut_phrases | 同套 | — | — | 0.097 | 0.129 | 0.078 | 0.000 | 运镜用标准英文词表写法 运镜是否用词表里的标准英文写法（Handhe | 切镜只用标准切法 |
| 80 | cam_move_vocab | wri_ref2va_word_count | 同套 | 旧 L6 / 新 L4 | — | 0.093 | 0.129 | 0.062 | 0.000 | 运镜用标准英文词表写法 运镜是否用词表里的标准英文写法（Handhe | 全参考描述达到规定词数 |
| 81 | cam_bezier_arc | cam_movement_natural_phrase | 同套 | — | — | 0.197 | 0.237 | 0.120 | 0.167 | 长镜头走弧线带呼吸停顿 长镜头运镜是否写成沿柔和弧线匀速过渡、并在中 | 运镜写成自然英文动作 |
| 82 | cam_bezier_arc | act_expression_transition | 同套 | 旧 L2 / 新 L4 | — | 0.109 | 0.158 | 0.058 | 0.000 | 长镜头走弧线带呼吸停顿 长镜头运镜是否写成沿柔和弧线匀速过渡、并在中 | 表情连续过渡 |
| 83 | cam_bezier_arc | cam_motion | 同套 | 旧 L6 / 新 L4 | — | 0.108 | 0.105 | 0.028 | 0.250 | 长镜头走弧线带呼吸停顿 长镜头运镜是否写成沿柔和弧线匀速过渡、并在中 | 运镜写没写清 |
| 84 | cam_bezier_arc | voice_no_music_paren | 同套 | 旧 L3 / 新 L4 | — | 0.102 | 0.132 | 0.093 | 0.000 | 长镜头走弧线带呼吸停顿 长镜头运镜是否写成沿柔和弧线匀速过渡、并在中 | 抑制音乐写在括号外 |
| 85 | cam_bezier_arc | act_no_edge_exit | 同套 | 旧 L2 / 新 L4 | — | 0.098 | 0.132 | 0.078 | 0.000 | 长镜头走弧线带呼吸停顿 长镜头运镜是否写成沿柔和弧线匀速过渡、并在中 | 结尾朝镜头走来黑掉 |
| 86 | cam_peering_occluder | cam_movement_natural_phrase | 同套 | — | — | 0.125 | 0.136 | 0.071 | 0.167 | 窥视镜前景遮挡写实物 窥视镜头的前景遮挡物是否写成具体实物（半开的门 | 运镜写成自然英文动作 |
| 87 | cam_peering_occluder | act_no_edge_exit | 同套 | 旧 L2 / 新 L4 | — | 0.104 | 0.136 | 0.087 | 0.000 | 窥视镜前景遮挡写实物 窥视镜头的前景遮挡物是否写成具体实物（半开的门 | 结尾朝镜头走来黑掉 |
| 88 | cam_peering_occluder | voice_no_music_paren | 同套 | 旧 L3 / 新 L4 | — | 0.089 | 0.114 | 0.083 | 0.000 | 窥视镜前景遮挡写实物 窥视镜头的前景遮挡物是否写成具体实物（半开的门 | 抑制音乐写在括号外 |
| 89 | cam_peering_occluder | act_expression_transition | 同套 | 旧 L2 / 新 L4 | — | 0.079 | 0.114 | 0.045 | 0.000 | 窥视镜前景遮挡写实物 窥视镜头的前景遮挡物是否写成具体实物（半开的门 | 表情连续过渡 |
| 90 | cam_peering_occluder | cam_angle_consistency | 同套 | — | — | 0.079 | 0.068 | 0.033 | 0.200 | 窥视镜前景遮挡写实物 窥视镜头的前景遮挡物是否写成具体实物（半开的门 | 正文细节与所定角度自洽 |
| 91 | cam_fpv_open_only | sb_no_seconds_in_body | 同套 | — | — | 0.102 | 0.132 | 0.091 | 0.000 | FPV俯冲仅限开阔场景 FPV 俯冲镜是否只出现在开阔场景，走廊、室 | 镜头正文不写秒数 |
| 92 | cam_fpv_open_only | cam_follow | 同套 | — | — | 0.089 | 0.079 | 0.047 | 0.200 | FPV俯冲仅限开阔场景 FPV 俯冲镜是否只出现在开阔场景，走廊、室 | 运镜照分镜一行 |
| 93 | cam_fpv_open_only | seg_assets | 同套 | 旧 L8 / 新 L4 | — | 0.086 | 0.132 | 0.029 | 0.000 | FPV俯冲仅限开阔场景 FPV 俯冲镜是否只出现在开阔场景，走廊、室 | 段资产＝本段实际用到的（不多不少、对应正确） |
| 94 | cam_fpv_open_only | vis_ref_positive_only | 同套 | 旧 L5 / 新 L4 | — | 0.078 | 0.079 | 0.038 | 0.143 | FPV俯冲仅限开阔场景 FPV 俯冲镜是否只出现在开阔场景，走廊、室 | 锚定只正向声明提供什么 |
| 95 | cam_fpv_open_only | voice_dialogue_once | 同套 | 旧 L3 / 新 L4 | — | 0.077 | 0.105 | 0.054 | 0.000 | FPV俯冲仅限开阔场景 FPV 俯冲镜是否只出现在开阔场景，走廊、室 | 逐字台词只出现一次 |
| 96 | sb_composition_named | comp_design | 同套 | — | — | 0.152 | 0.220 | 0.080 | 0.000 | 每镜注明一个构图法则 每个镜头是否都注明了一个构图法则（三分法、黄金 | 构图是否服务叙事 |
| 97 | sb_composition_named | sb_shot_spec | 同套 | — | — | 0.126 | 0.120 | 0.097 | 0.200 | 每镜注明一个构图法则 每个镜头是否都注明了一个构图法则（三分法、黄金 | 每镜写死景别机位运镜 |
| 98 | sb_composition_named | act_action_density_per_shot | 同套 | 旧 L2 / 新 L4 | — | 0.088 | 0.120 | 0.065 | 0.000 | 每镜注明一个构图法则 每个镜头是否都注明了一个构图法则（三分法、黄金 | 每镜至少两到三个可观测动作 |
| 99 | sb_composition_named | sb_end_state_line | 同套 | — | — | 0.086 | 0.080 | 0.051 | 0.167 | 每镜注明一个构图法则 每个镜头是否都注明了一个构图法则（三分法、黄金 | 每镜末尾一个末态行 |
| 100 | sb_composition_named | vis_light_source_type | 同套 | 旧 L5 / 新 L4 | — | 0.076 | 0.100 | 0.066 | 0.000 | 每镜注明一个构图法则 每个镜头是否都注明了一个构图法则（三分法、黄金 | 光源类型方向色温写死 |
| 101 | cam_no_pure_profile | cam_no_profile_90 | 同套 | — | — | 0.342 | 0.360 | 0.143 | 0.600 | 禁纯侧面90度构图 人物构图是否避开了纯侧面 90°，全部写成 3/ | 禁纯侧面 90° |
| 102 | cam_no_pure_profile | wri_ref_no_angle | 同套 | 旧 L6 / 新 L4 | — | 0.169 | 0.200 | 0.111 | 0.143 | 禁纯侧面90度构图 人物构图是否避开了纯侧面 90°，全部写成 3/ | 不描述参考图角度构图 |
| 103 | cam_no_pure_profile | vis_crowd_empty_plate | 同套 | 旧 L5 / 新 L4 | — | 0.088 | 0.120 | 0.062 | 0.000 | 禁纯侧面90度构图 人物构图是否避开了纯侧面 90°，全部写成 3/ | 人群场景参考图用无人版 |
| 104 | cam_no_pure_profile | vis_anchor_facts | 同套 | 旧 L5 / 新 L4 | — | 0.084 | 0.120 | 0.047 | 0.000 | 禁纯侧面90度构图 人物构图是否避开了纯侧面 90°，全部写成 3/ | 锚点五项事实不写保持 |
| 105 | cam_no_pure_profile | geo_no_teleport | 同套 | 旧 L1 / 新 L4 | — | 0.082 | 0.080 | 0.038 | 0.167 | 禁纯侧面90度构图 人物构图是否避开了纯侧面 90°，全部写成 3/ | 镜内不瞬移不形变 |
| 106 | cam_dutch_disorder_only | comp_design | 同套 | — | — | 0.115 | 0.171 | 0.047 | 0.000 | 荷兰角只用于失序场景 荷兰角（倾斜构图）是否只出现在失序、失衡的场景 | 构图是否服务叙事 |
| 107 | cam_dutch_disorder_only | sb_no_seconds_in_body | 同套 | — | — | 0.110 | 0.143 | 0.096 | 0.000 | 荷兰角只用于失序场景 荷兰角（倾斜构图）是否只出现在失序、失衡的场景 | 镜头正文不写秒数 |
| 108 | cam_dutch_disorder_only | seg_assets | 同套 | 旧 L8 / 新 L4 | — | 0.093 | 0.143 | 0.030 | 0.000 | 荷兰角只用于失序场景 荷兰角（倾斜构图）是否只出现在失序、失衡的场景 | 段资产＝本段实际用到的（不多不少、对应正确） |
| 109 | cam_dutch_disorder_only | vis_no_absent_character | 同套 | 旧 L5 / 新 L4 | — | 0.086 | 0.114 | 0.070 | 0.000 | 荷兰角只用于失序场景 荷兰角（倾斜构图）是否只出现在失序、失衡的场景 | 不提及画面外角色 |
| 110 | cam_dutch_disorder_only | vis_focus_ref_only | 同套 | 旧 L5 / 新 L4 | — | 0.084 | 0.086 | 0.043 | 0.143 | 荷兰角只用于失序场景 荷兰角（倾斜构图）是否只出现在失序、失衡的场景 | 每镜只引用焦点角色形象图 |
| 111 | sb_shot_function | sb_shot_spec | 同套 | — | — | 0.210 | 0.171 | 0.128 | 0.500 | 每镜有独立镜头功能 多镜 prompt 里每个镜头是否各有独立的镜头 | 每镜写死景别机位运镜 |
| 112 | sb_shot_function | act_action_density_per_shot | 同套 | 旧 L2 / 新 L4 | — | 0.164 | 0.200 | 0.092 | 0.143 | 每镜有独立镜头功能 多镜 prompt 里每个镜头是否各有独立的镜头 | 每镜至少两到三个可观测动作 |
| 113 | sb_shot_function | vis_light_source_type | 同套 | 旧 L5 / 新 L4 | — | 0.128 | 0.171 | 0.100 | 0.000 | 每镜有独立镜头功能 多镜 prompt 里每个镜头是否各有独立的镜头 | 光源类型方向色温写死 |
| 114 | sb_shot_function | sb_axis | 同套 | — | — | 0.111 | 0.114 | 0.020 | 0.250 | 每镜有独立镜头功能 多镜 prompt 里每个镜头是否各有独立的镜头 | 轴线是否一致 |
| 115 | sb_shot_function | sb_end_state_line | 同套 | — | — | 0.109 | 0.114 | 0.062 | 0.167 | 每镜有独立镜头功能 多镜 prompt 里每个镜头是否各有独立的镜头 | 每镜末尾一个末态行 |
| 116 | vis_mirror_write | vis_anchor_facts | 同套 | — | — | 0.150 | 0.163 | 0.090 | 0.200 | 镜面反射内容文字写死 有镜面反射的镜，镜中内容是否用文字逐项写死（谁 | 锚点五项事实不写保持 |
| 117 | vis_mirror_write | sp_orbit_absolute | 同套 | 旧 L1 / 新 L5 | — | 0.101 | 0.140 | 0.069 | 0.000 | 镜面反射内容文字写死 有镜面反射的镜，镜中内容是否用文字逐项写死（谁 | 环绕运镜用绝对几何定位 |
| 118 | vis_mirror_write | cam_angle_content_lock | 同套 | 旧 L4 / 新 L5 | — | 0.099 | 0.140 | 0.062 | 0.000 | 镜面反射内容文字写死 有镜面反射的镜，镜中内容是否用文字逐项写死（谁 | 机位由正向物理事实锁定 |
| 119 | vis_mirror_write | vis_face_lock | 同套 | — | — | 0.095 | 0.093 | 0.036 | 0.200 | 镜面反射内容文字写死 有镜面反射的镜，镜中内容是否用文字逐项写死（谁 | 角色一致性：脸只认参考图 |
| 120 | vis_mirror_write | voice_reference_placeholder | 同套 | 旧 L3 / 新 L5 | — | 0.093 | 0.140 | 0.038 | 0.000 | 镜面反射内容文字写死 有镜面反射的镜，镜中内容是否用文字逐项写死（谁 | 参考音频未到要先留占位，不许把声音段留空 |

## 需求单（t03 · 同判法裁决）

# 需求单 t03 · 同判法裁决（逐对读 ask 全文）

> 用途：入库前的重复裁决。判定单位是**判法**，不是对象名、不是关键词。
> 字段法（bigram／id 相似度）只用来产候选，**不能用来下结论**。

## 任务

对下面每一对候选，读两条判据的 `ask` 全文，按四档判「同判法 / 包含 / 重叠但独立 / 不同判法」，并写理由；判 `包含` 的必须写清方向与分项接手情况。

## 输入

- 新条款清单：`out/requests/camera_language_02_条款.yaml`
- 现有判据：238 条（规则集 `rulesets/v0.2_promptwriting`）
- 候选对（脚本用字段法生成，只保证「读起来像」，不保证同判法）：

| # | 新条 id | 旧条 id | 同套/跨套 | 判定 | 疑似专属 | 理由 |
|---|---|---|---|---|---|---|
| 1 | sp_distance_specify | sp_i2va_spatial_consistency | 同套 |  |  |  |
| 2 | sp_distance_specify | sp_orbit_absolute | 同套 |  |  |  |
| 3 | sp_distance_specify | act_eye_life | 同套 |  |  |  |
| 4 | sp_distance_specify | method_distance | 同套 |  |  |  |
| 5 | sp_distance_specify | sp_position_handoff | 同套 |  |  |  |
| 6 | sp_walking_direction | style_base | 同套 |  |  |  |
| 7 | sp_walking_direction | seg_boundary_carry | 同套 |  |  |  |
| 8 | sp_walking_direction | sp_scheduling | 同套 |  |  |  |
| 9 | sp_walking_direction | vis_hold_continuity | 同套 |  |  |  |
| 10 | sp_walking_direction | vis_no_absent_character | 同套 |  |  |  |
| 11 | sp_geo_block | geo_block | 同套 |  |  |  |
| 12 | sp_geo_block | sp_scheduling | 同套 |  |  |  |
| 13 | sp_geo_block | sp_model_consistent | 同套 |  |  |  |
| 14 | sp_geo_block | seg_cut_offset | 同套 |  |  |  |
| 15 | sp_geo_block | sp_i2va_spatial_consistency | 同套 |  |  |  |
| 16 | sp_looking_room | vis_bokeh_not_statue | 同套 |  |  |  |
| 17 | sp_looking_room | sp_orbit_absolute | 同套 |  |  |  |
| 18 | sp_looking_room | comp_ratio | 同套 |  |  |  |
| 19 | sp_looking_room | sp_scheduling | 同套 |  |  |  |
| 20 | sp_looking_room | act_no_edge_exit | 同套 |  |  |  |
| 21 | act_emotion_chain | act_expression_transition | 同套 |  |  |  |
| 22 | act_emotion_chain | act_beat_link | 同套 |  |  |  |
| 23 | act_emotion_chain | act_emotion_physical | 同套 |  |  |  |
| 24 | act_emotion_chain | act_emotion_arc | 同套 |  |  |  |
| 25 | act_emotion_chain | act_group_stagger | 同套 |  |  |  |
| 26 | act_listener_react | act_listener_reaction | 同套 |  |  |  |
| 27 | act_listener_react | act_reaction_timing | 同套 |  |  |  |
| 28 | act_listener_react | act_group_stagger | 同套 |  |  |  |
| 29 | act_listener_react | act_respond_action | 同套 |  |  |  |
| 30 | act_listener_react | vis_bokeh_not_statue | 同套 |  |  |  |
| 31 | act_no_lip_press | voice_offscreen_lips | 同套 |  |  |  |
| 32 | act_no_lip_press | act_no_standing | 同套 |  |  |  |
| 33 | act_no_lip_press | act_no_edge_exit | 同套 |  |  |  |
| 34 | act_no_lip_press | act_listener_reaction | 同套 |  |  |  |
| 35 | act_no_lip_press | voice_no_theme_line | 同套 |  |  |  |
| 36 | act_no_tears | act_no_static_pose | 同套 |  |  |  |
| 37 | act_no_tears | comp_no_pronouns | 同套 |  |  |  |
| 38 | act_no_tears | voice_no_music_paren | 同套 |  |  |  |
| 39 | act_no_tears | act_no_standing | 同套 |  |  |  |
| 40 | act_no_tears | act_no_pity_signs | 同套 |  |  |  |
| 41 | act_au_split | act_favor_detail_not_stated | 同套 |  |  |  |
| 42 | act_au_split | act_subtext | 同套 |  |  |  |
| 43 | act_au_split | act_hand_prop | 同套 |  |  |  |
| 44 | act_au_split | act_full_arc | 同套 |  |  |  |
| 45 | act_au_split | act_no_frozen_au | 同套 |  |  |  |
| 46 | act_four_layers | act_four_layer_dynamics | 同套 |  |  |  |
| 47 | act_four_layers | act_breath_blink | 同套 |  |  |  |
| 48 | act_four_layers | act_body_weight | 同套 |  |  |  |
| 49 | act_four_layers | act_beat_detail | 同套 |  |  |  |
| 50 | act_four_layers | act_no_lip_press | 同套 |  |  |  |
| 51 | act_youth_clash | act_respond_action | 同套 |  |  |  |
| 52 | act_youth_clash | act_expression_transition | 同套 |  |  |  |
| 53 | act_youth_clash | sp_relation_state | 同套 |  |  |  |
| 54 | act_youth_clash | act_group_stagger | 同套 |  |  |  |
| 55 | act_youth_clash | act_hand_prop | 同套 |  |  |  |
| 56 | cam_shot_lens | shot_size_adjacent_ban | 同套 |  |  |  |
| 57 | cam_shot_lens | sb_shot_spec | 同套 |  |  |  |
| 58 | cam_shot_lens | cam_angle_consistency | 同套 |  |  |  |
| 59 | cam_shot_lens | act_action_density_per_shot | 同套 |  |  |  |
| 60 | cam_shot_lens | sb_camera_five | 同套 |  |  |  |
| 61 | cam_dof_by_shot | cam_topdown_facts | 同套 |  |  |  |
| 62 | cam_dof_by_shot | shot_opening_frame | 同套 |  |  |  |
| 63 | cam_dof_by_shot | sp_light_by_use | 同套 |  |  |  |
| 64 | cam_dof_by_shot | sb_cut_brings_new_info | 同套 |  |  |  |
| 65 | cam_dof_by_shot | shot_size_adjacent_ban | 同套 |  |  |  |
| 66 | cam_optics_physical | cam_angle_content_lock | 同套 |  |  |  |
| 67 | cam_optics_physical | cam_physical_feasible | 同套 |  |  |  |
| 68 | cam_optics_physical | cam_topdown_facts | 同套 |  |  |  |
| 69 | cam_optics_physical | act_emotion_physical | 同套 |  |  |  |
| 70 | cam_optics_physical | comp_three_layers | 同套 |  |  |  |
| 71 | cam_anamorphic_no_repeat | sb_no_comedy_in_key_scene | 同套 |  |  |  |
| 72 | cam_anamorphic_no_repeat | wri_no_costume | 同套 |  |  |  |
| 73 | cam_anamorphic_no_repeat | vis_no_absent_character | 同套 |  |  |  |
| 74 | cam_anamorphic_no_repeat | wri_no_subtitle | 同套 |  |  |  |
| 75 | cam_anamorphic_no_repeat | comp_no_pronouns | 同套 |  |  |  |
| 76 | cam_move_vocab | cam_follow | 同套 |  |  |  |
| 77 | cam_move_vocab | cam_movement_natural_phrase | 同套 |  |  |  |
| 78 | cam_move_vocab | cam_motion | 同套 |  |  |  |
| 79 | cam_move_vocab | sb_standard_cut_phrases | 同套 |  |  |  |
| 80 | cam_move_vocab | wri_ref2va_word_count | 同套 |  |  |  |
| 81 | cam_bezier_arc | cam_movement_natural_phrase | 同套 |  |  |  |
| 82 | cam_bezier_arc | act_expression_transition | 同套 |  |  |  |
| 83 | cam_bezier_arc | cam_motion | 同套 |  |  |  |
| 84 | cam_bezier_arc | voice_no_music_paren | 同套 |  |  |  |
| 85 | cam_bezier_arc | act_no_edge_exit | 同套 |  |  |  |
| 86 | cam_peering_occluder | cam_movement_natural_phrase | 同套 |  |  |  |
| 87 | cam_peering_occluder | act_no_edge_exit | 同套 |  |  |  |
| 88 | cam_peering_occluder | voice_no_music_paren | 同套 |  |  |  |
| 89 | cam_peering_occluder | act_expression_transition | 同套 |  |  |  |
| 90 | cam_peering_occluder | cam_angle_consistency | 同套 |  |  |  |
| 91 | cam_fpv_open_only | sb_no_seconds_in_body | 同套 |  |  |  |
| 92 | cam_fpv_open_only | cam_follow | 同套 |  |  |  |
| 93 | cam_fpv_open_only | seg_assets | 同套 |  |  |  |
| 94 | cam_fpv_open_only | vis_ref_positive_only | 同套 |  |  |  |
| 95 | cam_fpv_open_only | voice_dialogue_once | 同套 |  |  |  |
| 96 | sb_composition_named | comp_design | 同套 |  |  |  |
| 97 | sb_composition_named | sb_shot_spec | 同套 |  |  |  |
| 98 | sb_composition_named | act_action_density_per_shot | 同套 |  |  |  |
| 99 | sb_composition_named | sb_end_state_line | 同套 |  |  |  |
| 100 | sb_composition_named | vis_light_source_type | 同套 |  |  |  |
| 101 | cam_no_pure_profile | cam_no_profile_90 | 同套 |  |  |  |
| 102 | cam_no_pure_profile | wri_ref_no_angle | 同套 |  |  |  |
| 103 | cam_no_pure_profile | vis_crowd_empty_plate | 同套 |  |  |  |
| 104 | cam_no_pure_profile | vis_anchor_facts | 同套 |  |  |  |
| 105 | cam_no_pure_profile | geo_no_teleport | 同套 |  |  |  |
| 106 | cam_dutch_disorder_only | comp_design | 同套 |  |  |  |
| 107 | cam_dutch_disorder_only | sb_no_seconds_in_body | 同套 |  |  |  |
| 108 | cam_dutch_disorder_only | seg_assets | 同套 |  |  |  |
| 109 | cam_dutch_disorder_only | vis_no_absent_character | 同套 |  |  |  |
| 110 | cam_dutch_disorder_only | vis_focus_ref_only | 同套 |  |  |  |
| 111 | sb_shot_function | sb_shot_spec | 同套 |  |  |  |
| 112 | sb_shot_function | act_action_density_per_shot | 同套 |  |  |  |
| 113 | sb_shot_function | vis_light_source_type | 同套 |  |  |  |
| 114 | sb_shot_function | sb_axis | 同套 |  |  |  |
| 115 | sb_shot_function | sb_end_state_line | 同套 |  |  |  |
| 116 | vis_mirror_write | vis_anchor_facts | 同套 |  |  |  |
| 117 | vis_mirror_write | sp_orbit_absolute | 同套 |  |  |  |
| 118 | vis_mirror_write | cam_angle_content_lock | 同套 |  |  |  |
| 119 | vis_mirror_write | vis_face_lock | 同套 |  |  |  |
| 120 | vis_mirror_write | voice_reference_placeholder | 同套 |  |  |  |

**新条款判据正文（id｜判据｜落位）**
- `sp_distance_specify`｜同框角色写具体距离与朝向 画面里出现两人及以上同框、或关键道具摆在特定表面时，正文是否用「A 距 B 几米」「C 在 A 身后几米被部分遮挡」这类带数值和方位的空间关系句写明位置，而不是只写「站在一起」「围在旁边」？（落位：always）
- `sp_walking_direction`｜行进方向全程同向不反向 同一场景里角色穿门、走动、走去的连续镜，行进方向是否全程同向——不出现上一镜向左走、下一镜向右走或中途掉头？（落位：always）
- `sp_geo_block`｜地板GEO块每镜同文粘贴 需要交代空间关系的镜，是否每镜都带着同一份 GEO 块（地标 + 米数 + 机位在哪一侧），且各镜之间的地标名称与米数完全一致？（落位：always）
- `sp_looking_room`｜主体视线方向留白 人物看向画面某一侧时，那一侧是否留出了可容纳视线的空白（约三分之一画幅），而不是鼻尖或额头顶到画框边缘？（落位：always）
- `act_emotion_chain`｜情绪转折写出过渡动作 情绪转折的每一拍，是否写出了从上一拍延续过来的过渡动作（如「抬着的眉没有落，单侧嘴角才提起来」），而不是两个表情直接并列跳变？（落位：always）
- `act_listener_react`｜倾听者脸部有反应 对话镜里一方开口时，倾听者的脸是否有可见反应（眼神移动、眉动、呼吸、头部微动至少一项），而不是全程静止空转？（落位：always）
- `act_no_lip_press`｜亚洲角色禁抿嘴与唇挤压 亚洲角色忍话、克制的镜，是否避开了「抿嘴」「嘴唇挤压」「AU24」「AU23」这类写法，改用喉咙咽一下、喉结滚动、下颌绷紧或视线移开？（落位：always）
- `act_no_tears`｜悲伤默认不落泪 剧本没有明确要求落泪的悲伤镜，是否写成眼里一层湿光带 catchlight 而不溢出，正文没有出现「泪珠滚落」「泪水流下脸颊」？（落位：always）
- `act_au_split`｜台词镜AU只管眉眼颊 带台词的镜里，AU 是否只作用在眉、眼、颊，唇与下颌是否留给 lip-sync 音素（同一镜内没有再用 AU 描述嘴形或下颌位移）？（落位：always）
- `act_four_layers`｜每个动作写全四层面 每个表演动作是否写全四层面——主动件（谁做什么）、稳定件（身体哪部分在支撑）、补偿件（哪个部位被动跟随）、不自主反应（呼吸/眨眼/微颤）？（落位：always）
- `act_youth_clash`｜少年冲撞戏用AU1哭相 少年第一次冲撞长辈的镜，脸是否按 AU1 哭相写（委屈底色），而不是按 AU4 怒相写成暴怒爆发？（落位：always）
- `cam_shot_lens`｜景别与焦段对应 每个镜头标注的景别是否配了对应焦段（中景 50mm、中近景 50-85mm、特写 85-100mm、大全景 24-35mm），没有出现「特写配 24mm」这类错配？（落位：always）
- `cam_dof_by_shot`｜浅景深与深焦按景别分配 对话与情绪镜是否标了浅景深（F1.4-F2.8），大全景与空间交代镜是否标了深焦（F8 以上、前后景全清晰）？（落位：always）
- `cam_optics_physical`｜光学效果落到物理事实句 用了长焦压缩、广角畸变、移轴、鱼眼等光学效果的镜，正文是否写出了对应的物理可见结果（如「背景人群与主体几乎贴在同一平面」），而不是只写效果术语？（落位：always）
- `cam_anamorphic_no_repeat`｜anamorphic全局属性不逐镜重述 正文是否没有逐镜重复声明 anamorphic 的全局属性（oval bokeh、horizontal lens flare），而只在需要的那一镜写光晕事件？（落位：always）
- `cam_move_vocab`｜运镜用标准英文词表写法 运镜是否用词表里的标准英文写法（Handheld Camera with natural breathing motion、Steadicam Tracking、slow push-in、rack focus from A to B 等），没有自造运镜名或中英混写？（落位：always）
- `cam_bezier_arc`｜长镜头走弧线带呼吸停顿 长镜头运镜是否写成沿柔和弧线匀速过渡、并在中途设 0.5-1s 呼吸停顿，而不是机械直线匀速？（落位：always）
- `cam_peering_occluder`｜窥视镜前景遮挡写实物 窥视镜头的前景遮挡物是否写成具体实物（半开的门板边缘、人群肩头的缝隙、柱侧），而不是笼统的「前景有遮挡」？（落位：always）
- `cam_fpv_open_only`｜FPV俯冲仅限开阔场景 FPV 俯冲镜是否只出现在开阔场景，走廊、室内、缝隙这类狭窄空间里没有使用高速掠地俯冲？（落位：always）
- `sb_composition_named`｜每镜注明一个构图法则 每个镜头是否都注明了一个构图法则（三分法、黄金比例、对角线、引导线、中心、荷兰角、对称、单点透视、负空间、框中框等）？（落位：always）
- `cam_no_pure_profile`｜禁纯侧面90度构图 人物构图是否避开了纯侧面 90°，全部写成 3/4 角度或斜侧角度？（落位：always）
- `cam_dutch_disorder_only`｜荷兰角只用于失序场景 荷兰角（倾斜构图）是否只出现在失序、失衡的场景，秩序场景里没有使用倾斜画面？（落位：always）
- `sb_shot_function`｜每镜有独立镜头功能 多镜 prompt 里每个镜头是否各有独立的镜头功能（建立/推进/爆点/收束），没有两镜功能重复？（落位：always）
- `vis_mirror_write`｜镜面反射内容文字写死 有镜面反射的镜，镜中内容是否用文字逐项写死（谁、什么姿态、什么物件在镜里），而不是只写「镜中映出他」？（落位：always）

**旧判据正文（id｜name｜ask）**
- `sp_i2va_spatial_consistency`｜首帧空间关系全段保持一致｜I2VA 后续镜头中，主体的左右站位、前后层次、遮挡关系以及关键道具位置是否与 `<Picture 1>` 首帧保持一致？
- `sp_orbit_absolute`｜环绕运镜用绝对几何定位｜环绕运镜里人物定位是否用绝对几何（两人分立桌子长边两侧）加画面方位写死，而不是箱前侧、箱后侧这类相对参照？
- `act_eye_life`｜眼睛要有任务｜画面里能看清眼睛的角色，眼睛是否有明确去处（看对方／看手里的东西／看向画外某物）？ 只写「看着」「眼神」而不给具体落点，判不通过。 景别是 MLS 及以上（人很小）时判「不适用」。
- `method_distance`｜距离即戏剧（用米写）｜检查人物之间的距离有没有写、写了多少米： 亲密 <0.5m（爱或暴力，不请自入＝侵略） 个人 0.5–1.2m（信任） 社交 1.2–3.5m（事务/戒备） 公共 3.5m+（疏离） 要求： ① 有没有用具体距离写两人的关系（不是「很近」「有点远」）？ ② 距离有没有变化（距离变化＝拍变化，「他从3米外绕到桌前，停在离她半步」）？ ③ 如果本段有距离变化却没写出来，判不通过。 单人镜或本段无人物关系时判「不适用」。
- `sp_position_handoff`｜跨条站位声明承接末态｜每条分段 CLIP 的空间与站位声明是否承接上条末态，且只写本条出镜或影响画面的角色？
- `style_base`｜画风兜底｜检查画风是否写清四项（任何画风都要有）： ① 画风定位：点名一类——写实 / 半写实 CG / 三渲二（cel-shaded 或 toon）/ 2D 动画 / 实拍。只说「cinematic」「CG」不算点名。 ② 主光方向与色温：光从哪来（方位＋高低）、大约多少 K，或写明光源被压成什么状态。 ③ 主要材质或表面质感：皮肤、布料、金属、冰、水、石、木等至少点到本镜出现的主要几种。 ④ 统一光向：同一场里的主体与背景共享同一个主光方向，不是各打各的灯。 缺哪项指出哪项；四项齐就通过。
- `seg_boundary_carry`｜段首承接写清（四件套＋动作顺接）｜除第一段外，每段 [Shot 1] 开头是否写全四样（少一样接不上）： ① 承接句（承接上一段末尾 / 从继承的末帧原样开始 / Continuing from the previous segment） ② 机位数值重写一遍（水平角、俯仰角、高度，原样再写，不许写「同上」） ③ 主体当前状态（「已经…」的进行中状态，不是重新起手） ④ 与上一段末帧的连续性（持物、破损、光位、未完成的动作要接住） 再查：跨段出入画方向是否「右出左入、左出右入」（同侧出入＝人物撞墙折返）。 第一段无上一段，判不适用。
- `sp_scheduling`｜俯视空间演算与调度图｜把这一镜当成俯视图来看，判断六要素齐不齐： ① 场景框：这个空间有没有边界（桌子多长、房间多大）？ ② 人物走位：从镜开到哪里、做了什么位移？ ③ 机位位置：机位在这个俯视图的哪个位置、朝哪？ ④ 灯位：主光从哪个方向来？ ⑤ 轴线：两人的关系线在哪、机位在线的哪一侧？ ⑥ 标尺：有没有可供参照的尺寸（人、桌椅、杯盘）？ 缺哪项指出。若正文完全没建立空间，判不通过。
- `vis_hold_continuity`｜持物连续性｜正文里出现的实物（叉子／筷子／杯子／碗／盘子／刀／书／灯／手机等），逐个追踪： ① 它从哪来（原本在桌上／被人拿着／从画外带入）？ ② 谁拿着它？左手还是右手？ ③ 到这一段结束时它在哪（还在手上／放到桌上／被带走）？ ④ 与上一段相比有没有凭空出现或凭空消失？ ⑤ 与同一场里其他描述有没有矛盾（比如写了「桌上空无一物」却又有叉子）？ 有任何一件东西交代不清或前后矛盾，判不通过，指出是哪一件、矛盾在哪。
- `vis_no_absent_character`｜不提及画面外角色｜正文与锚定段是否没有提及画面中不出现的角色名字？
- `geo_block`｜GEO块只写场所不写人｜GEO 块是否只写场所不写人，包含地标物清单、镜头视角左右关系、机位站哪侧、180°轴线、背光方向，并每镜原样粘贴？
- `sp_model_consistent`｜空间摆位是否自洽｜从 subject_definitions 与正文提取空间信息，判断： ① 场上到底有几个人/物？各自在哪（桌子哪一边、谁在谁的左手边）？ ② 各自朝哪（面朝对方／面朝桌子／侧身）？ ③ 姿态与身高（坐着／站着；坐下时头顶约 1.25 米、站着约 1.7 米）？ ④ 道具在谁手边、在桌面哪一侧？ ⑤ 前后段之间人的位置有没有莫名移动？ 有矛盾或缺失就指出具体冲突。
- `seg_cut_offset`｜段边界与镜切点错开（动作顺接）｜把整条稿拼起来看（段间用【段 N】标记）。 先按前提判：输入若已按段切好，这里不判「切分方案是否合理」，只判切点处的动作是否接得上。 ① 段与段之间的边界，是不是正好压在一个 [Shot] 切换点（镜切点）上？ ② 段内 [Shot] 的切换点，与段边界（段首、段尾）是否重合？ ③ 跨切点的两镜，是不是同一个动作相位——手在哪、脸朝哪、物在哪，三者对得上？    （对不上＝动作断裂，不是动作顺接） ④ 同主体相邻镜，机位差≥30° 或 景别跨一级，二者是否至少占一个？ 任何一处重合或动作相位对不上，判不通过，写清是哪个边界、撞了什么或哪一项对不上。 只有一段且无段内切点时，判不适用。
- `vis_bokeh_not_statue`｜焦外人物不是雕像｜焦外人物是否也写有头部或视线方向、肩微动与错峰反应，而不是静立如雕像？
- `comp_ratio`｜主体占比与负空间｜判断三件事： ① 主体占画面比例是否在 40-60%（凭描述估算，给出百分比）？ ② 负空间是否留出 30-50%？在画面的哪一侧？ ③ 前景有没有层次（虚焦物件在前）？ 只写「居中」「特写」而不给比例与层次的，判不通过。
- `act_no_edge_exit`｜结尾朝镜头走来黑掉｜角色结尾是否朝镜头走来后黑掉，而不是走向画面边缘的门口或巷口？
- `act_expression_transition`｜表情连续过渡｜表情是否写成连续过渡（从 A 变到 B，中间有过程），而不是直接给结果（她笑了／她皱眉）？ 是否只钉了 1-2 个关键动作单元（AU）而非冻结成一句静态描述？ 「她露出微笑」这类从零直接到满的，判不通过。
- `act_beat_link`｜相邻拍要接得上（因果/回应）｜相邻两拍，后一拍是否由前一拍引起或回应（他这么做了，所以对方那样反应）？ 还是两件事各自成立、硬接在一起、中间没有由上一拍长出来的过渡？ 例：A 抢了肉，B 的下一拍若是「眼睛跟着肉走／手护住盘」＝有连接； 若 B 只是「继续吃／没反应」＝两拍断了。 判不通过时，指出断在哪两拍之间、缺哪种回应。
- `act_emotion_physical`｜情绪必须物理分解｜检查正文有没有直接写情绪词（nervous / awkward / embarrassed / happy / sad / angry / tense / 紧张 / 尴尬 / 高兴 / 生气）。 情绪必须落到可拍的物理事实：呼吸、重心、手指、下颌、视线。 有情绪词而无对应物理动作的，判不通过，并指出该换成什么物理事实。
- `act_emotion_arc`｜情绪节奏与四味｜这一段有没有情绪起落（不是一条平线）？判断： ① 情绪四味（喜/怒/哀/惧 或对应变体）里这一段主要给的是哪一味？给得出吗？ ② 情绪有没有递进或反转（不能从头到尾同一个调）？ ③ 该克制的地方有没有过度煽情（防悲情化：人在硬撑时不会哭天抢地）？ 一条平线、或情绪与情境不符，判不通过。
- `act_group_stagger`｜群体反应错峰时序｜群体反应是否写出错峰时序（甲先转头、0.4s 后乙、再 0.4s 丙），而不是全体同步？
- `act_listener_reaction`｜倾听者要有反应｜一段台词进行中，画内的听者是否有可见反应（点头／视线移动／身体微调／呼吸变化）？ 听者全程只有「坐着／站着」而无任何反应，判不通过。 只说「听着」「沉默」不算反应。
- `act_reaction_timing`｜反应不早于对方台词后半｜一个角色说完，另一个才反应。检查：听者的反应（抬眼／停手／转头）是否落在 说话人的台词后半或说完之后？反应写在对方开口之前，判不通过。 镜头只拍听者、说话人在画外时，按画外声音的先后判断。
- `act_respond_action`｜旁人搭话主角必给回应动作｜当有旁人向主角搭话时，提示词是否给主角写了可见的回应动作（抬眼、笑、举杯、点头等），而不是只写成「没抬头、应了一声」这类孤傲反应？
- `voice_offscreen_lips`｜画外音时画内那张嘴必须保持闭合｜本段有没有画外音——说话人在画外或不在这一镜，用 <d> 标了台词？ ① 有：该 <d> 之后，有没有对**画内那个露面的人**写一句看得见的闭嘴事实    （the lips of <Subject N> stay closed through the whole line / 嘴唇闭合 / 下颌不动）？ ② 只写了 does not speak / 不说话 / silent 这类**否定句** → 判不通过（模型不照做否定句）。 ③ 画内有两张及以上脸，却没写清谁在说、谁的嘴闭着 → 判不通过。 ④ 全段没有画外音 → 判「不适用」。  推荐写法只用状态，不用挤压动词：the lips stay closed / the mouth closed / the jaw still。禁止写成 presses the lips / seals the lips（撞禁抿嘴）。
- `act_no_standing`｜角色无站桩A-pose｜每个角色每个时段是否都有动作动词，没有站桩或 A-pose？
- `voice_no_theme_line`｜不许台词直说主题｜提示词里是否有角色直接把主题说出来的台词（如「我想出去看看」这类），而不是由动作承担？
- `act_no_static_pose`｜持续姿势不超两秒｜持续姿势是否没有超过 2 秒，超过时是否写成动作循环？
- `comp_no_pronouns`｜全文禁代词｜提示词全文是否没有出现 he / she / it / they / them / his / her / their / 他 / 她 / 它 / 他们 / 她们 / 两人 / 双方 / 对方 / 彼此 / 主角 / 角色 等代词，动作的发出者与承受者都写成 `<Subject N>` 或明确视觉特征？
- `voice_no_music_paren`｜抑制音乐写在括号外｜抑制音乐是否写在括号外的正文里，而不是写成 (no music)？
- `act_no_pity_signs`｜删除心凉类同情符号｜提示词里是否出现了「心凉」类默认符号（叹气、凉掉的茶、勉强扯出的笑等）用来博取观众同情？
- `act_favor_detail_not_stated`｜偏爱用微动作不点破｜表现「他对她不一样」是否只用同一动作的两处细节不同（杯把朝向、多放一块点心）来体现，而没有用台词或音乐点破（这个差别不能被另一个角色说破）？
- `act_subtext`｜台词与身体要偏离（潜台词）｜这一段里，台词的表面意思，和角色此刻的注意力/身体落点，是否一致到"说啥做啥"？ 说「赶紧吃」身体就真的殷勤夹菜、脸上也全是热情——表里焊死、没有潜台词，判不通过。 合格：台词说A，眼睛/身体在B（嘴说客套、手在护盘；嘴上催、眼神在掂量）。 纯动作戏（本段无台词）判「不适用」。
- `act_hand_prop`｜双手与持物状态在镜内转换｜人物、双手和持物的状态转换是否都在本镜内写出（持物在谁手里、双手空满如何变化），而不是留给下一镜？
- `act_full_arc`｜完整实现起点动作终点｜可复制正文是否完整实现分镜的“起点→唯一动作→终点”，且交接、换手、道具落位都在本镜内完成、没有省略到下一镜？
- `act_no_frozen_au`｜AU码后接事件去向｜AU 码后是否接事件去向（头微仰、手收回膝上），没有眉毛钉在这个高度、眉间一直锁着等冻结句？
- `act_four_layer_dynamics`｜全身动力学四层面｜每个动作是否写全主动件、稳定件、补偿件、不自主反应四层面？
- `act_breath_blink`｜角色有不自主呼吸眨眼｜每个出镜角色是否写有呼吸、眨眼或微晃等不自主反应？
- `act_body_weight`｜身体重心与呼吸｜姿态是否写清重心（压在哪个脚／靠在椅背／身体前倾多少）与呼吸（深吸／屏住／松一口气）？ 只有「坐着」「站着」这类无重心描述的姿态，判不通过。 景别 MCU 及以上才要求；远景观不到重心时判「不适用」。
- `act_beat_detail`｜动作含触发接触落点｜唯一动作是否写明触发、接触、落点三个节点？
- `act_no_lip_press`｜禁抿嘴｜技能原文（acting_craft.md:63 / ksrsdv7:258）：「抿嘴——任何角色、任何镜、任何层面都不用这个动作」；「亚洲角色禁 AU24/23 及抿嘴/双唇压成一线/嘴唇抿了一下类唇挤压描写」。 判：正文有没有写**主动挤压嘴唇**的表情动作（无论用哪种语言表述，按语义判，不要只对字面）。 **不算**：描述「没说话」的状态句（the lips stay closed / the mouth closed / the jaw still / 嘴唇静止 / 颌闭合在听）——这些是闭嘴上事实，必须写。 判定依据只看一件事：这个动作是在挤嘴唇（表情），还是在说明不说话（状态）。挤压即不通过，并引原句。 **中文原文命中＝直接看重**：正文里若出现「抿嘴／双唇压成一线／嘴唇抿了一下」，一律视为命中，必须引原句并说明它是挤压还是状态，不许因为它是中文就跳过。英文按语义判：presses / purses / tightens / bites 嘴唇这类写法同样算挤压。
- `sp_relation_state`｜限制动作空间的关系写成贯穿可见状态｜限制动作空间的已确认关系，是否被写成贯穿全镜的正向可见状态，而不是只在开头提一次、或只用否定句禁止？
- `shot_size_adjacent_ban`｜相邻镜景别禁区｜先看这一对相邻镜是不是同一机位续接（正文或镜头表写明 same camera position / 续接 / 不换机位）：是 → 这一对跳过，同景别续接是设计，不算违规。 其余相邻两镜：中景后接中景 或 中景后接中近景 → 判不通过（相似景别相邻切换＝生硬，绝对禁区）。 合格：相邻两镜的景别必须落在可区分的档位（跨档）。 情绪递进段可以是连续跨档收紧（中近→近→特写），但每一档要能看出来不同。
- `sb_shot_spec`｜每镜写死景别机位运镜｜每个镜头是否写死景别、机位、运镜三项？
- `cam_angle_consistency`｜正文细节与所定角度自洽｜每个镜头正文里的细节是否与该镜所定角度自洽，俯拍镜不出现门板开一半、管道横贯头顶等仰视细节，仰拍镜不出现俯视细节？
- `act_action_density_per_shot`｜每镜至少两到三个可观测动作｜打斗与高燃段落的每个镜头，是否至少包含 2–3 个可观测动作或状态变化，而没有留白让模型降速成慢动作？
- `sb_camera_five`｜机位五数写死｜每个 [Shot] 是否写清五项？ ① 水平方位角：与场景某条线成多少度，或 dead centre on <Subject N> ② 俯仰角：tilted N degrees up/down，或 eye level ③ 高度：镜头在什么高度（眼平／胸高／腰高／具体米数／低于头部） ④ 距离：距主体或距桌边多少米 ⑤ 焦段：多少 mm 逐镜列出五项，缺哪项写「缺」。  同时查自相矛盾： · eye level 与 tilted N degrees down 同时出现（eye level 就是 0 度，不能再俯） · 水平方位角与"正对/侧身"的描述冲突 · 距离与景别不匹配（3.2 米写 MCU）
- `cam_topdown_facts`｜俯拍写平面感物理事实｜俯拍镜是否写出平面感事实（之字形层层下落、踏步面清晰可见、人物只见头顶肩背、高处结构只露顶面）？
- `shot_opening_frame`｜开场构图避雷｜如果这一段是 [Shot 1]（开场镜），检查构图是不是踩了雷： 写「两人面对面站立」「正对镜头并排而立」这类死板对称 → 判不通过。 合格的开场要有：低/高角度、前景遮挡、浅景深焦点偏移、斜向纵深、局部特写切全貌、运动中的抓拍——至少一项。
- `sp_light_by_use`｜光线陈设按使用状态写｜有人天天在用的空间，提示词是否照实写亮、写满（仪器亮着、桌上堆零件与空杯），而不是默认写成暗、空、静？
- `sb_cut_brings_new_info`｜每次切镜必须带来新信息｜每一次切镜是否都带来新信息（主体、空间、状态、视点或时间发生变化），而不是只改变景别或轻微角度？
- `cam_angle_content_lock`｜机位由正向物理事实锁定｜正文是否用只有该机位角度才看得到的物理细节来锁定机位（如俯拍见踏步面、仰拍见结构下沿），而不是只写“俯拍/仰拍/高角度”等角度形容词？
- `cam_physical_feasible`｜机位物理可行｜每个机位从俯视图反推是否物理可拍（仰拍拍不到地面上的猫），镜头与主体的距离、高度、角度是否成立？
- `comp_three_layers`｜三层画面是否真的三层｜正文是否真的写出三层：前景（虚焦的物件：杯沿／肩／栏杆／草穗）、 焦点层（主体）、背景（虚焦的环境）？分别引前景句、焦点句、背景句。 如果 foreground 与 background 形容的是同一个东西，或者只有两层，判不通过。 景别 MCU 及以下时前景可以只是虚焦的肩或餐具，仍要存在。
- `sb_no_comedy_in_key_scene`｜名场面不加喜剧调味｜已经写对的重场／名场面，是否没有掺入搞笑动作，且喜剧元素在它开始的那一帧已全部收掉？
- `wri_no_costume`｜反衣物重复描写｜除特写外，正文是否不重复描写已由 @Image 锚定的服装？
- `wri_no_subtitle`｜正文直白声明不生成非画内字幕｜正文是否用本镜提示词语言直接声明“全镜任何时刻都不生成非画内字幕、caption 和对白文字叠加”？
- `cam_follow`｜运镜照分镜一行｜运镜是否按分镜“运镜”一行写，没有自行添加或替换成与分镜不同的运镜？
- `cam_movement_natural_phrase`｜运镜写成自然英文动作｜运镜是否写成镜头内的自然英文动作，包含运动类型并在需要时带幅度与速度（如 `The camera pushes in with small amplitude at fast speed toward ...`），而不是在句尾堆叠标签？
- `cam_motion`｜运镜写没写清｜本镜的运镜是怎么写的？判断： ① 有没有写清运镜方式（推／拉／摇／移／跟／升降／环绕）与方向？ ② 有没有写清起点与终点（从哪开始、到哪停）？ ③ 幅度与速度有没有交代（多少度、多快）？ ④ 是不是只写了一串否定（no pan / no dolly / static）却没写正面运镜？ 只写否定清单、或只写「镜头移动」不写方式的，判不通过。 固定机位也是有效选择——但必须明写 static / locked off。
- `sb_standard_cut_phrases`｜切镜只用标准切法｜切镜是否使用 `the camera cuts to`、`the shot cuts to`、`the shot transitions to`、`the shot changes to`、`the shot switches to` 之一，且未在无明确要求时使用 cross-dissolve / fade / wipe？
- `wri_ref2va_word_count`｜全参考描述达到规定词数｜全参考模式的 `detailed_description` 在生成任务下是否达到 350–500 英文词，且没有因为单镜头而缩短？
- `sb_no_seconds_in_body`｜镜头正文不写秒数｜镜头正文里是否只出现 `[Shot N]` 标记，没有任何秒数（如 `At 00:03.500`、`0.0-1.0s`）？
- `seg_assets`｜段资产＝本段实际用到的（不多不少、对应正确）｜逐个 <Subject N> 两向核对： ① 声明里有、正文没用到 → 多声明（模型会硬塞这个人/物进画面）。 ② 正文用了、声明里没有 → 漏声明（模型不知道长什么样，会换脸/换场景）。 再查三样： ③ 每张 <Picture N> 是否绑到某个 <Subject N>（没绑＝拿错图）。 ④ 编号是否从 1 起连续、没有全局编号（<Picture 5>、<Subject 9> 这类）。 ⑤ 同一主体在不同段的描述是否一字不差（各写各的会漂）。 逐个列出：声明/正文各用到哪些 <Subject N>、多声明哪些、漏声明哪些。 场景、道具也算 Subject，一并核对。
- `vis_ref_positive_only`｜锚定只正向声明提供什么｜参考图锚定是否只正向声明该图提供空间结构、材质或光照等参考内容，并写明机位由正文定义？
- `voice_dialogue_once`｜逐字台词只出现一次｜同一句逐字对白是否在单镜可复制正文中只出现一次，没有在动作段和声音段各抄一遍？
- `comp_design`｜构图是否服务叙事｜这个构图是为了什么？判断： ① 构图形式（居中/偏左/偏右/对角/对称）与要传达的东西是否匹配？    （权力＝仰角＋对称＋顶光；孤独＝负空间＋背对或剪影；不安＝荷兰角＋强对比） ② 有没有该用某种构图而没用（比如一个孤立的人却给了居中满幅）？ 构图与叙事意图相悖，判不通过。
- `sb_end_state_line`｜每镜末尾一个末态行｜时间码版每个 Shot 末尾是否只有一行末态，且正文内没有逐拍起始标签？
- `vis_light_source_type`｜光源类型方向色温写死｜每个镜头是否写死光源类型、方向、色温，且闪回或特殊场没有默认环境色？
- `cam_no_profile_90`｜禁纯侧面 90°｜逐镜检查机位与主体的夹角： 写「纯侧面」「profile shot」「90 degrees to the subject」→ 判不通过。 合格：3/4 角度或斜侧角度（约 20-70 度之间）。 写成 dead centre / front-on 是可以的，唯独纯 90 度侧面是禁区。
- `wri_ref_no_angle`｜不描述参考图角度构图｜锚定段是否完全没有描述参考图本身的角度或构图？
- `vis_crowd_empty_plate`｜人群场景参考图用无人版｜人群场景的参考图是否声明为无人版，人群全部由正文生成？
- `vis_anchor_facts`｜锚点五项事实不写保持｜静态视觉锚点是否逐项写明人物、造型、地点、构图和光线，而不是只写 preserve、keep 或“保持已有外观”？
- `geo_no_teleport`｜镜内不瞬移不形变｜镜内人物或道具是否没有发生无过程的瞬移、位置跳变或形变？
- `vis_focus_ref_only`｜每镜只引用焦点角色形象图｜每个 Shot 是否只引用画面焦点角色的 @Image，背景虚焦角色只写虚焦人影而不引用、不提名字？
- `sb_axis`｜轴线是否一致｜判断相邻两镜有没有跳轴。步骤： ① 先看前镜有没有在画面里确立两人的左右关系。若前镜是单人正打、另一人只在画外，    则前镜并没有确立左右关系，后镜不存在「翻转」的问题。 ② 若前镜确立了左右，检查后镜的主体左右顺序是否与前镜一致。 ③ 检查机位变化是否跨过两人之间的连线（180° 线）。 注意：正文里写 different axis 不等于越轴——要判的是实际机位关系。 但若正文写了 different axis 这类字样，即使实际没越轴，也可能被生成模型理解成越轴， 这种情况要单独指出「措辞有歧义」。 单镜或无人物关系时判「不适用」。
- `vis_face_lock`｜角色一致性：脸只认参考图｜`subject_definitions` 里每个主体是否明确「只认 <Picture N>，外观不得漂移」，并逐项锁死外观（发型/发色/服装/配饰/体型）？ 只写性格或气质、没锁外观 → 判不通过：模型会按文字自由重设计，成片变脸。
- `voice_reference_placeholder`｜参考音频未到要先留占位，不许把声音段留空｜本段需要参考音频而音频还没到位时，稿里有没有留下**明确的占位与绑定位置**（`<Audio N>` 的位置＋它绑哪个 `<Subject N>`），而不是把声音相关的内容整段留空、或干脆不写音色？ 要求：音色先用文字写全七项，同时在交付说明里预留 `<Audio N>` 位置与替换点；替换时只动 `subject_definitions` 与说话人那一处，不动台词与动作。 把声音段留空 → 判不通过。

候选表里已内联**新条款判据全文**与**旧判据 name＋ask 全文**，本单自足：判据正文就在下面，不需要再去读任何文件。

## 逐项要求

**判前次序（硬约束，先做这一步）**

判「同判法」前必须先查是否一方包含另一方：
- 先比两条各自的判准项集合；
- 若 A 的判准项 ⊆ B 的判准项 且 A 少 → 判「包含」（写明方向 旧⊃新 / 新⊃旧），**禁止判同判法**；
- 只有两边判准项集合相等、且对任意一份稿子都给同样结论时，才判「同判法」。
判错的后果不同：同判法→剔除新条；包含→覆盖替换旧条。方向不能混。

1. **同判法**：对同一份稿子，两条会给出同样的通过／不通过。
2. **包含**：一条的判面把另一条**整条**包住——合判条（N 项一起判）含逐项分判条，或总条含子条。必须写清三件事：
   - **谁含谁**，用箭头写明方向：`旧⊃新`（旧条含新条）或 `新⊃旧`（新条含旧条）；
   - **含哪几项**：逐个列出被含方的分项（`①…②…`／bullet／分号句）分别由哪条新条接手；
   - **被含方有无未被接手的项**：有就点名缺哪项；一项都不缺才允许写「可退役」。
3. **重叠但独立**：判的是同一件事的相邻侧面，但两条各自能独立给出结论，谁也不能整条包住谁（例如一条判「有没有写」，另一条判「写了但自相矛盾」）。
4. **不同判法**：判的是不同侧面、不同标准，或触发条件不同（例如一条判「有没有写」，另一条判「写了但自相矛盾」）。
5. 必须读两条 `ask` 全文再判（正文已内联在本单「候选表」里，不要开文件）。只读 `name`、只读 id、只看关键词重合，都不算做过。
6. 每对必写一句理由，说清「两者判的是不是同一件事」；`包含` 还必须写方向、接手项与未接手项。无理由的裁决视为没做过，不得进表。
7. **层不作为去重单元**：同层优先，但不排除跨层；跨层命中一律当异常处理，并同时提示「归层可能不一致」（同一内容被分到两层）。理由里写明是哪两层（旧 Lx / 新 Ly）——不要因为层号不同就判「不同判法」。

## 分组约束（硬）

本单已按 t05 落位**先分套再查重**，每个候选对的「同套/跨套」列已标 `同套` 或 `跨套`。

- **只判本单内的对**：不自行扩对、不跨单比对。
- **跨套一律判「跨套·各自保留」**：跨套对是两套各自的要求，即使表述相同也各自保留；**不得判「同判法」或「包含」**。`判定` 列填 `跨套·各自保留`，理由首句写 `跨套·各自保留：<A 是 X 套的要求，B 是 Y 套的要求>`。
- **同套（同技能＋同分支）内才允许判「同判法」或「包含」**；同套内仍按下面的四档判。
- `同套/跨套` 列照抄候选表的值（`同套` / `跨套` / `—`），不许改写、不许留空。`—` 表示全库模式未分组，按普通四档判。
- 裁决四档不变：`同判法` / `包含` / `重叠但独立` / `不同判法`；`跨套·各自保留` 是仅用于跨套对的专用值，不得套到同套对上。

## 处置口径（按判定推导，不写进表）

| 判定 | 推导出的处置 |
|---|---|
| 同判法 | `剔除新条＋追加来源`：剔除新条，把它在技能里的来源追加到保留那条的 `source`（格式 `skills/<A>:<行> ＋ skills/<B>:<行>`），旧条条文措辞不改写 |
| 包含（旧⊃新） | `退役旧条（全部接手）`：被含旧条的每一项都找到接手新条才可退役；缺一项写 `阻塞（缺项：<项>）`，**不许退役** |
| 包含（新⊃旧） | `保留（新条含旧条）`：旧条不动，新条按含的方向单独过闸 |
| 重叠但独立 | `保留`：两条并存，原样保留，不得为了「看起来不重复」改写任何一条 |
| 不同判法 | `保留`：两条并存，原样保留，不得为了「看起来不重复」改写任何一条 |
| 跨套·各自保留 | `保留`：两套各自保留，不得合并、不得改写（跨套对专用） |

## 输出格式（严格按表）

表头逐字复制下面这行（7 列，不增删、不改序）：

| # | 新条 id | 旧条 id | 同套/跨套 | 判定 | 疑似专属 | 理由 |
|---|---|---|---|---|---|---|

- `同套/跨套` 只允许照抄候选表的 `同套` / `跨套` / `—`。
- `判定` 同套对只允许四个取值：`同判法`、`包含`、`重叠但独立`、`不同判法`；跨套对只允许 `跨套·各自保留`。不确定就留空（脚本会记为「未判」）。
- `疑似专属`：**只对 `落位：always` 的新条填**。留空＝确实泛用；填 `轴/值`＝判断它其实专属该套（如 `画风域/toon_shaded`）。填了值必须在 `理由` 写一句依据（哪句话说明它专属该套）。套内组（`落位：轴/值`）这一列一律留空。
- **「疑似专属仅供参考，本环节不得改落位」**：它只报告线索，落位仍按 t05 产物执行；不得据此把该条改归到别的套。
- `理由` 一句话以上，必须同时提到两条各自判什么；`包含` 行必须写出 `旧⊃新`／`新⊃旧` 与分项接手清单，并点名未接手项；填了 `疑似专属` 的行必须写依据。
- 表后补一节 `## 汇总`，写：同判法 N 对／包含 N 对（其中可退役 N、阻塞 N）／重叠但独立 N 对／不同判法 N 对／跨套·各自保留 N 对（不计入率）／疑似专属 N 条／未判 N 对、同判法率（同判法涉及的同组新条款去重数 ÷ 同组新增总数）。
- 若同一旧判据被 ≥3 条新条款判为同判法，**或**被 ≥3 条新条款判为 `包含` 而旧条尚未完成接手（未退役），必须在 `## 异常` 下面单列，并给出处理决定（拆旧条／并新条／补齐接手项），不得并排放着。

## 禁止事项

- 禁止调用任何工具（terminal/read_file/ls 等）；新旧双方条款正文已直接给足，不要去读文件。
- 禁止用字符串相似度、关键词重叠、id 命名相似度下结论。字段分只能用来决定「先读哪一对」。
- 禁止无理由的判定；禁止只写「重复」「不重复」而不说判的是不是同一件事。
- 禁止跳过候选对（每一对都要有判定，或明确留空为未判）。
- 禁止改写旧判据的 `ask`／`name`，禁止给旧条新增判据内容。
- 禁止把「同判法」当作「相似」的同义词：措辞不同但判法相同才算同判法；措辞相同但触发条件不同算不同判法。
- 禁止把「包含」当「不同判法」放着：旧条 N 项合判、新条逐项分判时，按 `包含` 记账并在处置里走「覆盖即替换」，否则同一件事会在报告里判两遍。
- 禁止把跨套对判成「同判法」或「包含」：跨套一律 `跨套·各自保留`，两套要求各自成立。
- 禁止在 `包含` 未写清方向、接手项与未接手项时就写「可退役」。

