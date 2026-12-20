import { Injectable, signal } from '@angular/core';
import { Municipality } from '../models/ogmb.models';

@Injectable({ providedIn: 'root' })
export class TerritorioStore {
  readonly selectedAxis = signal<string | null>(null);
  readonly selectedPorte = signal<string>('');
  readonly searchQuery = signal<string>('');
  readonly selectedMunicipality = signal<Municipality | null>(null);
}
