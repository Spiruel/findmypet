import { Link } from 'react-router-dom';
import { Instagram } from 'lucide-react';
import { RiTwitterXLine, RiBlueskyLine } from 'react-icons/ri';

export default function Footer() {
  return (
    <footer className="bg-gray-50 border-t border-gray-200">
      <div className="max-w-7xl mx-auto py-8 md:py-12 px-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-8">
          <div className="col-span-1 sm:col-span-2">
            <h3 className="text-lg font-semibold mb-4">FindMyPet</h3>
            <p className="text-gray-600">
              Using AI technology to help reunite lost pets with their families.
            </p>
            
            {/* Social Media Links */}
            <div className="mt-6 flex space-x-6">
              <a 
                href="https://twitter.com/findmypet_ai" 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-gray-400 hover:text-gray-500"
              >
                <span className="sr-only">X (Twitter)</span>
                <RiTwitterXLine className="h-6 w-6" />
              </a>
              <a 
                href="https://instagram.com/findmypet.ai" 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-gray-400 hover:text-gray-500"
              >
                <span className="sr-only">Instagram</span>
                <Instagram className="h-6 w-6" />
              </a>
              <a 
                href="https://bsky.app/profile/findmypet.ai" 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-gray-400 hover:text-gray-500"
              >
                <span className="sr-only">Bluesky</span>
                <RiBlueskyLine className="h-6 w-6" />
              </a>
            </div>
          </div>
          
          <div>
            <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wider mb-4">
              Quick Links
            </h3>
            <ul className="space-y-3">
              <li>
                <Link to="/report-lost" className="text-gray-500 hover:text-gray-900">
                  Report Lost Pet
                </Link>
              </li>
              <li>
                <Link to="/report-found" className="text-gray-500 hover:text-gray-900">
                  Report Found Pet
                </Link>
              </li>
              <li>
                <Link to="/search" className="text-gray-500 hover:text-gray-900">
                  Search
                </Link>
              </li>
              <li>
                <Link to="/contact" className="text-gray-500 hover:text-gray-900">
                  Contact Us
                </Link>
              </li>
            </ul>
          </div>
          
          <div>
            <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wider mb-4">
              Legal
            </h3>
            <ul className="space-y-3">
              <li>
                <Link to="/privacy" className="text-gray-500 hover:text-gray-900">
                  Privacy Policy
                </Link>
              </li>
            </ul>
          </div>
        </div>
        
        <div className="mt-8 pt-8 border-t border-gray-200">
          <p className="text-gray-400 text-sm text-center">
            © {new Date().getFullYear()} FindMyPet. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
} 