import React from 'react';
import { AbsoluteFill, useCurrentFrame, spring } from 'remotion';
import { Upload, Camera } from 'lucide-react';

export const UploadScene: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Animations
  const titleOpacity = spring({
    frame,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });
  
  const uploadIconScale = spring({
    frame: frame - 20,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });
  
  const petImageOpacity = spring({
    frame: frame - 40,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });

  const arrowProgress = spring({
    frame: frame - 50,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });

  return (
    <AbsoluteFill className="bg-gray-900 flex items-center justify-center">
      <div className="text-center">
        <h1 
          className="text-4xl font-bold text-white mb-12"
          style={{ opacity: titleOpacity }}
        >
          Step 1: Upload Your Pet's Photo
        </h1>
        
        <div className="flex items-center justify-center space-x-16">
          <div 
            className="bg-blue-500 p-8 rounded-xl flex flex-col items-center"
            style={{ 
              transform: `scale(${uploadIconScale})`,
              opacity: uploadIconScale
            }}
          >
            <Upload size={80} color="white" />
            <p className="text-white mt-4 text-xl">Upload Photo</p>
          </div>
          
          <div 
            className="relative"
            style={{ opacity: petImageOpacity }}
          >
            <img 
              src="https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?ixlib=rb-1.2.1&auto=format&fit=crop&w=400&h=400&q=80" 
              alt="Cat" 
              className="w-64 h-64 object-cover rounded-xl"
            />
            <div 
              className="absolute -top-4 -right-4 bg-green-500 p-2 rounded-full"
            >
              <Camera size={24} color="white" />
            </div>
          </div>
        </div>
        
        {/* Animated Arrow */}
        <svg 
          width="200" 
          height="80" 
          viewBox="0 0 200 80" 
          className="mx-auto mt-12"
        >
          <defs>
            <marker
              id="arrowhead"
              markerWidth="10"
              markerHeight="7"
              refX="0"
              refY="3.5"
              orient="auto"
            >
              <polygon 
                points="0 0, 10 3.5, 0 7" 
                fill="#60A5FA"
              />
            </marker>
          </defs>
          <path
            d="M 10,40 H 190"
            stroke="#60A5FA"
            strokeWidth="4"
            markerEnd="url(#arrowhead)"
            strokeDasharray="180"
            strokeDashoffset={180 - 180 * arrowProgress}
          />
        </svg>
      </div>
    </AbsoluteFill>
  );
};