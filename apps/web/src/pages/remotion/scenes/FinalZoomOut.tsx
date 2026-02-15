import React from 'react';
import { AbsoluteFill, useCurrentFrame, spring } from 'remotion';
import { Upload, Scan, Database, Bell, ArrowRight } from 'lucide-react';

export const FinalZoomOut: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Animations
  const titleOpacity = spring({
    frame,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });
  
  const zoomScale = spring({
    frame: frame - 10,
    from: 1,
    to: 0.7,
    durationInFrames: 30,
    fps: 30,
  });
  
  const processOpacity = spring({
    frame: frame - 20,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });

  return (
    <AbsoluteFill className="bg-gray-900 flex flex-col items-center justify-center">
      <h1 
        className="text-4xl font-bold text-white mb-12"
        style={{ opacity: titleOpacity }}
      >
        FindMyPetAI: Complete Process
      </h1>
      
      <div 
        className="flex items-center justify-center"
        style={{ 
          transform: `scale(${zoomScale})`,
          opacity: processOpacity
        }}
      >
        {/* Step 1: Upload */}
        <div className="bg-blue-600 p-6 rounded-xl flex flex-col items-center mx-4">
          <div className="bg-blue-700 p-4 rounded-full mb-3">
            <Upload size={40} color="white" />
          </div>
          <p className="text-white font-semibold">Upload Photo</p>
          <p className="text-blue-200 text-sm mt-1">Step 1</p>
        </div>
        
        {/* Arrow 1 */}
        <ArrowRight size={30} color="#60A5FA" className="mx-2" />
        
        {/* Step 2: Process */}
        <div className="bg-purple-600 p-6 rounded-xl flex flex-col items-center mx-4">
          <div className="bg-purple-700 p-4 rounded-full mb-3">
            <Scan size={40} color="white" />
          </div>
          <p className="text-white font-semibold">Extract Features</p>
          <p className="text-purple-200 text-sm mt-1">Step 2</p>
        </div>
        
        {/* Arrow 2 */}
        <ArrowRight size={30} color="#818CF8" className="mx-2" />
        
        {/* Step 3: Database */}
        <div className="bg-indigo-600 p-6 rounded-xl flex flex-col items-center mx-4">
          <div className="bg-indigo-700 p-4 rounded-full mb-3">
            <Database size={40} color="white" />
          </div>
          <p className="text-white font-semibold">Compare Database</p>
          <p className="text-indigo-200 text-sm mt-1">Step 3</p>
        </div>
        
        {/* Arrow 3 */}
        <ArrowRight size={30} color="#10B981" className="mx-2" />
        
        {/* Step 4: Notify */}
        <div className="bg-green-600 p-6 rounded-xl flex flex-col items-center mx-4">
          <div className="bg-green-700 p-4 rounded-full mb-3">
            <Bell size={40} color="white" />
          </div>
          <p className="text-white font-semibold">Notify Owner</p>
          <p className="text-green-200 text-sm mt-1">Step 4</p>
        </div>
      </div>
      
      <div 
        className="mt-12 bg-gradient-to-r from-blue-600 to-green-600 px-8 py-4 rounded-full"
        style={{ 
          opacity: spring({
            frame: frame - 40,
            from: 0,
            to: 1,
            durationInFrames: 20,
            fps: 30,
          })
        }}
      >
        <p className="text-white text-xl font-bold">Reuniting Lost Pets with Their Families</p>
      </div>
    </AbsoluteFill>
  );
};