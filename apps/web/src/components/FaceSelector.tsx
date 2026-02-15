import { Check } from 'lucide-react';
import type { PetType } from '@findmypet/shared';
import type { SelectableCandidate } from '../types/pets';

interface FaceSelectorProps {
  candidates: SelectableCandidate[];
  petType: PetType;
  onToggle: (id: string) => void;
  onContinue: () => void;
  continueLabel?: string;
}

export default function FaceSelector({
  candidates,
  petType,
  onToggle,
  onContinue,
  continueLabel = 'Continue',
}: FaceSelectorProps) {
  const selectedCount = candidates.filter((c) => c.selected).length;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold">Select Best {petType === 'cat' ? 'Cat' : 'Dog'} Photos</h2>
        <p className="text-sm text-gray-600 mt-1">
          Select the clearest views of the same {petType}. Aligned faces are preferred; full-body shots are used when a face isn&apos;t visible.
        </p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
        {candidates.map((candidate, index) => {
          const previewB64 = candidate.alignedBase64 || candidate.croppedBase64 || candidate.bodyBase64;
          return (
            <button
              key={candidate.id}
              type="button"
              onClick={() => onToggle(candidate.id)}
              className={`relative text-left rounded-lg overflow-hidden border-2 transition ${
                candidate.selected
                  ? 'border-indigo-600 ring-2 ring-indigo-200'
                  : 'border-gray-200 hover:border-indigo-400'
              }`}
            >
              <img
                src={`data:image/jpeg;base64,${previewB64}`}
                alt={`Candidate ${index + 1}`}
                className="w-full h-44 object-cover"
              />
              <div className="absolute bottom-2 left-2">
                <span
                  className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                    candidate.hasFace
                      ? 'bg-emerald-600/85 text-white'
                      : 'bg-amber-600/85 text-white'
                  }`}
                >
                  {candidate.hasFace
                    ? `Face ${Math.round(candidate.confidence * 100)}%`
                    : 'Body Fallback'}
                </span>
              </div>
              {candidate.selected && (
                <div className="absolute top-2 right-2 bg-indigo-600 rounded-full p-1">
                  <Check className="h-4 w-4 text-white" />
                </div>
              )}
            </button>
          );
        })}
      </div>

      <div className="flex justify-between items-center">
        <span className="text-sm text-gray-500">{selectedCount} photo(s) selected</span>
        <button
          type="button"
          onClick={onContinue}
          disabled={selectedCount === 0}
          className="bg-indigo-600 text-white py-2 px-5 rounded-md hover:bg-indigo-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {continueLabel}
        </button>
      </div>
    </div>
  );
}
