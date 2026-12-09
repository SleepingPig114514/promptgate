（本批 20 条 / 总 38 条）

# 需求单 t04 · 逐条条款复核（可判性 / 防废性 / 改法可执行 / 同判法）

> 用途：入库前的最后一道人替。判的是**这条条款值不值得入库**，不是它读起来像不像条款。
> 只给「收 / 不收」，不入库、不改条款；入库与否由 apply 按本表决定。

## 任务

对下面每一条候选 yaml 条款，逐条判四项，给出「收 / 不收」。

- 判的是这一条本身能不能用，不是它和别条合起来够不够。
- 一条只判自己；四条全 ✓ 才 `收`，任一项 ✗ 即 `不收`。

## 输入

- 候选条款：20 条（yaml 全文，含 `id` / `scope` / `name` / `layer` / `source` / `ask` / `fail_hint`）

```yaml
- id: sp_distance_specify
  scope: 空间
  name: 同框角色写具体距离与朝向
  layer: L1
  source: skills/ksrsdv7/references/camera_language.md:183「转成正文时用具体空间关系："甲距乙 2m，丙在甲身后1.5m被部分遮挡"」
  ask: |
    画面里出现两人及以上同框、或关键道具摆在特定表面时，正文是否用「A 距 B 几米」「C 在 A 身后几米被部分遮挡」这类带数值和方位的空间关系句写明位置，而不是只写「站在一起」「围在旁边」？
  fail_hint: |
    把「两人站在一起」改成「甲距乙 2m，丙在甲身后 1.5m，被门框遮住半个肩膀」。

- id: sp_walking_direction
  scope: 空间
  name: 行进方向全程同向不反向
  layer: L1
  source: skills/ksrsdv7/references/camera_language.md:138「行进方向全程同向连续（穿门/对话/走去不反向掉头）」
  ask: |
    同一场景里角色穿门、走动、走去的连续镜，行进方向是否全程同向——不出现上一镜向左走、下一镜向右走或中途掉头？
  fail_hint: |
    把反向的下一镜改成与上一镜同向，或补一句「她保持原方向继续朝门口走」。

- id: sp_geo_block
  scope: 空间
  name: 地板GEO块每镜同文粘贴
  layer: L1
  source: skills/ksrsdv7/references/camera_language.md:184「场景级地板用GEO块（地标+米数+机位侧，写一次每镜粘贴——SKILL.md分段CLIP铁律三，模板见v8_template.md）」
  ask: |
    需要交代空间关系的镜，是否每镜都带着同一份 GEO 块（地标 + 米数 + 机位在哪一侧），且各镜之间的地标名称与米数完全一致？
  fail_hint: |
    给缺 GEO 的镜补上与首镜同文的「门在画面左侧 3m，机位在走廊南侧」一句。

- id: sp_looking_room
  scope: 空间
  name: 主体视线方向留白
  layer: L1
  source: skills/ksrsdv7/references/camera_language.md:137「主体视线方向留白（looking room）」
  ask: |
    人物看向画面某一侧时，那一侧是否留出了可容纳视线的空白（约三分之一画幅），而不是鼻尖或额头顶到画框边缘？
  fail_hint: |
    把人物挪到画面反侧三分线，让他脸朝向的一侧留出约三分之一画幅空白。

- id: act_emotion_chain
  scope: 演出
  name: 情绪转折写出过渡动作
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:88「每拍从前一拍长出来，过渡过程写进正文」
  ask: |
    情绪转折的每一拍，是否写出了从上一拍延续过来的过渡动作（如「抬着的眉没有落，单侧嘴角才提起来」），而不是两个表情直接并列跳变？
  fail_hint: |
    把「他先皱眉，然后笑了」改成「眉头还抬着没落下，单侧嘴角才慢慢提起来」。

- id: act_listener_react
  scope: 演出
  name: 倾听者脸部有反应
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:88「一方说话时另一方在听在反应，倾听者的脸不空转」
  ask: |
    对话镜里一方开口时，倾听者的脸是否有可见反应（眼神移动、眉动、呼吸、头部微动至少一项），而不是全程静止空转？
  fail_hint: |
    给倾听者加一句「听到这句时他眨眼停了一拍，视线从对方眼睛移到嘴角」。

- id: act_no_lip_press
  scope: 演出
  name: 亚洲角色禁抿嘴与唇挤压
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:89「亚洲角色禁AU24/23及唇挤压描写」
  ask: |
    亚洲角色忍话、克制的镜，是否避开了「抿嘴」「嘴唇挤压」「AU24」「AU23」这类写法，改用喉咙咽一下、喉结滚动、下颌绷紧或视线移开？
  fail_hint: |
    把「他抿了抿嘴」改成「他喉咙咽了一下，下颌绷紧，视线移向窗外」。

- id: act_no_tears
  scope: 演出
  name: 悲伤默认不落泪
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:90「眼里湿光带catchlight，永不溢出」
  ask: |
    剧本没有明确要求落泪的悲伤镜，是否写成眼里一层湿光带 catchlight 而不溢出，正文没有出现「泪珠滚落」「泪水流下脸颊」？
  fail_hint: |
    把「泪水顺着脸颊滑下」改成「眼里一层湿光，catchlight 挂在瞳仁上，始终没有溢出」。

- id: act_au_split
  scope: 演出
  name: 台词镜AU只管眉眼颊
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:91「AU只管眉/眼/颊，唇/颌让位给lip-sync音素」
  ask: |
    带台词的镜里，AU 是否只作用在眉、眼、颊，唇与下颌是否留给 lip-sync 音素（同一镜内没有再用 AU 描述嘴形或下颌位移）？
  fail_hint: |
    把「AU25 嘴角下拉说出台词」改成「眉压低、眼尾收紧，唇形随台词音素变化」。

- id: act_four_layers
  scope: 演出
  name: 每个动作写全四层面
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:109「每个动作写全四层面：主动件（做什么）+稳定件（身体哪个部位在支撑）+补偿件（哪个部位被动跟随）+不自主反应（呼吸/眨眼/微颤）」
  ask: |
    每个表演动作是否写全四层面——主动件（谁做什么）、稳定件（身体哪部分在支撑）、补偿件（哪个部位被动跟随）、不自主反应（呼吸/眨眼/微颤）？
  fail_hint: |
    给「他伸手拿杯子」补上支撑与跟随：「肩胛下沉稳住上身，袖口随前臂荡了一下，呼吸浅了半拍」。

- id: act_youth_clash
  scope: 演出
  name: 少年冲撞戏用AU1哭相
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:107「哭腔委屈底色（AU1哭相，非AU4怒相）」
  ask: |
    少年第一次冲撞长辈的镜，脸是否按 AU1 哭相写（委屈底色），而不是按 AU4 怒相写成暴怒爆发？
  fail_hint: |
    把「AU4 怒相、吼出来」改成「AU1 哭相，声音在同一次气口里从低到略高，憋出来的第一声」。

- id: cam_shot_lens
  scope: 镜头
  name: 景别与焦段对应
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:11-12「| 中景 | Medium Shot (MS) | 对话/动作主体 | 50mm |」、「| 中近景 | Medium Close-Up (MCU) | 对话主力/情绪推进 | 50-85mm |」
  ask: |
    每个镜头标注的景别是否配了对应焦段（中景 50mm、中近景 50-85mm、特写 85-100mm、大全景 24-35mm），没有出现「特写配 24mm」这类错配？
  fail_hint: |
    把「24mm 特写」改成「85mm 特写」，或把景别改回大全景。

- id: cam_dof_by_shot
  scope: 镜头
  name: 浅景深与深焦按景别分配
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:17「浅景深（对话/情绪镜头）：F1.4-F2.8；深焦（大全景/空间交代）：F8+全画面清晰」
  ask: |
    对话与情绪镜是否标了浅景深（F1.4-F2.8），大全景与空间交代镜是否标了深焦（F8 以上、前后景全清晰）？
  fail_hint: |
    给对话特写补「浅景深 F2.0，背景虚化」，给大全景补「深焦 F8，前后景全清晰」。

- id: cam_optics_physical
  scope: 光学
  name: 光学效果落到物理事实句
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:28「长焦镜正文写"背景人群与主体几乎贴在同一平面"」
  ask: |
    用了长焦压缩、广角畸变、移轴、鱼眼等光学效果的镜，正文是否写出了对应的物理可见结果（如「背景人群与主体几乎贴在同一平面」），而不是只写效果术语？
  fail_hint: |
    把「Telephoto Compression」改成「背景人群与主体几乎贴在同一平面，人和人叠成一层」。

- id: cam_anamorphic_no_repeat
  scope: 光学
  name: anamorphic全局属性不逐镜重述
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:28「anamorphic已在STYLE LOCK④全局锁定（oval bokeh+horizontal lens flare），正文不重复声明，只在特定镜写光晕事件」
  ask: |
    正文是否没有逐镜重复声明 anamorphic 的全局属性（oval bokeh、horizontal lens flare），而只在需要的那一镜写光晕事件？
  fail_hint: |
    删掉各镜重复的「anamorphic, oval bokeh」，只在该镜保留「一道横向光晕从画面左侧扫过」。

- id: cam_move_vocab
  scope: 运镜
  name: 运镜用标准英文词表写法
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:30-32「运镜英文词表（正文用词标准化）」、「固定带呼吸感：Handheld Camera with natural breathing motion」
  ask: |
    运镜是否用词表里的标准英文写法（Handheld Camera with natural breathing motion、Steadicam Tracking、slow push-in、rack focus from A to B 等），没有自造运镜名或中英混写？
  fail_hint: |
    把「镜头慢慢往前挪一点点」改成「slow push-in」。

- id: cam_bezier_arc
  scope: 运镜
  name: 长镜头走弧线带呼吸停顿
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:41「贝塞尔弧线长镜头：镜头沿柔和弧线匀速过渡，中间设呼吸停顿（0.5-1s缓停）——禁机械直线匀速」
  ask: |
    长镜头运镜是否写成沿柔和弧线匀速过渡、并在中途设 0.5-1s 呼吸停顿，而不是机械直线匀速？
  fail_hint: |
    把「镜头直线匀速推过走廊」改成「镜头沿柔和弧线匀速过渡，中段缓停 0.8s 再续」。

- id: cam_peering_occluder
  scope: 运镜
  name: 窥视镜前景遮挡写实物
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:48「前景遮挡物必须写实物（"半开的门板边缘""人群肩头的缝隙"）」
  ask: |
    窥视镜头的前景遮挡物是否写成具体实物（半开的门板边缘、人群肩头的缝隙、柱侧），而不是笼统的「前景有遮挡」？
  fail_hint: |
    把「前景遮挡构图」改成「前景是半开的门板边缘，遮住画面左侧三分之一」。

- id: cam_fpv_open_only
  scope: 运镜
  name: FPV俯冲仅限开阔场景
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:47「仅开阔场景用；狭窄空间易穿帮」
  ask: |
    FPV 俯冲镜是否只出现在开阔场景，走廊、室内、缝隙这类狭窄空间里没有使用高速掠地俯冲？
  fail_hint: |
    把狭窄巷内的 FPV 俯冲改成 Steadicam Tracking 跟拍。

- id: sb_composition_named
  scope: 分镜
  name: 每镜注明一个构图法则
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:122「构图法则（每镜注明一个）」
  ask: |
    每个镜头是否都注明了一个构图法则（三分法、黄金比例、对角线、引导线、中心、荷兰角、对称、单点透视、负空间、框中框等）？
  fail_hint: |
    给没标构图的镜补一行「构图：Leading Lines，地砖缝引向门口」。
```

- 现有判据：284 条（`id` / `name` / `ask` 全文；用于第 4 项「同判法」比对）

- id: `sp_model_consistent`（主库）
  - name：空间摆位是否自洽
  - ask：从 subject_definitions 与正文提取空间信息，判断： ① 场上到底有几个人/物？各自在哪（桌子哪一边、谁在谁的左手边）？ ② 各自朝哪（面朝对方／面朝桌子／侧身）？ ③ 姿态与身高（坐着／站着；坐下时头顶约 1.25 米、站着约 1.7 米）？ ④ 道具在谁手边、在桌面哪一侧？ ⑤ 前后段之间人的位置有没有莫名移动？ 有矛盾或缺失就指出具体冲突。
- id: `sp_scheduling`（主库）
  - name：俯视空间演算与调度图
  - ask：把这一镜当成俯视图来看，判断六要素齐不齐： ① 场景框：这个空间有没有边界（桌子多长、房间多大）？ ② 人物走位：从镜开到哪里、做了什么位移？ ③ 机位位置：机位在这个俯视图的哪个位置、朝哪？ ④ 灯位：主光从哪个方向来？ ⑤ 轴线：两人的关系线在哪、机位在线的哪一侧？ ⑥ 标尺：有没有可供参照的尺寸（人、桌椅、杯盘）？ 缺哪项指出。若正文完全没建立空间，判不通过。
- id: `sp_frame_declare`（主库）
  - name：谁在画框内
  - ask：本镜的机位能拍到谁？正文有没有说清「谁在画框内、谁在画外」？ 画框内的角色是否写明位置（frame left / frame right / centre）？ 画外的角色是否明确标注 out of frame？ 一个角色既没说在画内也没说在画外，判不通过（模型会自己决定谁入画）。
- id: `sp_read_shot`（主库）
  - name：机位能拍到谁（按焦段与距离算）
  - ask：读上游上下文「【脚本已算好的机位数字】」段里本镜的画框高度区间与覆盖米数（geo_check/calc_fov 实算），用它判：稿子里写到的**关键动作与关键物**（手、筷子、碗沿、道具、接触点、脚）的高度是否落在该区间内。 **不判主体是否完整、不判构图居中、不判头顶切不切框——裁切与主体出画是允许的，错的只有机位与角度。** 判不通过时引用脚本给的区间原文数字（例：「画框 0.279–1.667 m，正文写脚在 0 m」）。脚本没给该镜数字就写「脚本未提供」。
- id: `sp_light_by_use`（主库）
  - name：光线陈设按使用状态写
  - ask：有人天天在用的空间，提示词是否照实写亮、写满（仪器亮着、桌上堆零件与空杯），而不是默认写成暗、空、静？
- id: `sp_atmosphere_answerable`（主库）
  - name：氛围句须能回答谁在用
  - ask：每一处写灯、灰、空、静的氛围句，是否都能回答「这个空间现在是谁在用、用成什么样」；答不出的那句是否已删掉？
- id: `sp_society_not_wasteland`（主库）
  - name：社会逝气不写成废墟
  - ask：表现「社会没了生气」时，提示词是否落成了废墟、醉汉、「人生没希望」这类悲苦景象，而不是「普遍的无聊与满足、不悲不苦」？
- id: `sp_i2va_spatial_consistency`（主库）
  - name：首帧空间关系全段保持一致
  - ask：I2VA 后续镜头中，主体的左右站位、前后层次、遮挡关系以及关键道具位置是否与 `<Picture 1>` 首帧保持一致？
- id: `sp_relation_state`（主库）
  - name：限制动作空间的关系写成贯穿可见状态
  - ask：限制动作空间的已确认关系，是否被写成贯穿全镜的正向可见状态，而不是只在开头提一次、或只用否定句禁止？
- id: `geo_no_teleport`（主库）
  - name：镜内不瞬移不形变
  - ask：镜内人物或道具是否没有发生无过程的瞬移、位置跳变或形变？
- id: `sp_space_endgame`（主库）
  - name：空间终局前置
  - ask：空间与站位声明第一句是否声明本条终局站位（谁在画面左、谁在画面右），并注明持续到结尾？
- id: `sp_prop_lifecycle`（主库）
  - name：道具连续块声明一生
  - ask：跨镜道具有生命周期时，站位声明内是否独立一段声明其一生（拿起、放下、点燃、吹灭），正文各镜只写状态变化？
- id: `sp_no_vague_position`（主库）
  - name：站位写死侧距朝向
  - ask：站位是否写死哪侧、距谁几步、朝向，且零旁边、附近、身后？
- id: `sp_orbit_absolute`（主库）
  - name：环绕运镜用绝对几何定位
  - ask：环绕运镜里人物定位是否用绝对几何（两人分立桌子长边两侧）加画面方位写死，而不是箱前侧、箱后侧这类相对参照？
- id: `sp_position_handoff`（主库）
  - name：跨条站位声明承接末态
  - ask：每条分段 CLIP 的空间与站位声明是否承接上条末态，且只写本条出镜或影响画面的角色？
- id: `geo_block`（主库）
  - name：GEO块只写场所不写人
  - ask：GEO 块是否只写场所不写人，包含地标物清单、镜头视角左右关系、机位站哪侧、180°轴线、背光方向，并每镜原样粘贴？
- id: `geo_landmark_meters`（主库）
  - name：位置用地标加米数
  - ask：位置是否用地标加米数（在祭坛、三米外），且每镜切完重新报谁站哪看哪？
- id: `act_motive_legible`（主库）
  - name：行为动机要可读
  - ask：这一段里每个角色的核心行为，动机/态度有没有落成可指认的可见信号—— 脸（表情变化）、眼（看对方/看手里的东西/看向画外某物）、手（活停不停、快慢）、 节奏（谁先谁后、停在哪一拍）？ 判据：观众能不能从画面指出「他为什么这么做」「他对面那个人是什么态度」。 只有纯动作（伸手/夹走/放下/夹菜），没有任何态度信号，判不通过，并指出缺哪一类信号。 景别远到看不清脸和眼时，按手、节奏、先后判断。
- id: `act_beat_link`（主库）
  - name：相邻拍要接得上（因果/回应）
  - ask：相邻两拍，后一拍是否由前一拍引起或回应（他这么做了，所以对方那样反应）？ 还是两件事各自成立、硬接在一起、中间没有由上一拍长出来的过渡？ 例：A 抢了肉，B 的下一拍若是「眼睛跟着肉走／手护住盘」＝有连接； 若 B 只是「继续吃／没反应」＝两拍断了。 判不通过时，指出断在哪两拍之间、缺哪种回应。
- id: `act_objective_stakes`（主库）
  - name：每个角色的目标与赌注
  - ask：这一段里，每个在场角色的「目标」能不能用动词说出来（让他给肉/让他领情/让他难堪）？ 目标只能用情绪词（生气/紧张/尴尬）替代的，判不通过。 「赌注」——他得不到会怎样？赌注吓不到角色的（无所谓得到不得到），判不通过。 两个都读不出的，说明这段没有戏剧目标，只有动作。
- id: `act_subtext`（主库）
  - name：台词与身体要偏离（潜台词）
  - ask：这一段里，台词的表面意思，和角色此刻的注意力/身体落点，是否一致到"说啥做啥"？ 说「赶紧吃」身体就真的殷勤夹菜、脸上也全是热情——表里焊死、没有潜台词，判不通过。 合格：台词说A，眼睛/身体在B（嘴说客套、手在护盘；嘴上催、眼神在掂量）。 纯动作戏（本段无台词）判「不适用」。
- id: `act_body_rhythm_open`（主库）
  - name：身体节奏与开放度（补齐四参数）
  - ask：这一段除了重心与呼吸，有没有写： ① 节奏——紧张（快碎）还是控制（慢省）？最危险的人往往动得最少。 ② 开放度——敞开（不设防/示威）还是收拢（防御/隐瞒）？手臂躯干是开是关。 两项都没写的判不通过（只写了重心呼吸不算齐）。 景别远到看不出躯干开合时，只查节奏。
- id: `act_action_quantified`（主库）
  - name：动作必须可量化
  - ask：逐个动作检查：是否写清「方向、幅度、落点」三项？ 方向＝朝哪（palm-up / to frame right / toward the plate） 幅度＝多少（30 cm / one full turn / a hand's width） 落点＝停在哪（stops at the rim / lands on the table edge） 只写「turns palm-up」「taps once」这类没有幅度与落点的，判不通过。
- id: `act_no_lip_press`（主库）
  - name：禁抿嘴
  - ask：技能原文（acting_craft.md:63 / ksrsdv7:258）：「抿嘴——任何角色、任何镜、任何层面都不用这个动作」；「亚洲角色禁 AU24/23 及抿嘴/双唇压成一线/嘴唇抿了一下类唇挤压描写」。 判：正文有没有写**主动挤压嘴唇**的表情动作（无论用哪种语言表述，按语义判，不要只对字面）。 **不算**：描述「没说话」的状态句（the lips stay closed / the mouth closed / the jaw still / 嘴唇静止 / 颌闭合在听）——这些是闭嘴上事实，必须写。 判定依据只看一件事：这个动作是在挤嘴唇（表情），还是在说明不说话（状态）。挤压即不通过，并引原句。 **中文原文命中＝直接看重**：正文里若出现「抿嘴／双唇压成一线／嘴唇抿了一下」，一律视为命中，必须引原句并说明它是挤压还是状态，不许因为它是中文就跳过。英文按语义判：presses / purses / tightens / bites 嘴唇这类写法同样算挤压。
- id: `act_interrupt_break`（主库）
  - name：被打断时手里的动作停半空
  - ask：本段有没有「一方说话被另一方打断」？如果有：被打断者的身体动作必须停在半空 （hand halts half way / freezes mid-motion），不能「话停了活还继续」。 如果只是听着、手里本来没在做事，判「不适用」。
- id: `act_reaction_timing`（主库）
  - name：反应不早于对方台词后半
  - ask：一个角色说完，另一个才反应。检查：听者的反应（抬眼／停手／转头）是否落在 说话人的台词后半或说完之后？反应写在对方开口之前，判不通过。 镜头只拍听者、说话人在画外时，按画外声音的先后判断。
- id: `act_eye_life`（主库）
  - name：眼睛要有任务
  - ask：画面里能看清眼睛的角色，眼睛是否有明确去处（看对方／看手里的东西／看向画外某物）？ 只写「看着」「眼神」而不给具体落点，判不通过。 景别是 MLS 及以上（人很小）时判「不适用」。
- id: `act_body_weight`（主库）
  - name：身体重心与呼吸
  - ask：姿态是否写清重心（压在哪个脚／靠在椅背／身体前倾多少）与呼吸（深吸／屏住／松一口气）？ 只有「坐着」「站着」这类无重心描述的姿态，判不通过。 景别 MCU 及以上才要求；远景观不到重心时判「不适用」。
- id: `act_emotion_physical`（主库）
  - name：情绪必须物理分解
  - ask：检查正文有没有直接写情绪词（nervous / awkward / embarrassed / happy / sad / angry / tense / 紧张 / 尴尬 / 高兴 / 生气）。 情绪必须落到可拍的物理事实：呼吸、重心、手指、下颌、视线。 有情绪词而无对应物理动作的，判不通过，并指出该换成什么物理事实。
- id: `act_listener_reaction`（主库）
  - name：倾听者要有反应
  - ask：一段台词进行中，画内的听者是否有可见反应（点头／视线移动／身体微调／呼吸变化）？ 听者全程只有「坐着／站着」而无任何反应，判不通过。 只说「听着」「沉默」不算反应。
- id: `act_expression_transition`（主库）
  - name：表情连续过渡
  - ask：表情是否写成连续过渡（从 A 变到 B，中间有过程），而不是直接给结果（她笑了／她皱眉）？ 是否只钉了 1-2 个关键动作单元（AU）而非冻结成一句静态描述？ 「她露出微笑」这类从零直接到满的，判不通过。
- id: `act_emotion_arc`（主库）
  - name：情绪节奏与四味
  - ask：这一段有没有情绪起落（不是一条平线）？判断： ① 情绪四味（喜/怒/哀/惧 或对应变体）里这一段主要给的是哪一味？给得出吗？ ② 情绪有没有递进或反转（不能从头到尾同一个调）？ ③ 该克制的地方有没有过度煽情（防悲情化：人在硬撑时不会哭天抢地）？ 一条平线、或情绪与情境不符，判不通过。
- id: `act_tactic_monotony`（主库）
  - name：单调战术（每 2-4 拍换战术）
  - ask：这一段里人物的「战术」变过吗？ 战术＝他为了达到目的做的事（施压／哄／羞辱／恳求／激怒／退让） 判据：整段只用一种手段（从头到尾都在施压，或从头到尾都在恳求）→ 判不通过。 要有换：先施压，被顶回来，改成退让——观众才看到「他在想」。
- id: `act_gesture_illustration`（主库）
  - name：手势不能只是复制词义
  - ask：检查手势：说「这边」就指这边、说「大」就摊开双手——这是手势在复制词义，判不通过。 合格的手势是下面三者之一： ① 手势先于思想（想到之前手已经动了） ② 手势与说出的话矛盾（嘴上说没事，手在收东西） ③ 这一拍根本没有手势
- id: `act_threat_telegraph`（主库）
  - name：威胁不能预告
  - ask：这一段有暴力或威胁吗？如果有，检查它是不是被「预告」了： 即将动手前写「眯起眼」「停顿一下」「慢慢转过身」「沉下脸」——判不通过。 正确写法：威胁是平淡的，暴力没有预告（话说完就来了，或者说完就走）。
- id: `act_dead_pause`（主库）
  - name：死停顿
  - ask：这一段有停顿吗？如果有，停顿里有没有事？ 合格：停顿里在评估（在掂量）／在决定（快要做出来了）／在拒答（话到嘴边咽回去） 不合格：写「停了一下」「沉默片刻」，里面什么也没发生——那是空洞，判不通过。
- id: `method_moment`（主库）
  - name：拍「刚刚」，不拍「正在」
  - ask：检查这一段写的是「正在」还是「刚刚」： · 差：她站着 / 两人对峙 / 他说话 · 好：她刚刚停下脚步 / 两根竹子缓慢回弹，下一秒必然相撞 / 他话说到一半停住 Anticipation（还没发生）比 Action（正在发生）更有张力——箭没射出、剑没相撞、 人物还没转身时，观众大脑会自动补全下一秒。 如果整段全是「正在」的状态描写，没有「刚刚」或「将发未发」的瞬间，判不通过。
- id: `method_attention`（主库）
  - name：注意力指向 = 故事方向
  - ask：找出画面里主体的注意力落点（眼睛/头朝向看哪里），判断它指向哪个故事： 看远方＝等待｜看天空＝向往｜看手中之物＝回忆｜看另一个人＝关系/对峙 看地面＝疲惫/失落/沉思｜闭眼＝承受｜看镜头＝禁止（立刻变写真） 判断： ① 有没有写出注意力落点（不是「看着」，是看向什么）？ ② 这个落点有没有指向本段要讲的事？ ③ 有没有违反「人物永远不注意摄影机」（除非故意打破第四面墙）？
- id: `method_distance`（主库）
  - name：距离即戏剧（用米写）
  - ask：检查人物之间的距离有没有写、写了多少米： 亲密 <0.5m（爱或暴力，不请自入＝侵略） 个人 0.5–1.2m（信任） 社交 1.2–3.5m（事务/戒备） 公共 3.5m+（疏离） 要求： ① 有没有用具体距离写两人的关系（不是「很近」「有点远」）？ ② 距离有没有变化（距离变化＝拍变化，「他从3米外绕到桌前，停在离她半步」）？ ③ 如果本段有距离变化却没写出来，判不通过。 单人镜或本段无人物关系时判「不适用」。
- id: `method_status`（主库）
  - name：Status 是做的不是身份的
  - ask：判断这一段有没有用动作表现地位关系（不是靠台词说「我是老板」）： 高 status 动作：头不动／动作慢／注视长／答前停顿／占空间／碰别人的东西 低 status 动作：小动作多／自摸头发／碎语／填充笑 最关键的是 status 断裂：老板露一秒怕、下属突然不笑了——断裂点＝镜头该给的地方。 判断： ① 有没有写清谁在这场戏里 status 高、谁低？靠什么动作表现？ ② 有没有 status 断裂（更值钱）？ ③ 两人的动作层次是否一致（不能一个克制一个浮夸，除非那正是设计）？ 单人镜或无地位关系时判「不适用」。
- id: `act_business_interrupt`（主库）
  - name：被打断时，手里的活停在半空
  - ask：本段有人被打断／被一句话打断动作时，有没有写**手里正在做的事停在哪**（例：`the chopsticks stop 10 cm below the chin, the food still on them`）？ 技能原文：被打断时手里的活停在半空，是最强的重音。 只写「愣住／停下」而不写手里那件东西停在哪 → 判不通过。
- id: `act_respond_action`（主库）
  - name：旁人搭话主角必给回应动作
  - ask：当有旁人向主角搭话时，提示词是否给主角写了可见的回应动作（抬眼、笑、举杯、点头等），而不是只写成「没抬头、应了一声」这类孤傲反应？
- id: `act_no_pity_signs`（主库）
  - name：删除心凉类同情符号
  - ask：提示词里是否出现了「心凉」类默认符号（叹气、凉掉的茶、勉强扯出的笑等）用来博取观众同情？
- id: `act_no_rally_gestures`（主库）
  - name：不用振作仪式动作
  - ask：提示词是否用「振作」类仪式动作（拍脸、深呼吸、攥拳、重新打开仪器）来表现主角的坚持？
- id: `act_care_before_ask`（主库）
  - name：照顾放在对方开口之前
  - ask：体现照顾的道具动作（提前温好的茶、多摆一副碗筷、备好的椅子）是否都发生在对方开口之前，且没有附加一句解释？
- id: `act_comedy_is_performance`（主库）
  - name：笑点落在演出层
  - ask：这一拍的笑点，把台词全部抽掉后还笑得出来吗（即笑点靠表演与调度，而非只靠台词说出来）？
- id: `act_favor_detail_not_stated`（主库）
  - name：偏爱用微动作不点破
  - ask：表现「他对她不一样」是否只用同一动作的两处细节不同（杯把朝向、多放一块点心）来体现，而没有用台词或音乐点破（这个差别不能被另一个角色说破）？
- id: `act_expression_independent`（主库）
  - name：删表情后戏仍成立
  - ask：把主角的所有表情删掉后，这场戏还成立吗（成立说明动作已承担叙事，不成立说明在靠表情解释情绪）？
- id: `act_child_nature_corrected`（主库）
  - name：小孩留天性再被按回
  - ask：小孩身上是否留了一点天性，并让现实把它按回去（被纠正、被改口、被拽回来），且不加解释？
- id: `act_action_density_per_shot`（主库）
  - name：每镜至少两到三个可观测动作
  - ask：打斗与高燃段落的每个镜头，是否至少包含 2–3 个可观测动作或状态变化，而没有留白让模型降速成慢动作？
- id: `act_start_end`（主库）
  - name：可见起点与可验证终点
  - ask：可复制正文是否从一个可见的起点开始，并在一个可被画面验证的终点结束？
- id: `act_full_arc`（主库）
  - name：完整实现起点动作终点
  - ask：可复制正文是否完整实现分镜的“起点→唯一动作→终点”，且交接、换手、道具落位都在本镜内完成、没有省略到下一镜？
- id: `act_hand_prop`（主库）
  - name：双手与持物状态在镜内转换
  - ask：人物、双手和持物的状态转换是否都在本镜内写出（持物在谁手里、双手空满如何变化），而不是留给下一镜？
- id: `act_beat_detail`（主库）
  - name：动作含触发接触落点
  - ask：唯一动作是否写明触发、接触、落点三个节点？
- id: `act_specificity`（主库）
  - name：动作六要素明确
  - ask：动作是否明确写出主体、动作对象、方向、幅度、速度和先后关系六项？
- id: `act_breath_blink`（主库）
  - name：角色有不自主呼吸眨眼
  - ask：每个出镜角色是否写有呼吸、眨眼或微晃等不自主反应？
- id: `act_motion_weight`（主库）
  - name：运动有惯性和重量
  - ask：是否逐项写明人物运动的惯性、重量，以及布料随质量与空气阻力的运动？
- id: `act_no_frozen_au`（主库）
  - name：AU码后接事件去向
  - ask：AU 码后是否接事件去向（头微仰、手收回膝上），没有眉毛钉在这个高度、眉间一直锁着等冻结句？
- id: `act_four_layer_dynamics`（主库）
  - name：全身动力学四层面
  - ask：每个动作是否写全主动件、稳定件、补偿件、不自主反应四层面？
- id: `act_group_stagger`（主库）
  - name：群体反应错峰时序
  - ask：群体反应是否写出错峰时序（甲先转头、0.4s 后乙、再 0.4s 丙），而不是全体同步？
- id: `act_au_split`（主库）
  - name：嘴说词眼演戏
  - ask：带台词的 beat 里，AU 是否只挂眉、眼、颊，唇、颌零码（12/15 只做表达性覆盖）？
- id: `act_no_standing`（主库）
  - name：角色无站桩A-pose
  - ask：每个角色每个时段是否都有动作动词，没有站桩或 A-pose？
- id: `act_no_static_pose`（主库）
  - name：持续姿势不超两秒
  - ask：持续姿势是否没有超过 2 秒，超过时是否写成动作循环？
- id: `act_verb_intensity`（主库）
  - name：动词强度分级
  - ask：动词强度是否分级准确（跑不等于快步走），没有用弱动词代替强动作？
- id: `act_no_edge_exit`（主库）
  - name：结尾朝镜头走来黑掉
  - ask：角色结尾是否朝镜头走来后黑掉，而不是走向画面边缘的门口或巷口？
- id: `voice_timbre_7`（主库）
  - name：音色 7 项
  - ask：检查台词的音色描述是否覆盖七项：① 年龄 ② 性别 ③ 是否画内 ④ 音高 ⑤ 音色质感 ⑥ 语速 ⑦ 口音。逐项判「有／无」并引原句，缺项列出缺哪几项。 并判断：这套音色是否贴合人物身份（孩子不会用中年低音）。 本条特有：若已挂参考音频 `<Audio N>`，音色以音频为准，文字只补语气与「是否画内」，不要自造与音频冲突的年龄／音高细节；同时确认 `<Audio N>` 已绑到具体说话人。
- id: `voice_dialogue_fit`（主库）
  - name：台词贴不贴人物
  - ask：逐个说话人判断：这段台词是否像这个人会说的话？ ① 用词与身份相符 ② 话里有没有潜台词 ③ 有没有该说而没说的 ④ 与说话人此前的行为是否一致 ⑤ 台词之间有没有接上（问句要有答）
- id: `voice_sentence_end`（主库）
  - name：句尾走向
  - ask：每一句台词都必须交代句尾往哪走： 往下掉（falls at the end）＝陈述、认命、压住情绪 往上抬（lifts at the end）＝疑问、不服、挑事 平着收（flat at the end）＝冷淡、机械 全篇没有一句交代句尾走向，判不通过。逐句检查，指出哪句缺。 注意：「lands」这类节奏词不能替代句尾走向。
- id: `voice_breath`（主库）
  - name：气口
  - ask：台词之间有没有留气口？检查是否写了：说话前吸一口气／说完后停一拍／两句之间留空。 完全没有气口描述，判不通过。注意：写了 talks without a break 这类「不停顿」是反向的，也判不通过。
- id: `voice_three_beats`（主库）
  - name：对白三拍
  - ask：每句关键台词是否写全三拍： 开口前（pre-line：吞咽／吸气／舔唇／姿态准备） 说话中（during：重音落在哪个词＋走什么物理通道——鼻孔／瞳孔／声调） 说完后（post-line：0.5 秒锁凝或屏息，再释放） 三拍须写全；只有单句 2 秒内的超短镜头可只写两拍，但开口前的准备与说完后的收束不能同时缺。只有台词本体而无前后的，判不通过。
- id: `voice_jcut`（主库）
  - name：跨切声音延续（J-Cut）
  - ask：画面切了，声音有没有跨切延续？检查： ① 有没有一处声音从前一镜延续到后一镜（画外声先到／画内声拖过去）？ ② 台词归属有没有双绑定（这句是谁说的、他当时在画内还是画外）？ ③ 段边界与镜切点是不是对齐的？ 全段没有任何跨切设计判「不适用」；有但不写清归属的判不通过。
- id: `voice_quiet_threat`（主库）
  - name：最轻的声音说最狠的话
  - ask：检查台词音量与内容的匹配： ① 最有杀伤力的话，是不是用最轻的声音说的？（喊叫是弱者的货币） ② 有没有把该压住的话写成喊出来的？ ③ 停顿有没有被当成「洞」来填（真正的停顿里应该有事：评估／决定／拒答）？ 如果全篇台词音量都一个档，或把狠话写成吼，判不通过。
- id: `voice_silent_mouth`（主库）
  - name：无台词者写正嘴状态
  - ask：画内有几个会说话的人？其中谁在这段没有台词？ 没有台词但在画内的人，必须写了**看得见的嘴部状态**（lips stay closed / mouth closed / jaw still / 嘴唇静止 / 颌闭合在听）。 **以下写法一律不算，出现这些而别无其他，直接判不通过**： does not speak / no sound / says nothing / silent / 不说话 / 没说话 / 沉默 / does not open the mouth。 理由：这些是「否定」，模型不执行否定；它要的是正面描述那张嘴在做什么。 如果画面里只有一个人形主体，判「不适用」。
- id: `voice_offscreen_lips`（主库）
  - name：画外音时画内那张嘴必须保持闭合
  - ask：本段有没有画外音——说话人在画外或不在这一镜，用 <d> 标了台词？ ① 有：该 <d> 之后，有没有对**画内那个露面的人**写一句看得见的闭嘴事实 （the lips of <Subject N> stay closed through the whole line / 嘴唇闭合 / 下颌不动）？ ② 只写了 does not speak / 不说话 / silent 这类**否定句** → 判不通过（模型不照做否定句）。 ③ 画内有两张及以上脸，却没写清谁在说、谁的嘴闭着 → 判不通过。 ④ 全段没有画外音 → 判「不适用」。 推荐写法只用状态，不用挤压动词：the lips stay closed / the mouth closed / the jaw still。禁止写成 presses the lips / seals the lips（撞禁抿嘴）。
- id: `voice_audio_bind`（主库）
  - name：声线必须绑到说话人（Audio N ↔ Subject N）
  - ask：本段的台词属于谁？ ① 稿里有没有把音色参考绑到这个说话人——写法如 `<Audio 1> is the voice-timbre reference for <Subject 2> (S2).`？ ② 若绑定了，绑的是不是**说这句台词的那个人**（不是画内可见的另一个人）？ 判不通过的两种情况： · 有台词，但**没有任何 `<Audio N>` 指向说这句的人** —— 模型会拿画内可见者的嗓子去念，实测会变成另一个人声线； · 有 `<Audio N>`，但绑的是别的角色。 若本段没有参考音频、只用文字音色描述，判「不适用」，但要求七项音色写全。
- id: `voice_offscreen_mode`（主库）
  - name：画外说话要分清 voiceover 还是现场 off-screen
  - ask：本段有画外台词时，判它属于哪一种，写法对不对： ① **旁白式画外音**（说话人不在这一镜的时空，声音盖在别的画面上）→ 必须写 `says in an off-screen voiceover`，并说明画面里那人嘴唇保持闭合； ② **现场人物在画框之外说话**（人就在这场戏里，只是这一镜没拍到）→ 必须写 `<Subject N> (Sx) speaks from off-screen at frame left / right`，**不许用 voiceover**。 判不通过：该用 ② 却写了 voiceover（成片会出现「人明明在场，声音却像回忆解说」）；该用 ① 却写成本人站在画外；或两种混用。 另外：只写 `the voice comes from out of frame` 这类模糊说法、没有指定上面两种句式之一 → 判不通过。
- id: `voice_silent_no_id`（主库）
  - name：不说一句话的对象不给 (Sx) ID
  - ask：本段所有带 `(Sx)` 的对象，是否真的在这个镜头里发声？ 全程不发声的对象给了 `(Sx)` → 判不通过（等于告诉模型这人要说话）。 多人同时发声才写 `(S1,S2)`。
- id: `voice_scenetrans`（主库）
  - name：台词跨切要写 scenetrans 与音频续接
  - ask：台词是否跨过镜头切口？ 跨切时：切口两侧都要有 `<scenetrans>` 标记，并写明音频续接（`continues seamlessly across the cut` / `carries over from the previous shot`）。 只写一句「carries over the cut」而没有 `<scenetrans>` → 判不通过。
- id: `voice_tone_acoustic`（主库）
  - name：语气写成可听的声学事实（四件各一句）
  - ask：有台词的段，音色句只交代了「这把嗓子什么调」，不算语气。必须四件事各写一句，缺哪件就缺哪种表现： ① **句尾走向**（每句末尾往哪走，如 `each sentence falls flat at the end`）； ② **pre-line**（开口前的物理准备，如 `draws a breath before the first word`）； ③ **during**（重音压在哪个词、走什么通道，如 `the weight lands on the word seven`）； ④ **post-line**（说完停一拍再放开，如 `after the last word the lips stay closed for one beat`）。 只写形容词（情绪饱满、抑扬顿挫、温柔）→ 判不通过：模型不执行形容词，等于没写。
- id: `voice_time_budget`（主库）
  - name：台词按每秒 4–5 汉字核时间预算
  - ask：数一下本段台词总字数，按中文每秒 4–5 字（英文每秒 2.5–3 词）折成秒数，再加上台词期间必须同帧发生的可见动作占用的时间，是否超过段长？ 超了 → 判不通过，并给出该砍到的字数或该拆段的建议。 参考档位：124 帧/5.17 s＝两句短台词（各 15–20 字）＋一组手部动作，或一句长台词；192 帧/8.00 s＝两句台词＋一次两拍互动（入画→抢走→出画）。
- id: `voice_reference_placeholder`（主库）
  - name：参考音频未到要先留占位，不许把声音段留空
  - ask：本段需要参考音频而音频还没到位时，稿里有没有留下**明确的占位与绑定位置**（`<Audio N>` 的位置＋它绑哪个 `<Subject N>`），而不是把声音相关的内容整段留空、或干脆不写音色？ 要求：音色先用文字写全七项，同时在交付说明里预留 `<Audio N>` 位置与替换点；替换时只动 `subject_definitions` 与说话人那一处，不动台词与动作。 把声音段留空 → 判不通过。
- id: `sound_three_layers`（主库）
  - name：声音写三层，不要写成一轨
  - ask：声音是否分三层各自成句：① 环境音（房间底噪、风、雨）② 物理动作音（布料、脚步、器物碰撞）③ 人声（台词、呼吸、非语言人声）？ 把三者混成一句泛泛的「环境很安静，有人在说话」→ 判不通过：模型会只保一层。 **若 `overall_soundscape` 已经分句写全三层（环境音／动作音／人声各自成句），直接判通过**，不许要求把已有内容换个说法再写一遍；只在整段混成一团、某层完全缺失时判不通过。
- id: `voice_one_d_block`（主库）
  - name：一句台词只写一个 <d> 块
  - ask：同一句台词有没有被拆成多个 `<d>` 块（中间插入动作描述、或按词切开）？ 一句台词只允许一个 `<d>` 块，块内只放语言标签＋台词原文；动作写块外。 拆成多块 → 判不通过（模型会当成两句话说，节奏断开）。
- id: `voice_bystander_flat`（主库）
  - name：旁人台词平铺如常
  - ask：旁人的台词是否写得理所当然、像说天气，而不是抱怨、愤慨或冷嘲？
- id: `voice_no_theme_line`（主库）
  - name：不许台词直说主题
  - ask：提示词里是否有角色直接把主题说出来的台词（如「我想出去看看」这类），而不是由动作承担？
- id: `voice_self_mocking_name`（主库）
  - name：专名由说话人先自嘲带出
  - ask：带丧气或庄重感的专名（剧团名、使团名等），是否由说话人自己先笑着带出（如「听着像办丧事的」），而不是一本正经地正面报名号？
- id: `voice_no_exposition_qna`（主库）
  - name：熟人不靠问答解释关系
  - ask：表现两人已很熟时，提示词是否用了「怎么弄的？」「因为……」这类一问一答去解释关系或手艺（且这组问答删掉后戏仍成立）？
- id: `voice_dialogue_from_card`（主库）
  - name：台词语感取自角色条
  - ask：台词里的俏皮话与语感，是否都能被角色条的「怎么说话」或称谓表原句撑住，而不是按情节需要现编？
- id: `voice_no_doom_in_dialogue`（主库）
  - name：台词不读出社会完蛋
  - ask：只读台词，能从中读出「这个社会已经完蛋」或「主角被欺负」吗（若读出即应重写）？
- id: `voice_no_hostile_line`（主库）
  - name：旁人无恶意台词
  - ask：旁人是否有任何一句带恶意的台词？
- id: `voice_dialogue_untranslated`（主库）
  - name：台词保留原语言不翻译
  - ask：英文提示词框内每个 `<d>...</d>` 块中的对话、歌词、念白，是否保留原始语言与原始标点、没有被译成英文，且 `<d>[Language]` 标签与原语言一致？
- id: `voice_nondiegetic_music_default_na`（主库）
  - name：无 BGM 要求时配乐字段填 N/A
  - ask：在用户没有明确要求 BGM/配乐时，`non_diegetic_music` 字段是否填 `N/A`，且没有把环境音、动作音写进该字段？
- id: `voice_dialogue_sync_event`（主库）
  - name：台词动作同步绑可见事件
  - ask：台词与动作的同步点是否绑在可听/可见事件上（如 `On the last word ...`），而不是绑在秒数或“同时”这类时间描述上？
- id: `voice_soundscape_content`（主库）
  - name：环境音字段只汇总环境与动作音
  - ask：`overall_soundscape` 是否为 1–4 句英文连续段落，汇总环境音、物理动作音与非语言人声，且没有重复正文已写的对白、演唱与画内音乐？
- id: `voice_dialogue_once`（主库）
  - name：逐字台词只出现一次
  - ask：同一句逐字对白是否在单镜可复制正文中只出现一次，没有在动作段和声音段各抄一遍？
- id: `voice_timeline`（主库）
  - name：发声时间线四要素
  - ask：有对白、VO 或 OS 时，声音是否按来源、说话人、口语语言和顺序写成一条完整时间线？
- id: `voice_duration_fit`（主库）
  - name：台词说得完
  - ask：每句台词是否能在本镜实际发声窗口内说完，按语速估算的时长不超过可用窗口？
- id: `voice_no_dialogue`（主库）
  - name：无对白镜写底声或静默
  - ask：无对白镜是否写明底声或静默，并给出其覆盖的时间区间？
- id: `voice_audio_ref`（主库）
  - name：参考音频行六项齐全
  - ask：参考音频行是否同时写出音频路径、中文名称、用途“音色”、角色名、控制范围和不得控制范围？
- id: `voice_audio_negative`（主库）
  - name：参考音频不得控制三项
  - ask：参考音频的“不得控制”是否至少逐项写出台词、语气、情绪三项？
- id: `voice_extra_sources`（主库）
  - name：不添加来源没有的声源
  - ask：声音是否只包含来源已有的声源，没有添加来源没有的人声、音效或重复的发声限制？
- id: `voice_music_chapter`（主库）
  - name：时间线音乐章节五要素
  - ask：用户要求时间线音乐时，文档是否有独立章节写明使用区间、剧情功能、进入/退出、动态曲线和禁用项？
- id: `voice_dialogue_inline`（主库）
  - name：台词嵌正文并注口音声调
  - ask：台词是否嵌在 Shot 正文内，并用引号加括号注明口音、声调或气声？
- id: `voice_quotes_only`（主库）
  - name：只说引号内台词
  - ask：带台词的条是否写死只说引号内台词、无台词者完全静默？
- id: `voice_readable_text`（主库）
  - name：引号内只放真台词
  - ask：正文引号内是否只有真台词，没有会被念出的潜台词文本（如 you too?）？
- id: `voice_name_phonetic`（主库）
  - name：生僻名字加注音
  - ask：台词或正文里出现生僻人名、地名、专名时，是否在该名称后紧跟注音（如「饕餮（tāo tiè）」），让模型能照音读出而不是念崩？
- id: `voice_four_channels`（主库）
  - name：音频四通道语法
  - ask：使用音频通道语法时，音乐是否用（）、音效是否用 <>、台词是否用 {}、字幕是否用【】？
- id: `voice_language_line`（主库）
  - name：非中文台词挂语言行
  - ask：非中文台词是否挂 Dialogue language 行并给出原语言？
- id: `voice_no_music_paren`（主库）
  - name：抑制音乐写在括号外
  - ask：抑制音乐是否写在括号外的正文里，而不是写成 (no music)？
- id: `voice_attribution`（主库）
  - name：台词归属双绑定
  - ask：每句台词是否双绑定说话者（画内写 lips move in sync，画外写 voice from XX）？
- id: `voice_voiceover`（主库）
  - name：旁白clip嘴唇不动零环境音
  - ask：旁白 clip 是否声明全程 voice-over、嘴唇绝对不动，且零环境音零 BGM？
- id: `sb_camera_five`（主库）
  - name：机位五数写死
  - ask：每个 [Shot] 是否写清五项？ ① 水平方位角：与场景某条线成多少度，或 dead centre on <Subject N> ② 俯仰角：tilted N degrees up/down，或 eye level ③ 高度：镜头在什么高度（眼平／胸高／腰高／具体米数／低于头部） ④ 距离：距主体或距桌边多少米 ⑤ 焦段：多少 mm 逐镜列出五项，缺哪项写「缺」。 同时查自相矛盾： · eye level 与 tilted N degrees down 同时出现（eye level 就是 0 度，不能再俯） · 水平方位角与"正对/侧身"的描述冲突 · 距离与景别不匹配（3.2 米写 MCU）
- id: `geo_frame_fit`（主库）
  - name：机位能否装下写到的动作
  - ask：读上游上下文「【脚本已算好的机位数字】」段里本镜的画框高度区间与覆盖米数（已含 脚/地面 0.0 m、膝 0.45、腰 1.0、胸 1.3、头顶 1.7 的逐个对照），核对正文写到的动作与身体部位有没有落出画框。 必须给出算出来的数字（覆盖多少米、主体占画面百分比）。
- id: `geo_visible_action`（主库）
  - name：写的动作这个景别拍不拍得到
  - ask：正文写了哪些动作？逐条判断动作发生的高度与位置，是否落在该景别的画面内。 注意：CU/ECU 只到面部与上胸，桌面高度、腰部以下、脚下都会出画。 举例：50mm／1.2 米、16:9 → 竖向约 0.49 米；坐姿眼高 1.2 米时画框约覆盖 0.95–1.45 米， 桌面 0.75 米在画框下沿之外。 逐条给结论，并指出要装下它该怎么改（退多远／换什么焦段／改什么俯仰）。
- id: `geo_cu_overload`（主库）
  - name：景别越紧动得越少
  - ask：先读脚本给的画幅覆盖与机位五数（上游上下文「【脚本已算好的机位数字】」），据此确定本镜真实景别，再判：正文写的动作数量与幅度是否超过这个景别能看清的上限？ CU/ECU 下同时写三四件事就看不全；MLS 及以上可以装多点但细节看不清。 超载就判不通过，并指出哪些动作该删或挪到别的镜。 **景别以机位五数为准**：先看该镜的距离／焦段／画框覆盖（上游上下文里有脚本算好的米数），再判是不是真的 CU。3.0 m 以上、35 mm 的镜头一律按 MLS 处理，不得按 CU 判「装不下微动作」。 **以下不算过载**：嘴角的一次动作、一次咀嚼、一次抬眼——这些在 MLS 上可作为「细节看不清」被容忍，除非该镜只剩这些微动作、没有任何可看的主动作。
- id: `sb_axis`（主库）
  - name：轴线是否一致
  - ask：判断相邻两镜有没有跳轴。步骤： ① 先看前镜有没有在画面里确立两人的左右关系。若前镜是单人正打、另一人只在画外， 则前镜并没有确立左右关系，后镜不存在「翻转」的问题。 ② 若前镜确立了左右，检查后镜的主体左右顺序是否与前镜一致。 ③ 检查机位变化是否跨过两人之间的连线（180° 线）。 注意：正文里写 different axis 不等于越轴——要判的是实际机位关系。 但若正文写了 different axis 这类字样，即使实际没越轴，也可能被生成模型理解成越轴， 这种情况要单独指出「措辞有歧义」。 单镜或无人物关系时判「不适用」。
- id: `cam_no_profile_90`（主库）
  - name：禁纯侧面 90°
  - ask：逐镜检查机位与主体的夹角： 写「纯侧面」「profile shot」「90 degrees to the subject」→ 判不通过。 合格：3/4 角度或斜侧角度（约 20-70 度之间）。 写成 dead centre / front-on 是可以的，唯独纯 90 度侧面是禁区。
- id: `comp_three_layers`（主库）
  - name：三层画面是否真的三层
  - ask：正文是否真的写出三层：前景（虚焦的物件：杯沿／肩／栏杆／草穗）、 焦点层（主体）、背景（虚焦的环境）？分别引前景句、焦点句、背景句。 如果 foreground 与 background 形容的是同一个东西，或者只有两层，判不通过。 景别 MCU 及以下时前景可以只是虚焦的肩或餐具，仍要存在。
- id: `comp_ratio`（主库）
  - name：主体占比与负空间
  - ask：判断三件事： ① 主体占画面比例是否在 40-60%（凭描述估算，给出百分比）？ ② 负空间是否留出 30-50%？在画面的哪一侧？ ③ 前景有没有层次（虚焦物件在前）？ 只写「居中」「特写」而不给比例与层次的，判不通过。
- id: `comp_design`（主库）
  - name：构图是否服务叙事
  - ask：这个构图是为了什么？判断： ① 构图形式（居中/偏左/偏右/对角/对称）与要传达的东西是否匹配？ （权力＝仰角＋对称＋顶光；孤独＝负空间＋背对或剪影；不安＝荷兰角＋强对比） ② 有没有该用某种构图而没用（比如一个孤立的人却给了居中满幅）？ 构图与叙事意图相悖，判不通过。
- id: `comp_visual_hook`（主库）
  - name：视觉钩子三眼序列
  - ask：这一镜有没有设计观众的观看顺序（三眼序列）： 第一眼＝最亮或最独特形状的东西（通常就是角色的注意力对象） 第二眼＝人物 第三眼＝环境 最后＝情绪（前面三眼铺完之后观众才发现的那个东西） 判断： ① 正文有没有写出「第一眼看到什么」（最亮/最独特）？ ② 三眼顺序是从「钩住」走向「读懂」，还是全平（没主次）？ ③ 前景虚焦有没有先入眼、焦点层承载注意力？ 三眼全平、没有先后主次，判不通过。
- id: `cut_separate`（主库）
  - name：切点与叙事断点必须错开
  - ask：找出所有切点（[Shot 2] 及之后的每一处切换），判断： 切点落的那一拍，与叙事断点（一个动作完成、一件事做完了）是不是同一个点？ 如果切点正好切在「事情刚做完」那一拍，等于用切换代替了收尾，判不通过。 正确做法：切点落在动作还在进行的那一拍（the cut lands while that turn is still moving）。 单镜无切点时判「不适用」。
- id: `cut_landing`（主库）
  - name：切点要写明落点
  - ask：每个切点是否写明它落在哪一拍（cuts on X / the cut lands while Y）？ 只写「硬切」而不说切在哪一拍的，判不通过。 并检查：写的落点与正文的动作描写是否一致（不能一边说切在转头，正文却没写转头）。
- id: `shot_one_thing`（主库）
  - name：一镜一事
  - ask：这一镜有几个核心动作、几个主运镜？ 判据：一个核心动作 ＋ 一个主运镜。两件大事挤在一镜里 → 判不通过。 再查动作路径能不能追踪：从哪进画 → 怎么动 → 落到哪。 写不出这条完整路径（只有「他打了一下」）→ 判不通过。
- id: `shot_opening_frame`（主库）
  - name：开场构图避雷
  - ask：如果这一段是 [Shot 1]（开场镜），检查构图是不是踩了雷： 写「两人面对面站立」「正对镜头并排而立」这类死板对称 → 判不通过。 合格的开场要有：低/高角度、前景遮挡、浅景深焦点偏移、斜向纵深、局部特写切全貌、运动中的抓拍——至少一项。
- id: `shot_size_adjacent_ban`（主库）
  - name：相邻镜景别禁区
  - ask：先看这一对相邻镜是不是同一机位续接（正文或镜头表写明 same camera position / 续接 / 不换机位）：是 → 这一对跳过，同景别续接是设计，不算违规。 其余相邻两镜：中景后接中景 或 中景后接中近景 → 判不通过（相似景别相邻切换＝生硬，绝对禁区）。 合格：相邻两镜的景别必须落在可区分的档位（跨档）。 情绪递进段可以是连续跨档收紧（中近→近→特写），但每一档要能看出来不同。
- id: `shot_change_two`（主库）
  - name：每镜至少改变两项
  - ask：逐对检查相邻两镜：这一镜相对前一镜，改变了哪几项？ 四项可选：镜头的职能（shot function）／景别（size）／角度（angle）／运镜（move）。 只改一项或一项没改 → 判不通过（等于同一个镜头拍了两遍）。
- id: `sb_social_decline_rhythm`（主库）
  - name：社会冷清用递减节奏堆叠
  - ask：表现社会失去生气时，提示词是否用「人一个个回家、摊子一个个收、声音一层层少下去」这类可数的逐层递减镜头，而不是用一句态度词概括？
- id: `sb_no_comedy_in_key_scene`（主库）
  - name：名场面不加喜剧调味
  - ask：已经写对的重场／名场面，是否没有掺入搞笑动作，且喜剧元素在它开始的那一帧已全部收掉？
- id: `sb_event_not_replayed`（主库）
  - name：已完成事件不复演
  - ask：相邻两幕按时间读一遍，是否出现「前一幕已完成的事，在下一幕又从头演一遍」的复演（把时钟拨回去）？
- id: `sb_no_seconds_in_body`（主库）
  - name：镜头正文不写秒数
  - ask：镜头正文里是否只出现 `[Shot N]` 标记，没有任何秒数（如 `At 00:03.500`、`0.0-1.0s`）？
- id: `sb_standard_cut_phrases`（主库）
  - name：切镜只用标准切法
  - ask：切镜是否使用 `the camera cuts to`、`the shot cuts to`、`the shot transitions to`、`the shot changes to`、`the shot switches to` 之一，且未在无明确要求时使用 cross-dissolve / fade / wipe？
- id: `sb_cut_brings_new_info`（主库）
  - name：每次切镜必须带来新信息
  - ask：每一次切镜是否都带来新信息（主体、空间、状态、视点或时间发生变化），而不是只改变景别或轻微角度？
- id: `cam_movement_natural_phrase`（主库）
  - name：运镜写成自然英文动作
  - ask：运镜是否写成镜头内的自然英文动作，包含运动类型并在需要时带幅度与速度（如 `The camera pushes in with small amplitude at fast speed toward ...`），而不是在句尾堆叠标签？
- id: `sb_i2va_first_frame_anchor`（主库）
  - name：首帧锚定先于新动作
  - ask：I2VA 正文是否先从 `<Picture 1>` 建立图中的风格、主体、构图与场景锚点，再写后续动作，而不是第一句就写新动作？
- id: `sb_fl2va_single_shot_tail`（主库）
  - name：首尾帧单镜头插值到尾帧
  - ask：FL2VA 是否通常写成单镜头，并让最后一个 `[Shot N]` 在片尾抵达 `<Picture 2>` 的尾帧状态？
- id: `sb_l2va_picture1_tail`（主库）
  - name：尾帧图归末镜不归首镜
  - ask：L2VA 是否把 `<Picture 1>` 当作片尾帧、归入最后的 `[Shot N]`，而不是当作 `[Shot 1]` 的首帧？
- id: `sb_gen_mode`（主库）
  - name：生成方式只写两个精确值
  - ask：“生成方式”字段是否只写“图生视频”或“文生视频”两个精确值之一，没有追加模型名、方言或其他说明？
- id: `sb_ref_slot_format`（主库）
  - name：参考槽位格式与用途枚举
  - ask：输入参考图的每个槽位是否逐字符合 `REF-<slot>（顺序：<n>）· <项目相对路径>《<中文名称>》（用途：<用途>；控制：<范围>；不得控制：<范围>）` 格式，且用途取规定的九个值之一？
- id: `sb_duration_native`（主库）
  - name：时长落在原生区间且不改动
  - ask：本镜时长是否落在目标模型档案的原生区间内，并与分镜标注的时长一致、正文没有暗自改动？
- id: `sb_reference_mode`（主库）
  - name：首帧首尾帧多槽与用途一致
  - ask：首帧、首尾帧还是多槽参考的选择，是否与槽位用途组合一致：单起始帧走首帧，起始帧加结束帧走首尾帧，含人物、地点或道具图时走多槽参考？
- id: `sb_continuation`（主库）
  - name：连续时空相邻段默认续接
  - ask：同一连续时空中相邻的正式生成段，是否默认选择“从上一段生成结果续接”，而不是各自独立文生？
- id: `sb_chain_inputs`（主库）
  - name：续接绑定实际视频与尾帧
  - ask：续接段是否同时绑定上一段的实际视频和从该视频取得的实际尾帧两项真实输入？
- id: `sb_motion_skeleton`（主库）
  - name：MOTION 八字段顺序
  - ask：每个 MOTION 段是否依次使用“分镜、时长、生成方式、输入参考图、静态视觉锚点、起始帧、状态链、终点”八个字段名，没有改名或另造字段？
- id: `cam_follow`（主库）
  - name：运镜照分镜一行
  - ask：运镜是否按分镜“运镜”一行写，没有自行添加或替换成与分镜不同的运镜？
- id: `cam_angle_content_lock`（主库）
  - name：机位由正向物理事实锁定
  - ask：正文是否用只有该机位角度才看得到的物理细节来锁定机位（如俯拍见踏步面、仰拍见结构下沿），而不是只写“俯拍/仰拍/高角度”等角度形容词？
- id: `sb_end_state_line`（主库）
  - name：每镜末尾一个末态行
  - ask：时间码版每个 Shot 末尾是否只有一行末态，且正文内没有逐拍起始标签？
- id: `cut_hard_cut`（主库）
  - name：Shot间硬切与运动接续不切
  - ask：每个 Shot 之间是否明确标注 HARD CUT，且运动接续的 Shot 之间没有标注切？
- id: `cam_angle_consistency`（主库）
  - name：正文细节与所定角度自洽
  - ask：每个镜头正文里的细节是否与该镜所定角度自洽，俯拍镜不出现门板开一半、管道横贯头顶等仰视细节，仰拍镜不出现俯视细节？
- id: `cam_topdown_facts`（主库）
  - name：俯拍写平面感物理事实
  - ask：俯拍镜是否写出平面感事实（之字形层层下落、踏步面清晰可见、人物只见头顶肩背、高处结构只露顶面）？
- id: `sb_shot_spec`（主库）
  - name：每镜写死景别机位运镜
  - ask：每个镜头是否写死景别、机位、运镜三项？
- id: `sb_concurrent_budget`（主库）
  - name：单镜并发语义预算
  - ask：单镜并发视觉事件是否文戏≤3、打斗≤5，且每秒≤2？
- id: `sb_action_chain`（主库）
  - name：单镜动作链四环封顶
  - ask：单镜主动作链是否≤4环（跃、扑、滚、停为4环封顶）？
- id: `sb_causal_chain`（主库）
  - name：单镜因果链三环
  - ask：单镜物理因果链是否≤3环，且关键环放在镜首或镜尾的明确节拍位？
- id: `cut_jcut`（主库）
  - name：J-Cut声音跨画面切换
  - ask：声音是否可从上一场景延续到画面切换后，且切点设在开口瞬间（词音跨点）？
- id: `cut_time_contiguous`（主库）
  - name：时间段不重叠不留空
  - ask：各时间段是否不重叠不留空，且上一段结束状态等于下一段起始状态？
- id: `sb_one_action_one_move`（主库）
  - name：每拍一个主动作每镜一个主运镜
  - ask：每拍是否只有一个主动作，每镜只有一个主运镜？
- id: `cut_join_point`（主库）
  - name：拆条衔接点末态接首态
  - ask：拆条衔接点是否设计成上一段末态等于下一段首态，或明确 HARD CUT？
- id: `sb_first_second_wide`（主库）
  - name：第一秒定场宽锁站位
  - ask：场景第一条 Shot 是否用约 1 秒宽镜锁站位，画面满员但无动作、无台词、无运镜？
- id: `cam_axis_same_side`（主库）
  - name：一场戏机位同侧不越轴
  - ask：一场戏内所有机位是否站在 180° 轴线同一侧，跨条 CLIP 时轴线信息是否逐字交接？
- id: `cam_physical_feasible`（主库）
  - name：机位物理可行
  - ask：每个机位从俯视图反推是否物理可拍（仰拍拍不到地面上的猫），镜头与主体的距离、高度、角度是否成立？
- id: `vis_hold_continuity`（主库）
  - name：持物连续性
  - ask：正文里出现的实物（叉子／筷子／杯子／碗／盘子／刀／书／灯／手机等），逐个追踪： ① 它从哪来（原本在桌上／被人拿着／从画外带入）？ ② 谁拿着它？左手还是右手？ ③ 到这一段结束时它在哪（还在手上／放到桌上／被带走）？ ④ 与上一段相比有没有凭空出现或凭空消失？ ⑤ 与同一场里其他描述有没有矛盾（比如写了「桌上空无一物」却又有叉子）？ 有任何一件东西交代不清或前后矛盾，判不通过，指出是哪一件、矛盾在哪。
- id: `vis_subject_count`（主库）
  - name：正文主体数不超声明
  - ask：数一下：subject_definitions 里声明了几个主体？正文提到了几个 <Subject N>？ 正文提到的主体如果多于这个机位声明能拍到的（看谁在画框内）， 说明有画外角色被写进了画面，判不通过。
- id: `vis_asset_bind`（主库）
  - name：资产绑定
  - ask：检查每个 <Picture N> 引用：它是否挂在某个 <Subject M> 的定义里？ 没挂在任何主体定义里的图，说明拿错图或图没对应上人，判不通过。
- id: `vis_no_clinch`（主库）
  - name：防穿模（禁复杂肢体纠缠）
  - ask：正文有没有写 AI 难生成的复杂肢体纠缠？ 禁区：地面柔术、背身过肩摔、多人扭打成一团、手指交扣拉扯、缠斗、扭在一起 → 判不通过。 合格的交锋必须写清三样：接触点 + 受力方向 + 位移结果。 替代方案：能量震飞、冲击波推开、硬切到结果、局部特写（拳/靴/刀锋）、武器格挡。
- id: `vis_offscreen_hand_owner`（主库）
  - name：画外入画的手/物必须绑主体（三件套＋正向点数）
  - ask：本段有没有「画外的人伸手进画／有东西从画外进画」？ 若有，必须写三件套，缺一即不通过： · **归属**：`the left glove of <Subject N>`（哪个主体的哪只手/物）； · **可见范围**：`only the glove, the sticks and a short cuff of the sleeve inside the frame`； · **进入边与方向**：`from beyond the lower right edge`。 并且要有一句**正向点数**（例：`Exactly three hands are in frame in this shot: the right glove and the left glove of <Subject 1>, and the left glove of <Subject 2>`）。 技能原文记录的失败：只写 `a second pair of chopsticks comes in from beyond the lower right edge`，模型会给这双手编一个主人——**成片第一镜多出一只手**。否定句（不许出现多余的手）不可代替正向点数。
- id: `vis_pov_camera_owner`（主库）
  - name：机位落在某人座位上＝POV，必须写出来
  - ask：机位是否架在某个角色的座位上（桌对面／床边／车后座）？ 若是，正文必须写 `[Shot N] is the point of view of <Subject N>`，并交代该主体以什么形式入画（完全不入画／只有一只手套／半边肩）。 只写 `Subject N stays out of frame` → 判不通过：模型不知道这支镜头就是那个人的眼睛，会把视点主人的手记到画面里的人身上。
- id: `vis_posture_constant`（主库）
  - name：一镜内的身体朝向写成全程不变项
  - ask：本段每个主体在这个镜头内的**身体朝向**，有没有写成一句全程不变的事实（例：`the chest of <Subject 1> stays square to the table for the whole shot`）？ 只写某一时刻的朝向、或中途换朝向而不写明转折点 → 判不通过：模型会在镜内把人物转身。
- id: `vis_face_lock`（主库）
  - name：角色一致性：脸只认参考图
  - ask：`subject_definitions` 里每个主体是否明确「只认 <Picture N>，外观不得漂移」，并逐项锁死外观（发型/发色/服装/配饰/体型）？ 只写性格或气质、没锁外观 → 判不通过：模型会按文字自由重设计，成片变脸。
- id: `own_action_chain_five`（主库）
  - name：动作链五项：谁把什么从哪拿到哪（引技能原文④）
  - ask：【技能原文】压句、补约束、改名次时最易丢的是动作的起点与终点（「越过桌面」「进的是对面那只碗」）。只剩 `closes on the slice` 时，模型完全可以在自己面前夹。改完逐句问：**主体、动作、对象、起点、终点五项还在不在。** 按原文判：逐条动作句检查五项是否都在—— ① 主体（谁的手，点名到 `<Subject N>` 与左/右）；② 动作（夹/拿/放/递）；③ 对象（那片肉、那碗饭）；④ 起点（从哪只碗、从画框哪一侧、隔着多远）；⑤ 终点（到谁面前、停在哪个高度）。 缺任何一项 → 不通过，缺哪项说哪项；改法给可粘英文，把起点写成 `out of the bowl of <Subject 1> across the table` 这类具名写法。
- id: `comp_same_object_identifiable`（主库）
  - name：同类物件须能一眼分开
  - ask：同一类物件在两处出现时，是否用可辨识的差异（补丁、旧痕、编号）让观众一眼分清是不是同一件？
- id: `comp_scene_self_consistent`（主库）
  - name：同场景描述不自相矛盾
  - ask：同一场景的地点、天气、光、已发生之事，是否存在互相矛盾的描述（如外面下雨却有人在楼下玩、灯全暗却在摆弄发光投影）？
- id: `vis_t2v_anchor`（主库）
  - name：文生视频静态锚点非空且入正文
  - ask：文生视频镜头是否写了非空“静态视觉锚点”，并把同一内容原样放进可复制正文？
- id: `vis_anchor_facts`（主库）
  - name：锚点五项事实不写保持
  - ask：静态视觉锚点是否逐项写明人物、造型、地点、构图和光线，而不是只写 preserve、keep 或“保持已有外观”？
- id: `vis_continuity_lock`（主库）
  - name：连续性锁锁面入正文
  - ask：本镜命中的连续性锁锁面是否原样出现在可复制正文中，颜色、材质、形制等跨镜不变事实是否逐项写出而未依赖模型记忆？
- id: `vis_exact_readable`（主库）
  - name：画内文字四要素且不被全局禁字覆盖
  - ask：画内可读文字是否逐字给出字符、语言、承载面和位置，而没有用全局 no-text 覆盖？
- id: `vis_no_empty_scene`（主库）
  - name：有人活动的场景无空桌空场
  - ask：有人物活动的场景里，每个桌面、每组、每个区域是否都写有具体人物与动作，而不存在空桌、空场或无人区域？
- id: `vis_character_count`（主库）
  - name：人物声明写死人数
  - ask：人物声明是否逐人写出服装、配饰、口音等特征，并写明本条严格 N 人？
- id: `vis_ref_anchor_line`（主库）
  - name：参考图锚定逐张一行三要素
  - ask：参考图锚定是否逐张一行，分别写明仅提供什么、以该图为准严格保持一致、机位由正文定义三项？
- id: `vis_crowd_anchor`（主库）
  - name：远景每人一个视觉锚点
  - ask：远景或大场面里每个必须在场的人是否都有一个可辨识视觉锚点加一个组合关系（如三人结成一个紧凑小组）？
- id: `vis_ref_positive_only`（主库）
  - name：锚定只正向声明提供什么
  - ask：参考图锚定是否只正向声明该图提供空间结构、材质或光照等参考内容，并写明机位由正文定义？
- id: `vis_no_absent_character`（主库）
  - name：不提及画面外角色
  - ask：正文与锚定段是否没有提及画面中不出现的角色名字？
- id: `vis_focus_ref_only`（主库）
  - name：每镜只引用焦点角色形象图
  - ask：每个 Shot 是否只引用画面焦点角色的 @Image，背景虚焦角色只写虚焦人影而不引用、不提名字？
- id: `vis_crowd_empty_plate`（主库）
  - name：人群场景参考图用无人版
  - ask：人群场景的参考图是否声明为无人版，人群全部由正文生成？
- id: `vis_env_dynamics`（主库）
  - name：每镜环境动态至少三四项
  - ask：每个 Shot 是否至少写 3-4 个环境动态元素（风、灰尘、雾、光焰、水、生物）？
- id: `vis_light_surface`（主库）
  - name：角色光照表面五要素
  - ask：场景参考弱或无时，每个可见角色是否写明主光源方向、照射部位、色温混合、反射光、阴影来源？
- id: `vis_crowd_three_elements`（主库）
  - name：每桌每组写死三要素
  - ask：每桌或每组路人是否写死人数、动作、事件三要素，且没有来来往往、熙熙攘攘这类笼统词？
- id: `vis_bokeh_not_statue`（主库）
  - name：焦外人物不是雕像
  - ask：焦外人物是否也写有头部或视线方向、肩微动与错峰反应，而不是静立如雕像？
- id: `vis_light_source_type`（主库）
  - name：光源类型方向色温写死
  - ask：每个镜头是否写死光源类型、方向、色温，且闪回或特殊场没有默认环境色？
- id: `vis_anchor_checklist`（主库）
  - name：正文实体逐项有锚定
  - ask：正文（含站位声明）里出现的每个角色、道具、场景结构，是否都能在挂图中找到对应锚定，没有缺锚？
- id: `vis_character_ref_always`（主库）
  - name：角色入画必挂形象图
  - ask：角色身影入画时（包括画面深处静立或虚焦半身），是否都挂了其形象参考图？
- id: `vis_prop_ref`（主库）
  - name：道具出镜必挂道具图
  - ask：出镜道具是否挂了道具图，且道具图状态与镜中状态一致？
- id: `vis_prop_two_states`（主库）
  - name：道具两态不混挂
  - ask：同一道具的两种状态参考图是否没有同时挂，只露一瞬的镜是否没有挂全貌图？
- id: `cam_motion`（主库）
  - name：运镜写没写清
  - ask：本镜的运镜是怎么写的？判断： ① 有没有写清运镜方式（推／拉／摇／移／跟／升降／环绕）与方向？ ② 有没有写清起点与终点（从哪开始、到哪停）？ ③ 幅度与速度有没有交代（多少度、多快）？ ④ 是不是只写了一串否定（no pan / no dolly / static）却没写正面运镜？ 只写否定清单、或只写「镜头移动」不写方式的，判不通过。 固定机位也是有效选择——但必须明写 static / locked off。
- id: `tail_motion`（主库）
  - name：结尾仍在进行
  - ask：看正文最后两三句：这一段结束时，画面里还有没有动作在进行？ 判断标准：最后一句是「人在动／东西在动／镜头在动」，还是「静止＋气氛描写收尾」？ 摆拍式收尾（人不动了、只剩光线与氛围），判不通过——生成模型会给一个定格画面。
- id: `tail_density`（主库）
  - name：段尾动作密度
  - ask：取正文最后三成的句子，逐句判断：这句在写「动作」还是在写「状态/描写」？ - 动作＝主体做了某件会改变画面的事（leans back / lowers the head / sets the fork down） - 状态＝形容、光线、氛围、心理（light is warm / the room feels quiet） 算出动作句占比（给出百分比）。占比低于三成说明整段在收尾处静下来了，判不通过。 注意：文戏的动作常是「放低视线」「松肩」这类小幅动作，也要算动作。
- id: `wri_texture_by_light`（主库）
  - name：质感来自光比不来自形容词
  - ask：检查质感是怎么写的： ① 有没有靠形容词堆质感（cinematic / filmic / high quality / detailed / 8K / masterpiece）→ 判不通过 ② 有没有写出光源数量与方向（一个强光源胜过打满光）？没写光源 → 判不通过 ③ 暗部有没有写「留纹理与色阶、不压成死黑」？全部压黑 → 判不通过 ④ 有没有至少一个「不完美」的细节（毛孔/褶皱/剥落/氧化）？
- id: `style_base`（主库）
  - name：画风兜底
  - ask：检查画风是否写清四项（任何画风都要有）： ① 画风定位：点名一类——写实 / 半写实 CG / 三渲二（cel-shaded 或 toon）/ 2D 动画 / 实拍。只说「cinematic」「CG」不算点名。 ② 主光方向与色温：光从哪来（方位＋高低）、大约多少 K，或写明光源被压成什么状态。 ③ 主要材质或表面质感：皮肤、布料、金属、冰、水、石、木等至少点到本镜出现的主要几种。 ④ 统一光向：同一场里的主体与背景共享同一个主光方向，不是各打各的灯。 缺哪项指出哪项；四项齐就通过。
- id: `wri_no_interior_explain`（主库）
  - name：旁白动作不解释内心
  - ask：旁白或动作描写里是否出现「他认出那台机器」「他明白了」这类解释人物内心的句子？
- id: `wri_no_explained_tic`（主库）
  - name：无意识动作不被台词解释
  - ask：用于表现「压久了忘了」的那个无意识动作，是否有台词在旁边解释它？
- id: `style_single_comedy_grammar`（主库）
  - name：喜剧语法只选一种为主
  - ask：这部片是否只采用一种喜剧语法（①人在世界里演 或 ②画面本身变形），没有在正经 2D 美术里混入 Q 版形变？
- id: `style_block_qversion_clause`（主库）
  - name：提示词封死Q版形变与弹窗
  - ask：若采用「人在世界里演」的喜剧语法，提示词里是否明确封死了「Q 版形变」「脑内弹窗」，并把喜剧限定在人物表演、站位与物件？
- id: `comp_no_parenthetical_notes`（主库）
  - name：正文无括号备注与解释性文字
  - ask：提示词正文里是否不含任何括号备注、旁注或解释性文字（如“图2中的”“参考上一段”“此处需要爆发”），只保留标签、字段名与特征描述？
- id: `comp_no_pronouns`（主库）
  - name：全文禁代词
  - ask：提示词全文是否没有出现 he / she / it / they / them / his / her / their / 他 / 她 / 它 / 他们 / 她们 / 两人 / 双方 / 对方 / 彼此 / 主角 / 角色 等代词，动作的发出者与承受者都写成 `<Subject N>` 或明确视觉特征？
- id: `wri_subject_defined_at_first_appearance`（主库）
  - name：基座模式主体首次出现即定义
  - ask：基座模式（T2VA / I2VA / FL2VA / L2VA）中，每个 `<Subject N>` 是否在 `[Shot 1]` 首次出现处就地给出可识别定义（身份、服装、外观特征），而不是只写编号？
- id: `wri_six_section_order`（主库）
  - name：全参考六段顺序固定
  - ask：全参考模式是否按 `subject_definitions` → `summary` → `retention_analysis` → `detailed_description` → `overall_soundscape` → `non_diegetic_music` 的固定顺序输出六段？
- id: `wri_three_fields_order`（主库）
  - name：三核心字段名与顺序固定
  - ask：基座模式是否按 `integrated_multimodal_description`、`overall_soundscape`、`non_diegetic_music` 的固定字段名与顺序输出，且字段之间保留空行？
- id: `wri_instruction_line_first`（主库）
  - name：指令行必须在第一行
  - ask：关键帧模式（I2VA / FL2VA / L2VA）的指令行是否是提示词第一行，后接一个空行再接核心字段，且 T2VA 没有指令行？
- id: `wri_ref2va_word_count`（主库）
  - name：全参考描述达到规定词数
  - ask：全参考模式的 `detailed_description` 在生成任务下是否达到 350–500 英文词，且没有因为单镜头而缩短？
- id: `style_shot1_style_and_composition`（主库）
  - name：首镜开头交代风格与初始构图
  - ask：`[Shot 1]` 开头是否先交代整体风格与初始构图，风格取自参考图或用户文本（如 `Live-action`、`Cinematic`、`2D-animated`）？
- id: `wri_no_subtitle`（主库）
  - name：正文直白声明不生成非画内字幕
  - ask：正文是否用本镜提示词语言直接声明“全镜任何时刻都不生成非画内字幕、caption 和对白文字叠加”？
- id: `wri_clean_copy`（主库）
  - name：正文不含占位符流程与路径
  - ask：可复制正文是否不含占位符、流程说明、文件路径或 QA 结论？
- id: `wri_quote_verbatim`（主库）
  - name：引号中文逐字有据
  - ask：正文引号或 `<d>` 内的中文（四字以上）是否逐字来自剧本、视觉设定或分镜自己写下的画内文字，而没有改写或新造？
- id: `wri_dialect`（主库）
  - name：采用命中方言不套相近模型
  - ask：正文结构是否采用命中目标模型的方言，包括素材 role 与正文语法，而没有套用相近模型的语法？
- id: `wri_visible_audible_only`（主库）
  - name：正文只写可见或可听内容
  - ask：正文每一句是否只描述画面中可见或可听的内容，而不含剧情原因、心理动机、抽象情感？
- id: `wri_negative_block`（主库）
  - name：NEGATIVE段三项与看镜头禁令
  - ask：[NEGATIVE] 段是否为 3-8 项英文短语加中文括注，且必含 characters looking at the camera？
- id: `wri_defense_words`（主库）
  - name：正文防御词清零
  - ask：正文（STYLE LOCK 之后到 BGM 之前）是否零 never、no、not、exactly、禁止、避免？
- id: `wri_age_en`（主库）
  - name：英文年龄词全禁
  - ask：正文英文是否零 boy、girl、child、teen、kid？
- id: `wri_age_zh`（主库）
  - name：中文年龄词用身份动作替代
  - ask：未成年角色加情绪冲突戏时，中文是否用服装、身份或动作替代男孩、女孩、孩子、少年、少女、小孩、年轻等年龄词？
- id: `wri_ref_no_angle`（主库）
  - name：不描述参考图角度构图
  - ask：锚定段是否完全没有描述参考图本身的角度或构图？
- id: `wri_grid_negative`（主库）
  - name：四宫格加负向锚定行
  - ask：用角色四宫格做参考时，锚定段是否有棚拍灰底与柔光一律忽略、不进入画面的负向锚定行？
- id: `wri_no_metaphor`（主库）
  - name：反比喻
  - ask：正文是否零像XX、如XX、仿佛XX的比喻句？
- id: `wri_no_costume`（主库）
  - name：反衣物重复描写
  - ask：除特写外，正文是否不重复描写已由 @Image 锚定的服装？
- id: `wri_no_eye_color`（主库）
  - name：反眼色
  - ask：正文是否零瞳孔或虹膜颜色描写，统一写成视线看向XX？
- id: `wri_warning_reasoning_only`（主库）
  - name：警告性文字只进导演推理
  - ask：正文是否零警告性文字（⚠️、注意、失败模式、防止），所有预警只写在导演推理段？
- id: `wri_negative_patch_count`（主库）
  - name：NEGATIVE补丁少于八条
  - ask：[NEGATIVE] 里为预防跑偏写的补丁是否少于 8 条？
- id: `wri_image_to_action`（主库）
  - name：意象翻译成动作序列
  - ask：抽象意象是否已翻译成动作序列（肃杀写成肃杀动作序列），正文没有抽象意象词？
- id: `seg_cut_offset`（主库）
  - name：段边界与镜切点错开（动作顺接）
  - ask：把整条稿拼起来看（段间用【段 N】标记）。 先按前提判：输入若已按段切好，这里不判「切分方案是否合理」，只判切点处的动作是否接得上。 ① 段与段之间的边界，是不是正好压在一个 [Shot] 切换点（镜切点）上？ ② 段内 [Shot] 的切换点，与段边界（段首、段尾）是否重合？ ③ 跨切点的两镜，是不是同一个动作相位——手在哪、脸朝哪、物在哪，三者对得上？ （对不上＝动作断裂，不是动作顺接） ④ 同主体相邻镜，机位差≥30° 或 景别跨一级，二者是否至少占一个？ 任何一处重合或动作相位对不上，判不通过，写清是哪个边界、撞了什么或哪一项对不上。 只有一段且无段内切点时，判不适用。
- id: `seg_assets`（主库）
  - name：段资产＝本段实际用到的（不多不少、对应正确）
  - ask：逐个 <Subject N> 两向核对： ① 声明里有、正文没用到 → 多声明（模型会硬塞这个人/物进画面）。 ② 正文用了、声明里没有 → 漏声明（模型不知道长什么样，会换脸/换场景）。 再查三样： ③ 每张 <Picture N> 是否绑到某个 <Subject N>（没绑＝拿错图）。 ④ 编号是否从 1 起连续、没有全局编号（<Picture 5>、<Subject 9> 这类）。 ⑤ 同一主体在不同段的描述是否一字不差（各写各的会漂）。 逐个列出：声明/正文各用到哪些 <Subject N>、多声明哪些、漏声明哪些。 场景、道具也算 Subject，一并核对。
- id: `seg_style`（主库）
  - name：风格块每段齐全（自足）
  - ask：看每一段 [Shot 1] 之前的部分，三样是否各自写出来： ① 画风定位（三渲二 / cel-shaded / 半写实 CG / 写实 / live-action 之类） ② 环境（什么地方、什么材质、什么天气或状态） ③ 光源方向与色温（光从哪来、什么颜色，或光被压成什么状态） 三样各自有具体内容才算有；只写「cinematic」不算画风、只写「a room」不算环境。 缺哪样指出哪样——这一段是全新工作流，模型拿不到上一段的记忆。 按正文自己声明的画风判，不强加三渲二；正文没写画风才判缺。
- id: `seg_boundary_carry`（主库）
  - name：段首承接写清（四件套＋动作顺接）
  - ask：除第一段外，每段 [Shot 1] 开头是否写全四样（少一样接不上）： ① 承接句（承接上一段末尾 / 从继承的末帧原样开始 / Continuing from the previous segment） ② 机位数值重写一遍（水平角、俯仰角、高度，原样再写，不许写「同上」） ③ 主体当前状态（「已经…」的进行中状态，不是重新起手） ④ 与上一段末帧的连续性（持物、破损、光位、未完成的动作要接住） 再查：跨段出入画方向是否「右出左入、左出右入」（同侧出入＝人物撞墙折返）。 第一段无上一段，判不适用。
- id: `seg_inheritance_sentence`（主库）
  - name：段首一句交代继承状态
  - ask：每段开头是否用 1 句状态描述交代从上一段继承的状态（如地面碎玻璃仍在、右手空握），且该句不含代词与段间编号？
- id: `seg_chain_order`（主库）
  - name：正文七段顺序
  - ask：正文是否按“静态锚点→起点→唯一动作→次级反应→运镜→声音→终点”的顺序组织，没有把声音或运镜提前、也没有漏段？
- id: `seg_job_split`（主库）
  - name：主导JOB单一
  - ask：一条 prompt 的主导 JOB 是否只有一个（physics 打斗或 performance 微表演），没有两个诚实答案？
- id: `seg_30s_limit`（主库）
  - name：单条不超过30秒
  - ask：单条 CLIP 是否不超过 30 秒？
- id: `seg_split_rule`（主库）
  - name：超四镜独立事件拆十五秒
  - ask：单条超过 4 镜且每镜有独立事件时，是否拆成 15 秒乘 2，且每条 CLIP 只有单一目标（一段对话、一个空间、一次动作链）？
- id: `seg_scene_ref_each`（主库）
  - name：每条分段挂场景图
  - ask：每条分段 CLIP 是否都挂场景参考图，并写该图仅提供空间层次与光照参考、机位由正文定义？
- id: `seg_one_core_action`（主库）
  - name：一个clip一个核心动作
  - ask：一个 clip 是否只有一个核心动作，最多两个叠加？
- id: `sp_scene_state`（条件 画风域/toon_shaded.yaml）
  - name：场景状态八要素齐全
  - ask：提示词是否写明了地点、室内外关系、时段、天气、能见度、光源方向、风向与表面状态这八项？
- id: `sp_shared_light_direction`（条件 画风域/toon_shaded.yaml）
  - name：角色与环境共享光向
  - ask：角色与环境是否共享同一明确光向和环境补光，而不是各自单独打光？
- id: `act_relevant_parts_only`（条件 画风域/toon_shaded.yaml）
  - name：只写角色实有且镜头相关部件
  - ask：视频提示词是否只写了该角色设定中实际具备、且本镜头运动相关的部件，没有编造不存在的结构？
- id: `act_joint_and_deform`（条件 画风域/toon_shaded.yaml）
  - name：活动部件受力五要素
  - ask：每个活动部件是否写明了连接点、支撑方式、刚柔程度、驱动力与可见形变这五项？
- id: `act_contact_shading_shift`（条件 画风域/toon_shaded.yaml）
  - name：动作处的光影与二级运动响应
  - ask：急停、接触或落脚所在的分镜，是否写了该时刻对应的明暗、反射与二级运动变化？
- id: `act_static_final_pose`（条件 画风域/toon_shaded.yaml）
  - name：静态图写定格姿态与接触
  - ask：静态单图的提示词是否写了最终定格姿态、接触点与受力褶皱？
- id: `voice_static_na`（条件 画风域/toon_shaded.yaml）
  - name：静态图声音字段填 N/A
  - ask：静态单图的两个声音字段是否都填了 N/A，没有写具体声音描述？
- id: `sb_action_timing`（条件 画风域/toon_shaded.yaml）
  - name：分镜动作时刻
  - ask：每个分镜是否交代了抬头、落脚、急停或接触发生的具体时刻？
- id: `sb_static_single_shot`（条件 画风域/toon_shaded.yaml）
  - name：静态图单分镜
  - ask：静态单图是否只写了一个静态分镜，没有拆成多个镜头？
- id: `vis_shot_scale_detail`（条件 画风域/toon_shaded.yaml）
  - name：景别决定细节落点
  - ask：每个镜头是否按景别分配细节：近景写到脸部体块、眼睛、发束与领口，中远景写到剪影、服装大色块与空间层次？
- id: `vis_camera_reveal_change`（条件 画风域/toon_shaded.yaml）
  - name：转身运镜的新增可见面
  - ask：有转身或运镜的镜头，是否写明了新出现的可见面、遮挡关系变化与反光变化？
- id: `vis_material_signature`（条件 画风域/toon_shaded.yaml）
  - name：材质区分特征
  - ask：每种主要可见材质是否写了能把它与相邻材质区分开的亮暗边缘、暗部色彩、亮斑宽度或纹理？
- id: `vis_material_individual_response`（条件 画风域/toon_shaded.yaml）
  - name：同光向下的材质各自响应
  - ask：多种材质共用同一光向时，是否各自写了不同的表面响应，而不是套用同一套高光？
- id: `vis_3d_model_base`（条件 画风域/toon_shaded.yaml）
  - name：三维模型基础
  - ask：角色是否写成有清楚脸颊、下颌与鼻侧面的三维模型，头发由大块重叠发束构成？
- id: `vis_not_cel_shading`（条件 画风域/toon_shaded.yaml）
  - name：三渲二而非平涂赛璐璐
  - ask：提示词是否把角色写成几何模型加卡通着色管线的实时三维渲染，并排除平涂赛璐璐与二维手绘的读法？
- id: `vis_two_tone_grouping`（条件 画风域/toon_shaded.yaml）
  - name：成组亮暗面建立三渲二层次
  - ask：是否用成组的受光面与暗面建立三渲二层次，并按曲面、材质与投影位置分配明暗边缘？
- id: `vis_intrinsic_colored_shadow`（条件 画风域/toon_shaded.yaml）
  - name：固有色与有色暗部
  - ask：每种材质是否保留了固有色，并用同色系的有色暗部压暗，而不是统一加灰黑？
- id: `vis_iris_pattern_tracking`（条件 画风域/toon_shaded.yaml）
  - name：瞳纹随虹膜视线移动
  - ask：星形瞳孔、异瞳等特征是否按参考图写明，并交代图案随虹膜与视线移动、留出可辨识的反光位置？
- id: `vis_value_separation_no_outline`（条件 画风域/toon_shaded.yaml）
  - name：外形靠明暗分离而非描边
  - ask：皮肤与大块织物的外形是否靠受光面与背景的亮度差、暗面与背景的色相差分开，边缘是一段窄而干净的过渡，而不是靠描边勾出？
- id: `vis_structure_line_only`（条件 画风域/toon_shaded.yaml）
  - name：结构线位置与粗细
  - ask：描边是否写成发丝般细、颜色贴近相邻暗部的结构线，且只出现在发束交叠、发饰与金属件边缘、蕾丝边、衣服结构缝、折边与上眼睑处？
- id: `vis_bloom_restraint`（条件 画风域/toon_shaded.yaml）
  - name：泛光只落在亮部
  - ask：泛光是否只落在合适的高光区域，眼睛、色块与服装细节保持清楚？
- id: `vis_single_character_instance`（条件 画风域/toon_shaded.yaml）
  - name：单一角色实例与连续场景
  - ask：成图是否只定义了一个连续场景和单一角色实例，没有出现同一角色重复或多场景拼接？
- id: `vis_anatomical_sidedness`（条件 画风域/toon_shaded.yaml）
  - name：解剖学左右一致
  - ask：同一角色的正面、背面与侧面描述是否保持解剖学左右一致，左右手与单侧发饰没有镜像错位？
- id: `wri_user_spec_fidelity`（条件 画风域/toon_shaded.yaml）
  - name：沿用用户指定参数
  - ask：提示词是否沿用用户指定的角色、比例、服装、场景、镜头、动作、画幅与时长，没有擅自替换或增删？
- id: `wri_occlusion_infill`（条件 画风域/toon_shaded.yaml）
  - name：遮挡处补全与已确认结构一致
  - ask：参考图中被遮挡的部位，提示词是否保留已确认结构，补全部分与现有设计的装饰和比例一致？
- id: `style_reference_render_only`（条件 画风域/toon_shaded.yaml）
  - name：风格参考只取渲染质感
  - ask：风格参考是否只用于渲染质感，没有把其中的角色、服装或场景搬进提示词？
- id: `wri_positive_anchor_statement`（条件 画风域/toon_shaded.yaml）
  - name：数值锚点用肯定句写实
  - ask：detailed_description 的全局段是否用肯定句写出数值锚点对应的具体表现，而不是只留数值或写成否定句？
- id: `style_real_time_toon_anchor`（条件 画风域/toon_shaded.yaml）
  - name：风格句写明实时三维卡通渲染
  - ask：detailed_description 开头的风格句是否写明 real-time 3D toon-shaded game render 这一渲染定位？
- id: `style_two_way_ban`（条件 画风域/toon_shaded.yaml）
  - name：三渲二方向不许写反
  - ask：检查这一稿对渲染方向的定义：是否写明 real-time 3D toon-shaded（实时三维卡通着色）？ 出现 3D-to-2D、把三维拍扁成二维、2D 化 三类说法任一 → 判不通过。 只判方向写没写反，不判五层是否齐全（齐全另判）。
- id: `seg_global_style_placement`（条件 画风域/toon_shaded.yaml）
  - name：全局风格句位置
  - ask：全局风格句是否写在 detailed_description 开头、[Shot 1] 之前，而没有放进 [Shot 1] 内部？
- id: `seg_style_subject_numbering`（条件 画风域/toon_shaded.yaml）
  - name：风格主体编号靠后
  - ask：有风格参考图时，是否把风格定义为编号靠后的 <Subject N>，并把 <Subject 1> 留给角色？
- id: `seg_subject_definitions_field`（条件 画风域/toon_shaded.yaml）
  - name：subject_definitions 字段内容
  - ask：subject_definitions 是否写明该风格主体取自 <Picture N>，且只用于轮廓粗细、阴影软硬、发束光泽与引擎画面感？
- id: `seg_summary_reference_generation`（条件 画风域/toon_shaded.yaml）
  - name：summary 声明 reference generation
  - ask：summary 是否声明了 [reference generation]，并说明渲染跟随该风格主体？
- id: `seg_retention_weak_reference`（条件 画风域/toon_shaded.yaml）
  - name：风格主体用 weak_reference
  - ask：retention_analysis 是否把风格主体标为 weak_reference，并列出被参考的渲染特征？
- id: `seg_multi_ref_one_subject`（条件 画风域/toon_shaded.yaml）
  - name：多格参考只定义一主体
  - ask：同一角色的多格参考是否只定义为一个主体，没有拆成多个 <Subject>？
- id: `style_color_physics`（条件 画风域/realistic.yaml）
  - name：色调落到光色物理
  - ask：色调段是否写出主色调对应的光区、反光与明暗交界线，而不只写颜色名？
- id: `style_live_action_lock`（条件 画风域/realistic.yaml）
  - name：电影质感锁定句
  - ask：STYLE LOCK 是否逐字包含 Live action, not animation, not CGI, not game engine，并写出物理摄影机、变形宽银幕、浅景深、180度快门、24fps运动模糊？
- id: `vis_practical_light_list`（条件 画风域/realistic.yaml）
  - name：光源清单与无额外补光
  - ask：物理照明段是否列出主光、底光、线光等场景内可见光源清单，并声明无额外补光？
- id: `vis_light_authority_six`（条件 画风域/realistic.yaml）
  - name：光源权威块六句式
  - ask：场景参考强时，⑤物理照明是否逐句写入六句光源权威：光只来自场景参考、按参考影调亮度色彩明暗比例执行、人物光只是参考光落点、无白光顶光冷白光棚拍光及人物专属光、发光道具不产生额外照明、画面亮度不高于参考？
- id: `wri_light_silence`（条件 画风域/realistic.yaml）
  - name：正文光沉默律
  - ask：光源权威块之外，镜头正文是否零照明动词（照亮、打亮、漫过来、映亮、洒在脸上），发光物只写点燃、吹灭、还在烧、还在晃等事件？
- id: `tail_brightness_anchor`（条件 画风域/realistic.yaml）
  - name：末镜亮度锚
  - ask：末镜是否写有画面亮度保持参考暗度、不再变暗的亮度锚？
- id: `fight_action_chain`（条件 内容/fight_only.yaml）
  - name：动作链因果完整
  - ask：逐个动作检查因果链：每个动作有没有「起手 → 过程 → 结果」三段？ 起手＝哪只手/哪个部位、从什么姿态开始 过程＝朝哪动、怎么动（直线/弧线/从上往下） 结果＝打到哪、对方怎么反应、自己落到什么姿态 只有「他挥剑」这种没有起手与结果的，判不通过。
- id: `fight_hit_reaction`（条件 内容/fight_only.yaml）
  - name：受击必须有反应
  - ask：每一次命中，被打的那一方有没有反应？反应要写三样： ① 受力点（被打到哪） ② 身体位移（后退多少、哪个方向、重心怎么变） ③ 后续动作（倒地/踉跄/反手） 只说「被击中」而无反应的，判不通过。
- id: `fight_spatial_logic`（条件 内容/fight_only.yaml）
  - name：打戏空间调度
  - ask：判断打斗的空间关系： ① 两人起手时相距多远、面朝哪？ ② 每一击之后距离怎么变（拉近/拉开/换位）？ ③ 机位在这个动作空间里的位置——会不会被动作甩出画框？ ④ 有没有用到环境（桌子、墙、地面）？ 距离变化不清、或机位跟不上动作的，判不通过。
- id: `fight_camera_follow`（条件 内容/fight_only.yaml）
  - name：镜头跟得上打斗
  - ask：按分镜的景别与机位，判断这个镜头能不能跟住动作： 大动作（翻越、横跨、翻滚）在 CU/MCU 下会甩出画框； 快招（连续三击）在 WS 下会看不清。 景别与动作幅度不匹配的，判不通过，并给出该用哪个景别。
- id: `speed_five`（条件 内容/speed_check.yaml）
  - name：速度五件套
  - ask：本段有高速动作吗？没有判「不适用」。 有就检查五要素是否写清： ① 速度（多快，给数字或可比较的说法） ② 方向（朝哪） ③ 轨迹（从哪到哪） ④ 身体姿态（受力之后什么样子：风衣下摆向上翻、头发朝画框上方飘、一腿屈一腿伸、 双臂锁直肩背拱起） ⑤ 落地结果（停在哪、地面或物体怎么了） 另查两项已知坑： · 速度线有没有被写成会发光的东西（white light streaks 会演变成从身体射出的光柱） · 飞行姿态有没有被写成头朝下俯冲（写"竖直向下飞"会演成头朝下）

## 本轮 replace 名单（若为空则忽略）

下列旧判据本轮将被拆解退役，**不参与同判法比对**，也不得作为“不收”的理由：

（本轮无 replace 名单）

此时同判法列填 `—（名单内旧条不参与比对）`。覆盖核验由 replace 子命令完成（逐项核接手），不在本复核里判。

## 逐项要求

四项，逐条对每一条条款判：

**判前次序（硬约束，先做这一步）**

判「同判法」前必须先查是否一方包含另一方：
- 先比两条各自的判准项集合；
- 若 A 的判准项 ⊆ B 的判准项 且 A 少 → 判「包含」（写明方向 旧⊃新 / 新⊃旧），**禁止判同判法**；
- 只有两边判准项集合相等、且对任意一份稿子都给同样结论时，才判「同判法」。
判错的后果不同：同判法→剔除新条；包含→覆盖替换旧条。方向不能混。

1. **可判性**：拿这条的 `ask` 对一份提示词正文，能否给出唯一的「通过／不通过」，而不是「看情况」。
   - ✗ 典型：`ask` 用「是否合适／是否自然／是否协调」这类没有落点的形容词；同一句能读出两种通过标准；判的是作者的意图而不是稿子里有没有。
2. **防废性**：删掉它，模型输出会变差吗——会变差（出废片／穿帮／说不清／切点不接）才算数；只是「更好听／更完整」不算。
   - ✗ 典型：删掉后模型照样能写出可用提示词，不产生任何具体后果。
3. **改法可执行**：`fail_hint` 是否照着就能改（把 X 改成 Y），而不是「写清楚些／更自然／注意一下」。
   - ✗ 典型：`fail_hint` 只写「补细节／写清楚／更自然／注意一下／完善」，没给可照着改的具体替换。
4. **同判法**：与**附上的现有判据清单**里是否有一条是同一判法（对同一份稿子给同样的通过／不通过结论）。判之前先按上「判前次序」查包含。
   - 命中同判法：在「同判法」列写 `✗ <对方 id>`，`包含方向` 填 `—`。
   - 命中包含：在「同判法」列写 `✗ <包含方 id>`，`包含方向` 必填 `旧⊃新` 或 `新⊃旧`；漏填方向则本行无效。
   - 未命中：`同判法` 填 `✓ —`，`包含方向` 填 `—`，并在理由里写「未见同判法」。
   - 拿不准不算命中——按未命中写 `—` 并在理由里说明差异，不要静默并入。

另外：
- 结论：四项全 `✓` 才填 `收`；任一项 `✗` 即填 `不收`。
- 理由必须指向具体内容（≤60 字）：引这条自己的 `ask`／`fail_hint` 片段，或点名对方 `id` 与差异；禁止空泛。
- 逐条判，不合并、不跳过、不改 `id`、不增删行。

## 输出格式（严格按表）

表头逐字复制下面这行（9 列，不增删、不改序）：

| # | id | 可判性 | 防废性 | 改法可执行 | 同判法 | 包含方向 | 结论 | 理由 |
|---|---|---|---|---|---|---|---|---|

- `可判性`／`防废性`／`改法可执行` 各填 `✓` 或 `✗`，不得留空、不得写「部分」「看情况」。
- `同判法` 列填 `✗ <对方 id>`（同判法或包含命中）或 `✓ —`（未命中）。
- `包含方向` 列只允许 `旧⊃新`、`新⊃旧`、`—`；判 `包含` 时必填方向，否则该行无效。
- `结论` 只允许两个取值：`收`、`不收`。
- 一行一条，序号与输入顺序一致；不得增删行、不得改 `id`。
- 表后补一行汇总：`收 N ／ 不收 M`。

## 禁止事项

- 禁止调用任何工具（terminal/read_file/ls 等）；条款与现有清单已直接给足，本次只输出文本。
- 禁止全部给 `✓` 却不写理由；每条理由都要能被人复核。
- 禁止用「看起来」「大致」「可能」下结论。
- 禁止把多条合并成一行，禁止漏条，禁止改 `id`。
- 禁止声称「已合格」「已入库」——本步只给收／不收，入库由 apply 按本表决定。
