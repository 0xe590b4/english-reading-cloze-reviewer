import React from 'react';
import {Composition} from 'remotion';
import {DURATION, Lesson} from './Lesson';

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Lesson"
    component={Lesson}
    durationInFrames={DURATION}
    fps={30}
    width={1920}
    height={1080}
  />
);