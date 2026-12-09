<!-- 来源需求单：out/requests/camera_language_04_复核_需求单_01.md -->
<!-- 时间：2026-12-08 00:23:16 -->
<!-- tokens：in 29916 / out 14729 / total 44645（reasoning medium） -->

| # | id | 可判性 | 防废性 | 改法可执行 | 同判法 | 包含方向 | 结论 | 理由 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | sp_distance_specify | ✓ | ✓ | ✓ | ✗ method_distance | 旧⊃新 | 不收 | method_distance 已判「用具体米数写两人距离」，本条只多加朝向/遮挡 |
| 2 | sp_walking_direction | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判「上一镜向左、下一镜向右或中途掉头」，fail_hint 给出同向改写；未见同判法 |
| 3 | sp_geo_block | ✓ | ✓ | ✓ | ✗ geo_block | 旧⊃新 | 不收 | geo_block 已含「每镜原样粘贴」GEO 块并要求地标米数机位侧，本条是其子集 |
| 4 | sp_looking_room | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判鼻尖是否顶框、留白约三分之一画幅；comp_ratio 只判占比与负空间总量，不判朝向侧 |
| 5 | act_emotion_chain | ✓ | ✓ | ✓ | ✗ act_expression_transition | 旧⊃新 | 不收 | 旧条已判表情须连续过渡，且多一条只钉 1-2 个 AU 的要求 |
| 6 | act_listener_react | ✓ | ✓ | ✓ | ✗ act_listener_reaction | 旧⊃新 | 不收 | 旧条判同一事且放宽到身体微调，本条只在脸上，结论更窄 |
| 7 | act_no_lip_press | ✓ | ✓ | ✓ | ✗ act_no_lip_press | 旧⊃新 | 不收 | 主库同 id 已判全部角色的唇挤压，本条把它缩到亚洲角色 |
| 8 | act_no_tears | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判有无「泪珠滚落」并要求写成湿光带 catchlight；act_no_pity_signs 不含落泪 |
| 9 | act_au_split | ✓ | ✓ | ✓ | ✗ act_au_split | 旧⊃新 | 不收 | 主库同 id 已判 AU 只挂眉眼颊、唇颌零码，本条未增判准 |
| 10 | act_four_layers | ✓ | ✓ | ✓ | ✗ act_four_layer_dynamics | — | 不收 | 与旧条四层面（主动件/稳定件/补偿件/不自主反应）判准逐字相同，同稿同结论 |
| 11 | act_youth_clash | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判冲撞镜是否按 AU1 委屈写而非 AU4 暴怒；act_emotion_arc 判四味与起落，落点不同 |
| 12 | cam_shot_lens | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判景别↔焦段配对（特写配 24mm 即不过）；sb_camera_five 只判距离↔景别 |
| 13 | cam_dof_by_shot | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判对话镜 F1.4-2.8、大全景 F8；style_live_action_lock 只锁全局浅景深，不按镜分配 |
| 14 | cam_optics_physical | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判是否写出「压缩」的可见结果；cam_angle_content_lock 只判角度词，对象不同 |
| 15 | cam_anamorphic_no_repeat | ✓ | ✗ | ✓ | ✓ — | — | 不收 | STYLE LOCK 已全局锁定 anamorphic，删掉只少一句冗余，输出不变 |
| 16 | cam_move_vocab | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判是否用词表标准写法；cam_motion 判起终点幅度，cam_movement_natural_phrase 判自然句 |
| 17 | cam_bezier_arc | ✓ | ✗ | ✓ | ✓ — | — | 不收 | 弧线与 0.8s 缓停属观感偏好，删掉后仍能出可用镜头，无穿帮或说不清 |
| 18 | cam_peering_occluder | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判遮挡物是否写实物（半开的门板边缘）；comp_three_layers 判三层是否成立 |
| 19 | cam_fpv_open_only | ✓ | ✓ | ✓ | ✓ — | — | 收 | 判狭窄空间有无 FPV 俯冲；fail_hint 给改 Steadicam Tracking 的可照改替换 |
| 20 | sb_composition_named | ✓ | ✗ | ✓ | ✓ — | — | 不收 | 只要求贴一个构图法则标签，标签不落地，删掉后机位与构图正文不变 |

收 10 ／ 不收 10

【下一步】结果需人审；确认后转成 yaml 片段交 apply（--dry-run 先看）。
