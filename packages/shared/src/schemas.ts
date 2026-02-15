import { z } from 'zod';

export const PetTypeSchema = z.enum(['cat', 'dog']);
export type PetType = z.infer<typeof PetTypeSchema>;

export const ReportStatusSchema = z.enum(['lost', 'found']);
export type ReportStatus = z.infer<typeof ReportStatusSchema>;

export const CoordinatesSchema = z.object({
  latitude: z.number().min(-90).max(90),
  longitude: z.number().min(-180).max(180),
});
export type Coordinates = z.infer<typeof CoordinatesSchema>;

export const AdditionalInfoSchema = z.object({
  microchip: z.boolean().default(false),
  collar: z.boolean().default(false),
  injuries: z.boolean().default(false),
  distinctiveFeatures: z.string().max(1000).optional().default(''),
});
export type AdditionalInfo = z.infer<typeof AdditionalInfoSchema>;

export const AnalyzedCandidateSchema = z.object({
  id: z.string(),
  imageIndex: z.number().int().nonnegative(),
  faceIndex: z.number().int().nonnegative(),
  hasFace: z.boolean(),
  confidence: z.number().min(0).max(1),
  bbox: z.array(z.number()).length(4).nullable(),
  landmarks: z.array(z.number()).length(10).nullable(),
  croppedBase64: z.string(),
  alignedBase64: z.string().nullable(),
  bodyBase64: z.string(),
});
export type AnalyzedCandidate = z.infer<typeof AnalyzedCandidateSchema>;

export const AnalyzeResponseSchema = z.object({
  candidates: z.array(AnalyzedCandidateSchema),
  warnings: z.array(z.string()).default([]),
});
export type AnalyzeResponse = z.infer<typeof AnalyzeResponseSchema>;

export const SelectedImagePayloadSchema = z.object({
  alignedBase64: z.string().min(1).optional(),
  bodyBase64: z.string().min(1),
  hasFace: z.boolean(),
});
export type SelectedImagePayload = z.infer<typeof SelectedImagePayloadSchema>;

export const CreateReportRequestSchema = z
  .object({
    petType: PetTypeSchema,
    status: ReportStatusSchema,
    petName: z.string().trim().max(120).optional(),
    description: z.string().trim().max(2000).optional().default(''),
    location: z.string().trim().min(1, 'Location is required').max(500),
    coordinates: CoordinatesSchema,
    contactEmail: z
      .string()
      .trim()
      .email('Invalid email address')
      .optional()
      .or(z.literal('')),
    contactPhone: z.string().trim().max(40).optional().or(z.literal('')),
    additionalInfo: AdditionalInfoSchema.optional().default({
      microchip: false,
      collar: false,
      injuries: false,
      distinctiveFeatures: '',
    }),
    images: z
      .array(SelectedImagePayloadSchema)
      .min(1, 'Select at least one pet photo')
      .max(10, 'Maximum 10 images per report'),
  })
  .superRefine((data, ctx) => {
    if (data.status === 'lost') {
      if (!data.petName || data.petName.trim().length === 0) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['petName'],
          message: 'Pet name is required for lost pet reports',
        });
      }
      const hasEmail = Boolean(data.contactEmail && data.contactEmail.trim().length > 0);
      const hasPhone = Boolean(data.contactPhone && data.contactPhone.trim().length > 0);
      if (!hasEmail && !hasPhone) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['contactEmail'],
          message: 'Provide at least an email or phone number for lost pet reports',
        });
      }
    }
  });
export type CreateReportRequest = z.infer<typeof CreateReportRequestSchema>;

export const SearchPetsRequestSchema = z.object({
  petType: PetTypeSchema,
  images: z
    .array(SelectedImagePayloadSchema)
    .min(1, 'Select at least one pet photo')
    .max(10, 'Maximum 10 images per search'),
  statusFilter: z.enum(['all', 'lost', 'found']).default('all'),
  threshold: z.number().min(0).max(1).default(0.4),
  limit: z.number().int().min(1).max(50).default(10),
  coordinates: CoordinatesSchema.optional(),
});
export type SearchPetsRequest = z.infer<typeof SearchPetsRequestSchema>;

export const MatchedImageSchema = z.object({
  imageId: z.string(),
  imageUrl: z.string(),
  similarity: z.number(),
  faceSimilarity: z.number().optional(),
  bodySimilarity: z.number().optional(),
});
export type MatchedImage = z.infer<typeof MatchedImageSchema>;

export const PetMatchGroupSchema = z.object({
  reportId: z.string(),
  status: ReportStatusSchema,
  petType: PetTypeSchema,
  petName: z.string().nullable().optional(),
  description: z.string(),
  location: z.string(),
  coordinates: CoordinatesSchema.nullable().optional(),
  contactEmail: z.string().nullable().optional(),
  contactPhone: z.string().nullable().optional(),
  additionalInfo: AdditionalInfoSchema,
  createdAt: z.string(),
  bestSimilarity: z.number(),
  faceSimilarity: z.number().optional(),
  bodySimilarity: z.number().optional(),
  distanceKm: z.number().optional(),
  matchedImages: z.array(MatchedImageSchema),
});
export type PetMatchGroup = z.infer<typeof PetMatchGroupSchema>;

export const CreateReportResponseSchema = z.object({
  reportId: z.string(),
  imageUrls: z.array(z.string()),
  matches: z.array(PetMatchGroupSchema),
});
export type CreateReportResponse = z.infer<typeof CreateReportResponseSchema>;

export const SearchPetsResponseSchema = z.object({
  matches: z.array(PetMatchGroupSchema),
  embedderBackend: z.string(),
});
export type SearchPetsResponse = z.infer<typeof SearchPetsResponseSchema>;

export const ContactRequestSchema = z.object({
  name: z.string().trim().min(1, 'Name is required').max(120),
  email: z.string().trim().email('Valid email is required'),
  subject: z.string().trim().min(1, 'Subject is required').max(200),
  message: z.string().trim().min(1, 'Message is required').max(5000),
});
export type ContactRequest = z.infer<typeof ContactRequestSchema>;

export const ContactResponseSchema = z.object({
  id: z.string(),
  createdAt: z.string(),
  message: z.string(),
});
export type ContactResponse = z.infer<typeof ContactResponseSchema>;

export const HealthResponseSchema = z.object({
  status: z.enum(['ok', 'degraded']),
  bff: z.object({
    ok: z.boolean(),
    reportCount: z.number().int().nonnegative(),
    storageMode: z.enum(['r2', 'local']),
  }),
  ml: z.object({
    ok: z.boolean(),
    backend: z.string().optional(),
    device: z.string().optional(),
    error: z.string().optional(),
  }),
});
export type HealthResponse = z.infer<typeof HealthResponseSchema>;

export const EmbeddingVectorSetSchema = z.object({
  face: z.array(z.number()).optional(),
  body: z.array(z.number()).optional(),
});
export type EmbeddingVectorSet = z.infer<typeof EmbeddingVectorSetSchema>;

export const EmbedResponseSchema = z.object({
  backend: z.string(),
  images: z.array(EmbeddingVectorSetSchema),
  prototype: EmbeddingVectorSetSchema,
});
export type EmbedResponse = z.infer<typeof EmbedResponseSchema>;
