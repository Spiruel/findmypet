import type { PetMatchGroup } from '@findmypet/shared';
import { MapPin, Mail, Phone } from 'lucide-react';

interface MatchResultsListProps {
  matches: PetMatchGroup[];
  emptyTitle?: string;
  emptyDescription?: string;
}

export default function MatchResultsList({
  matches,
  emptyTitle = 'No Matches Yet',
  emptyDescription = 'No matching reports were found above the similarity threshold.',
}: MatchResultsListProps) {
  if (matches.length === 0) {
    return (
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <h3 className="text-lg font-medium text-blue-800">{emptyTitle}</h3>
        <p className="text-sm text-blue-600 mt-1">{emptyDescription}</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="bg-green-50 border border-green-200 rounded-lg p-4">
        <h3 className="text-lg font-medium text-green-800">Potential Matches Found!</h3>
        <p className="text-sm text-green-700 mt-1">
          Found {matches.length} matching report{matches.length === 1 ? '' : 's'} ranked by visual &amp; location similarity.
        </p>
      </div>

      <div className="space-y-4">
        {matches.map((group) => {
          const pct = Math.round(group.bestSimilarity * 100);
          return (
            <div
              key={group.reportId}
              className="bg-white border border-gray-200 shadow-sm rounded-lg p-4 space-y-3"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span
                      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase ${
                        group.status === 'lost'
                          ? 'bg-rose-100 text-rose-700'
                          : 'bg-emerald-100 text-emerald-700'
                      }`}
                    >
                      {group.status}
                    </span>
                    <h4 className="font-semibold text-gray-900">
                      {group.petName || `${group.petType === 'cat' ? 'Cat' : 'Dog'} Report`}
                    </h4>
                  </div>

                  <div className="flex flex-wrap items-center gap-3 text-sm text-gray-600 mt-1">
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5" />
                      {group.location}
                    </span>
                    {typeof group.distanceKm === 'number' && (
                      <span className="text-xs bg-gray-100 px-2 py-0.5 rounded">
                        {group.distanceKm < 1 ? '< 1 km away' : `${group.distanceKm.toFixed(1)} km away`}
                      </span>
                    )}
                  </div>
                </div>

                <div className="text-right">
                  <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-semibold bg-indigo-100 text-indigo-800">
                    {pct}% Match
                  </span>
                  {(group.faceSimilarity !== undefined || group.bodySimilarity !== undefined) && (
                    <div className="text-xs text-gray-500 mt-1 space-x-2">
                      {group.faceSimilarity !== undefined && (
                        <span>Face {Math.round(group.faceSimilarity * 100)}%</span>
                      )}
                      {group.bodySimilarity !== undefined && (
                        <span>Body {Math.round(group.bodySimilarity * 100)}%</span>
                      )}
                    </div>
                  )}
                </div>
              </div>

              {group.description && <p className="text-sm text-gray-700">{group.description}</p>}

              {(group.contactEmail || group.contactPhone) && (
                <div className="flex flex-wrap gap-4 text-sm text-gray-700 bg-gray-50 px-3 py-2 rounded-md">
                  {group.contactEmail && (
                    <span className="inline-flex items-center gap-1.5">
                      <Mail className="h-4 w-4 text-indigo-600" />
                      {group.contactEmail}
                    </span>
                  )}
                  {group.contactPhone && (
                    <span className="inline-flex items-center gap-1.5">
                      <Phone className="h-4 w-4 text-indigo-600" />
                      {group.contactPhone}
                    </span>
                  )}
                </div>
              )}

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                {group.matchedImages.map((img) => (
                  <div key={img.imageId} className="relative">
                    <img
                      src={img.imageUrl}
                      alt={group.petName || 'Matched pet'}
                      className="w-full h-40 object-cover rounded-lg border border-gray-200"
                    />
                    <span className="absolute bottom-2 right-2 px-2 py-0.5 rounded-full text-xs font-medium bg-black/60 text-white">
                      {Math.round(img.similarity * 100)}%
                    </span>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
