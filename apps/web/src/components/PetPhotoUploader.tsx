import { useDropzone } from 'react-dropzone';
import { ChevronRight, Loader2, Upload, X } from 'lucide-react';
import type { PetType } from '@findmypet/shared';
import { useObjectUrls } from '../hooks/useObjectUrls';

interface PetPhotoUploaderProps {
  petType: PetType;
  onPetTypeChange: (petType: PetType) => void;
  files: File[];
  onFilesChange: (files: File[]) => void;
  onAnalyze: () => void;
  isProcessing: boolean;
  uploadPrompt?: string;
}

export default function PetPhotoUploader({
  petType,
  onPetTypeChange,
  files,
  onFilesChange,
  onAnalyze,
  isProcessing,
  uploadPrompt = "Upload clear photos of your pet's face",
}: PetPhotoUploaderProps) {
  const previewUrls = useObjectUrls(files);

  const { getRootProps, getInputProps } = useDropzone({
    accept: {
      'image/*': ['.jpeg', '.jpg', '.png', '.webp'],
    },
    maxFiles: 5,
    onDrop: (acceptedFiles) => {
      onFilesChange(acceptedFiles.slice(0, 5));
    },
  });

  return (
    <div className="space-y-6">
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">Pet Type</label>
          <div className="grid grid-cols-2 gap-4">
            <button
              type="button"
              onClick={() => onPetTypeChange('cat')}
              className={`p-4 border rounded-lg flex flex-col items-center justify-center space-y-2 transition ${
                petType === 'cat'
                  ? 'border-indigo-600 bg-indigo-50 text-indigo-600'
                  : 'border-gray-300 hover:border-indigo-400'
              }`}
            >
              <span className="text-lg">🐱</span>
              <span className="font-medium">Cat</span>
            </button>
            <button
              type="button"
              onClick={() => onPetTypeChange('dog')}
              className={`p-4 border rounded-lg flex flex-col items-center justify-center space-y-2 transition ${
                petType === 'dog'
                  ? 'border-indigo-600 bg-indigo-50 text-indigo-600'
                  : 'border-gray-300 hover:border-indigo-400'
              }`}
            >
              <span className="text-lg">🐕</span>
              <span className="font-medium">Dog</span>
            </button>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">Pet Photos</label>
          <div
            {...getRootProps()}
            className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-indigo-600 transition cursor-pointer"
          >
            <input {...getInputProps()} />
            <Upload className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <p className="text-gray-600">{uploadPrompt}</p>
            <p className="text-sm text-gray-500 mt-2">
              Up to 5 images (JPEG, PNG, WebP). Multiple angles improve accuracy.
            </p>
          </div>

          {files.length > 0 && (
            <div className="mt-4 grid grid-cols-3 sm:grid-cols-5 gap-3">
              {files.map((file, index) => (
                <div
                  key={`${file.name}-${file.size}-${index}`}
                  className="relative group rounded-lg overflow-hidden border border-gray-200"
                >
                  <img
                    src={previewUrls[index]}
                    alt={`Preview ${index + 1}`}
                    className="h-24 w-full object-cover"
                  />
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      onFilesChange(files.filter((_, i) => i !== index));
                    }}
                    className="absolute top-1 right-1 bg-red-500 text-white p-1 rounded-full opacity-0 group-hover:opacity-100 transition-opacity"
                    aria-label="Remove image"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <button
        type="button"
        onClick={onAnalyze}
        disabled={isProcessing || files.length === 0}
        className="w-full bg-indigo-600 text-white py-2.5 px-4 rounded-md hover:bg-indigo-700 transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
      >
        {isProcessing ? (
          <>
            <Loader2 className="animate-spin h-5 w-5 mr-2" />
            Analyzing Pet Photos...
          </>
        ) : (
          <>
            <ChevronRight className="h-5 w-5 mr-2" />
            Analyze Photos
          </>
        )}
      </button>
    </div>
  );
}
