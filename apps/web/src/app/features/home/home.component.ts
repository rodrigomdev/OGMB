import { CommonModule } from '@angular/common';
import {
  AfterViewInit,
  Component,
  ElementRef,
  OnDestroy,
  OnInit,
  ViewChild,
  inject,
  signal,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import * as L from 'leaflet';
import { Municipality, OverviewStats } from '../../core/models/ogmb.models';
import { OgmbApiService } from '../../core/services/ogmb-api.service';
import { TerritorioStore } from '../../core/store/territorio.store';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  template: `
    <!-- Hero inspirado no Mockup 01 -->
    <section class="ogmb-grid-bg border-b border-slate-200 bg-white">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 py-10 text-center">
        <h1 class="text-2xl sm:text-4xl font-bold tracking-tight text-slate-900">
          Monitoramento de Dados Municipais e Metas ODS no Estado do Pará
        </h1>
        <p class="mt-2 text-sm sm:text-base text-slate-600 max-w-2xl mx-auto">
          Acompanhe a transparência, indicadores socioeconômicos e dados recuperados dos 144
          municípios paraenses.
        </p>

        <form
          (ngSubmit)="onSearch()"
          class="mt-6 max-w-2xl mx-auto flex items-center bg-white border border-slate-300 rounded-xl shadow-sm p-1.5 focus-within:ring-2 focus-within:ring-emerald-600"
        >
          <input
            type="text"
            [(ngModel)]="query"
            name="q"
            placeholder="Buscar município do Pará (ex.: Parauapebas, Belém, Santarém)..."
            class="flex-1 px-3 py-2 text-sm bg-transparent outline-none text-slate-800 placeholder:text-slate-400"
          />
          <button
            type="submit"
            class="px-5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-sm font-medium transition-colors"
          >
            Buscar
          </button>
        </form>

        <div class="mt-4 flex flex-wrap items-center justify-center gap-2 text-xs">
          <span class="text-slate-500 mr-1">Filtrar por porte:</span>
          <button
            type="button"
            (click)="setPorte('')"
            class="px-3 py-1 rounded-full border font-medium transition-colors"
            [ngClass]="
              selectedPorte() === ''
                ? 'bg-slate-900 text-white border-slate-900'
                : 'bg-white text-slate-600 border-slate-300 hover:bg-slate-100'
            "
          >
            Todos (144)
          </button>
          <button
            type="button"
            (click)="setPorte('pequeno')"
            class="px-3 py-1 rounded-full border font-medium transition-colors"
            [ngClass]="
              selectedPorte() === 'pequeno'
                ? 'bg-blue-700 text-white border-blue-700'
                : 'bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100'
            "
          >
            Pequeno (≤ 20k)
          </button>
          <button
            type="button"
            (click)="setPorte('medio')"
            class="px-3 py-1 rounded-full border font-medium transition-colors"
            [ngClass]="
              selectedPorte() === 'medio'
                ? 'bg-emerald-700 text-white border-emerald-700'
                : 'bg-emerald-50 text-emerald-700 border-emerald-200 hover:bg-emerald-100'
            "
          >
            Médio (20k–100k)
          </button>
          <button
            type="button"
            (click)="setPorte('grande')"
            class="px-3 py-1 rounded-full border font-medium transition-colors"
            [ngClass]="
              selectedPorte() === 'grande'
                ? 'bg-indigo-700 text-white border-indigo-700'
                : 'bg-indigo-50 text-indigo-700 border-indigo-200 hover:bg-indigo-100'
            "
          >
            Grande (> 100k)
          </button>
        </div>
      </div>
    </section>

    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <!-- 4 Cards KPI -->
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div class="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <div class="text-xs font-medium text-slate-500">Território Coberto</div>
          <div class="mt-1 text-2xl font-bold text-slate-900">
            {{ overview()?.total_municipios ?? 144 }}
          </div>
          <div class="text-xs text-slate-500 mt-0.5">Municípios do Pará (100%)</div>
        </div>
        <div class="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <div class="text-xs font-medium text-slate-500">Catálogo ODS</div>
          <div class="mt-1 text-2xl font-bold text-indigo-700">
            {{ overview()?.total_ods ?? 18 }} ODS
          </div>
          <div class="text-xs text-slate-500 mt-0.5">Inclui ODS 18 Étnico-Racial</div>
        </div>
        <div class="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <div class="text-xs font-medium text-emerald-700">Dados Oficiais</div>
          <div class="mt-1 text-2xl font-bold text-emerald-700">
            {{ overview()?.pct_oficiais ?? '—' }}%
          </div>
          <div class="text-xs text-slate-500 mt-0.5">Bases IBGE, INEP, DATASUS, SNIS, TSE</div>
        </div>
        <div class="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <div class="text-xs font-medium text-cyan-700">Recuperados via RAG</div>
          <div class="mt-1 text-2xl font-bold text-cyan-700">
            {{ overview()?.pct_rag_recuperados ?? '—' }}%
          </div>
          <div class="text-xs text-slate-500 mt-0.5">
            Estimados A1: {{ overview()?.pct_estimados ?? '—' }}% · Sem dado:
            {{ overview()?.pct_sem_dado ?? '—' }}%
          </div>
        </div>
      </div>

      <!-- Grade principal: Lista de Completude + Mapa Leaflet -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div
          class="lg:col-span-5 bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col"
        >
          <div class="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
            <div>
              <h2 class="text-sm font-semibold text-slate-900">Completude por Município</h2>
              <p class="text-xs text-slate-500">
                {{ total() }} município(s) encontrado(s) · Ano base 2024
              </p>
            </div>
          </div>

          <div class="divide-y divide-slate-100 flex-1">
            @for (mun of municipalities(); track mun.codigo_ibge) {
              <a
                [routerLink]="['/municipios', mun.codigo_ibge]"
                class="block px-5 py-3 hover:bg-slate-50 transition-colors"
              >
                <div class="flex items-center justify-between gap-2 text-sm">
                  <span class="font-medium text-slate-900 truncate">
                    {{ mun.nome }}
                    <span class="text-xs font-normal text-slate-400">
                      · {{ mun.porte_estrato }}
                    </span>
                  </span>
                  <span
                    class="text-[11px] font-semibold px-2 py-0.5 rounded-full whitespace-nowrap"
                    [ngClass]="levelBadgeClass(mun.completude?.nivel)"
                  >
                    {{ levelLabel(mun.completude?.nivel) }}
                  </span>
                </div>
                <div class="mt-2 flex items-center gap-3">
                  <div class="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
                    <div
                      class="h-full rounded-full transition-all"
                      [style.width.%]="mun.completude?.completude_pct ?? 0"
                      [ngClass]="barColorClass(mun.completude?.nivel)"
                    ></div>
                  </div>
                  <span class="text-xs font-semibold text-slate-700 w-10 text-right">
                    {{ mun.completude?.completude_pct ?? 0 }}%
                  </span>
                </div>
              </a>
            } @empty {
              <div class="p-8 text-center text-sm text-slate-500">
                Nenhum município encontrado para o filtro informado.
              </div>
            }
          </div>

          <div
            class="px-5 py-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-600"
          >
            <span>
              Exibindo {{ municipalities().length }} de {{ total() }} municípios
            </span>
            <div class="flex items-center gap-2">
              <button
                type="button"
                (click)="prevPage()"
                [disabled]="offset() === 0"
                class="px-2.5 py-1 rounded border border-slate-200 disabled:opacity-40 hover:bg-slate-50"
              >
                Anterior
              </button>
              <button
                type="button"
                (click)="nextPage()"
                [disabled]="offset() + limit >= total()"
                class="px-2.5 py-1 rounded border border-slate-200 disabled:opacity-40 hover:bg-slate-50"
              >
                Próxima
              </button>
            </div>
          </div>
        </div>

        <div class="lg:col-span-7 bg-white rounded-xl border border-slate-200 shadow-sm p-5">
          <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div>
              <h2 class="text-sm font-semibold text-slate-900">
                Mapa de Completude — Onde Faltam Dados
              </h2>
              <p class="text-xs text-slate-500">
                Clique em qualquer município do Pará para abrir o perfil dos 18 ODS e a matriz de
                lacunas.
              </p>
            </div>
          </div>

          <div #mapContainer class="w-full h-[460px] rounded-xl border border-slate-200 z-0"></div>

          <div class="mt-3 flex flex-wrap items-center gap-4 text-xs text-slate-600">
            <span class="font-medium text-slate-700">Legenda:</span>
            <span class="inline-flex items-center gap-1.5">
              <span class="w-3 h-3 rounded-sm bg-[#065F46]"></span> Oficial (≥ 75%)
            </span>
            <span class="inline-flex items-center gap-1.5">
              <span class="w-3 h-3 rounded-sm bg-[#0E7490]"></span> Recuperado RAG (50%–74%)
            </span>
            <span class="inline-flex items-center gap-1.5">
              <span class="w-3 h-3 rounded-sm bg-[#B45309]"></span> Estimado A1 (25%–49%)
            </span>
            <span class="inline-flex items-center gap-1.5">
              <span class="w-3 h-3 rounded-sm bg-[#94A3B8]"></span> Sem Dado (&lt; 25%)
            </span>
          </div>
        </div>
      </div>
    </div>
  `,
})
export class HomeComponent implements OnInit, AfterViewInit, OnDestroy {
  private readonly api = inject(OgmbApiService);
  private readonly router = inject(Router);
  private readonly store = inject(TerritorioStore);

  @ViewChild('mapContainer', { static: true }) mapContainer!: ElementRef<HTMLDivElement>;

  query = this.store.searchQuery();
  readonly limit = 10;
  readonly offset = signal(0);
  readonly total = signal(0);
  readonly selectedPorte = this.store.selectedPorte;
  readonly municipalities = signal<Municipality[]>([]);
  readonly overview = signal<OverviewStats | null>(null);

  private map?: L.Map;
  private geoLayer?: L.GeoJSON;

  ngOnInit(): void {
    this.api.getOverview().subscribe({
      next: (data) => this.overview.set(data),
    });
    this.loadMunicipalities();
  }

  ngAfterViewInit(): void {
    this.initMap();
    this.loadGeoJson();
  }

  ngOnDestroy(): void {
    this.map?.remove();
  }

  onSearch(): void {
    this.store.searchQuery.set(this.query);
    this.offset.set(0);
    this.loadMunicipalities();
  }

  setPorte(porte: string): void {
    this.store.selectedPorte.set(porte);
    this.offset.set(0);
    this.loadMunicipalities();
  }

  prevPage(): void {
    if (this.offset() >= this.limit) {
      this.offset.update((v) => v - this.limit);
      this.loadMunicipalities();
    }
  }

  nextPage(): void {
    if (this.offset() + this.limit < this.total()) {
      this.offset.update((v) => v + this.limit);
      this.loadMunicipalities();
    }
  }

  levelLabel(level?: string): string {
    if (level === 'alto') return 'Nível Alto';
    if (level === 'moderado') return 'Moderado';
    return 'Em Recuperação';
  }

  levelBadgeClass(level?: string): string {
    if (level === 'alto') return 'bg-emerald-50 text-emerald-800 border border-emerald-200';
    if (level === 'moderado') return 'bg-cyan-50 text-cyan-800 border border-cyan-200';
    return 'bg-amber-50 text-amber-800 border border-amber-200';
  }

  barColorClass(level?: string): string {
    if (level === 'alto') return 'bg-emerald-700';
    if (level === 'moderado') return 'bg-cyan-700';
    return 'bg-amber-600';
  }

  private loadMunicipalities(): void {
    this.api
      .listMunicipalities({
        q: this.query,
        porte: this.selectedPorte(),
        limit: this.limit,
        offset: this.offset(),
      })
      .subscribe({
        next: (res) => {
          this.total.set(res.total);
          this.municipalities.set(res.items);
        },
      });
  }

  private initMap(): void {
    this.map = L.map(this.mapContainer.nativeElement, {
      center: [-3.8, -52.5],
      zoom: 5,
      zoomControl: true,
    });
    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
      attribution: '&copy; OpenStreetMap &copy; CARTO',
      maxZoom: 12,
    }).addTo(this.map);
  }

  private loadGeoJson(): void {
    this.api.getMunicipalitiesGeoJson().subscribe({
      next: (geojson) => {
        if (!this.map) return;
        this.geoLayer?.remove();
        this.geoLayer = L.geoJSON(geojson, {
          style: (feature) => {
            const pct = Number(feature?.properties?.completude_pct ?? 0);
            const fillColor =
              pct >= 75 ? '#065F46' : pct >= 50 ? '#0E7490' : pct >= 25 ? '#B45309' : '#94A3B8';
            return {
              fillColor,
              weight: 1,
              opacity: 1,
              color: '#ffffff',
              fillOpacity: 0.78,
            };
          },
          onEachFeature: (feature, layer) => {
            const props = feature.properties ?? {};
            layer.bindTooltip(
              `<div class="text-xs">
                <strong>${props.nome}</strong> (${props.porte_estrato})<br/>
                Completude: <strong>${props.completude_pct}%</strong><br/>
                Região: ${props.regiao_integracao}
              </div>`,
              { sticky: true },
            );
            layer.on('click', () => {
              this.router.navigate(['/municipios', props.codigo_ibge]);
            });
          },
        }).addTo(this.map);

        const bounds = this.geoLayer.getBounds();
        if (bounds.isValid()) {
          this.map.fitBounds(bounds, { padding: [12, 12] });
        }
      },
    });
  }
}
