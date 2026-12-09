# 同判法裁决表 · camera_language（第 2/2 批）

**覆盖 38/38 条新条款（190/9044 对候选）**
**先分套再查重**：always 38 条 → 主库 238 条；0 个标签组 0 条 → 组内 0 条；新标签 0 个跳过（0 候选）。跨套不比，同套才判同判法/包含。
（本份第 2/2 批，70 对；每份上限 120 对）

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
| 1 | vis_light_physical | vis_light_surface | 同套 |  |  |  |
| 2 | vis_light_physical | voice_no_music_paren | 同套 |  |  |  |
| 3 | vis_light_physical | vis_anchor_facts | 同套 |  |  |  |
| 4 | vis_light_physical | sp_light_by_use | 同套 |  |  |  |
| 5 | vis_light_physical | vis_light_source_type | 同套 |  |  |  |
| 6 | vis_practical_light | vis_light_surface | 同套 |  |  |  |
| 7 | vis_practical_light | vis_light_source_type | 同套 |  |  |  |
| 8 | vis_practical_light | vis_anchor_checklist | 同套 |  |  |  |
| 9 | vis_practical_light | vis_no_empty_scene | 同套 |  |  |  |
| 10 | vis_practical_light | vis_exact_readable | 同套 |  |  |  |
| 11 | wri_no_emotion_words | comp_no_pronouns | 同套 |  |  |  |
| 12 | wri_no_emotion_words | act_emotion_physical | 同套 |  |  |  |
| 13 | wri_no_emotion_words | wri_no_metaphor | 同套 |  |  |  |
| 14 | wri_no_emotion_words | wri_no_costume | 同套 |  |  |  |
| 15 | wri_no_emotion_words | vis_no_absent_character | 同套 |  |  |  |
| 16 | wri_no_table_copy | wri_no_metaphor | 同套 |  |  |  |
| 17 | wri_no_table_copy | wri_no_costume | 同套 |  |  |  |
| 18 | wri_no_table_copy | wri_clean_copy | 同套 |  |  |  |
| 19 | wri_no_table_copy | wri_no_subtitle | 同套 |  |  |  |
| 20 | wri_no_table_copy | wri_no_eye_color | 同套 |  |  |  |
| 21 | wri_no_temperament_words | comp_no_pronouns | 同套 |  |  |  |
| 22 | wri_no_temperament_words | wri_no_eye_color | 同套 |  |  |  |
| 23 | wri_no_temperament_words | wri_no_metaphor | 同套 |  |  |  |
| 24 | wri_no_temperament_words | wri_no_costume | 同套 |  |  |  |
| 25 | wri_no_temperament_words | vis_no_absent_character | 同套 |  |  |  |
| 26 | voice_bgm_sources | voice_extra_sources | 同套 |  |  |  |
| 27 | voice_bgm_sources | voice_no_music_paren | 同套 |  |  |  |
| 28 | voice_bgm_sources | voice_no_theme_line | 同套 |  |  |  |
| 29 | voice_bgm_sources | voice_bystander_flat | 同套 |  |  |  |
| 30 | voice_bgm_sources | voice_reference_placeholder | 同套 |  |  |  |
| 31 | voice_footstep_gait | wri_subject_defined_at_first_appearance | 同套 |  |  |  |
| 32 | voice_footstep_gait | voice_bystander_flat | 同套 |  |  |  |
| 33 | voice_footstep_gait | voice_no_music_paren | 同套 |  |  |  |
| 34 | voice_footstep_gait | act_group_stagger | 同套 |  |  |  |
| 35 | voice_footstep_gait | vis_anchor_facts | 同套 |  |  |  |
| 36 | voice_vo_pure | voice_voiceover | 同套 |  |  |  |
| 37 | voice_vo_pure | voice_readable_text | 同套 |  |  |  |
| 38 | voice_vo_pure | voice_extra_sources | 同套 |  |  |  |
| 39 | voice_vo_pure | voice_soundscape_content | 同套 |  |  |  |
| 40 | voice_vo_pure | sb_end_state_line | 同套 |  |  |  |
| 41 | voice_dialogue_clip | sound_three_layers | 同套 |  |  |  |
| 42 | voice_dialogue_clip | voice_dialogue_once | 同套 |  |  |  |
| 43 | voice_dialogue_clip | voice_soundscape_content | 同套 |  |  |  |
| 44 | voice_dialogue_clip | voice_nondiegetic_music_default_na | 同套 |  |  |  |
| 45 | voice_dialogue_clip | voice_dialogue_sync_event | 同套 |  |  |  |
| 46 | voice_jcut_cross | cut_jcut | 同套 |  |  |  |
| 47 | voice_jcut_cross | voice_jcut | 同套 |  |  |  |
| 48 | voice_jcut_cross | voice_timeline | 同套 |  |  |  |
| 49 | voice_jcut_cross | voice_scenetrans | 同套 |  |  |  |
| 50 | voice_jcut_cross | act_reaction_timing | 同套 |  |  |  |
| 51 | seg_shots_per_prompt | sb_shot_spec | 同套 |  |  |  |
| 52 | seg_shots_per_prompt | sb_duration_native | 同套 |  |  |  |
| 53 | seg_shots_per_prompt | act_action_density_per_shot | 同套 |  |  |  |
| 54 | seg_shots_per_prompt | seg_split_rule | 同套 |  |  |  |
| 55 | seg_shots_per_prompt | sb_one_action_one_move | 同套 |  |  |  |
| 56 | seg_split_over_4 | seg_split_rule | 同套 |  |  |  |
| 57 | seg_split_over_4 | seg_job_split | 同套 |  |  |  |
| 58 | seg_split_over_4 | seg_30s_limit | 同套 |  |  |  |
| 59 | seg_split_over_4 | sb_shot_spec | 同套 |  |  |  |
| 60 | seg_split_over_4 | sb_concurrent_budget | 同套 |  |  |  |
| 61 | seg_max_30s | seg_30s_limit | 同套 |  |  |  |
| 62 | seg_max_30s | voice_duration_fit | 同套 |  |  |  |
| 63 | seg_max_30s | seg_split_rule | 同套 |  |  |  |
| 64 | seg_max_30s | act_no_static_pose | 同套 |  |  |  |
| 65 | seg_max_30s | sb_duration_native | 同套 |  |  |  |
| 66 | seg_shot_block | sb_shot_spec | 同套 |  |  |  |
| 67 | seg_shot_block | act_action_density_per_shot | 同套 |  |  |  |
| 68 | seg_shot_block | cam_movement_natural_phrase | 同套 |  |  |  |
| 69 | seg_shot_block | seg_boundary_carry | 同套 |  |  |  |
| 70 | seg_shot_block | vis_light_source_type | 同套 |  |  |  |

## 跨层候选（24 对，一律当异常处理）

跨层命中＝同一内容被分到两层：裁决里除「同/不同判法」外，还要提示「归层可能不一致」。

| 新条款 id | 旧判据 id | 跨层 |
|---|---|---|
| vis_light_physical | voice_no_music_paren | 旧 L3 / 新 L5 |
| vis_light_physical | sp_light_by_use | 旧 L1 / 新 L5 |
| wri_no_emotion_words | act_emotion_physical | 旧 L2 / 新 L6 |
| wri_no_emotion_words | vis_no_absent_character | 旧 L5 / 新 L6 |
| wri_no_temperament_words | vis_no_absent_character | 旧 L5 / 新 L6 |
| voice_footstep_gait | wri_subject_defined_at_first_appearance | 旧 L6 / 新 L3 |
| voice_footstep_gait | act_group_stagger | 旧 L2 / 新 L3 |
| voice_footstep_gait | vis_anchor_facts | 旧 L5 / 新 L3 |
| voice_vo_pure | sb_end_state_line | 旧 L4 / 新 L3 |
| voice_jcut_cross | cut_jcut | 旧 L4 / 新 L3 |
| voice_jcut_cross | act_reaction_timing | 旧 L2 / 新 L3 |
| seg_shots_per_prompt | sb_shot_spec | 旧 L4 / 新 L8 |
| seg_shots_per_prompt | sb_duration_native | 旧 L4 / 新 L8 |
| seg_shots_per_prompt | act_action_density_per_shot | 旧 L2 / 新 L8 |
| seg_shots_per_prompt | sb_one_action_one_move | 旧 L4 / 新 L8 |
| seg_split_over_4 | sb_shot_spec | 旧 L4 / 新 L8 |
| seg_split_over_4 | sb_concurrent_budget | 旧 L4 / 新 L8 |
| seg_max_30s | voice_duration_fit | 旧 L3 / 新 L8 |
| seg_max_30s | act_no_static_pose | 旧 L2 / 新 L8 |
| seg_max_30s | sb_duration_native | 旧 L4 / 新 L8 |
| seg_shot_block | sb_shot_spec | 旧 L4 / 新 L8 |
| seg_shot_block | act_action_density_per_shot | 旧 L2 / 新 L8 |
| seg_shot_block | cam_movement_natural_phrase | 旧 L4 / 新 L8 |
| seg_shot_block | vis_light_source_type | 旧 L5 / 新 L8 |

## 字段分明细（仅供排序，不作为结论）

| # | 新条 id | 旧条 id | 同套/跨套 | 跨层 | 兜底 | 字段分 | 覆盖 | bigram | id 词根 | 新条判据（截断） | 旧条 name |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | vis_light_physical | vis_light_surface | 同套 | — | — | 0.170 | 0.132 | 0.064 | 0.500 | 光线写物理句不写术语 正文里的光线是否写成物理句（光源方位 + 落在 | 角色光照表面五要素 |
| 2 | vis_light_physical | voice_no_music_paren | 同套 | 旧 L3 / 新 L5 | — | 0.144 | 0.184 | 0.135 | 0.000 | 光线写物理句不写术语 正文里的光线是否写成物理句（光源方位 + 落在 | 抑制音乐写在括号外 |
| 3 | vis_light_physical | vis_anchor_facts | 同套 | — | — | 0.126 | 0.132 | 0.067 | 0.200 | 光线写物理句不写术语 正文里的光线是否写成物理句（光源方位 + 落在 | 锚点五项事实不写保持 |
| 4 | vis_light_physical | sp_light_by_use | 同套 | 旧 L1 / 新 L5 | — | 0.119 | 0.132 | 0.060 | 0.167 | 光线写物理句不写术语 正文里的光线是否写成物理句（光源方位 + 落在 | 光线陈设按使用状态写 |
| 5 | vis_light_physical | vis_light_source_type | 同套 | — | — | 0.119 | 0.079 | 0.045 | 0.400 | 光线写物理句不写术语 正文里的光线是否写成物理句（光源方位 + 落在 | 光源类型方向色温写死 |
| 6 | vis_practical_light | vis_light_surface | 同套 | — | — | 0.179 | 0.143 | 0.074 | 0.500 | 光源只用场景内可见光源 每个镜的光源是否都来自场景内可见光源（窗、油 | 角色光照表面五要素 |
| 7 | vis_practical_light | vis_light_source_type | 同套 | — | — | 0.150 | 0.119 | 0.074 | 0.400 | 光源只用场景内可见光源 每个镜的光源是否都来自场景内可见光源（窗、油 | 光源类型方向色温写死 |
| 8 | vis_practical_light | vis_anchor_checklist | 同套 | — | — | 0.134 | 0.143 | 0.074 | 0.200 | 光源只用场景内可见光源 每个镜的光源是否都来自场景内可见光源（窗、油 | 正文实体逐项有锚定 |
| 9 | vis_practical_light | vis_no_empty_scene | 同套 | — | — | 0.094 | 0.095 | 0.049 | 0.167 | 光源只用场景内可见光源 每个镜的光源是否都来自场景内可见光源（窗、油 | 有人活动的场景无空桌空场 |
| 10 | vis_practical_light | vis_exact_readable | 同套 | — | — | 0.082 | 0.071 | 0.037 | 0.200 | 光源只用场景内可见光源 每个镜的光源是否都来自场景内可见光源（窗、油 | 画内文字四要素且不被全局禁字覆盖 |
| 11 | wri_no_emotion_words | comp_no_pronouns | 同套 | — | — | 0.132 | 0.150 | 0.067 | 0.167 | 情绪词禁入正文 正文是否没有出现「紧张」「愤怒」「悲伤」「震惊」这类 | 全文禁代词 |
| 12 | wri_no_emotion_words | act_emotion_physical | 同套 | 旧 L2 / 新 L6 | — | 0.130 | 0.150 | 0.058 | 0.167 | 情绪词禁入正文 正文是否没有出现「紧张」「愤怒」「悲伤」「震惊」这类 | 情绪必须物理分解 |
| 13 | wri_no_emotion_words | wri_no_metaphor | 同套 | — | — | 0.120 | 0.075 | 0.059 | 0.400 | 情绪词禁入正文 正文是否没有出现「紧张」「愤怒」「悲伤」「震惊」这类 | 反比喻 |
| 14 | wri_no_emotion_words | wri_no_costume | 同套 | — | — | 0.117 | 0.075 | 0.050 | 0.400 | 情绪词禁入正文 正文是否没有出现「紧张」「愤怒」「悲伤」「震惊」这类 | 反衣物重复描写 |
| 15 | wri_no_emotion_words | vis_no_absent_character | 同套 | 旧 L5 / 新 L6 | — | 0.117 | 0.125 | 0.082 | 0.143 | 情绪词禁入正文 正文是否没有出现「紧张」「愤怒」「悲伤」「震惊」这类 | 不提及画面外角色 |
| 16 | wri_no_table_copy | wri_no_metaphor | 同套 | — | — | 0.112 | 0.065 | 0.053 | 0.400 | 禁止整行照抄速查表 正文是否没有把情绪→镜头速查表的整行原样堆进去（ | 反比喻 |
| 17 | wri_no_table_copy | wri_no_costume | 同套 | — | — | 0.110 | 0.065 | 0.045 | 0.400 | 禁止整行照抄速查表 正文是否没有把情绪→镜头速查表的整行原样堆进去（ | 反衣物重复描写 |
| 18 | wri_no_table_copy | wri_clean_copy | 同套 | — | — | 0.110 | 0.065 | 0.043 | 0.400 | 禁止整行照抄速查表 正文是否没有把情绪→镜头速查表的整行原样堆进去（ | 正文不含占位符流程与路径 |
| 19 | wri_no_table_copy | wri_no_subtitle | 同套 | — | — | 0.108 | 0.065 | 0.035 | 0.400 | 禁止整行照抄速查表 正文是否没有把情绪→镜头速查表的整行原样堆进去（ | 正文直白声明不生成非画内字幕 |
| 20 | wri_no_table_copy | wri_no_eye_color | 同套 | — | — | 0.100 | 0.065 | 0.045 | 0.333 | 禁止整行照抄速查表 正文是否没有把情绪→镜头速查表的整行原样堆进去（ | 反眼色 |
| 21 | wri_no_temperament_words | comp_no_pronouns | 同套 | — | — | 0.147 | 0.171 | 0.079 | 0.167 | 气质词不进正文 正文是否没有出现「权力威压」「孤独漂泊」「危险魅力」 | 全文禁代词 |
| 22 | wri_no_temperament_words | wri_no_eye_color | 同套 | — | — | 0.125 | 0.098 | 0.066 | 0.333 | 气质词不进正文 正文是否没有出现「权力威压」「孤独漂泊」「危险魅力」 | 反眼色 |
| 23 | wri_no_temperament_words | wri_no_metaphor | 同套 | — | — | 0.118 | 0.073 | 0.058 | 0.400 | 气质词不进正文 正文是否没有出现「权力威压」「孤独漂泊」「危险魅力」 | 反比喻 |
| 24 | wri_no_temperament_words | wri_no_costume | 同套 | — | — | 0.116 | 0.073 | 0.049 | 0.400 | 气质词不进正文 正文是否没有出现「权力威压」「孤独漂泊」「危险魅力」 | 反衣物重复描写 |
| 25 | wri_no_temperament_words | vis_no_absent_character | 同套 | 旧 L5 / 新 L6 | — | 0.115 | 0.122 | 0.081 | 0.143 | 气质词不进正文 正文是否没有出现「权力威压」「孤独漂泊」「危险魅力」 | 不提及画面外角色 |
| 26 | voice_bgm_sources | voice_extra_sources | 同套 | — | — | 0.102 | 0.036 | 0.024 | 0.500 | 环境段写具体声源不写音乐情绪 BGM/环境段是否写出了具体声源（排水 | 不添加来源没有的声源 |
| 27 | voice_bgm_sources | voice_no_music_paren | 同套 | — | — | 0.096 | 0.089 | 0.069 | 0.167 | 环境段写具体声源不写音乐情绪 BGM/环境段是否写出了具体声源（排水 | 抑制音乐写在括号外 |
| 28 | voice_bgm_sources | voice_no_theme_line | 同套 | — | — | 0.092 | 0.089 | 0.054 | 0.167 | 环境段写具体声源不写音乐情绪 BGM/环境段是否写出了具体声源（排水 | 不许台词直说主题 |
| 29 | voice_bgm_sources | voice_bystander_flat | 同套 | — | — | 0.085 | 0.071 | 0.048 | 0.200 | 环境段写具体声源不写音乐情绪 BGM/环境段是否写出了具体声源（排水 | 旁人台词平铺如常 |
| 30 | voice_bgm_sources | voice_reference_placeholder | 同套 | — | — | 0.079 | 0.071 | 0.023 | 0.200 | 环境段写具体声源不写音乐情绪 BGM/环境段是否写出了具体声源（排水 | 参考音频未到要先留占位，不许把声音段留空 |
| 31 | voice_footstep_gait | wri_subject_defined_at_first_appearance | 同套 | 旧 L6 / 新 L3 | — | 0.123 | 0.171 | 0.082 | 0.000 | 脚步声写步态特征 有脚步的镜是否写出步态特征（重踩、轻踩、碎步拖拽、 | 基座模式主体首次出现即定义 |
| 32 | voice_footstep_gait | voice_bystander_flat | 同套 | — | — | 0.114 | 0.114 | 0.063 | 0.200 | 脚步声写步态特征 有脚步的镜是否写出步态特征（重踩、轻踩、碎步拖拽、 | 旁人台词平铺如常 |
| 33 | voice_footstep_gait | voice_no_music_paren | 同套 | — | — | 0.113 | 0.114 | 0.077 | 0.167 | 脚步声写步态特征 有脚步的镜是否写出步态特征（重踩、轻踩、碎步拖拽、 | 抑制音乐写在括号外 |
| 34 | voice_footstep_gait | act_group_stagger | 同套 | 旧 L2 / 新 L3 | — | 0.107 | 0.143 | 0.086 | 0.000 | 脚步声写步态特征 有脚步的镜是否写出步态特征（重踩、轻踩、碎步拖拽、 | 群体反应错峰时序 |
| 35 | voice_footstep_gait | vis_anchor_facts | 同套 | 旧 L5 / 新 L3 | — | 0.103 | 0.143 | 0.069 | 0.000 | 脚步声写步态特征 有脚步的镜是否写出步态特征（重踩、轻踩、碎步拖拽、 | 锚点五项事实不写保持 |
| 36 | voice_vo_pure | voice_voiceover | 同套 | — | — | 0.274 | 0.318 | 0.184 | 0.250 | 旁白clip零环境音零音效 旁白 clip 是否只有 voice-o | 旁白clip嘴唇不动零环境音 |
| 37 | voice_vo_pure | voice_readable_text | 同套 | — | — | 0.195 | 0.227 | 0.114 | 0.200 | 旁白clip零环境音零音效 旁白 clip 是否只有 voice-o | 引号内只放真台词 |
| 38 | voice_vo_pure | voice_extra_sources | 同套 | — | — | 0.192 | 0.227 | 0.104 | 0.200 | 旁白clip零环境音零音效 旁白 clip 是否只有 voice-o | 不添加来源没有的声源 |
| 39 | voice_vo_pure | voice_soundscape_content | 同套 | — | — | 0.185 | 0.227 | 0.074 | 0.200 | 旁白clip零环境音零音效 旁白 clip 是否只有 voice-o | 环境音字段只汇总环境与动作音 |
| 40 | voice_vo_pure | sb_end_state_line | 同套 | 旧 L4 / 新 L3 | — | 0.161 | 0.227 | 0.100 | 0.000 | 旁白clip零环境音零音效 旁白 clip 是否只有 voice-o | 每镜末尾一个末态行 |
| 41 | voice_dialogue_clip | sound_three_layers | 同套 | — | — | 0.157 | 0.237 | 0.058 | 0.000 | 对话clip三层音与气口 对话 clip 是否同时含环境音、动作音与 | 声音写三层，不要写成一轨 |
| 42 | voice_dialogue_clip | voice_dialogue_once | 同套 | — | — | 0.152 | 0.105 | 0.054 | 0.500 | 对话clip三层音与气口 对话 clip 是否同时含环境音、动作音与 | 逐字台词只出现一次 |
| 43 | voice_dialogue_clip | voice_soundscape_content | 同套 | — | — | 0.143 | 0.158 | 0.072 | 0.200 | 对话clip三层音与气口 对话 clip 是否同时含环境音、动作音与 | 环境音字段只汇总环境与动作音 |
| 44 | voice_dialogue_clip | voice_nondiegetic_music_default_na | 同套 | — | — | 0.139 | 0.158 | 0.090 | 0.143 | 对话clip三层音与气口 对话 clip 是否同时含环境音、动作音与 | 无 BGM 要求时配乐字段填 N/A |
| 45 | voice_dialogue_clip | voice_dialogue_sync_event | 同套 | — | — | 0.136 | 0.105 | 0.053 | 0.400 | 对话clip三层音与气口 对话 clip 是否同时含环境音、动作音与 | 台词动作同步绑可见事件 |
| 46 | voice_jcut_cross | cut_jcut | 同套 | 旧 L4 / 新 L3 | — | 0.560 | 0.649 | 0.533 | 0.250 | J-Cut声音跨切点 需要 J-Cut 的镜，声音是否从上一场景延续 | J-Cut声音跨画面切换 |
| 47 | voice_jcut_cross | voice_jcut | 同套 | — | — | 0.246 | 0.216 | 0.063 | 0.667 | J-Cut声音跨切点 需要 J-Cut 的镜，声音是否从上一场景延续 | 跨切声音延续（J-Cut） |
| 48 | voice_jcut_cross | voice_timeline | 同套 | — | — | 0.097 | 0.081 | 0.043 | 0.250 | J-Cut声音跨切点 需要 J-Cut 的镜，声音是否从上一场景延续 | 发声时间线四要素 |
| 49 | voice_jcut_cross | voice_scenetrans | 同套 | — | — | 0.096 | 0.081 | 0.038 | 0.250 | J-Cut声音跨切点 需要 J-Cut 的镜，声音是否从上一场景延续 | 台词跨切要写 scenetrans 与音频续接 |
| 50 | voice_jcut_cross | act_reaction_timing | 同套 | 旧 L2 / 新 L3 | — | 0.093 | 0.135 | 0.046 | 0.000 | J-Cut声音跨切点 需要 J-Cut 的镜，声音是否从上一场景延续 | 反应不早于对方台词后半 |
| 51 | seg_shots_per_prompt | sb_shot_spec | 同套 | 旧 L4 / 新 L8 | — | 0.172 | 0.222 | 0.154 | 0.000 | 每条1-4镜每镜3.5-8秒 每条 prompt 是否只装 1-4  | 每镜写死景别机位运镜 |
| 52 | seg_shots_per_prompt | sb_duration_native | 同套 | 旧 L4 / 新 L8 | — | 0.157 | 0.222 | 0.094 | 0.000 | 每条1-4镜每镜3.5-8秒 每条 prompt 是否只装 1-4  | 时长落在原生区间且不改动 |
| 53 | seg_shots_per_prompt | act_action_density_per_shot | 同套 | 旧 L2 / 新 L8 | — | 0.148 | 0.185 | 0.071 | 0.125 | 每条1-4镜每镜3.5-8秒 每条 prompt 是否只装 1-4  | 每镜至少两到三个可观测动作 |
| 54 | seg_shots_per_prompt | seg_split_rule | 同套 | — | — | 0.128 | 0.148 | 0.056 | 0.167 | 每条1-4镜每镜3.5-8秒 每条 prompt 是否只装 1-4  | 超四镜独立事件拆十五秒 |
| 55 | seg_shots_per_prompt | sb_one_action_one_move | 同套 | 旧 L4 / 新 L8 | — | 0.113 | 0.148 | 0.098 | 0.000 | 每条1-4镜每镜3.5-8秒 每条 prompt 是否只装 1-4  | 每拍一个主动作每镜一个主运镜 |
| 56 | seg_split_over_4 | seg_split_rule | 同套 | — | — | 0.306 | 0.344 | 0.159 | 0.400 | 超4镜且各有事件须拆条 镜头数超过 4 且每镜有独立事件的条目，是否 | 超四镜独立事件拆十五秒 |
| 57 | seg_split_over_4 | seg_job_split | 同套 | — | — | 0.083 | 0.031 | 0.017 | 0.400 | 超4镜且各有事件须拆条 镜头数超过 4 且每镜有独立事件的条目，是否 | 主导JOB单一 |
| 58 | seg_split_over_4 | seg_30s_limit | 同套 | — | — | 0.075 | 0.062 | 0.051 | 0.167 | 超4镜且各有事件须拆条 镜头数超过 4 且每镜有独立事件的条目，是否 | 单条不超过30秒 |
| 59 | seg_split_over_4 | sb_shot_spec | 同套 | 旧 L4 / 新 L8 | — | 0.072 | 0.094 | 0.064 | 0.000 | 超4镜且各有事件须拆条 镜头数超过 4 且每镜有独立事件的条目，是否 | 每镜写死景别机位运镜 |
| 60 | seg_split_over_4 | sb_concurrent_budget | 同套 | 旧 L4 / 新 L8 | — | 0.071 | 0.094 | 0.060 | 0.000 | 超4镜且各有事件须拆条 镜头数超过 4 且每镜有独立事件的条目，是否 | 单镜并发语义预算 |
| 61 | seg_max_30s | seg_30s_limit | 同套 | — | — | 0.346 | 0.333 | 0.286 | 0.500 | 单条时长不超过30秒 单条 prompt 的总时长是否控制在 30s | 单条不超过30秒 |
| 62 | seg_max_30s | voice_duration_fit | 同套 | 旧 L3 / 新 L8 | — | 0.192 | 0.278 | 0.102 | 0.000 | 单条时长不超过30秒 单条 prompt 的总时长是否控制在 30s | 台词说得完 |
| 63 | seg_max_30s | seg_split_rule | 同套 | — | — | 0.179 | 0.222 | 0.065 | 0.200 | 单条时长不超过30秒 单条 prompt 的总时长是否控制在 30s | 超四镜独立事件拆十五秒 |
| 64 | seg_max_30s | act_no_static_pose | 同套 | 旧 L2 / 新 L8 | — | 0.160 | 0.222 | 0.105 | 0.000 | 单条时长不超过30秒 单条 prompt 的总时长是否控制在 30s | 持续姿势不超两秒 |
| 65 | seg_max_30s | sb_duration_native | 同套 | 旧 L4 / 新 L8 | — | 0.113 | 0.167 | 0.052 | 0.000 | 单条时长不超过30秒 单条 prompt 的总时长是否控制在 30s | 时长落在原生区间且不改动 |
| 66 | seg_shot_block | sb_shot_spec | 同套 | 旧 L4 / 新 L8 | — | 0.155 | 0.158 | 0.120 | 0.200 | 多镜内部按镜头块分写 多镜 prompt 内部每个镜头切换处是否写成 | 每镜写死景别机位运镜 |
| 67 | seg_shot_block | act_action_density_per_shot | 同套 | 旧 L2 / 新 L8 | — | 0.116 | 0.132 | 0.062 | 0.143 | 多镜内部按镜头块分写 多镜 prompt 内部每个镜头切换处是否写成 | 每镜至少两到三个可观测动作 |
| 68 | seg_shot_block | cam_movement_natural_phrase | 同套 | 旧 L4 / 新 L8 | — | 0.114 | 0.158 | 0.077 | 0.000 | 多镜内部按镜头块分写 多镜 prompt 内部每个镜头切换处是否写成 | 运镜写成自然英文动作 |
| 69 | seg_shot_block | seg_boundary_carry | 同套 | — | — | 0.099 | 0.105 | 0.022 | 0.200 | 多镜内部按镜头块分写 多镜 prompt 内部每个镜头切换处是否写成 | 段首承接写清（四件套＋动作顺接） |
| 70 | seg_shot_block | vis_light_source_type | 同套 | 旧 L5 / 新 L8 | — | 0.098 | 0.132 | 0.078 | 0.000 | 多镜内部按镜头块分写 多镜 prompt 内部每个镜头切换处是否写成 | 光源类型方向色温写死 |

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
| 1 | vis_light_physical | vis_light_surface | 同套 |  |  |  |
| 2 | vis_light_physical | voice_no_music_paren | 同套 |  |  |  |
| 3 | vis_light_physical | vis_anchor_facts | 同套 |  |  |  |
| 4 | vis_light_physical | sp_light_by_use | 同套 |  |  |  |
| 5 | vis_light_physical | vis_light_source_type | 同套 |  |  |  |
| 6 | vis_practical_light | vis_light_surface | 同套 |  |  |  |
| 7 | vis_practical_light | vis_light_source_type | 同套 |  |  |  |
| 8 | vis_practical_light | vis_anchor_checklist | 同套 |  |  |  |
| 9 | vis_practical_light | vis_no_empty_scene | 同套 |  |  |  |
| 10 | vis_practical_light | vis_exact_readable | 同套 |  |  |  |
| 11 | wri_no_emotion_words | comp_no_pronouns | 同套 |  |  |  |
| 12 | wri_no_emotion_words | act_emotion_physical | 同套 |  |  |  |
| 13 | wri_no_emotion_words | wri_no_metaphor | 同套 |  |  |  |
| 14 | wri_no_emotion_words | wri_no_costume | 同套 |  |  |  |
| 15 | wri_no_emotion_words | vis_no_absent_character | 同套 |  |  |  |
| 16 | wri_no_table_copy | wri_no_metaphor | 同套 |  |  |  |
| 17 | wri_no_table_copy | wri_no_costume | 同套 |  |  |  |
| 18 | wri_no_table_copy | wri_clean_copy | 同套 |  |  |  |
| 19 | wri_no_table_copy | wri_no_subtitle | 同套 |  |  |  |
| 20 | wri_no_table_copy | wri_no_eye_color | 同套 |  |  |  |
| 21 | wri_no_temperament_words | comp_no_pronouns | 同套 |  |  |  |
| 22 | wri_no_temperament_words | wri_no_eye_color | 同套 |  |  |  |
| 23 | wri_no_temperament_words | wri_no_metaphor | 同套 |  |  |  |
| 24 | wri_no_temperament_words | wri_no_costume | 同套 |  |  |  |
| 25 | wri_no_temperament_words | vis_no_absent_character | 同套 |  |  |  |
| 26 | voice_bgm_sources | voice_extra_sources | 同套 |  |  |  |
| 27 | voice_bgm_sources | voice_no_music_paren | 同套 |  |  |  |
| 28 | voice_bgm_sources | voice_no_theme_line | 同套 |  |  |  |
| 29 | voice_bgm_sources | voice_bystander_flat | 同套 |  |  |  |
| 30 | voice_bgm_sources | voice_reference_placeholder | 同套 |  |  |  |
| 31 | voice_footstep_gait | wri_subject_defined_at_first_appearance | 同套 |  |  |  |
| 32 | voice_footstep_gait | voice_bystander_flat | 同套 |  |  |  |
| 33 | voice_footstep_gait | voice_no_music_paren | 同套 |  |  |  |
| 34 | voice_footstep_gait | act_group_stagger | 同套 |  |  |  |
| 35 | voice_footstep_gait | vis_anchor_facts | 同套 |  |  |  |
| 36 | voice_vo_pure | voice_voiceover | 同套 |  |  |  |
| 37 | voice_vo_pure | voice_readable_text | 同套 |  |  |  |
| 38 | voice_vo_pure | voice_extra_sources | 同套 |  |  |  |
| 39 | voice_vo_pure | voice_soundscape_content | 同套 |  |  |  |
| 40 | voice_vo_pure | sb_end_state_line | 同套 |  |  |  |
| 41 | voice_dialogue_clip | sound_three_layers | 同套 |  |  |  |
| 42 | voice_dialogue_clip | voice_dialogue_once | 同套 |  |  |  |
| 43 | voice_dialogue_clip | voice_soundscape_content | 同套 |  |  |  |
| 44 | voice_dialogue_clip | voice_nondiegetic_music_default_na | 同套 |  |  |  |
| 45 | voice_dialogue_clip | voice_dialogue_sync_event | 同套 |  |  |  |
| 46 | voice_jcut_cross | cut_jcut | 同套 |  |  |  |
| 47 | voice_jcut_cross | voice_jcut | 同套 |  |  |  |
| 48 | voice_jcut_cross | voice_timeline | 同套 |  |  |  |
| 49 | voice_jcut_cross | voice_scenetrans | 同套 |  |  |  |
| 50 | voice_jcut_cross | act_reaction_timing | 同套 |  |  |  |
| 51 | seg_shots_per_prompt | sb_shot_spec | 同套 |  |  |  |
| 52 | seg_shots_per_prompt | sb_duration_native | 同套 |  |  |  |
| 53 | seg_shots_per_prompt | act_action_density_per_shot | 同套 |  |  |  |
| 54 | seg_shots_per_prompt | seg_split_rule | 同套 |  |  |  |
| 55 | seg_shots_per_prompt | sb_one_action_one_move | 同套 |  |  |  |
| 56 | seg_split_over_4 | seg_split_rule | 同套 |  |  |  |
| 57 | seg_split_over_4 | seg_job_split | 同套 |  |  |  |
| 58 | seg_split_over_4 | seg_30s_limit | 同套 |  |  |  |
| 59 | seg_split_over_4 | sb_shot_spec | 同套 |  |  |  |
| 60 | seg_split_over_4 | sb_concurrent_budget | 同套 |  |  |  |
| 61 | seg_max_30s | seg_30s_limit | 同套 |  |  |  |
| 62 | seg_max_30s | voice_duration_fit | 同套 |  |  |  |
| 63 | seg_max_30s | seg_split_rule | 同套 |  |  |  |
| 64 | seg_max_30s | act_no_static_pose | 同套 |  |  |  |
| 65 | seg_max_30s | sb_duration_native | 同套 |  |  |  |
| 66 | seg_shot_block | sb_shot_spec | 同套 |  |  |  |
| 67 | seg_shot_block | act_action_density_per_shot | 同套 |  |  |  |
| 68 | seg_shot_block | cam_movement_natural_phrase | 同套 |  |  |  |
| 69 | seg_shot_block | seg_boundary_carry | 同套 |  |  |  |
| 70 | seg_shot_block | vis_light_source_type | 同套 |  |  |  |

**新条款判据正文（id｜判据｜落位）**
- `vis_light_physical`｜光线写物理句不写术语 正文里的光线是否写成物理句（光源方位 + 落在哪 + 阴影形态），而不是 Rembrandt、Top Light、Golden Hour 这类术语速记？（落位：always）
- `vis_practical_light`｜光源只用场景内可见光源 每个镜的光源是否都来自场景内可见光源（窗、油灯、火塘、霓虹灯管），没有出现无来源的打光或补光？（落位：always）
- `wri_no_emotion_words`｜情绪词禁入正文 正文是否没有出现「紧张」「愤怒」「悲伤」「震惊」这类情绪词，情绪全部落到运镜、微表演或生理反应上？（落位：always）
- `wri_no_table_copy`｜禁止整行照抄速查表 正文是否没有把情绪→镜头速查表的整行原样堆进去（如「史诗感 + EWS + 低角度 + Crane Up + Golden Hour」连排），而是拆成各自的物理句？（落位：always）
- `wri_no_temperament_words`｜气质词不进正文 正文是否没有出现「权力威压」「孤独漂泊」「危险魅力」这类气质词，而是写成光线、色调与镜头组合？（落位：always）
- `voice_bgm_sources`｜环境段写具体声源不写音乐情绪 BGM/环境段是否写出了具体声源（排水口水滴、冷风灌巷、靴跟踩碎石、篝火噼啪之类），而不是「紧张的音乐」「悲伤的配乐」这类情绪词？（落位：always）
- `voice_footstep_gait`｜脚步声写步态特征 有脚步的镜是否写出步态特征（重踩、轻踩、碎步拖拽、稳健步），而不是只写「传来脚步声」？（落位：always）
- `voice_vo_pure`｜旁白clip零环境音零音效 旁白 clip 是否只有 voice-over，正文没有混入环境音、音效或 BGM？（落位：always）
- `voice_dialogue_clip`｜对话clip三层音与气口 对话 clip 是否同时含环境音、动作音与台词三层，且每句台词结束后留出约 0.3s 气口再接下一句？（落位：always）
- `voice_jcut_cross`｜J-Cut声音跨切点 需要 J-Cut 的镜，声音是否从上一场景延续到画面切换之后，且切点落在开口瞬间、词音跨过切点？（落位：always）
- `seg_shots_per_prompt`｜每条1-4镜每镜3.5-8秒 每条 prompt 是否只装 1-4 个镜头行，且每个镜头标注的时长都落在 3.5-8s 之间？（落位：always）
- `seg_split_over_4`｜超4镜且各有事件须拆条 镜头数超过 4 且每镜有独立事件的条目，是否已经拆成多条 prompt？（落位：always）
- `seg_max_30s`｜单条时长不超过30秒 单条 prompt 的总时长是否控制在 30s 以内？（落位：always）
- `seg_shot_block`｜多镜内部按镜头块分写 多镜 prompt 内部每个镜头切换处是否写成【镜头N】块，且每块各自带机位、背景、动作、微表演子块？（落位：always）

**旧判据正文（id｜name｜ask）**
- `vis_light_surface`｜角色光照表面五要素｜场景参考弱或无时，每个可见角色是否写明主光源方向、照射部位、色温混合、反射光、阴影来源？
- `voice_no_music_paren`｜抑制音乐写在括号外｜抑制音乐是否写在括号外的正文里，而不是写成 (no music)？
- `vis_anchor_facts`｜锚点五项事实不写保持｜静态视觉锚点是否逐项写明人物、造型、地点、构图和光线，而不是只写 preserve、keep 或“保持已有外观”？
- `sp_light_by_use`｜光线陈设按使用状态写｜有人天天在用的空间，提示词是否照实写亮、写满（仪器亮着、桌上堆零件与空杯），而不是默认写成暗、空、静？
- `vis_light_source_type`｜光源类型方向色温写死｜每个镜头是否写死光源类型、方向、色温，且闪回或特殊场没有默认环境色？
- `vis_anchor_checklist`｜正文实体逐项有锚定｜正文（含站位声明）里出现的每个角色、道具、场景结构，是否都能在挂图中找到对应锚定，没有缺锚？
- `vis_no_empty_scene`｜有人活动的场景无空桌空场｜有人物活动的场景里，每个桌面、每组、每个区域是否都写有具体人物与动作，而不存在空桌、空场或无人区域？
- `vis_exact_readable`｜画内文字四要素且不被全局禁字覆盖｜画内可读文字是否逐字给出字符、语言、承载面和位置，而没有用全局 no-text 覆盖？
- `comp_no_pronouns`｜全文禁代词｜提示词全文是否没有出现 he / she / it / they / them / his / her / their / 他 / 她 / 它 / 他们 / 她们 / 两人 / 双方 / 对方 / 彼此 / 主角 / 角色 等代词，动作的发出者与承受者都写成 `<Subject N>` 或明确视觉特征？
- `act_emotion_physical`｜情绪必须物理分解｜检查正文有没有直接写情绪词（nervous / awkward / embarrassed / happy / sad / angry / tense / 紧张 / 尴尬 / 高兴 / 生气）。 情绪必须落到可拍的物理事实：呼吸、重心、手指、下颌、视线。 有情绪词而无对应物理动作的，判不通过，并指出该换成什么物理事实。
- `wri_no_metaphor`｜反比喻｜正文是否零像XX、如XX、仿佛XX的比喻句？
- `wri_no_costume`｜反衣物重复描写｜除特写外，正文是否不重复描写已由 @Image 锚定的服装？
- `vis_no_absent_character`｜不提及画面外角色｜正文与锚定段是否没有提及画面中不出现的角色名字？
- `wri_clean_copy`｜正文不含占位符流程与路径｜可复制正文是否不含占位符、流程说明、文件路径或 QA 结论？
- `wri_no_subtitle`｜正文直白声明不生成非画内字幕｜正文是否用本镜提示词语言直接声明“全镜任何时刻都不生成非画内字幕、caption 和对白文字叠加”？
- `wri_no_eye_color`｜反眼色｜正文是否零瞳孔或虹膜颜色描写，统一写成视线看向XX？
- `voice_extra_sources`｜不添加来源没有的声源｜声音是否只包含来源已有的声源，没有添加来源没有的人声、音效或重复的发声限制？
- `voice_no_theme_line`｜不许台词直说主题｜提示词里是否有角色直接把主题说出来的台词（如「我想出去看看」这类），而不是由动作承担？
- `voice_bystander_flat`｜旁人台词平铺如常｜旁人的台词是否写得理所当然、像说天气，而不是抱怨、愤慨或冷嘲？
- `voice_reference_placeholder`｜参考音频未到要先留占位，不许把声音段留空｜本段需要参考音频而音频还没到位时，稿里有没有留下**明确的占位与绑定位置**（`<Audio N>` 的位置＋它绑哪个 `<Subject N>`），而不是把声音相关的内容整段留空、或干脆不写音色？ 要求：音色先用文字写全七项，同时在交付说明里预留 `<Audio N>` 位置与替换点；替换时只动 `subject_definitions` 与说话人那一处，不动台词与动作。 把声音段留空 → 判不通过。
- `wri_subject_defined_at_first_appearance`｜基座模式主体首次出现即定义｜基座模式（T2VA / I2VA / FL2VA / L2VA）中，每个 `<Subject N>` 是否在 `[Shot 1]` 首次出现处就地给出可识别定义（身份、服装、外观特征），而不是只写编号？
- `act_group_stagger`｜群体反应错峰时序｜群体反应是否写出错峰时序（甲先转头、0.4s 后乙、再 0.4s 丙），而不是全体同步？
- `voice_voiceover`｜旁白clip嘴唇不动零环境音｜旁白 clip 是否声明全程 voice-over、嘴唇绝对不动，且零环境音零 BGM？
- `voice_readable_text`｜引号内只放真台词｜正文引号内是否只有真台词，没有会被念出的潜台词文本（如 you too?）？
- `voice_soundscape_content`｜环境音字段只汇总环境与动作音｜`overall_soundscape` 是否为 1–4 句英文连续段落，汇总环境音、物理动作音与非语言人声，且没有重复正文已写的对白、演唱与画内音乐？
- `sb_end_state_line`｜每镜末尾一个末态行｜时间码版每个 Shot 末尾是否只有一行末态，且正文内没有逐拍起始标签？
- `sound_three_layers`｜声音写三层，不要写成一轨｜声音是否分三层各自成句：① 环境音（房间底噪、风、雨）② 物理动作音（布料、脚步、器物碰撞）③ 人声（台词、呼吸、非语言人声）？ 把三者混成一句泛泛的「环境很安静，有人在说话」→ 判不通过：模型会只保一层。 **若 `overall_soundscape` 已经分句写全三层（环境音／动作音／人声各自成句），直接判通过**，不许要求把已有内容换个说法再写一遍；只在整段混成一团、某层完全缺失时判不通过。
- `voice_dialogue_once`｜逐字台词只出现一次｜同一句逐字对白是否在单镜可复制正文中只出现一次，没有在动作段和声音段各抄一遍？
- `voice_nondiegetic_music_default_na`｜无 BGM 要求时配乐字段填 N/A｜在用户没有明确要求 BGM/配乐时，`non_diegetic_music` 字段是否填 `N/A`，且没有把环境音、动作音写进该字段？
- `voice_dialogue_sync_event`｜台词动作同步绑可见事件｜台词与动作的同步点是否绑在可听/可见事件上（如 `On the last word ...`），而不是绑在秒数或“同时”这类时间描述上？
- `cut_jcut`｜J-Cut声音跨画面切换｜声音是否可从上一场景延续到画面切换后，且切点设在开口瞬间（词音跨点）？
- `voice_jcut`｜跨切声音延续（J-Cut）｜画面切了，声音有没有跨切延续？检查： ① 有没有一处声音从前一镜延续到后一镜（画外声先到／画内声拖过去）？ ② 台词归属有没有双绑定（这句是谁说的、他当时在画内还是画外）？ ③ 段边界与镜切点是不是对齐的？ 全段没有任何跨切设计判「不适用」；有但不写清归属的判不通过。
- `voice_timeline`｜发声时间线四要素｜有对白、VO 或 OS 时，声音是否按来源、说话人、口语语言和顺序写成一条完整时间线？
- `voice_scenetrans`｜台词跨切要写 scenetrans 与音频续接｜台词是否跨过镜头切口？ 跨切时：切口两侧都要有 `<scenetrans>` 标记，并写明音频续接（`continues seamlessly across the cut` / `carries over from the previous shot`）。 只写一句「carries over the cut」而没有 `<scenetrans>` → 判不通过。
- `act_reaction_timing`｜反应不早于对方台词后半｜一个角色说完，另一个才反应。检查：听者的反应（抬眼／停手／转头）是否落在 说话人的台词后半或说完之后？反应写在对方开口之前，判不通过。 镜头只拍听者、说话人在画外时，按画外声音的先后判断。
- `sb_shot_spec`｜每镜写死景别机位运镜｜每个镜头是否写死景别、机位、运镜三项？
- `sb_duration_native`｜时长落在原生区间且不改动｜本镜时长是否落在目标模型档案的原生区间内，并与分镜标注的时长一致、正文没有暗自改动？
- `act_action_density_per_shot`｜每镜至少两到三个可观测动作｜打斗与高燃段落的每个镜头，是否至少包含 2–3 个可观测动作或状态变化，而没有留白让模型降速成慢动作？
- `seg_split_rule`｜超四镜独立事件拆十五秒｜单条超过 4 镜且每镜有独立事件时，是否拆成 15 秒乘 2，且每条 CLIP 只有单一目标（一段对话、一个空间、一次动作链）？
- `sb_one_action_one_move`｜每拍一个主动作每镜一个主运镜｜每拍是否只有一个主动作，每镜只有一个主运镜？
- `seg_job_split`｜主导JOB单一｜一条 prompt 的主导 JOB 是否只有一个（physics 打斗或 performance 微表演），没有两个诚实答案？
- `seg_30s_limit`｜单条不超过30秒｜单条 CLIP 是否不超过 30 秒？
- `sb_concurrent_budget`｜单镜并发语义预算｜单镜并发视觉事件是否文戏≤3、打斗≤5，且每秒≤2？
- `voice_duration_fit`｜台词说得完｜每句台词是否能在本镜实际发声窗口内说完，按语速估算的时长不超过可用窗口？
- `act_no_static_pose`｜持续姿势不超两秒｜持续姿势是否没有超过 2 秒，超过时是否写成动作循环？
- `cam_movement_natural_phrase`｜运镜写成自然英文动作｜运镜是否写成镜头内的自然英文动作，包含运动类型并在需要时带幅度与速度（如 `The camera pushes in with small amplitude at fast speed toward ...`），而不是在句尾堆叠标签？
- `seg_boundary_carry`｜段首承接写清（四件套＋动作顺接）｜除第一段外，每段 [Shot 1] 开头是否写全四样（少一样接不上）： ① 承接句（承接上一段末尾 / 从继承的末帧原样开始 / Continuing from the previous segment） ② 机位数值重写一遍（水平角、俯仰角、高度，原样再写，不许写「同上」） ③ 主体当前状态（「已经…」的进行中状态，不是重新起手） ④ 与上一段末帧的连续性（持物、破损、光位、未完成的动作要接住） 再查：跨段出入画方向是否「右出左入、左出右入」（同侧出入＝人物撞墙折返）。 第一段无上一段，判不适用。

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

