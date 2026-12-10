import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

/* ═══════════════════════════════════════════════════════════════
   讲解视频模板：左边原文，右边题干，讲到哪句哪句亮，其余压暗。
   要改的只有下面「内容区」和「时间轴」两块，组件本身不用动。
   ═══════════════════════════════════════════════════════════════ */

const C = {
  bg: '#0B0E13',
  panel: 'rgba(255,255,255,0.028)',
  ink: '#E6EDF3',
  dim: '#8B949E',
  gold: '#F0B429',
  green: '#3FB950',
  red: '#F85149',
  line: 'rgba(230,237,243,0.12)',
};

const FONT =
  '"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Helvetica Neue", sans-serif';
const SERIF = '"Georgia", "Times New Roman", serif';

// ── 内容区：改这里 ────────────────────────────────────────────

type Opt = {
  label: string;
  text: string;
  state: 'out' | 'ok';
  /** 划掉的原因，两到四个字，如「熬夜」「太绝对」 */
  reason?: string;
  /** 出现帧（相对本幕） */
  delay: number;
  /** 划掉的帧，state=out 时用 */
  crossAt?: number;
  /** 变绿的帧，state=ok 时用 */
  okAt?: number;
};

const TITLE = {
  eyebrow: '初中英语 · 阅读 + 完形 · 七年级',
  /** 用 ** 包住的词会显示成金色 */
  big: ['Read the passage,', 'not the **options**.'],
  sub: '左边原文，右边题干 —— 讲到哪句，哪句亮。',
  footer: '过程批改示范课 · 第 1 讲',
};

const SCENE = {
  tag: '完形填空 · 第 1 空',
  lines: [
    'Most people believe that memory works like a camera.',
    'It records what happens, and plays it back when needed.',
    'Scientists now think this picture is ___1___: memory rebuilds itself every time.',
  ],
  /** 当前讲到第几句（从 0 数） */
  active: 2,
  /** 句内高亮的词序号（按空格切分，从 0 数） */
  hl: [8, 9] as [number, number],
  /** 高亮的起止帧（相对本幕） */
  hlWindow: [34, 210] as [number, number],
  hint: '空格前是 is，冒号后面是对它的解释 → 先定方向：这个说法不成立',
  guess: '是错的',
  options: [
    {label: 'A', text: 'simple', state: 'out', reason: '反义', delay: 104, crossAt: 150},
    {label: 'B', text: 'wrong', state: 'ok', delay: 112, okAt: 196},
    {label: 'C', text: 'perfect', state: 'out', reason: '太绝对', delay: 120, crossAt: 165},
    {label: 'D', text: 'strange', state: 'out', reason: '无中生有', delay: 128, crossAt: 180},
  ] as Opt[],
  caption: '冒号后面就是对空格的解释 → 选 wrong，B。',
};

const RECAP = [
  {n: '1', title: '通读盲猜', body: '先不看选项，在每个空格上方写下意思和词性。'},
  {n: '2', title: '逐句定位', body: '把题号写在原文对应句旁，用 before / after 找线索。'},
  {n: '3', title: '排除留痕', body: '选完把另外三个各划一道，旁边写两个字错因。'},
];

// ── 时间轴（帧，30fps）：配音改了，这里一起改 ─────────────────

export const T = {
  title: [0, 150] as [number, number],
  scene: [150, 560] as [number, number],
  recap: [560, 720] as [number, number],
};

export const DURATION = 720;

/** 配音：把 01.wav 放进 public/audio/ 后改成 true */
const USE_AUDIO = false;

/* ═══════════════════════════════════════════════════════════════
   以下不用改
   ═══════════════════════════════════════════════════════════════ */

const clamp = (f: number, a: number, b: number, from = 0, to = 1) =>
  interpolate(f, [a, b], [from, to], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

const Background: React.FC = () => (
  <AbsoluteFill
    style={{
      backgroundColor: C.bg,
      backgroundImage:
        'radial-gradient(circle at 10% 6%, rgba(240,180,41,0.07), transparent 40%), radial-gradient(circle at 92% 94%, rgba(88,166,255,0.07), transparent 42%)',
    }}
  />
);

const Progress: React.FC = () => {
  const f = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        height: 4,
        width: `${(f / durationInFrames) * 100}%`,
        backgroundColor: C.gold,
        opacity: 0.8,
      }}
    />
  );
};

const Tag: React.FC<{children: React.ReactNode; color?: string}> = ({
  children,
  color = C.dim,
}) => (
  <div
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: 12,
      fontSize: 24,
      letterSpacing: 2,
      color,
      fontFamily: FONT,
      fontWeight: 500,
    }}
  >
    <span style={{width: 32, height: 2, backgroundColor: color, display: 'inline-block'}} />
    {children}
  </div>
);

/** 左栏原文：整段常驻，当前句亮，其余压到 0.26 */
const Passage: React.FC<{
  lines: string[];
  active: number;
  hl: [number, number];
  hlWindow: [number, number];
  size?: number;
}> = ({lines, active, hl, hlWindow, size = 33}) => {
  const f = useCurrentFrame();
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        gap: 22,
        flex: 1,
        fontFamily: SERIF,
        fontSize: size,
        lineHeight: 1.75,
      }}
    >
      {lines.map((line, li) => {
        const isActive = li === active;
        const appear = clamp(f, li * 5, li * 5 + 16);
        const lit = isActive ? 1 : 0.26;
        return (
          <div
            key={li}
            style={{
              opacity: appear * lit,
              display: 'flex',
              flexWrap: 'wrap',
              columnGap: '0.3em',
              rowGap: '0.18em',
              paddingLeft: 20,
              borderLeft: `3px solid ${isActive && f >= hlWindow[0] ? C.gold : 'transparent'}`,
            }}
          >
            {line.split(' ').map((w, i) => {
              const on =
                isActive && i >= hl[0] && i <= hl[1] && f >= hlWindow[0] && f <= hlWindow[1];
              // 坑 7：空格落在高亮区间里会被当成普通词上色，渲染成金色色块，像打码。
              // 一律画成透明字 + 下划线，绝不给底色。
              if (/^_+$/.test(w)) {
                return (
                  <span
                    key={i}
                    style={{
                      color: 'transparent',
                      borderBottom: `2px solid ${isActive ? C.gold : 'rgba(230,237,243,0.45)'}`,
                      paddingBottom: 10,
                      marginBottom: -10,
                    }}
                  >
                    {w}
                  </span>
                );
              }
              return (
                <span
                  key={i}
                  style={{
                    color: on ? C.gold : C.ink,
                    backgroundColor: on ? 'rgba(240,180,41,0.15)' : 'transparent',
                    borderRadius: 5,
                    padding: on ? '0 6px' : 0,
                  }}
                >
                  {w}
                </span>
              );
            })}
          </div>
        );
      })}
    </div>
  );
};

const Option: React.FC<Opt & {f: number}> = ({
  label,
  text,
  state,
  reason,
  delay,
  crossAt = 200,
  okAt = 0,
  f,
}) => {
  const {fps} = useVideoConfig();
  const p = spring({frame: f - delay, fps, config: {damping: 200}});
  const slash = spring({frame: f - crossAt, fps, config: {damping: 200}});
  const isOut = state === 'out' && f >= crossAt;
  const isOk = state === 'ok' && f >= okAt;

  return (
    <div
      style={{
        position: 'relative',
        width: 700,
        padding: '18px 24px',
        borderRadius: 12,
        border: `2px solid ${isOk ? C.green : isOut ? 'rgba(248,81,73,0.4)' : C.line}`,
        backgroundColor: isOk ? 'rgba(63,185,80,0.13)' : 'rgba(255,255,255,0.025)',
        opacity: p,
        transform: `translateY(${(1 - p) * 14}px)`,
        fontFamily: FONT,
        display: 'flex',
        alignItems: 'center',
        gap: 14,
        boxSizing: 'border-box',
        overflow: 'hidden',
      }}
    >
      <span
        style={{
          fontSize: 26,
          fontWeight: 700,
          width: 22,
          color: isOk ? C.green : isOut ? C.red : C.dim,
        }}
      >
        {label}
      </span>
      <span
        style={{
          fontSize: 30,
          lineHeight: 1.4,
          color: isOut ? C.dim : C.ink,
          fontFamily: SERIF,
          flex: 1,
        }}
      >
        {text}
      </span>
      {isOut && reason ? (
        <span style={{fontSize: 19, color: C.red, opacity: clamp(f, crossAt, crossAt + 10)}}>
          {reason}
        </span>
      ) : null}
      {isOk ? <span style={{fontSize: 30, color: C.green}}>✓</span> : null}
      {isOut ? (
        <div
          style={{
            position: 'absolute',
            left: 16,
            right: reason ? 122 : 16,
            top: '50%',
            height: 2,
            backgroundColor: C.red,
            transformOrigin: 'left center',
            transform: `scaleX(${slash})`,
          }}
        />
      ) : null}
    </div>
  );
};

/** 预判词气泡：alignSelf 必须给，否则在 flex 列里会被拉成整行 */
const Guess: React.FC<{delay: number; text: string}> = ({delay, text}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - delay, fps, config: {damping: 14, mass: 0.7}});
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 12,
        padding: '10px 20px',
        borderRadius: 999,
        border: `2px dashed ${C.gold}`,
        backgroundColor: 'rgba(240,180,41,0.10)',
        transform: `scale(${p})`,
        opacity: Math.min(1, p * 1.4),
        alignSelf: 'flex-start',
      }}
    >
      <span style={{fontSize: 19, color: C.gold, fontFamily: FONT}}>预判</span>
      <span style={{fontSize: 26, color: C.gold, fontFamily: FONT, fontWeight: 600}}>
        {text}
      </span>
    </div>
  );
};

const Stage: React.FC<{tag: React.ReactNode; children: React.ReactNode}> = ({
  tag,
  children,
}) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{padding: '66px 84px', display: 'flex', flexDirection: 'column'}}>
      <div style={{opacity: clamp(f, 0, 10)}}>
        <Tag color={C.gold}>{tag}</Tag>
      </div>
      <div
        style={{
          display: 'flex',
          gap: 52,
          flex: 1,
          marginTop: 30,
          alignItems: 'flex-start',
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};

const LeftCol: React.FC<{children: React.ReactNode}> = ({children}) => (
  <div
    style={{
      width: 1010,
      padding: '34px 34px 34px 30px',
      borderRadius: 16,
      backgroundColor: C.panel,
      border: '1px solid rgba(230,237,243,0.08)',
      display: 'flex',
      flexDirection: 'column',
      gap: 16,
      boxSizing: 'border-box',
      height: 880,
      overflow: 'hidden',
    }}
  >
    {children}
  </div>
);

const RightCol: React.FC<{children: React.ReactNode}> = ({children}) => (
  <div
    style={{
      flex: 1,
      display: 'flex',
      flexDirection: 'column',
      gap: 14,
      height: 880,
      paddingTop: 8,
    }}
  >
    {children}
  </div>
);

/** 把 **词** 渲染成金色 */
const accent = (text: string): React.ReactNode =>
  text.split('**').map((part, i) =>
    i % 2 === 1 ? (
      <span key={i} style={{color: C.gold}}>
        {part}
      </span>
    ) : (
      <React.Fragment key={i}>{part}</React.Fragment>
    ),
  );

const TitleScene: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - 6, fps, config: {damping: 200}});
  const [l1, l2] = TITLE.big;
  return (
    <AbsoluteFill style={{padding: '96px 120px'}}>
      <div style={{opacity: clamp(f, 0, 14)}}>
        <Tag>{TITLE.eyebrow}</Tag>
      </div>
      <div
        style={{
          marginTop: 140,
          fontFamily: SERIF,
          fontSize: 92,
          lineHeight: 1.35,
          color: C.ink,
          opacity: p,
          transform: `translateY(${(1 - p) * 28}px)`,
          maxWidth: 1500,
        }}
      >
        {accent(l1)}
        <br />
        {accent(l2)}
      </div>
      <div
        style={{
          marginTop: 56,
          fontFamily: FONT,
          fontSize: 38,
          color: C.dim,
          opacity: clamp(f, 34, 48),
        }}
      >
        {TITLE.sub}
      </div>
      <div
        style={{
          position: 'absolute',
          right: 120,
          bottom: 86,
          fontFamily: FONT,
          fontSize: 21,
          color: C.dim,
          opacity: clamp(f, 50, 64),
          letterSpacing: 3,
        }}
      >
        {TITLE.footer}
      </div>
    </AbsoluteFill>
  );
};

const TeachScene: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <Stage tag={SCENE.tag}>
      <LeftCol>
        <div
          style={{
            fontFamily: FONT,
            fontSize: 17,
            color: 'rgba(139,148,158,0.7)',
            letterSpacing: 2,
          }}
        >
          PASSAGE
        </div>
        {/* 坑 8：只有一两行的幕，33px 会把左栏空掉一半；短幕放大到 40。 */}
        <Passage
          lines={SCENE.lines}
          active={SCENE.active}
          hl={SCENE.hl}
          hlWindow={SCENE.hlWindow}
          size={SCENE.lines.length <= 2 ? 40 : 33}
        />
        <div style={{marginTop: 'auto'}}>
          <div
            style={{
              fontFamily: FONT,
              fontSize: 22,
              lineHeight: 1.55,
              color: C.dim,
              opacity: clamp(f, 70, 82),
            }}
          >
            {SCENE.hint}
          </div>
        </div>
      </LeftCol>

      <RightCol>
        <Guess delay={72} text={SCENE.guess} />
        {SCENE.options.map((o) => (
          <Option key={o.label} {...o} f={f} />
        ))}
        <div style={{marginTop: 'auto'}}>
          <div
            style={{
              fontFamily: FONT,
              fontSize: 28,
              lineHeight: 1.5,
              color: C.green,
              opacity: clamp(f, 210, 224),
            }}
          >
            {SCENE.caption}
          </div>
        </div>
      </RightCol>
    </Stage>
  );
};

const RecapScene: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{padding: '86px 110px', display: 'flex', flexDirection: 'column'}}>
      <div style={{opacity: clamp(f, 0, 10)}}>
        <Tag color={C.gold}>这套卷子，三个动作</Tag>
      </div>
      <div style={{display: 'flex', gap: 36, marginTop: 70, flex: 1, alignItems: 'center'}}>
        {RECAP.map((s, i) => (
          <div
            key={s.n}
            style={{
              flex: 1,
              minHeight: 320,
              padding: '40px 36px',
              borderRadius: 16,
              backgroundColor: C.panel,
              border: '1px solid rgba(230,237,243,0.08)',
              opacity: clamp(f, 16 + i * 12, 30 + i * 12),
              transform: `translateY(${(1 - clamp(f, 16 + i * 12, 30 + i * 12)) * 20}px)`,
            }}
          >
            <div style={{fontFamily: SERIF, fontSize: 56, color: C.gold, lineHeight: 1.1}}>
              {s.n}
            </div>
            <div
              style={{
                fontFamily: FONT,
                fontSize: 34,
                color: C.ink,
                marginTop: 18,
                fontWeight: 600,
              }}
            >
              {s.title}
            </div>
            <div
              style={{
                fontFamily: FONT,
                fontSize: 24,
                lineHeight: 1.6,
                color: C.dim,
                marginTop: 14,
              }}
            >
              {s.body}
            </div>
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* 时间轴：每幕一个 Sequence，配音用 Audio 挂在对应幕里 */
export const Lesson: React.FC = () => (
  <AbsoluteFill style={{backgroundColor: C.bg}}>
    <Background />
    <Progress />

    <Sequence from={T.title[0]} durationInFrames={T.title[1] - T.title[0]}>
      <TitleScene />
      {USE_AUDIO ? <Audio src={staticFile('audio/01.wav')} /> : null}
    </Sequence>

    <Sequence from={T.scene[0]} durationInFrames={T.scene[1] - T.scene[0]}>
      {/* 配音从第 15 帧起，让画面先落一下 */}
      {USE_AUDIO ? (
        <Sequence from={15}>
          <Audio src={staticFile('audio/02.wav')} />
        </Sequence>
      ) : null}
      <TeachScene />
    </Sequence>

    <Sequence from={T.recap[0]} durationInFrames={T.recap[1] - T.recap[0]}>
      <RecapScene />
      {USE_AUDIO ? <Audio src={staticFile('audio/03.wav')} /> : null}
    </Sequence>
  </AbsoluteFill>
);