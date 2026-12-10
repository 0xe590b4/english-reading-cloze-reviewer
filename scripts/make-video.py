#!/usr/bin/env python3
"""出片自动化（半自动）：处方定选题 → 生成 Lesson.tsx + 配音文案 + 时间轴。

渲染仍走 Remotion，本脚本只消掉"手抄分镜 / 手写组件 / 手排时间轴"这三步苦力。

用法：
  make-video.py scenes.json --out src/Lesson.tsx
      读场景 JSON，生成完整多场景 Lesson.tsx（fix 写句/改错 + mcq 完形/阅读）。

  make-video.py scenes.json --out src/Lesson.tsx --durations "11.79,19.01,14.84,21.47"
      按 ffprobe 实测时长（秒，顺序=标题+各场景+总结）反推时间轴（30fps）。

  make-video.py scenes.json --out public/audio/scripts.txt --scripts
      只生成配音文案清单，一段一行，喂给 macOS say / TTS。

scenes.json 结构（kind 二选一）：
  {
    "title": {"eyebrow": "", "big": ["", ""], "sub": "", "footer": ""},
    "scenes": [
      { "kind": "fix", "tag": "", "lines": [""], "active": 0, "hl": [a,b],
        "hint": "", "clue": "", "answer": "", "wrong": "", "why": "", "caption": "" },
      { "kind": "mcq", "tag": "", "lines": [""], "active": 0, "hl": [a,b],
        "hint": "", "guess": "", "caption": "",
        "options": [{"label":"A","text":"","state":"out","reason":"太绝对",
                     "delay":104,"crossAt":150,"okAt":0}] }
    ],
    "recap": [{"n": "1", "title": "", "body": ""}]
  }

big 里的 **词** 会渲染成金色；lines 里的 ___ 会画成空格下划线（填空）。
只依赖标准库。渲染命令：npx remotion render src/index.ts Lesson out/xxx.mp4
"""

import argparse
import json
import os
import sys

FPS = 30


def ts_str(s):
    """把任意文本变成 TS 单引号字符串字面量。"""
    return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n") + "'"


def plain(s):
    return str(s).replace("**", "")


def speech(*parts):
    """把多段解说拼成一句，缺句号才补，不产生「。。」「？。」。"""
    s = ""
    for p in parts:
        p = plain(p).strip()
        if not p:
            continue
        if s and s[-1] not in "。！？.!?；;，,":
            s += "。"
        s += p
    return s


def build_title(t):
    return "\n".join([
        "const TITLE = {",
        f"  eyebrow: {ts_str(t['eyebrow'])},",
        f"  big: [{ts_str(t['big'][0])}, {ts_str(t['big'][1])}],",
        f"  sub: {ts_str(t['sub'])},",
        f"  footer: {ts_str(t['footer'])},",
        "};",
    ])


def build_scenes(scenes):
    out = ["const SCENES: Scene[] = ["]
    for s in scenes:
        kind = s.get("kind", "fix")
        lines = json.dumps(s["lines"], ensure_ascii=False)
        hl = s["hl"]
        parts = [
            f"    kind: {ts_str(kind)},",
            f"    tag: {ts_str(s['tag'])},",
            f"    lines: {lines},",
            f"    active: {int(s.get('active', 0))},",
            f"    hl: [{int(hl[0])}, {int(hl[1])}] as [number, number],",
            f"    hint: {ts_str(s['hint'])},",
        ]
        if kind == "fix":
            for k in ("clue", "answer", "wrong", "why", "caption"):
                parts.append(f"    {k}: {ts_str(s[k])},")
        else:  # mcq
            parts.append(f"    guess: {ts_str(s['guess'])},")
            parts.append(f"    caption: {ts_str(s['caption'])},")
            parts.append("    options: [")
            for o in s["options"]:
                o_ts = (
                    "{ label: " + ts_str(o["label"])
                    + ", text: " + ts_str(o["text"])
                    + ", state: " + ts_str(o["state"])
                    + ", reason: " + ts_str(o.get("reason", ""))
                    + ", delay: " + str(int(o["delay"]))
                    + ", crossAt: " + str(int(o.get("crossAt", 150)))
                    + ", okAt: " + str(int(o.get("okAt", 0)))
                    + " },"
                )
                parts.append("      " + o_ts)
            parts.append("    ] as Opt[],")
        out.append("  {")
        out.extend(parts)
        out.append("  },")
    out.append("];")
    return "\n".join(out)


def build_recap(recap):
    out = ["const RECAP = ["]
    for r in recap:
        out.append("  {")
        out.append(f"    n: {ts_str(r['n'])},")
        out.append(f"    title: {ts_str(r['title'])},")
        out.append(f"    body: {ts_str(r['body'])},")
        out.append("  },")
    out.append("];")
    return "\n".join(out)


def build_timeline(durations):
    """durations: [标题, 场景1..N, 总结] 的秒数，30fps 反推。"""
    bounds, cur = [], 0
    for d in durations:
        end = cur + max(1, round(float(d) * FPS))
        bounds.append([cur, end])
        cur = end
    title = bounds[0]
    scenes = bounds[1:-1]
    recap = bounds[-1]
    scene_rows = ",\n".join(f"    [{a}, {b}]" for a, b in scenes)
    n_audio = 1 + len(scenes) + 1
    audio = ", ".join(f"'{i:02d}'" for i in range(1, n_audio + 1))
    return "\n".join([
        "// 时间轴由 make-video.py 按 ffprobe 实测时长 ×30 反推",
        "export const T = {",
        f"  title: [{title[0]}, {title[1]}] as [number, number],",
        "  scenes: [",
        scene_rows,
        "  ] as [number, number][],",
        f"  recap: [{recap[0]}, {recap[1]}] as [number, number],",
        "};",
        "",
        f"export const DURATION = {cur};",
        "",
        f"const AUDIO = [{audio}];",
    ])


def build_timeline_placeholder(n_scenes):
    scene_rows = ",\n".join("    [0, 0]" for _ in range(n_scenes))
    n_audio = 1 + n_scenes + 1
    audio = ", ".join(f"'{i:02d}'" for i in range(1, n_audio + 1))
    return "\n".join([
        "// TODO: 配音后 ffprobe 量每段秒数，跑 `make-video.py scenes.json --durations \"...\"` 重新生成",
        "export const T = {",
        "  title: [0, 0] as [number, number],",
        "  scenes: [",
        scene_rows,
        "  ] as [number, number][],",
        "  recap: [0, 0] as [number, number],",
        "};",
        "",
        "export const DURATION = 0;",
        "",
        f"const AUDIO = [{audio}];",
    ])


def build_scripts(title, scenes, recap):
    out = []
    out.append("01 标题")
    out.append("   " + speech(title['eyebrow'], title['big'][0], title['big'][1], title['sub']))
    for i, s in enumerate(scenes, start=2):
        out.append(f"{i:02d} {plain(s['tag'])}")
        if s.get("kind", "fix") == "fix":
            out.append("   " + speech(s['hint'], s['clue'], s['answer'], s['why'], s['caption']))
        else:
            out.append("   " + speech(s['hint'], "先盲猜：" + s['guess'], s['caption']))
    out.append(f"{len(scenes) + 2:02d} 总结")
    for r in recap:
        out.append("   " + speech(r['title'], r['body']))
    return "\n".join(out) + "\n"


# ── 组件模板（固定部分，生成时只把 @DATA@ 换成上面产出的内容）──────────

TEMPLATE = r'''import React from 'react';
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
   由 make-video.py 生成的多场景讲解片。
   左边原文/原句，右边解题过程，讲到哪句哪句亮，其余压暗。
   配音放在 public/audio/ 下，01.wav 起顺序对应 AUDIO。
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

// ── 内容区 ──────────────────────────────────────────────────

type Opt = {
  label: string;
  text: string;
  state: 'out' | 'ok';
  reason?: string;
  delay: number;
  crossAt?: number;
  okAt?: number;
};

type Scene = {
  kind: 'fix' | 'mcq';
  tag: string;
  lines: string[];
  active: number;
  hl: [number, number];
  hint: string;
  clue?: string;
  answer?: string;
  wrong?: string;
  why?: string;
  caption?: string;
  guess?: string;
  options?: Opt[];
};

@DATA@

/* ═══════════════════════════════════════════════════════════════
   以下为组件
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
        gap: 24,
        flex: 1,
        fontFamily: SERIF,
        fontSize: size,
        lineHeight: 1.7,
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

const Clue: React.FC<{delay: number; text: string}> = ({delay, text}) => {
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
        maxWidth: 760,
      }}
    >
      <span style={{fontSize: 19, color: C.gold, fontFamily: FONT, flexShrink: 0}}>查法</span>
      <span style={{fontSize: 24, color: C.gold, fontFamily: FONT, fontWeight: 600}}>{text}</span>
    </div>
  );
};

const AnswerCard: React.FC<{
  delay: number;
  answer: string;
  wrong: string;
}> = ({delay, answer, wrong}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - delay, fps, config: {damping: 200}});
  return (
    <div
      style={{
        width: 700,
        padding: '24px 26px',
        borderRadius: 14,
        border: `2px solid ${C.green}`,
        backgroundColor: 'rgba(63,185,80,0.10)',
        opacity: p,
        transform: `translateY(${(1 - p) * 14}px)`,
        fontFamily: FONT,
        boxSizing: 'border-box',
      }}
    >
      <div style={{fontSize: 18, letterSpacing: 3, color: C.dim}}>正确写法</div>
      <div
        style={{
          marginTop: 10,
          fontFamily: SERIF,
          fontSize: 34,
          lineHeight: 1.4,
          color: C.green,
        }}
      >
        {answer}
      </div>
      <div style={{marginTop: 12, fontSize: 20, lineHeight: 1.4, color: C.red}}>
        卷面写的是 <span style={{textDecoration: 'line-through'}}>{wrong}</span>
      </div>
    </div>
  );
};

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
      <span style={{fontSize: 26, color: C.gold, fontFamily: FONT, fontWeight: 600}}>{text}</span>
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
      gap: 18,
      height: 880,
      paddingTop: 8,
    }}
  >
    {children}
  </div>
);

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
          marginTop: 130,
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
          marginTop: 46,
          fontFamily: FONT,
          fontSize: 38,
          color: C.dim,
          opacity: clamp(f, 26, 40),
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
          opacity: clamp(f, 40, 54),
          letterSpacing: 3,
        }}
      >
        {TITLE.footer}
      </div>
    </AbsoluteFill>
  );
};

const TeachScene: React.FC<{scene: Scene; len: number}> = ({scene, len}) => {
  const f = useCurrentFrame();
  const hlWindow: [number, number] = [Math.round(len * 0.16), Math.round(len * 0.84)];
  const isFix = scene.kind === 'fix';
  return (
    <Stage tag={scene.tag}>
      <LeftCol>
        <div
          style={{
            fontFamily: FONT,
            fontSize: 17,
            color: 'rgba(139,148,158,0.7)',
            letterSpacing: 2,
          }}
        >
          {isFix ? 'YOUR ANSWER' : 'PASSAGE'}
        </div>
        <Passage
          lines={scene.lines}
          active={scene.active}
          hl={scene.hl}
          hlWindow={hlWindow}
          size={scene.lines.length <= 2 ? 40 : 33}
        />
        <div style={{marginTop: 'auto'}}>
          <div
            style={{
              fontFamily: FONT,
              fontSize: 22,
              lineHeight: 1.55,
              color: C.dim,
              opacity: clamp(f, Math.round(len * 0.26), Math.round(len * 0.26) + 12),
            }}
          >
            {scene.hint}
          </div>
        </div>
      </LeftCol>

      <RightCol>
        {isFix ? (
          <>
            <Clue delay={Math.round(len * 0.1)} text={scene.clue || ''} />
            <AnswerCard
              delay={Math.round(len * 0.32)}
              answer={scene.answer || ''}
              wrong={scene.wrong || ''}
            />
            <div
              style={{
                width: 700,
                paddingLeft: 20,
                borderLeft: `3px solid ${C.gold}`,
                fontFamily: FONT,
                fontSize: 24,
                lineHeight: 1.65,
                color: C.ink,
                opacity: clamp(f, Math.round(len * 0.5), Math.round(len * 0.5) + 12),
                boxSizing: 'border-box',
              }}
            >
              {scene.why}
            </div>
          </>
        ) : (
          <>
            <Guess delay={Math.round(len * 0.1)} text={scene.guess || ''} />
            {(scene.options || []).map((o) => (
              <Option key={o.label} {...o} f={f} />
            ))}
          </>
        )}
        <div style={{marginTop: 'auto'}}>
          <div
            style={{
              fontFamily: FONT,
              fontSize: 28,
              lineHeight: 1.5,
              color: isFix ? C.red : C.green,
              opacity: clamp(f, Math.round(len * 0.72), Math.round(len * 0.72) + 12),
            }}
          >
            {scene.caption}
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
        <Tag color={C.gold}>这套卷子，三步走</Tag>
      </div>
      <div style={{display: 'flex', gap: 36, marginTop: 66, flex: 1, alignItems: 'center'}}>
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
              opacity: clamp(f, 10 + i * 12, 22 + i * 12),
              transform: `translateY(${(1 - clamp(f, 10 + i * 12, 22 + i * 12)) * 20}px)`,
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

const seq = (k: [number, number]) => ({
  from: k[0],
  durationInFrames: k[1] - k[0],
});

export const Lesson: React.FC = () => (
  <AbsoluteFill style={{backgroundColor: C.bg}}>
    <Background />
    <Progress />

    <Sequence {...seq(T.title)}>
      <TitleScene />
      <Sequence from={10}>
        <Audio src={staticFile(`audio/${AUDIO[0]}.wav`)} />
      </Sequence>
    </Sequence>

    {T.scenes.map((k, i) => (
      <Sequence key={i} {...seq(k)}>
        <Sequence from={10}>
          <Audio src={staticFile(`audio/${AUDIO[i + 1]}.wav`)} />
        </Sequence>
        <TeachScene scene={SCENES[i]} len={k[1] - k[0]} />
      </Sequence>
    ))}

    <Sequence {...seq(T.recap)}>
      <RecapScene />
      <Sequence from={10}>
        <Audio src={staticFile(`audio/${AUDIO[AUDIO.length - 1]}.wav`)} />
      </Sequence>
    </Sequence>
  </AbsoluteFill>
);
'''


def build_lesson(data, durations):
    title = build_title(data["title"])
    scenes = build_scenes(data["scenes"])
    recap = build_recap(data["recap"])
    if durations:
        timeline = build_timeline(durations)
    else:
        timeline = build_timeline_placeholder(len(data["scenes"]))
    content = "\n\n".join([title, scenes, recap, timeline])
    return TEMPLATE.replace("@DATA@", content)


def main():
    ap = argparse.ArgumentParser(description="英语批改 Skill 出片自动化（半自动）")
    ap.add_argument("scenes_json")
    ap.add_argument("--out", default="src/Lesson.tsx")
    ap.add_argument("--durations", default="", help="ffprobe 实测秒数，逗号分隔：标题,场景1..N,总结")
    ap.add_argument("--scripts", action="store_true", help="只生成配音文案清单")
    a = ap.parse_args()

    if not os.path.exists(a.scenes_json):
        sys.exit(f"找不到场景文件：{a.scenes_json}")
    with open(a.scenes_json, encoding="utf-8") as fh:
        data = json.load(fh)

    for key in ("title", "scenes", "recap"):
        if key not in data:
            sys.exit(f"scenes.json 缺字段：{key}")
    if not data["scenes"]:
        sys.exit("scenes 不能为空")

    if a.scripts:
        out = build_scripts(data["title"], data["scenes"], data["recap"])
    else:
        durations = [float(x) for x in a.durations.split(",") if x.strip()] if a.durations else None
        if durations and len(durations) != len(data["scenes"]) + 2:
            sys.exit(f"--durations 要 {len(data['scenes']) + 2} 段（标题 + {len(data['scenes'])} 场景 + 总结），"
                     f"你给了 {len(durations)} 段")
        out = build_lesson(data, durations)

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(out)
    print(f"已生成：{a.out}")
    if not a.scripts:
        print("\n下一步：")
        print("  1) 配音：对每段解说跑 macOS `say -v Tingting -r 188 -o 01.aiff '文案'`，ffmpeg 转 wav 放 public/audio/")
        print("  2) 量时长：ffprobe 各 wav，把秒数喂回 `make-video.py scenes.json --durations \"...\"` 重生成")
        print("  3) 渲染：npx remotion still src/index.ts Lesson out/check.png --frame=N 验收后 render 成片")


if __name__ == "__main__":
    main()
