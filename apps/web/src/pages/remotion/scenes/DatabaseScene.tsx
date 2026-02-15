import React from 'react';
import { AbsoluteFill, useCurrentFrame, spring, interpolate } from 'remotion';
import { Database, Search, ArrowRightLeft } from 'lucide-react';

export const DatabaseScene: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Animations
  const titleOpacity = spring({
    frame,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });
  
  const petDataOpacity = spring({
    frame: frame - 15,
    from: 0,
    to: 1,
    durationInFrames: 15,
    fps: 30,
  });

  const databaseOpacity = spring({
    frame: frame - 25,
    from: 0,
    to: 1,
    durationInFrames: 15,
    fps: 30,
  });

  const compareOpacity = spring({
    frame: frame - 35,
    from: 0,
    to: 1,
    durationInFrames: 15,
    fps: 30,
  });

  const matchOpacity = spring({
    frame: frame - 50,
    from: 0,
    to: 1,
    durationInFrames: 15,
    fps: 30,
  });

  const arrowProgress = spring({
    frame: frame - 55,
    from: 0,
    to: 1,
    durationInFrames: 15,
    fps: 30,
  });

  // Pulsing animation for the comparison
  const pulseScale = interpolate(
    frame % 30,
    [0, 15, 30],
    [1, 1.1, 1],
    {
      extrapolateRight: 'clamp',
      extrapolateLeft: 'clamp',
    }
  );

  return (
    <AbsoluteFill className="bg-gray-900 flex items-center justify-center">
      <div className="text-center">
        <h1 
          className="text-4xl font-bold text-white mb-12"
          style={{ opacity: titleOpacity }}
        >
          Step 3: Compare with Lost Pet Database
        </h1>
        
        <div className="flex items-center justify-center">
          {/* Pet Data */}
          <div 
            className="bg-indigo-600 p-6 rounded-xl mr-8"
            style={{ opacity: petDataOpacity }}
          >
            <div className="text-white text-left font-mono text-sm">
              <p>Pet ID: #CAT8472</p>
              <p>Breed: Domestic Shorthair</p>
              <p>Colour: Black and White</p>
              <p>Confidence: 98.7%</p>
              <p>Embedding: [0.24, 0.91, ...</p>
              <p>Location: Tib St, Manchester</p>
            </div>
          </div>
          
          {/* Comparison Arrow */}
          <div 
            className="mx-4"
            style={{ 
              opacity: compareOpacity,
              transform: `scale(${pulseScale})` 
            }}
          >
            <div className="bg-blue-500 p-4 rounded-full">
              <ArrowRightLeft size={40} color="white" />
            </div>
          </div>
          
          {/* Database */}
          <div 
            className="bg-blue-700 p-6 rounded-xl flex flex-col items-center ml-8"
            style={{ opacity: databaseOpacity }}
          >
            <Database size={50} color="white" className="mb-4" />
            <div className="text-white text-left font-mono text-sm">
              <p>Lost Pets Database</p>
              <p>Records: 24,891</p>
              <p>Last Updated: 2m ago</p>
              <div className="mt-2 flex items-center">
                <Search size={16} color="white" className="mr-2" />
                <span>Searching...</span>
              </div>
            </div>
          </div>
        </div>
        
        {/* Match Result */}
        <div 
          className="mt-8 bg-green-600 p-4 rounded-xl inline-block"
          style={{ opacity: matchOpacity }}
        >
          <div className="flex items-center">
            <div className="mr-6">
              <img 
                src="https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?ixlib=rb-1.2.1&auto=format&fit=crop&w=100&h=100&q=80" 
                alt="Cat" 
                className="w-20 h-20 object-cover rounded-lg"
              />
            </div>
            <div className="text-white text-left">
              <p className="text-xl font-bold">Match Found! (98.2% similarity)</p>
              <p>Lost on: 12th June, 2025</p>
              <p>Location: Blossom St, Manchester</p>
              <p>Name: Cheerios</p>
            </div>
          </div>
        </div>
        
        {/* Animated Arrow */}
        <svg 
          width="200" 
          height="80" 
          viewBox="0 0 200 80" 
          className="mx-auto mt-8"
        >
          <defs>
            <marker
              id="arrowhead3"
              markerWidth="10"
              markerHeight="7"
              refX="0"
              refY="3.5"
              orient="auto"
            >
              <polygon 
                points="0 0, 10 3.5, 0 7" 
                fill="#10B981"
              />
            </marker>
          </defs>
          <path
            d="M 10,40 H 190"
            stroke="#10B981"
            strokeWidth="4"
            markerEnd="url(#arrowhead3)"
            strokeDasharray="180"
            strokeDashoffset={180 - 180 * arrowProgress}
          />
        </svg>
      </div>
    </AbsoluteFill>
  );
};