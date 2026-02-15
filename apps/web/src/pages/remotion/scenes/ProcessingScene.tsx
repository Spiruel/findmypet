import React from 'react';
import { AbsoluteFill, useCurrentFrame, spring, interpolate } from 'remotion';
import { Scan, Cog } from 'lucide-react';

export const ProcessingScene: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Animations
  const titleOpacity = spring({
    frame,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });
  
  const petImageOpacity = spring({
    frame: frame - 15,
    from: 0,
    to: 1,
    durationInFrames: 15,
    fps: 30,
  });

  const faceLandmarksOpacity = spring({
    frame: frame - 30,
    from: 0,
    to: 1,
    durationInFrames: 15,
    fps: 30,
  });

  const cogRotation = interpolate(
    frame,
    [30, 70],
    [0, 360],
    {
      extrapolateRight: 'clamp',
      extrapolateLeft: 'clamp',
    }
  );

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
          Step 2: AI Extracts Pet Facial Features
        </h1>
        
        <div className="flex items-center justify-center space-x-20">
          <div 
            className="relative"
            style={{ opacity: petImageOpacity }}
          >
            <img 
              src="https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?ixlib=rb-1.2.1&auto=format&fit=crop&w=400&h=400&q=80" 
              alt="Cat" 
              className="w-64 h-64 object-cover rounded-xl"
            />
            
            {/* Facial landmarks overlay */}
            <svg 
              className="absolute top-0 left-0 w-full h-full"
              style={{ opacity: faceLandmarksOpacity }}
              viewBox="0 0 64 64"
              preserveAspectRatio="none"
            >
              {/* Eyes */}
              <circle cx="22" cy="25" r="2" fill="#4ADE80" />
              <circle cx="42" cy="25" r="2" fill="#4ADE80" />
              
              {/* Nose */}
              <circle cx="32" cy="35" r="2" fill="#4ADE80" />
              
              {/* Mouth */}
              <path d="M 25,42 Q 32,46 39,42" stroke="#4ADE80" fill="none" strokeWidth="1" />
              
              {/* Ears */}
              <circle cx="18" cy="15" r="2" fill="#4ADE80" />
              <circle cx="46" cy="15" r="2" fill="#4ADE80" />
              
              {/* Connecting lines */}
              <line x1="22" y1="25" x2="32" y2="35" stroke="#4ADE80" strokeWidth="1" />
              <line x1="42" y1="25" x2="32" y2="35" stroke="#4ADE80" strokeWidth="1" />
              <line x1="22" y1="25" x2="18" y2="15" stroke="#4ADE80" strokeWidth="1" />
              <line x1="42" y1="25" x2="46" y2="15" stroke="#4ADE80" strokeWidth="1" />
              <line x1="32" y1="35" x2="32" y2="42" stroke="#4ADE80" strokeWidth="1" />
            </svg>
          </div>
          
          <div className="flex flex-col items-center">
            <div 
              className="bg-purple-600 p-6 rounded-full mb-4"
              style={{ 
                transform: `rotate(${cogRotation}deg)`,
              }}
            >
              <Cog size={60} color="white" />
            </div>
            <div 
              className="bg-purple-600 p-6 rounded-full"
            >
              <Scan size={60} color="white" />
            </div>
          </div>
          
          <div 
            className="bg-indigo-600 p-6 rounded-xl"
            style={{ opacity: faceLandmarksOpacity }}
          >
            <div className="text-white text-left font-mono text-sm">
              <p>Pet ID: #CAT8472</p>
              <p>Features: [0.82, 0.45, 0.67, ...</p>
              <p>Breed: Domestic Shorthair</p>
              <p>Color: Gray Tabby</p>
              <p>Confidence: 98.7%</p>
              <p>Embedding: [0.24, 0.91, ...</p>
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
              id="arrowhead2"
              markerWidth="10"
              markerHeight="7"
              refX="0"
              refY="3.5"
              orient="auto"
            >
              <polygon 
                points="0 0, 10 3.5, 0 7" 
                fill="#818CF8"
              />
            </marker>
          </defs>
          <path
            d="M 10,40 H 190"
            stroke="#818CF8"
            strokeWidth="4"
            markerEnd="url(#arrowhead2)"
            strokeDasharray="180"
            strokeDashoffset={180 - 180 * arrowProgress}
          />
        </svg>
      </div>
    </AbsoluteFill>
  );
};