import React from 'react';
import { AbsoluteFill, Sequence, useCurrentFrame, spring } from 'remotion';
import { UploadScene } from './scenes/UploadScene';
import { ProcessingScene } from './scenes/ProcessingScene';
import { DatabaseScene } from './scenes/DatabaseScene';
import { NotificationScene } from './scenes/NotificationScene';
import { FinalZoomOut } from './scenes/FinalZoomOut';

export const FindMyPetVideo: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Increase scene durations (originally 75)
  const uploadSceneDuration = 120;
  const processingSceneDuration = 120;
  const databaseSceneDuration = 120;
  const notificationSceneDuration = 120;
  const finalZoomOutDuration = 120;
  
  // Increase transition duration (originally 25)
  const transitionDuration = 40;
  
  // Slow down the spring animation by adjusting fps
  const getTransitionOpacity = (startFrame: number) => {
    return spring({
      frame: frame - startFrame,
      from: 0,
      to: 1,
      durationInFrames: transitionDuration,
      fps: 30, // Reduced from 15 to make transitions smoother
    });
  };

  return (
    <AbsoluteFill className="bg-gray-900 flex items-center justify-center">
      <div className="w-full h-full flex items-center justify-center">
        {/* Upload Scene */}
        <Sequence from={0} durationInFrames={uploadSceneDuration + transitionDuration}>
          <UploadScene />
        </Sequence>

        {/* Processing Scene with transition */}
        <Sequence from={uploadSceneDuration - transitionDuration} durationInFrames={processingSceneDuration + transitionDuration * 2}>
          <div style={{ opacity: getTransitionOpacity(uploadSceneDuration - transitionDuration) }}>
            <ProcessingScene />
          </div>
        </Sequence>

        {/* Database Scene with transition */}
        <Sequence from={uploadSceneDuration + processingSceneDuration - transitionDuration} durationInFrames={databaseSceneDuration + transitionDuration * 2}>
          <div style={{ opacity: getTransitionOpacity(uploadSceneDuration + processingSceneDuration - transitionDuration) }}>
            <DatabaseScene />
          </div>
        </Sequence>

        {/* Notification Scene with transition */}
        <Sequence from={uploadSceneDuration + processingSceneDuration + databaseSceneDuration - transitionDuration} durationInFrames={notificationSceneDuration + transitionDuration}>
          <div style={{ opacity: getTransitionOpacity(uploadSceneDuration + processingSceneDuration + databaseSceneDuration - transitionDuration) }}>
            <NotificationScene />
          </div>
        </Sequence>
        
        {/* Final Zoom Out Scene */}
        <Sequence from={uploadSceneDuration + processingSceneDuration + databaseSceneDuration + notificationSceneDuration - transitionDuration} durationInFrames={finalZoomOutDuration}>
          <div style={{ opacity: getTransitionOpacity(uploadSceneDuration + processingSceneDuration + databaseSceneDuration + notificationSceneDuration - transitionDuration) }}>
            <FinalZoomOut />
          </div>
        </Sequence>
      </div>
    </AbsoluteFill>
  );
};