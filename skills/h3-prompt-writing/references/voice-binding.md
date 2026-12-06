# 声线归属：谁的声音念哪句

## 症状与定位

台词写对了、画面也对，但**成片里念词的是另一个人**（常见是画内可见那个人的嗓子）。不是画面状态问题，是音频绑定问题。三处缺口，缺一处就会犯：

| 处 | 写了什么 | 缺了会怎样 |
|---|---|---|
| 图→人 | `图 1 → <Picture 1> → <Subject 1>` | 外观与身份错位，与声线错叠加 |
| **音→说话人** | `<Audio 1> is the voice-timbre reference for <Subject 2> (S2).` | 模型拿画内可见者的音色去念画外台词 |
| 画外句式 | `<Subject 2> (S2) speaks from off-screen at frame right` | 台词被读成后期旁白，人物失去现场归属 |

## 机制（决定能不能靠提示词救）

参考音频**整段编码成 `audio_latent` 直接进模型，音色与台词在同一个信号里，没有「只取音色不取台词」的开关**（`comfy_extras/nodes_minimax_h3.py:361-366`）。推论：

- 工作流里只挂了一条 A 的参考音频，整条 latent 就是 A 的嗓子——**稿子写成什么都没用**。
- 参考音频里如果录着目标台词本身，模型会连台词一起搬（物理层面，非提示词可挡）。

所以「声线错了」先查工作流槽位挂了谁，再查稿。只改稿不改槽位 = 白改。

## 写法（照 `h3-prompt-guide` §3.7／§5.1）

在 subject_definitions 之后：

```text
<Audio 1> is the voice-timbre reference for <Subject 2> (S2).
```

画外说话**必须二选一，不许用模糊句**——写 `the voice comes from out of frame` 这类说法，模型读不到「这声音属于现场哪个人」：

| 情形 | 写法 |
|---|---|
| 旁白式画外音（说话人不在这一镜的时空） | `says in an off-screen voiceover` ＋ 说明画内那人嘴唇保持闭合 |
| **现场人物在画框外说话**（人在场、只是没拍到） | `<Subject N> (Sx) speaks from off-screen at frame left / right`，**不许用 voiceover** |

两者混用，成片会出现「人明明在桌边，声音却像回忆解说」（原文原话）。

台词句前可再加一句锚定：`the voice belongs to <Subject 2> and <Audio 1>`。

## 自检

1. `grep -n "<Audio" 稿.md` —— 有台词却没有 `<Audio N>`，直接判不可靠（除非本段完全不用参考音频、只用文字音色）。
2. `grep -n "out of frame\|from off-screen\|voiceover" 稿.md` —— 命中前者且不是后两者的写法，按「模糊句」改掉。
3. `<Audio N>` 指向的必须是**说这句台词的人**，不是画内可见的另一个人。
4. 全程不发声的对象不要给 `(Sx)`——给了等于告诉模型这人要开口。
