import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'react-hot-toast';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import Home from './pages/Home';
import ReportLost from './pages/ReportLost';
import ReportFound from './pages/ReportFound';
import SearchPets from './pages/SearchPets';
import PrivacyPolicy from './pages/PrivacyPolicy';
import ContactUs from './pages/ContactUs';
import { renderMatchFoundLostPetEmail } from './templates/emails/MatchFoundLostPetEmail';
import { renderMatchFoundReporterEmail } from './templates/emails/MatchFoundReporterEmail';

const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="min-h-screen flex flex-col">
          <Navbar />
          <main className="flex-grow">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/report-lost" element={<ReportLost />} />
              <Route path="/report-found" element={<ReportFound />} />
              <Route path="/search" element={<SearchPets />} />
              <Route path="/privacy" element={<PrivacyPolicy />} />
              <Route path="/contact" element={<ContactUs />} />
              <Route
                path="/email-preview/lost-pet-match"
                element={
                  <div
                    dangerouslySetInnerHTML={{
                      __html: renderMatchFoundLostPetEmail({
                        petType: 'cat',
                        matchPercentage: 95,
                        originalReport: {
                          petName: 'Whiskers',
                          description: 'Grey tabby cat with white paws',
                          location: 'Near Central Park, New York',
                          reportDate: '2024-03-15',
                          imageUrl: 'https://placekitten.com/400/300',
                        },
                        matchedReport: {
                          location: 'Brooklyn, New York',
                          reportDate: '2024-03-16',
                          imageUrl: 'https://placekitten.com/401/301',
                          contactEmail: 'finder@example.com',
                          contactPhone: '(555) 123-4567',
                          description: 'Found a friendly grey cat',
                        },
                      }),
                    }}
                  />
                }
              />
              <Route
                path="/email-preview/found-pet-match"
                element={
                  <div
                    dangerouslySetInnerHTML={{
                      __html: renderMatchFoundReporterEmail({
                        petType: 'dog',
                        matchPercentage: 92,
                        foundReport: {
                          location: 'Queens, New York',
                          reportDate: '2024-03-16',
                          imageUrl: 'https://placedog.net/400/300',
                          description: 'Found a golden retriever',
                        },
                        lostReport: {
                          petName: 'Max',
                          description: 'Golden retriever, very friendly',
                          lastSeenLocation: 'Forest Hills, Queens',
                          reportDate: '2024-03-15',
                          imageUrl: 'https://placedog.net/401/301',
                          contactEmail: 'owner@example.com',
                          contactPhone: '(555) 987-6543',
                        },
                      }),
                    }}
                  />
                }
              />
            </Routes>
          </main>
          <Footer />
          <Toaster position="bottom-right" />
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
