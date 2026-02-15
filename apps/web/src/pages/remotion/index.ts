import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { FindMyPetVideo } from './FindMyPetVideo';

export const RemotionRoot: React.FC = () => {
  return React.createElement(Composition, {
    id: 'FindMyPetVideo',
    component: FindMyPetVideo,
    durationInFrames: 475,
    fps: 30,
    width: 1280,
    height: 720,
  });
};

registerRoot(RemotionRoot);
