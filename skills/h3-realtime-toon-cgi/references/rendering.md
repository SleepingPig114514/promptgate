# 全局渲染写法

先从镜头判断哪些表面、交叠与视角变化可见。在英文全局段开头写明这是实机实时三维渲染（real-time 3D toon-shaded game render）。随后用连贯的描述交代以下规则，将本次镜头内能直接看到的结果写进提示词。沿用用户的画幅、构图、镜头、时长和参考分工。

## 视觉定位与 Ref2VA 映射

本风格是三维角色模型加卡通着色的实时渲染，不是手绘赛璐璐或二维插画。提示词的主语写成引擎内渲染的三维角色模型，明暗由材质与光照驱动，形体靠明暗交界与背景的亮度差、色相差分开，环境是有透视、倒角、材质反射和景深的三维场景。

完整提示词按 Ref2VA 六段式交付：风格句放在 detailed_description 的 `[Shot 1]` 之前，材质与光照规则写在风格句之后的全局段，动作带来的明暗变化写进对应分镜。各画风内容在六段中的归属、数值锚点、景别取舍和风格参考图的写法见 [Ref2VA 风格映射](ref2va-style-mapping.md)。

约束尽量用肯定句写成画面上应有的样子，少用 no、without、avoid 开头的句子。

## 从造型到照明

1. **建模与曲线。** 先交代大轮廓和可辨三维体积。脸由圆弧面颊、短鼻侧面、收窄的下颌和清楚的上眼睑组织。按参考保留体型和比例，用连续人体曲线衔接服装折角、分片、袖口和硬件。头发按体块分成有厚度的交叠发束，交代发尖收窄、内外层遮挡和侧面体积。对特殊附肢按参考保留根部、结构和剪影。
2. **二分与固有色色块。** 二分是主亮面与主暗面的组织方式。块内可有窄过渡和轻微体积渐变，肤色、头发、织物和硬件各自保留不同的暗部色相、边界硬度和亮度跨度。区分物体固有色、随方向变化的大块暗面，以及刘海下、衣领内、织物搭接处的小面积深遮蔽。保持大块面可读。服装配色、里外侧分色与饰品强调色取自参考。
3. **脸部、眼睛和鼻部。** 让脸部明暗随头部和光向关系连续变化。柔光近景保留宽缓的脸颊过渡，直射光和明确遮挡按实际位置加清晰暗边。参见 [面部渲染](face-rendering.md)。鼻侧面的亮暗与轻细鼻线随视角变化。保留虹膜内的形状、分色及方向，小反光给图案留出空间。发束和眼睑的遮挡随视角自然变化。
4. **轮廓与内线。** 皮肤和大块织物的外形靠受光面与背景的亮度差、暗面与背景的色相差分开，边缘是一段窄而干净的明暗过渡，不依赖连续的深色外轮廓。线只作为发丝般细、颜色贴近相邻暗部的结构线，出现在发束交叠、发饰与金属件边缘、蕾丝边、衣服结构缝、折边和上眼睑处。发尾和细饰品保留清晰剪影。近推和转头时，边缘随投影形状和明暗交界移动。
5. **材质与细节。** 逐项确定固有色、暗部颜色、亮斑宽度和位置、表面纹理与厚薄。皮肤用宽弱反射；有色发束用沿曲面移动、在束与束之间断开的亮带；哑光布料用低对比软亮面和局部褶内遮蔽；缎面亮带顺着折边转折，提花或印花贴着衣料；网纱同时保留底层肤色和可辨花纹；硬壳和金属用更清楚的边缘高光与有色反射。浅浮纹、缝线和磨损集中在接缝、折边、扣件和实际接触处。按实际参考选材质。
6. **角色与环境照明。** 给出具体主光方向和补光来源，保留角色脸部与服装的可读暗面，使环境投影与反光服从相同空间关系。场景形体用尺度、倒角、板缝和接触阴影落实。粗糙材料的反射宽而弱，光洁表面的反光更集中。若有玻璃，分别写反射与透过层和镜头移动时的视差。仅在镜头需要时写局部高光泛光或其他光效。
7. **运动中的光线。** 全局定义哪些高光、阴影与服装纹理受表面朝向和视角控制。分镜中选一两个可直接观察的变化。例如转头后脸颊暗面沿轮廓移动，移动机位时玻璃反射滑过但仍能看到水中物体。二级运动根据当前部件的连接和受力展开。

避免仅靠 crispy cel shading、cinematic lighting 或 detailed materials 等抽象标签交付。短提示词可以合并句子，保留材质之间的差异及其可见表现。以上是可复用的视觉目标。

## 暖光室内双人截图｜可迁移的渲染判断

- **二分与过渡。** 用成组亮暗面维持形体。刘海、领口、指节与手套交界、袖口硬件等遮挡处用短而清楚的暗边。脸颊、发束宽面和鼓起的衣袖随曲率保留更宽的过渡。按局部形体和受光条件选择边缘硬度。
- **光照范围、色调与配色。** 让灯的暖亮区从近白灯面经奶黄色过渡到邻近墙面，在距离和遮挡下衰减。远离主光的门、格栅及装备可保留低饱和蓝灰和炭色。根据固有色分别组织有色暗面，例如珊瑚红发落到砖红阴面，奶油金发落到浅金棕。小面积亮色饰件在深色附近更易辨认。其它场景按实际光源调整色温和范围。
- **用相邻表面明确材质差异。** 同一光位下，皮肤呈宽柔亮面，低光泽手套靠指节剪影和接触线读形，浅布的宽亮面随褶皱转折、暗部偏有色灰，较厚的袖面由鼓度与分片缝线表现。扣件和铆钉以短而清楚的倒角亮边塑形。头发和辫子先用发束的大面与叠压表现厚度，细节集中在束间、缝线、折边和接触处。
- **环境表面与边缘处理。** 用砖缝、凸边和局部凹暗表现砖墙厚度，用低对比斑驳表现哑光墙面，用开孔、圆角和旋钮分清道具结构。描边从表面暗色取色，发束交叠偏深红棕，浅色表面用更细的有色线，眼睑、布边和硬件可加重。灯旁轻微扩散和少量边缘色偏属于按画面需要启用的效果。

## 英文示例｜带鲸尾的角色与水族馆玻璃

This is a real-time 3D gameplay shot in a real-time 3D toon-shaded anime game render. Model the cheek and tapered jaw as continuous planes and build the long navy-to-pale-blue hair from thick, overlapping locks with tapered ends. Preserve the looped forelock, fin-shaped ears and broad paired tail flukes. Use clear navy, pale blue and ivory local-color blocks. Give the far cheek one coherent warm-rose shadow with a narrow transition, and a smaller, deeper shadow beneath the fringe. Keep the nose accent fine and angle-dependent. A thin colored contour follows the illuminated cheek, with stronger edges at overlapping hair locks, the sailor collar and the fluke silhouette.

Across the curved locks, break the cool satin highlight bands at the lock boundaries. The ivory blouse carries a broad soft highlight, with muted lavender shadows at sleeve folds and under the collar. The matte navy pleats keep distinct darker valleys and clean folded edges. Give the blue tail a broad, subdued highlight that wraps around its curved volume, with tighter shading where the flukes meet. Cool light from the observation tank and softer neutral room fill establish the character's light and shadow shapes. The glass carries a faint grazing reflection of the room, while the fish remain legible in a distinct transmitted layer behind the pane. As the camera slides toward front three-quarter and she raises her chin, the cheek shadow shifts with her head and the reflection slides across the glass relative to the fish.

## 用同一方法判断不同镜头

| 输入和镜头 | 写入提示词的决定 |
|---|---|
| 白底正面角色参考图，近距离肖像 | 从参考确认脸型、眼眉、虹膜和发饰。用中性斜前人物主光与弱补光交代近侧面颊和远侧暗面。背景保持白色，主要材质预算留给眼、发、皮肤和上衣。 |
| 参考图中的缎面服装，室内坐下 | 根据上衣结构、坐姿支撑和主光方向写腰胯褶皱、缎面亮带及贴着布面移动的提花。座垫表面较哑，受力处轻微下陷。镜头只在看得见该变化时明确描述。 |
| 短发、棉质外套与硬质扣件，夜间站台 | 根据明确的站台灯和环境色组织亮面、有色暗面及投影。短发用窄而分段的亮带，棉布用广而弱的漫反射，扣件用小而清楚的高光。 |
| 角色走向玻璃，镜头由侧面到正面 | 用侧面确认轮廓和附着，正面保留身份特征。交代玻璃反射与透过层随角度变化、头转时脸部暗面移动，以及确实在画面里的衣料或配件收势。 |

每个示例只展示如何从画面观察得出写法。换角色、光位、服装、画幅或运镜时重新判断。首先保留用户要求的动作和构图，再按其可见范围取舍。
