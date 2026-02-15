import React, { useState } from 'react';
import { Loader2 } from 'lucide-react';
import toast from 'react-hot-toast';
import type { PetMatchGroup } from '@findmypet/shared';
import apiService from '../services/api';
import LocationPicker from '../components/LocationPicker';
import PetPhotoUploader from '../components/PetPhotoUploader';
import FaceSelector from '../components/FaceSelector';
import MatchResultsList from '../components/MatchResultsList';
import type { PetReportFormState, SelectableCandidate, SelectedLocation } from '../types/pets';

type Step = 'detect-faces' | 'select' | 'details' | 'confirm';

const INITIAL_FORM: PetReportFormState = {
  petType: 'cat',
  petName: '',
  description: '',
  location: '',
  email: '',
  phone: '',
  additionalInfo: {
    microchip: false,
    collar: false,
    injuries: false,
    distinctiveFeatures: '',
  },
};

export default function ReportLost() {
  const [currentStep, setCurrentStep] = useState<Step>('detect-faces');
  const [isProcessing, setIsProcessing] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isComplete, setIsComplete] = useState(false);
  const [originalImages, setOriginalImages] = useState<File[]>([]);
  const [candidates, setCandidates] = useState<SelectableCandidate[]>([]);
  const [selectedLocation, setSelectedLocation] = useState<SelectedLocation | null>(null);
  const [formData, setFormData] = useState<PetReportFormState>(INITIAL_FORM);
  const [matchResults, setMatchResults] = useState<PetMatchGroup[]>([]);

  const steps: Step[] = ['detect-faces', 'select', 'details', 'confirm'];

  const canNavigateToStep = (step: Step) => {
    const stepIndex = steps.indexOf(step);
    const currentIndex = steps.indexOf(currentStep);
    if (stepIndex < currentIndex) return true;
    switch (step) {
      case 'select':
        return candidates.length > 0;
      case 'details':
        return candidates.some((img) => img.selected);
      case 'confirm':
        return Boolean(
          formData.petName.trim() &&
            selectedLocation &&
            (formData.email.trim() || formData.phone.trim())
        );
      default:
        return true;
    }
  };

  const handleAnalyze = async () => {
    if (originalImages.length === 0) return;
    setIsProcessing(true);
    try {
      const response = await apiService.analyzePhotos(originalImages, formData.petType);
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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const selected = candidates.filter((c) => c.selected);
    if (selected.length === 0) {
      toast.error('Please select at least one image to submit');
      return;
    }
    if (!selectedLocation) {
      toast.error('Please select a location where the pet was last seen');
      return;
    }
    if (!formData.email.trim() && !formData.phone.trim()) {
      toast.error('Please provide at least one contact method');
      return;
    }

    setIsSubmitting(true);
    try {
      const res = await apiService.createPetReport({
        petType: formData.petType,
        status: 'lost',
        petName: formData.petName.trim(),
        description: formData.description.trim(),
        location: selectedLocation.address,
        coordinates: {
          latitude: selectedLocation.lat,
          longitude: selectedLocation.lng,
        },
        contactEmail: formData.email.trim() || undefined,
        contactPhone: formData.phone.trim() || undefined,
        additionalInfo: formData.additionalInfo,
        images: selected.map((c) => ({
          alignedBase64: c.alignedBase64 ?? undefined,
          bodyBase64: c.bodyBase64,
          hasFace: c.hasFace,
        })),
      });

      setMatchResults(res.matches);
      setIsComplete(true);
      toast.success('Lost pet report saved!');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to submit report');
    } finally {
      setIsSubmitting(false);
    }
  };

  const resetForm = () => {
    setCurrentStep('detect-faces');
    setOriginalImages([]);
    setCandidates([]);
    setSelectedLocation(null);
    setFormData(INITIAL_FORM);
    setMatchResults([]);
    setIsComplete(false);
  };

  const renderStep = () => {
    switch (currentStep) {
      case 'detect-faces':
        return (
          <PetPhotoUploader
            petType={formData.petType}
            onPetTypeChange={(petType) => setFormData((prev) => ({ ...prev, petType }))}
            files={originalImages}
            onFilesChange={setOriginalImages}
            onAnalyze={handleAnalyze}
            isProcessing={isProcessing}
          />
        );

      case 'select':
        return (
          <FaceSelector
            candidates={candidates}
            petType={formData.petType}
            onToggle={(id) =>
              setCandidates((prev) =>
                prev.map((item) => (item.id === id ? { ...item, selected: !item.selected } : item))
              )
            }
            onContinue={() => setCurrentStep('details')}
            continueLabel="Continue to Details"
          />
        );

      case 'details':
        return (
          <div className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Pet Name</label>
              <input
                type="text"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-600"
                placeholder="Your pet's name"
                value={formData.petName}
                onChange={(e) => setFormData((prev) => ({ ...prev, petName: e.target.value }))}
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Description</label>
              <textarea
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-600"
                rows={4}
                placeholder="Describe markings, collar, temperament, and distinctive features"
                value={formData.description}
                onChange={(e) => setFormData((prev) => ({ ...prev, description: e.target.value }))}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Last Seen Location
              </label>
              <LocationPicker
                onLocationSelect={(location) => {
                  setSelectedLocation(location);
                  setFormData((prev) => ({ ...prev, location: location.address }));
                }}
              />
            </div>

            <div className="space-y-2">
              <label className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  checked={formData.additionalInfo.microchip}
                  onChange={(e) =>
                    setFormData((prev) => ({
                      ...prev,
                      additionalInfo: { ...prev.additionalInfo, microchip: e.target.checked },
                    }))
                  }
                  className="rounded text-indigo-600"
                />
                <span>Has microchip</span>
              </label>
              <label className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  checked={formData.additionalInfo.collar}
                  onChange={(e) =>
                    setFormData((prev) => ({
                      ...prev,
                      additionalInfo: { ...prev.additionalInfo, collar: e.target.checked },
                    }))
                  }
                  className="rounded text-indigo-600"
                />
                <span>Wearing collar</span>
              </label>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Contact Email
                </label>
                <input
                  type="email"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-600"
                  placeholder="your@email.com"
                  value={formData.email}
                  onChange={(e) => setFormData((prev) => ({ ...prev, email: e.target.value }))}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Contact Phone
                </label>
                <input
                  type="tel"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-600"
                  placeholder="07123456789"
                  value={formData.phone}
                  onChange={(e) => setFormData((prev) => ({ ...prev, phone: e.target.value }))}
                />
              </div>
              <p className="text-sm text-amber-600">Please provide at least one contact method</p>
            </div>

            <button
              type="button"
              onClick={() => setCurrentStep('confirm')}
              disabled={
                !formData.petName.trim() ||
                !selectedLocation ||
                (!formData.email.trim() && !formData.phone.trim())
              }
              className="w-full bg-indigo-600 text-white py-2.5 px-4 rounded-md hover:bg-indigo-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Continue
            </button>
          </div>
        );

      case 'confirm':
        if (isComplete) {
          return (
            <div className="space-y-6">
              <h2 className="text-2xl font-semibold text-gray-900">Report Submitted Successfully</h2>
              <MatchResultsList
                matches={matchResults}
                emptyTitle="No Found-Pet Matches Yet"
                emptyDescription="Your lost pet report is saved in our database. Check Search anytime as new found-pet reports arrive."
              />
              <button
                type="button"
                onClick={resetForm}
                className="w-full bg-indigo-600 text-white py-2.5 px-4 rounded-md hover:bg-indigo-700 transition"
              >
                Submit Another Report
              </button>
            </div>
          );
        }

        return (
          <form onSubmit={handleSubmit} className="space-y-6">
            <h2 className="text-lg font-semibold">Confirm Details</h2>

            <div className="bg-gray-50 p-4 rounded-lg space-y-2 text-sm text-gray-700">
              <p>
                <strong>Pet:</strong> {formData.petName} ({formData.petType})
              </p>
              <p>
                <strong>Last Seen:</strong> {selectedLocation?.address}
              </p>
              {formData.description && (
                <p>
                  <strong>Description:</strong> {formData.description}
                </p>
              )}
              {formData.email && (
                <p>
                  <strong>Email:</strong> {formData.email}
                </p>
              )}
              {formData.phone && (
                <p>
                  <strong>Phone:</strong> {formData.phone}
                </p>
              )}
            </div>

            <div className="grid grid-cols-4 gap-2">
              {candidates
                .filter((c) => c.selected)
                .map((c, idx) => (
                  <img
                    key={c.id}
                    src={`data:image/jpeg;base64,${c.alignedBase64 || c.croppedBase64}`}
                    alt={`Selected ${idx + 1}`}
                    className="w-full h-24 object-cover rounded-lg"
                  />
                ))}
            </div>

            <div className="flex gap-4">
              <button
                type="button"
                onClick={() => setCurrentStep('details')}
                className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 transition"
              >
                Edit Details
              </button>
              <button
                type="submit"
                disabled={isSubmitting}
                className="flex-1 bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition disabled:opacity-50 flex items-center justify-center"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="animate-spin h-5 w-5 mr-2" />
                    Submitting...
                  </>
                ) : (
                  'Submit Report'
                )}
              </button>
            </div>
          </form>
        );
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">Report a Lost Pet</h1>

      {!isComplete && (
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
            <span>Details</span>
            <span>Confirm</span>
          </div>
        </div>
      )}

      {renderStep()}
    </div>
  );
}
