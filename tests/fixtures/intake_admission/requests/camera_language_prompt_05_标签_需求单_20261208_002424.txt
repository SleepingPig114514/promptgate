# 需求单 t05 · 整批标签判定（按来源分组 / 组内可出 always / 一组可多标签）

> 用途：一轮条款整批判一次「落位」，不逐条各判各的。每条只给一个落位：`always` 或 `轴/值`。
> 只给落位，不改条款、不入库；入库由 `apply --tag-plan <本产物 md>` 按本表一次落位。

## 任务

对下面整批候选条款逐条判「落位」。**先看来源、再看内容、最后求同批一致**——不要一条一个标签。

## 输入

### 1. 待入库条款（整批，38 条；`id` / `layer` / `name` / `ask` / `source` / `fail_hint` 全文内联）

```yaml

- id: sp_distance_specify
  scope: 空间
  name: 同框角色写具体距离与朝向
  layer: L1
  source: skills/ksrsdv7/references/camera_language.md:183「转成正文时用具体空间关系："甲距乙 2m，丙在甲身后1.5m被部分遮挡"」
  ask: |
    画面里出现两人及以上同框、或关键道具摆在特定表面时，正文是否用「A 距 B 几米」「C 在 A 身后几米被部分遮挡」这类带数值和方位的空间关系句写明位置，而不是只写「站在一起」「围在旁边」？
  fail_hint: 把「两人站在一起」改成「甲距乙 2m，丙在甲身后 1.5m，被门框遮住半个肩膀」。

- id: sp_walking_direction
  scope: 空间
  name: 行进方向全程同向不反向
  layer: L1
  source: skills/ksrsdv7/references/camera_language.md:138「行进方向全程同向连续（穿门/对话/走去不反向掉头）」
  ask: |
    同一场景里角色穿门、走动、走去的连续镜，行进方向是否全程同向——不出现上一镜向左走、下一镜向右走或中途掉头？
  fail_hint: 把反向的下一镜改成与上一镜同向，或补一句「她保持原方向继续朝门口走」。

- id: sp_geo_block
  scope: 空间
  name: 地板GEO块每镜同文粘贴
  layer: L1
  source: skills/ksrsdv7/references/camera_language.md:184「场景级地板用GEO块（地标+米数+机位侧，写一次每镜粘贴——SKILL.md分段CLIP铁律三，模板见v8_template.md）」
  ask: |
    需要交代空间关系的镜，是否每镜都带着同一份 GEO 块（地标 + 米数 + 机位在哪一侧），且各镜之间的地标名称与米数完全一致？
  fail_hint: 给缺 GEO 的镜补上与首镜同文的「门在画面左侧 3m，机位在走廊南侧」一句。

- id: sp_looking_room
  scope: 空间
  name: 主体视线方向留白
  layer: L1
  source: skills/ksrsdv7/references/camera_language.md:137「主体视线方向留白（looking room）」
  ask: |
    人物看向画面某一侧时，那一侧是否留出了可容纳视线的空白（约三分之一画幅），而不是鼻尖或额头顶到画框边缘？
  fail_hint: 把人物挪到画面反侧三分线，让他脸朝向的一侧留出约三分之一画幅空白。

- id: act_emotion_chain
  scope: 演出
  name: 情绪转折写出过渡动作
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:88「每拍从前一拍长出来，过渡过程写进正文」
  ask: |
    情绪转折的每一拍，是否写出了从上一拍延续过来的过渡动作（如「抬着的眉没有落，单侧嘴角才提起来」），而不是两个表情直接并列跳变？
  fail_hint: 把「他先皱眉，然后笑了」改成「眉头还抬着没落下，单侧嘴角才慢慢提起来」。

- id: act_listener_react
  scope: 演出
  name: 倾听者脸部有反应
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:88「一方说话时另一方在听在反应，倾听者的脸不空转」
  ask: |
    对话镜里一方开口时，倾听者的脸是否有可见反应（眼神移动、眉动、呼吸、头部微动至少一项），而不是全程静止空转？
  fail_hint: 给倾听者加一句「听到这句时他眨眼停了一拍，视线从对方眼睛移到嘴角」。

- id: act_no_lip_press
  scope: 演出
  name: 亚洲角色禁抿嘴与唇挤压
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:89「亚洲角色禁AU24/23及唇挤压描写」
  ask: |
    亚洲角色忍话、克制的镜，是否避开了「抿嘴」「嘴唇挤压」「AU24」「AU23」这类写法，改用喉咙咽一下、喉结滚动、下颌绷紧或视线移开？
  fail_hint: 把「他抿了抿嘴」改成「他喉咙咽了一下，下颌绷紧，视线移向窗外」。

- id: act_no_tears
  scope: 演出
  name: 悲伤默认不落泪
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:90「眼里湿光带catchlight，永不溢出」
  ask: |
    剧本没有明确要求落泪的悲伤镜，是否写成眼里一层湿光带 catchlight 而不溢出，正文没有出现「泪珠滚落」「泪水流下脸颊」？
  fail_hint: 把「泪水顺着脸颊滑下」改成「眼里一层湿光，catchlight 挂在瞳仁上，始终没有溢出」。

- id: act_au_split
  scope: 演出
  name: 台词镜AU只管眉眼颊
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:91「AU只管眉/眼/颊，唇/颌让位给lip-sync音素」
  ask: |
    带台词的镜里，AU 是否只作用在眉、眼、颊，唇与下颌是否留给 lip-sync 音素（同一镜内没有再用 AU 描述嘴形或下颌位移）？
  fail_hint: 把「AU25 嘴角下拉说出台词」改成「眉压低、眼尾收紧，唇形随台词音素变化」。

- id: act_four_layers
  scope: 演出
  name: 每个动作写全四层面
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:109「每个动作写全四层面：主动件（做什么）+稳定件（身体哪个部位在支撑）+补偿件（哪个部位被动跟随）+不自主反应（呼吸/眨眼/微颤）」
  ask: |
    每个表演动作是否写全四层面——主动件（谁做什么）、稳定件（身体哪部分在支撑）、补偿件（哪个部位被动跟随）、不自主反应（呼吸/眨眼/微颤）？
  fail_hint: 给「他伸手拿杯子」补上支撑与跟随：「肩胛下沉稳住上身，袖口随前臂荡了一下，呼吸浅了半拍」。

- id: act_youth_clash
  scope: 演出
  name: 少年冲撞戏用AU1哭相
  layer: L2
  source: skills/ksrsdv7/references/camera_language.md:107「哭腔委屈底色（AU1哭相，非AU4怒相）」
  ask: |
    少年第一次冲撞长辈的镜，脸是否按 AU1 哭相写（委屈底色），而不是按 AU4 怒相写成暴怒爆发？
  fail_hint: 把「AU4 怒相、吼出来」改成「AU1 哭相，声音在同一次气口里从低到略高，憋出来的第一声」。

- id: cam_shot_lens
  scope: 镜头
  name: 景别与焦段对应
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:11-12「| 中景 | Medium Shot (MS) | 对话/动作主体 | 50mm |」、「| 中近景 | Medium Close-Up (MCU) | 对话主力/情绪推进 | 50-85mm |」
  ask: |
    每个镜头标注的景别是否配了对应焦段（中景 50mm、中近景 50-85mm、特写 85-100mm、大全景 24-35mm），没有出现「特写配 24mm」这类错配？
  fail_hint: 把「24mm 特写」改成「85mm 特写」，或把景别改回大全景。

- id: cam_dof_by_shot
  scope: 镜头
  name: 浅景深与深焦按景别分配
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:17「浅景深（对话/情绪镜头）：F1.4-F2.8；深焦（大全景/空间交代）：F8+全画面清晰」
  ask: |
    对话与情绪镜是否标了浅景深（F1.4-F2.8），大全景与空间交代镜是否标了深焦（F8 以上、前后景全清晰）？
  fail_hint: 给对话特写补「浅景深 F2.0，背景虚化」，给大全景补「深焦 F8，前后景全清晰」。

- id: cam_optics_physical
  scope: 光学
  name: 光学效果落到物理事实句
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:28「长焦镜正文写"背景人群与主体几乎贴在同一平面"」
  ask: |
    用了长焦压缩、广角畸变、移轴、鱼眼等光学效果的镜，正文是否写出了对应的物理可见结果（如「背景人群与主体几乎贴在同一平面」），而不是只写效果术语？
  fail_hint: 把「Telephoto Compression」改成「背景人群与主体几乎贴在同一平面，人和人叠成一层」。

- id: cam_anamorphic_no_repeat
  scope: 光学
  name: anamorphic全局属性不逐镜重述
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:28「anamorphic已在STYLE LOCK④全局锁定（oval bokeh+horizontal lens flare），正文不重复声明，只在特定镜写光晕事件」
  ask: |
    正文是否没有逐镜重复声明 anamorphic 的全局属性（oval bokeh、horizontal lens flare），而只在需要的那一镜写光晕事件？
  fail_hint: 删掉各镜重复的「anamorphic, oval bokeh」，只在该镜保留「一道横向光晕从画面左侧扫过」。

- id: cam_move_vocab
  scope: 运镜
  name: 运镜用标准英文词表写法
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:30-32「运镜英文词表（正文用词标准化）」、「固定带呼吸感：Handheld Camera with natural breathing motion」
  ask: |
    运镜是否用词表里的标准英文写法（Handheld Camera with natural breathing motion、Steadicam Tracking、slow push-in、rack focus from A to B 等），没有自造运镜名或中英混写？
  fail_hint: 把「镜头慢慢往前挪一点点」改成「slow push-in」。

- id: cam_bezier_arc
  scope: 运镜
  name: 长镜头走弧线带呼吸停顿
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:41「贝塞尔弧线长镜头：镜头沿柔和弧线匀速过渡，中间设呼吸停顿（0.5-1s缓停）——禁机械直线匀速」
  ask: |
    长镜头运镜是否写成沿柔和弧线匀速过渡、并在中途设 0.5-1s 呼吸停顿，而不是机械直线匀速？
  fail_hint: 把「镜头直线匀速推过走廊」改成「镜头沿柔和弧线匀速过渡，中段缓停 0.8s 再续」。

- id: cam_peering_occluder
  scope: 运镜
  name: 窥视镜前景遮挡写实物
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:48「前景遮挡物必须写实物（"半开的门板边缘""人群肩头的缝隙"）」
  ask: |
    窥视镜头的前景遮挡物是否写成具体实物（半开的门板边缘、人群肩头的缝隙、柱侧），而不是笼统的「前景有遮挡」？
  fail_hint: 把「前景遮挡构图」改成「前景是半开的门板边缘，遮住画面左侧三分之一」。

- id: cam_fpv_open_only
  scope: 运镜
  name: FPV俯冲仅限开阔场景
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:47「仅开阔场景用；狭窄空间易穿帮」
  ask: |
    FPV 俯冲镜是否只出现在开阔场景，走廊、室内、缝隙这类狭窄空间里没有使用高速掠地俯冲？
  fail_hint: 把狭窄巷内的 FPV 俯冲改成 Steadicam Tracking 跟拍。

- id: sb_composition_named
  scope: 分镜
  name: 每镜注明一个构图法则
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:122「构图法则（每镜注明一个）」
  ask: |
    每个镜头是否都注明了一个构图法则（三分法、黄金比例、对角线、引导线、中心、荷兰角、对称、单点透视、负空间、框中框等）？
  fail_hint: 给没标构图的镜补一行「构图：Leading Lines，地砖缝引向门口」。

- id: cam_no_pure_profile
  scope: 构图
  name: 禁纯侧面90度构图
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:136「禁纯侧面90°构图，全部3/4角度或斜侧角度」
  ask: |
    人物构图是否避开了纯侧面 90°，全部写成 3/4 角度或斜侧角度？
  fail_hint: 把「正侧面全身」改成「3/4 斜侧，能看到另一侧脸颊的轮廓」。

- id: cam_dutch_disorder_only
  scope: 构图
  name: 荷兰角只用于失序场景
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:124「Dutch Angle（倾斜构图，仅失序场景用）」
  ask: |
    荷兰角（倾斜构图）是否只出现在失序、失衡的场景，秩序场景里没有使用倾斜画面？
  fail_hint: 把秩序场景的 Dutch Angle 改成 Center Composition 水平构图。

- id: sb_shot_function
  scope: 分镜
  name: 每镜有独立镜头功能
  layer: L4
  source: skills/ksrsdv7/references/camera_language.md:116「每镜必须有独立的shot function变化（建立/推进/爆点/收束）」
  ask: |
    多镜 prompt 里每个镜头是否各有独立的镜头功能（建立/推进/爆点/收束），没有两镜功能重复？
  fail_hint: 把功能重复的第二镜改成另一功能，如把重复的「推进」改为「爆点：手停在门把上」。

- id: vis_mirror_write
  scope: 可见
  name: 镜面反射内容文字写死
  layer: L5
  source: skills/ksrsdv7/references/camera_language.md:133「镜像内容必须文字写死（模型不会自动镜像）」
  ask: |
    有镜面反射的镜，镜中内容是否用文字逐项写死（谁、什么姿态、什么物件在镜里），而不是只写「镜中映出他」？
  fail_hint: 补写「镜中是他左半张脸、右手握着杯子，镜里杯子比本体低半寸」。

- id: vis_light_physical
  scope: 光线
  name: 光线写物理句不写术语
  layer: L5
  source: skills/ksrsdv7/references/camera_language.md:142「术语只进导演推理段当速记；进正文的必须是右列物理句（或以其为底改写）」
  ask: |
    正文里的光线是否写成物理句（光源方位 + 落在哪 + 阴影形态），而不是 Rembrandt、Top Light、Golden Hour 这类术语速记？
  fail_hint: 把「Rembrandt 侧光」改成「窗口光从侧前方 45° 照过来，暗面脸颊上有一块指甲盖大的三角光斑」。

- id: vis_practical_light
  scope: 光线
  name: 光源只用场景内可见光源
  layer: L5
  source: skills/ksrsdv7/references/camera_language.md:142「所有光源遵守Practical Light only——来自场景内可见光源」
  ask: |
    每个镜的光源是否都来自场景内可见光源（窗、油灯、火塘、霓虹灯管），没有出现无来源的打光或补光？
  fail_hint: 把「一束顶光打在他脸上」改成「头顶那盏裸露的灯泡直射下来，眼窝与鼻下投出深影」。

- id: wri_no_emotion_words
  scope: 写法
  name: 情绪词禁入正文
  layer: L6
  source: skills/ksrsdv7/references/camera_language.md:62「情绪词本身禁入正文——此表只用于选择运镜，不用于描写」
  ask: |
    正文是否没有出现「紧张」「愤怒」「悲伤」「震惊」这类情绪词，情绪全部落到运镜、微表演或生理反应上？
  fail_hint: 把「他很紧张」改成「呼吸变浅变快，手指反复摩挲衣角」。

- id: wri_no_table_copy
  scope: 写法
  name: 禁止整行照抄速查表
  layer: L6
  source: skills/ksrsdv7/references/camera_language.md:80「此表是起手式不是模板——每镜仍须过五层描写与preflight，禁止整行照抄进正文」
  ask: |
    正文是否没有把情绪→镜头速查表的整行原样堆进去（如「史诗感 + EWS + 低角度 + Crane Up + Golden Hour」连排），而是拆成各自的物理句？
  fail_hint: 把照抄的整行拆开：景别角度一句、运镜一句、光线转写一句。

- id: wri_no_temperament_words
  scope: 写法
  name: 气质词不进正文
  layer: L6
  source: skills/ksrsdv7/references/camera_language.md:164「气质词本身不进正文」
  ask: |
    正文是否没有出现「权力威压」「孤独漂泊」「危险魅力」这类气质词，而是写成光线、色调与镜头组合？
  fail_hint: 把「他气质危险」改成「低调单硬光源，冷调暖肤，MCU 加轻微荷兰角」。

- id: voice_bgm_sources
  scope: 声音
  name: 环境段写具体声源不写音乐情绪
  layer: L3
  source: skills/ksrsdv7/references/camera_language.md:188「BGM段=环境音效层，写具体声源（排水口水滴/冷风灌巷/靴跟踩碎石/篝火噼啪），禁音乐情绪词」
  ask: |
    BGM/环境段是否写出了具体声源（排水口水滴、冷风灌巷、靴跟踩碎石、篝火噼啪之类），而不是「紧张的音乐」「悲伤的配乐」这类情绪词？
  fail_hint: 把「响起紧张的音乐」改成「排水口滴水声、冷风灌进巷子、靴跟踩碎石的碎响」。

- id: voice_footstep_gait
  scope: 声音
  name: 脚步声写步态特征
  layer: L3
  source: skills/ksrsdv7/references/camera_language.md:189「脚步声写步态特征（重踩/轻踩/碎步拖拽/稳健步）」
  ask: |
    有脚步的镜是否写出步态特征（重踩、轻踩、碎步拖拽、稳健步），而不是只写「传来脚步声」？
  fail_hint: 把「传来脚步声」改成「碎石上急促的碎步，脚跟拖出半拍沙响」。

- id: voice_vo_pure
  scope: 声音
  name: 旁白clip零环境音零音效
  layer: L3
  source: skills/ksrsdv7/references/camera_language.md:190「旁白clip：仅voice-over，零环境音零音效零BGM」
  ask: |
    旁白 clip 是否只有 voice-over，正文没有混入环境音、音效或 BGM？
  fail_hint: 删掉旁白 clip 里的「远处犬吠、风声」等音效句，只保留声线描述与台词。

- id: voice_dialogue_clip
  scope: 声音
  name: 对话clip三层音与气口
  layer: L3
  source: skills/ksrsdv7/references/camera_language.md:191「对话clip：环境音+动作音+台词，每句结束留0.3s气口」
  ask: |
    对话 clip 是否同时含环境音、动作音与台词三层，且每句台词结束后留出约 0.3s 气口再接下一句？
  fail_hint: 在每句台词后补「（0.3s 停顿，只剩火塘噼啪）」再接下句。

- id: voice_jcut_cross
  scope: 声音
  name: J-Cut声音跨切点
  layer: L3
  source: skills/ksrsdv7/references/camera_language.md:192「J-Cut：声音从上一场景延续到画面切换后；切点设在开口瞬间，词音跨点」
  ask: |
    需要 J-Cut 的镜，声音是否从上一场景延续到画面切换之后，且切点落在开口瞬间、词音跨过切点？
  fail_hint: 把切点后移到「他张嘴第一个字音已响起」的那一格，让词音跨过画面切换。

- id: seg_shots_per_prompt
  scope: 分段
  name: 每条1-4镜每镜3.5-8秒
  layer: L8
  source: skills/ksrsdv7/references/camera_language.md:115「每条prompt装1-4个镜头行；每镜3.5-8s」
  ask: |
    每条 prompt 是否只装 1-4 个镜头行，且每个镜头标注的时长都落在 3.5-8s 之间？
  fail_hint: 把 6 镜的 prompt 拆成两条，每镜时长改到 3.5-8s 区间内。

- id: seg_split_over_4
  scope: 分段
  name: 超4镜且各有事件须拆条
  layer: L8
  source: skills/ksrsdv7/references/camera_language.md:118「超过4镜且每镜有独立事件→拆条」
  ask: |
    镜头数超过 4 且每镜有独立事件的条目，是否已经拆成多条 prompt？
  fail_hint: 从第 5 镜起另起一条 prompt，镜头编号重新从【镜头1】开始。

- id: seg_max_30s
  scope: 分段
  name: 单条时长不超过30秒
  layer: L8
  source: skills/ksrsdv7/references/camera_language.md:119「单条时长上限30s」
  ask: |
    单条 prompt 的总时长是否控制在 30s 以内？
  fail_hint: 把 38s 的条按镜头对半拆成两条 19s。

- id: seg_shot_block
  scope: 分段
  name: 多镜内部按镜头块分写
  layer: L8
  source: skills/ksrsdv7/references/camera_language.md:117「多镜prompt内部结构：每个内部切换写成【镜头N】块，各自带机位/背景/动作/微表演子块」
  ask: |
    多镜 prompt 内部每个镜头切换处是否写成【镜头N】块，且每块各自带机位、背景、动作、微表演子块？
  fail_hint: 把混在一段里的第二镜拆出【镜头2】块，补上机位与背景子块。

## 未过门槛的候选

| 出处 | 候选内容 | 没过哪条门槛 |
|------|----------|--------------|
| 45 | 同镜变速「2.5对速度指令执行未充分实测，首次使用先单镜试跑」 | 门槛 3：属于试跑操作流程 |
| 46 | 滑动变焦「执行难度高，优先单镜试跑」 | 门槛 3：属于试跑操作流程 |
| 178-182 | 先出俯视调度图、标点标箭、用户确认后才写提示词 | 门槛 3：属于流程与交付步骤 |
| 180 | 调度图符号约定（圆点+名字、三角+编号） | 门槛 3：属于画图操作，不在提示词正文 |
| 119 | 「项目有指定规格时优先项目规格（如2.35:1、3.5-8s）」 | 门槛 4：无规格输入时无法判定有/无 |
| 45-46 | 高级运镜执行难度分级本身 | 门槛 2：分级说明删掉不直接出废片 |

## 与现有近似（待裁决）

| 建议 id | 疑似现有条目 | 差异一句话 |
|---------|--------------|------------|
| act_no_lip_press | AU禁律 / 抿嘴禁律 | 本条只判亚洲角色唇挤压与 AU24/23 写法，不覆盖全部 AU 码纪律 |
| act_au_split | AU分工律 | 本条只判带台词镜 AU 只管眉眼颊、唇颌让位 lip-sync |
| wri_no_emotion_words | 情绪词禁入正文 | 疑似同条，待裁决 |
| vis_light_physical | 光线物理转写 | 疑似同条，待裁决（本条只判「正文是否为物理句」） |
| cam_bezier_arc | 运镜弧线呼吸停顿 | 待裁决 |
| seg_max_30s | 密度预算单条上限 | 待裁决 |
| voice_dialogue_clip | 对白三拍 / 台词构造律 | 本条只判三层音与 0.3s 气口 |

## 汇总

- 条数：38
- 按层分布：L1 4、L2 7、L3 5、L4 12、L5 3、L6 3、L8 4
- 防废/提质：25 : 13
- 可判性分档：正则 4（act_no_lip_press、cam_move_vocab、wri_no_emotion_words、wri_no_temperament_words）；结构可数 10（act_four_layers、cam_shot_lens、cam_dof_by_shot、sb_composition_named、voice_vo_pure、voice_dialogue_clip、seg_shots_per_prompt、seg_split_over_4、seg_max_30s、seg_shot_block）；跨块一致 3（sp_geo_block、sp_walking_direction、voice_jcut_cross）；其余 21 为逐句可判
```

### 2. 现扫标签表（轴 / 值 / 现有条数 / 条件）

| 编号 | 轴 | 值 | 现有条数 | 条件 |
|---|---|---|---|---|
| 1 | 画风域 | toon_shaded | 35 | toon_style |
| 2 | 画风域 | cel_2d | 0 | cel_2d |
| 3 | 画风域 | cg_3dcg | 0 | cg_3dcg |
| 4 | 画风域 | ink | 0 | ink |
| 5 | 画风域 | realistic | 6 | realistic |
| 6 | 内容 | has_dialogue | 0 | has_dialogue |
| 7 | 内容 | fight_only | 4 | fight_only |
| 8 | 内容 | speed_check | 1 | speed_check |
| 9 | 内容 | has_prop | 0 | has_prop |
| 10 | 内容 | has_sfx | 0 | has_sfx |
| 11 | 结构 | single_shot | 0 | single_shot |
| 12 | 结构 | has_cut | 0 | has_cut |
| 13 | 结构 | continuation | 0 | continuation |
| 14 | 结构 | stitch | 0 | stitch |
| 15 | 平台 | h3 | 0 | h3 |
| 16 | 题材 | wuxia | 0 | wuxia |
| 17 | 题材 | daily | 0 | daily |
| 18 | 题材 | horror | 0 | horror |
| 19 | 阶段 | first_frame | 0 | first_frame |
| 20 | 阶段 | delivery | 0 | delivery |

### 3. 来源归属表（`_cond/_来源归属.yaml`：技能 → 默认标签；`null` ＝无默认）

```yaml
# 技能 → 默认标签归属表（供 t05 / tagplan 判落位）
# null   = 这套是通用规则，默认全 always
# 按分支 = 内部有多个风格，按 source 分支分开、不得合并
h3-realtime-toon-cgi: 画风域/toon_shaded
cinema-director: 按分支
ksrsdv7: 按分支
scene-tone-calibration: 按分支
ksr-director-plus: 按分支
h3-prompt-guide: null
short-drama-video-prompts: null
screenplay-dialogue-derivation: null
```

## 判定五条硬规矩

1. 按来源分组（技能→分支），一组当一套。
2. 组内仍可出 `always`：属「语言/格式/流程」或「通用视听语言」（换风格重拍仍成立：轴线、正反打、主光方向、景别递进逻辑）的条款 → `always`。
3. 一组可以对应多个标签：多分支（如 2D 美学 vs 3DCG 美学）分别归，不得合并。
4. 一条只挂一个标签，禁双挂。
5. 新建标签：`tag_reason` 必须写明「这是哪一套」；**单条也可成标签**（若它是该套的标志性要求，需写明）；**不设数量上限**，但 apply 必须打印新建清单。

## 两类标签的判定依据不同

| 类 | 例子 | 怎么判 |
|---|---|---|
| **套标签** | `画风域/toon_shaded`、`题材/wuxia`、未来的 `导演风格/…` | 看**来源**，走上面五条硬规矩 |
| **属性标签** | `内容/fight_only`、`内容/speed_check`、`内容/has_dialogue` | 看**稿子自身**（有没有打斗/高速/台词），由 `infer_tags` 自动推断；t05 遇到这类归属时**沿用现有归属、不重新判**，也不得因此触发新建标签 |

## 输出格式（严格按表，6 列，不增删、不改序）

表头逐字复制下面这行：

| # | id | 来源技能 | 落位 | tag_reason | reason |
|---|---|---|---|---|---|

- `id` 逐字照抄输入，不改、不增删行。
- `来源技能`：从 `source` 路径 `skills/<名>/…` 取 `<名>`；取不到写 `—`。
- `落位`：只允许 `always` 或 `轴/值`（如 `画风域/toon_shaded`）。**轴只能用现扫标签表里的六个轴之一，不得新建轴**。
- `tag_reason`：落位是**新建值**（现扫标签表里没有这个值）时必填，写明「这是哪一套」（为何现有标签都不适合）；单条也可成标签；**不设数量上限**。其余留 `—`。
- `reason`：只有「内容推翻来源默认」（来源有默认却改判 always，或来源无默认却改判某标签）时才必填，写依据原话；来源优先直接照默认时留 `—`。
- 表后补一行汇总：`always N ／ 条件 M ／ 新建值 K`。

## 禁止事项

- 禁止调用任何工具（terminal/read_file/ls 等）；三项输入已直接给足，本次只输出文本。
- 禁止不看来源归属就逐条凭感觉判；禁止同类规则判成不同标签。
- 禁止新建轴（只许 画风域／内容／结构／平台／题材／阶段）；禁止给新建标签值省掉 `tag_reason`。
- 禁止把「内容推翻」当默认——没有明确普适依据就按来源默认。
