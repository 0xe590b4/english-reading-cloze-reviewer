# 讲解视频：从批改结论到成片

批完之后，用户常说"能不能给讲讲"。这支片子不讲整篇课文，只讲**卷子上真正扣分的那几处**——分屏、逐句点亮、逐空排除，30 秒到 1 分钟。

先做 30 秒样片给用户看，确认版式和音色再扩成整支。不要一上来做 3 分钟。

## 一、环境自检

```bash
node -v && npm -v && ffmpeg -version | head -1 && say -v '?' | grep Tingting
```

四样齐了再往下。macOS 自带 `say`（中文音色 Tingting）；Linux 没有 `say`，改用其它 TTS 或让用户自己录音。**macOS 没有 `timeout` 命令**，别在脚本里用它。

## 二、装 Remotion 与官方 Skill

```bash
npx --yes skills@latest add remotion-dev/skills -g -y
```

一次会装上 `remotion-create` / `remotion-docs` / `remotion-markup` / `remotion-captions` / `remotion-upgrade`，落在 `~/.agents/skills/`。写代码前若要查 API，读 `remotion-docs` 的 SKILL.md，别凭记忆猜 props。

浏览器依赖单独拉一次：

```bash
npx remotion browser ensure
```

## 三、建工程

把本 Skill 的 `assets/remotion-starter/` 整个复制到工作目录，然后：

```bash
npm install
```

**必须前台跑。** 实测把 `npm install` 丢进后台任务，会落在网络受限的执行环境里，15 分钟一个包都装不上（npm cache tmp 卡在 6 MB 不动）；改前台执行，5 秒装完 242 个包。

## 四、配音与时间轴

固定流程：先出声，再按实测时长反推帧号。不要凭感觉估算秒数。

```bash
say -v Tingting -r 188 -o 01.aiff "先看原文，再看选项。这句话告诉我们，猫有自己的生物钟。"
ffmpeg -y -i 01.aiff -ar 44100 -ac 1 public/audio/01.wav
ffprobe -v error -show_entries format=duration -of csv=p=0 public/audio/01.wav
```

拿到秒数后，30fps 下 `帧数 = 秒数 × 30`，再留 6–15 帧让画面先落一下：

| 段 | 文案要点 | 实测时长 | 起点帧 | 长度 |
|---|---|---|---|---|
| 01 | 标题 + 今天讲什么 | 4.24s | 0 | 150 |
| 02 | 第 1 空的线索句 | 8.17s | 156 | 261 |
| 03 | 第 2 空的对比结构 | 7.96s | 417 | 255 |

配音用 `<Sequence from={起点帧}><Audio src={staticFile('audio/01.wav')} /></Sequence>` 挂在对应幕里。语音比画面长就补帧，比画面短就压下一幕的起点，**以音频为准，不要以文案字数估算**。

## 五、版式参数（已调好的，别重新发明）

1920×1080，左边原文右边题干，讲哪句哪句亮：

- 左栏 `width: 1010`，高度 880，圆角 16，`backgroundColor: rgba(255,255,255,0.028)`
- 右栏 `flex: 1`，选项 `width: 700`、`padding: 18px 24px`
- 非当前句 `opacity: 0.26`，当前句左侧 `3px` 金色竖条
- 句内关键词再叠一层金色底 `rgba(240,180,41,0.15)`
- 顶部 4px 进度条按帧推进，给观众"还剩多久"的预期
- 配色：底 `#0B0E13`、字 `#E6EDF3`、金 `#F0B429`、绿 `#3FB950`、红 `#F85149`、灰 `#8B949E`

模板里 `Passage` / `Option` / `Guess` / `Stage` / `LeftCol` / `RightCol` 都是现成的，改内容区数据即可，不用重写组件。

## 六、渲染

先抽查关键帧，别直接渲整支：

```bash
npx remotion still src/index.ts Lesson out/check.png --frame=300
npx remotion render src/index.ts Lesson out/lesson.mp4 --log=error
```

参考耗时：720 帧约 13 秒，1900 帧（63 秒片）约 30 秒。渲染完用 `ffprobe` 核时长和音轨，别信自己的感觉。

## 七、六个踩过的坑

1. **`npm install` 放后台会卡死**——见上文，前台跑。
2. **词索引算错**：`hl={[8,9]}` 是按空格切分后的下标。写之前把目标句 `split(' ')` 数一遍，否则高亮会移到隔壁词上。
3. **划线压住原因文字**：选项右侧有 `reason` 时，划线终点要把 `right` 从 16 推到 122，否则穿过"太绝对""无中生有"。
4. **预判气泡被拉满整行**：它在 flex 列里，必须给 `alignSelf: 'flex-start'`。
5. **左栏下方一大片空白**：给原文容器 `flex: 1` + `justifyContent: 'center'`，原文垂直居中；底部提示用 `marginTop: 'auto'` 压到边。
6. **改完不重渲就交付**：改源码后 `out/` 里的 mp4 还是旧版。每次改版都重渲一次，并用 `ffprobe` 确认时长没变。

## 八、内容边界

- **教材原文不要整篇搬。** 公开传播的片子用卷子里的句子要控制在必要范围；选项不完整时不要自己补完就当真题讲——在画面角落标"示例题"，并告诉用户补拍选项页。
- 片子只讲扣分点，不复述全文，不放"你真棒"。
- 音色是 `say` 的机器音，先做样片让用户听；要更自然再换商用 TTS，别默认替用户决定花钱。
- 成片交给用户时，同时给时长、分辨率、体积三项参数，方便他判断要不要再压。