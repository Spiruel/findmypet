import { Link } from 'react-router-dom';
import { Heart, Search, AlertCircle, Shield, Award, Users } from 'lucide-react';
import { Player } from '@remotion/player';
import { FindMyPetVideo } from './remotion/FindMyPetVideo';

export default function Home() {
  return (
    <div className="relative">
      {/* Hero Section with Video Space */}
      <div className="bg-gradient-to-r from-indigo-600 to-purple-600 min-h-[500px] flex items-center justify-center py-12 px-4">
        <div className="text-center text-white">
          <h1 className="text-4xl md:text-5xl font-bold mb-6">Reuniting Lost Pets with Their Families</h1>
          <p className="text-lg md:text-xl mb-8">AI-powered pet recognition to help find your furry friends</p>
          <div className="flex flex-col sm:flex-row justify-center space-y-4 sm:space-y-0 sm:space-x-4">
            <Link
              to="/report-lost"
              className="bg-white text-indigo-600 px-6 py-3 rounded-lg font-semibold hover:bg-indigo-50 transition"
            >
              Report Lost Pet
            </Link>
            <Link
              to="/report-found"
              className="bg-transparent border-2 border-white text-white px-6 py-3 rounded-lg font-semibold hover:bg-white/10 transition"
            >
              Report Found Pet
            </Link>
          </div>
        </div>
      </div>

      {/* How It Works Section */}
      <div className="bg-white max-w-7xl mx-auto px-4 py-16">
        <h2 className="text-3xl font-bold text-center mb-12">How It Works</h2>
        <div className="grid sm:grid-cols-2 md:grid-cols-3 gap-8">
          <div className="text-center p-6">
            <Heart className="h-12 w-12 text-indigo-600 mx-auto mb-4" />
            <h3 className="text-xl font-semibold mb-2">Report Lost Pets</h3>
            <p className="text-gray-600">
              Upload clear photos of your pet. Our system will analyse and align facial features for optimal matching.
            </p>
          </div>
          <div className="text-center p-6">
            <Search className="h-12 w-12 text-indigo-600 mx-auto mb-4" />
            <h3 className="text-xl font-semibold mb-2">Advanced Search</h3>
            <p className="text-gray-600">
              Our system matches your pet's unique features with our database of found pets in real-time.
            </p>
          </div>
          <div className="text-center p-6">
            <AlertCircle className="h-12 w-12 text-indigo-600 mx-auto mb-4" />
            <h3 className="text-xl font-semibold mb-2">Instant Alerts</h3>
            <p className="text-gray-600">
              Receive immediate notifications when potential matches are found in your area.
            </p>
          </div>
        </div>
      </div>

      {/* Remotion Video Section */}
      <div className="bg-gray-900 py-12 md:py-24">
        <div className="max-w-7xl mx-auto px-4">
          <div className="text-center mb-8 md:mb-12">
            <h2 className="text-2xl md:text-3xl font-bold text-white mb-4">How Our Technology Works</h2>
            {/* <p className="text-gray-400">Watch how our pet recognition system helps reunite families</p> */}
          </div>
          <div className="aspect-video bg-black/50 rounded-xl overflow-hidden">
            <Player
              component={FindMyPetVideo}
              durationInFrames={475}
              compositionWidth={1280}
              compositionHeight={720}
              fps={30}
              controls
              style={{
                width: '100%',
              }}
            />
          </div>
        </div>
      </div>

      {/* Success Stories */}
      <div className="bg-white py-12 md:py-16">
        <div className="max-w-7xl mx-auto px-4">
          <h2 className="text-2xl md:text-3xl font-bold text-center mb-8 md:mb-12">Success Stories</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8">
            {[
              {
                name: "Luna",
                image: "https://images.unsplash.com/photo-1543466835-00a7907e9de1",
                story: "Reunited after 2 weeks thanks to facial recognition"
              },
              {
                name: "Max",
                image: "https://images.unsplash.com/photo-1482434368596-fbd06cae4f89",
                story: "Found 20 miles from home within 24 hours"
              },
              {
                name: "Bella",
                image: "https://images.unsplash.com/photo-1513360371669-4adf3dd7dff8",
                story: "Matched with a local shelter posting within days"
              }
            ].map((story, index) => (
              <div key={index} className="bg-gray-50 rounded-lg shadow-md overflow-hidden">
                <img src={story.image} alt={story.name} className="w-full h-48 object-cover" />
                <div className="p-6">
                  <h3 className="font-semibold text-lg mb-2">{story.name}'s Story</h3>
                  <p className="text-gray-600">{story.story}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Trust & Privacy Section */}
      <div className="bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 py-16">
          <div className="grid md:grid-cols-3 gap-8">
            <div className="text-center p-6">
              <Shield className="h-12 w-12 text-indigo-600 mx-auto mb-4" />
              <h3 className="text-xl font-semibold mb-2">Data Privacy</h3>
              <p className="text-gray-600">
                Your data is securely stored. We never share personal information without consent.
              </p>
            </div>
            <div className="text-center p-6">
              <Award className="h-12 w-12 text-indigo-600 mx-auto mb-4" />
              <h3 className="text-xl font-semibold mb-2">Partnership</h3>
              <p className="text-gray-600">
                Working closely with organisations such as RSPCA to ensure comprehensive coverage of missing pet sightings.
              </p>
            </div>
            <div className="text-center p-6">
              <Users className="h-12 w-12 text-indigo-600 mx-auto mb-4" />
              <h3 className="text-xl font-semibold mb-2">Community Impact</h3>
              <p className="text-gray-600">
                Over 1,000 pets reunited with their families through our platform.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}