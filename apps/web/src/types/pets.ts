import type {
  AdditionalInfo,
  AnalyzedCandidate,
  PetType,
} from '@findmypet/shared';

export interface SelectableCandidate extends AnalyzedCandidate {
  selected: boolean;
}

export interface SelectedLocation {
  lat: number;
  lng: number;
  address: string;
}

export interface PetReportFormState {
  petType: PetType;
  petName: string;
  description: string;
  location: string;
  email: string;
  phone: string;
  additionalInfo: AdditionalInfo;
}
