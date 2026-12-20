import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import {
  DashboardResponse,
  GapsResponse,
  HealthReadyResponse,
  MunicipalitiesResponse,
  OdsHierarchyResponse,
  OverviewStats,
} from '../models/ogmb.models';

@Injectable({ providedIn: 'root' })
export class OgmbApiService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = '/api/v1';

  getHealthReady(): Observable<HealthReadyResponse> {
    return this.http.get<HealthReadyResponse>(`${this.baseUrl}/health/ready`);
  }

  getOverview(ano = 2024): Observable<OverviewStats> {
    return this.http.get<OverviewStats>(`${this.baseUrl}/stats/overview`, {
      params: new HttpParams().set('ano', ano),
    });
  }

  listMunicipalities(params: {
    q?: string;
    porte?: string;
    limit?: number;
    offset?: number;
    ano?: number;
  }): Observable<MunicipalitiesResponse> {
    let httpParams = new HttpParams()
      .set('limit', params.limit ?? 10)
      .set('offset', params.offset ?? 0)
      .set('ano', params.ano ?? 2024);
    if (params.q && params.q.trim()) {
      httpParams = httpParams.set('q', params.q.trim());
    }
    if (params.porte) {
      httpParams = httpParams.set('porte', params.porte);
    }
    return this.http.get<MunicipalitiesResponse>(`${this.baseUrl}/municipalities`, {
      params: httpParams,
    });
  }

  getMunicipalitiesGeoJson(ano = 2024): Observable<any> {
    return this.http.get<any>(`${this.baseUrl}/municipalities/geojson`, {
      params: new HttpParams().set('ano', ano),
    });
  }

  getMunicipalityDashboard(ibge: string, ano = 2024): Observable<DashboardResponse> {
    return this.http.get<DashboardResponse>(`${this.baseUrl}/municipalities/${ibge}/dashboard`, {
      params: new HttpParams().set('ano', ano),
    });
  }

  getMunicipalityGaps(ibge: string): Observable<GapsResponse> {
    return this.http.get<GapsResponse>(`${this.baseUrl}/municipalities/${ibge}/gaps`);
  }

  getOdsHierarchy(): Observable<OdsHierarchyResponse> {
    return this.http.get<OdsHierarchyResponse>(`${this.baseUrl}/ods`);
  }
}
