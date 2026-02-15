import React from 'react';
import { AbsoluteFill, useCurrentFrame, spring, interpolate } from 'remotion';
import { Bell, Mail, CheckCircle, Smartphone } from 'lucide-react';

export const NotificationScene: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Animations
  const titleOpacity = spring({
    frame,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });
  
  const phoneOpacity = spring({
    frame: frame - 20,
    from: 0,
    to: 1,
    durationInFrames: 15,
    fps: 30,
  });

  const emailOpacity = spring({
    frame: frame - 30,
    from: 0,
    to: 1,
    durationInFrames: 15,
    fps: 30,
  });

  const successOpacity = spring({
    frame: frame - 45,
    from: 0,
    to: 1,
    durationInFrames: 20,
    fps: 30,
  });

  // Notification bell animation
  const bellRotation = interpolate(
    frame % 20,
    [0, 5, 10, 15, 20],
    [0, 15, 0, -15, 0],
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
          Step 4: Notification Sent to Owner
        </h1>
        
        <div className="flex items-center justify-center space-x-16">
          {/* Phone Notification */}
          <div 
            className="flex flex-col items-center"
            style={{ opacity: phoneOpacity }}
          >
            <div className="relative">
              <div className="bg-gray-800 w-64 h-96 rounded-3xl p-4 border-4 border-gray-700 flex flex-col">
                <div className="bg-gray-700 h-6 w-32 rounded-full mx-auto mb-4"></div>
                <div className="flex-1 bg-gray-700 rounded-xl p-4">
                  <div 
                    className="absolute -top-4 -right-4 bg-red-500 p-2 rounded-full"
                    style={{ transform: `rotate(${bellRotation}deg)` }}
                  >
                    <Bell size={24} color="white" />
                  </div>
                  
                  <div className="bg-blue-600 p-3 rounded-lg mb-4 flex items-start">
                    <Bell size={20} color="white" className="mr-2 mt-1 flex-shrink-0" />
                    <div className="text-left text-white">
                      <p className="font-bold">FindMyPetAI</p>
                      <p className="text-sm">Match found for your lost cat!</p>
                    </div>
                  </div>
                  
                  <div className="bg-gray-600 p-3 rounded-lg flex items-center">
                    <img 
                      src="https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?ixlib=rb-1.2.1&auto=format&fit=crop&w=60&h=60&q=80" 
                      alt="Cat" 
                      className="w-12 h-12 object-cover rounded-lg mr-3"
                    />
                    <div className="text-left text-white text-sm">
                      <p className="font-bold">98.2% Match</p>
                      <p>Tap to view details</p>
                    </div>
                  </div>
                </div>
                <div className="mt-4 bg-gray-700 h-12 w-12 rounded-full mx-auto"></div>
              </div>
              <div className="absolute bottom-4 left-1/2 transform -translate-x-1/2">
                <Smartphone size={24} color="white" />
              </div>
            </div>
            <p className="text-white mt-4">Instant Notification</p>
          </div>
          
          {/* Email Notification */}
          <div 
            className="flex flex-col items-center"
            style={{ opacity: emailOpacity }}
          >
            <div className="bg-white w-80 h-96 rounded-xl p-6 flex flex-col">
              <div className="flex items-center mb-4 border-b pb-4">
                <Mail size={24} className="text-blue-600 mr-2" />
                <div className="text-left">
                  <p className="font-bold text-gray-800">FindMyPetAI</p>
                  <p className="text-sm text-gray-600">noreply@findmypet.ai</p>
                </div>
              </div>
              
              <div className="flex-1 text-left">
                <h2 className="text-xl font-bold text-gray-800 mb-4">We Found Your Pet!</h2>
                {/* <p className="text-gray-700 mb-4">Dear Sarah,</p> */}
                <p className="text-gray-700 mb-4">Great news! We've found a 98.2% match for your lost cat in our database.</p>
                
                <div className="bg-gray-100 p-3 rounded-lg mb-4 flex items-center">
                  <img 
                    src="https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?ixlib=rb-1.2.1&auto=format&fit=crop&w=60&h=60&q=80" 
                    alt="Cat" 
                    className="w-16 h-16 object-cover rounded-lg mr-3"
                  />
                  <div>
                    <p className="font-bold text-gray-800">Cheerios</p>
                    <p className="text-sm text-gray-600">Last seen: Tib St, Manchester</p>
                  </div>
                </div>
                
                {/* <div className="bg-blue-600 text-white text-center py-2 px-4 rounded-lg inline-block">
                  View Details
                </div> */}
              </div>
            </div>
            <p className="text-white mt-4">Email Notification</p>
          </div>
        </div>
        
        {/* Success Message */}
        <div 
          className="mt-12 inline-flex items-center bg-green-600 px-6 py-3 rounded-full"
          style={{ 
            opacity: successOpacity,
            transform: `scale(${successOpacity})` 
          }}
        >
          <CheckCircle size={30} color="white" className="mr-3" />
          <p className="text-white text-xl font-bold">Reunited with owner successfully!</p>
        </div>
      </div>
    </AbsoluteFill>
  );
};