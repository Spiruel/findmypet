import { useState } from 'react';
import { Loader2 } from 'lucide-react';
import toast from 'react-hot-toast';
import type { PetMatchGroup, PetType } from '@findmypet/shared';
import apiService from '../services/api';
import PetPhotoUploader from '../components/PetPhotoUploader';
import FaceSelector from '../components/FaceSelector';
import MatchResultsList from '../components/MatchResultsList';
import type { SelectableCandidate } from '../types/pets';

type Step = 'detect-faces' | 'select' | 'search';

export default function SearchPets() {
  const [currentStep, setCurrentStep] = useState<Step>('detect-faces');
  const [isProcessing, setIsProcessing] = useState(false);
  const [isSearching, setIsSearching] = useState(false);
  const [originalImages, setOriginalImages] = useState<File[]>([]);
  const [candidates, setCandidates] = useState<SelectableCandidate[]>([]);
  const [petType, setPetType] = useState<PetType>('cat');
  const [statusFilter, setStatusFilter] = useState<'all' | 'lost' | 'found'>('all');
  const [threshold, setThreshold] = useState<number>(0.4);
  const [matchResults, setMatchResults] = useState<PetMatchGroup[]>([]);
  const [embedderBackend, setEmbedderBackend] = useState<string | null>(null);

  const steps: Step[] = ['detect-faces', 'select', 'search'];

  const canNavigateToStep = (step: Step) => {
    const stepIndex = steps.indexOf(step);
    const currentIndex = steps.indexOf(currentStep);
    if (stepIndex < currentIndex) return true;
    switch (step) {
      case 'select':
        return candidates.length > 0;
      case 'search':
        return candidates.some((c) => c.selected);
      default:
        return true;
    }
  };

  const handleAnalyze = async () => {
    if (originalImages.length === 0) return;
    setIsProcessing(true);
    try {
      const response = await apiService.analyzePhotos(originalImages, petType);
      if (response.warnings.length > 0) {
        toast(response.warnings[0]);
      }
      if (response.candidates.length === 0) {
        toast.error('No usable pet images were found. Please try clearer photos.');
        return;
      }
      setCandidates(
        response.candidates.map((c, idx) => ({
          ...c,
          selected: c.hasFace || idx === 0,
        }))
      );
      setCurrentStep('select');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to analyze photos');
    } finally {
      setIsProcessing(false);
    }
  };

  const runSearch = async (overrideFilter = statusFilter, overrideThreshold = threshold) => {
    const selected = candidates.filter((c) => c.selected);
    if (selected.length === 0) {
      toast.error('Please select at least one photo to search');
      return;
    }

    setIsSearching(true);
    try {
      const res = await apiService.searchPets({
        petType,
        statusFilter: overrideFilter,
        threshold: overrideThreshold,
        limit: 10,
        images: selected.map((c) => ({
          alignedBase64: c.alignedBase64 ?? undefined,
          bodyBase64: c.bodyBase64,
          hasFace: c.hasFace,
        })),
      });

      setMatchResults(res.matches);
      setEmbedderBackend(res.embedderBackend);
      if (res.matches.length === 0) {
        toast('Search completed — no matches above threshold.');
      } else {
        toast.success(`Found ${res.matches.length} matching report(s)!`);
      }
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Search failed');
      setMatchResults([]);
    } finally {
      setIsSearching(false);
    }
  };

  const renderStep = () => {
    switch (currentStep) {
      case 'detect-faces':
        return (
          <PetPhotoUploader
            petType={petType}
            onPetTypeChange={setPetType}
            files={originalImages}
            onFilesChange={setOriginalImages}
            onAnalyze={handleAnalyze}
            isProcessing={isProcessing}
            uploadPrompt="Upload clear photos of the pet you're looking for"
          />
        );

      case 'select':
        return (
          <div className="space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 bg-gray-50 p-4 rounded-lg border border-gray-200">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Search Scope
                </label>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value as 'all' | 'lost' | 'found')}
                  className="w-full px-3 py-2 bg-white border border-gray-300 rounded-md text-sm"
                >
                  <option value="all">All Reports (Lost &amp; Found)</option>
                  <option value="lost">Lost Pets Only</option>
                  <option value="found">Found Pets Only</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Minimum Similarity ({Math.round(threshold * 100)}%)
                </label>
                <input
                  type="range"
                  min={0.2}
                  max={0.85}
                  step={0.05}
                  value={threshold}
                  onChange={(e) => setThreshold(Number(e.target.value))}
                  className="w-full accent-indigo-600 mt-2"
                />
              </div>
            </div>

            <FaceSelector
              candidates={candidates}
              petType={petType}
              onToggle={(id) =>
                setCandidates((prev) =>
                  prev.map((item) => (item.id === id ? { ...item, selected: !item.selected } : item))
                )
              }
              onContinue={() => {
                setCurrentStep('search');
                void runSearch();
              }}
              continueLabel="Search Database"
            />
          </div>
        );

      case 'search':
        if (isSearching) {
          return (
            <div className="flex flex-col items-center justify-center py-12 space-y-3">
              <Loader2 className="animate-spin h-8 w-8 text-indigo-600" />
              <p className="text-gray-600">Searching database with AI embeddings...</p>
            </div>
          );
        }

        return (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-semibold">Search Results</h2>
              {embedderBackend && (
                <span className="text-xs bg-gray-100 text-gray-600 px-2.5 py-1 rounded-full">
                  Model: {embedderBackend}
                </span>
              )}
            </div>

            <MatchResultsList
              matches={matchResults}
              emptyTitle="No Matches Found"
              emptyDescription="Try lowering the minimum similarity threshold or uploading another angle."
            />

            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => setCurrentStep('select')}
                className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 transition"
              >
                Adjust Filters / Images
              </button>
              <button
                type="button"
                onClick={() => void runSearch()}
                className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 transition"
              >
                Re-run Search
              </button>
              <button
                type="button"
                onClick={() => {
                  setCurrentStep('detect-faces');
                  setOriginalImages([]);
                  setCandidates([]);
                  setMatchResults([]);
                }}
                className="flex-1 bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition"
              >
                New Search
              </button>
            </div>
          </div>
        );
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">Search for Pets</h1>

      <div className="mb-8">
        <div className="flex items-center justify-between">
          {steps.map((step, index) => (
            <button
              key={step}
              type="button"
              onClick={() => canNavigateToStep(step) && setCurrentStep(step)}
              className={`flex items-center ${
                canNavigateToStep(step) ? 'cursor-pointer' : 'cursor-not-allowed opacity-50'
              }`}
            >
              <div
                className={`w-8 h-8 rounded-full flex items-center justify-center transition-colors ${
                  index <= steps.indexOf(currentStep)
                    ? 'bg-indigo-600 text-white'
                    : 'bg-gray-200 text-gray-600'
                }`}
              >
                {index + 1}
              </div>
            </button>
          ))}
        </div>
        <div className="flex justify-between mt-2 text-sm text-gray-600">
          <span>Analyze Photos</span>
          <span>Select Photos</span>
          <span>Results</span>
        </div>
      </div>

      {renderStep()}
    </div>
  );
}
