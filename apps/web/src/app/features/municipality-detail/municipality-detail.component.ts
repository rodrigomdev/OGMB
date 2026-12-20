import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { DashboardResponse, EpistemicOrigin, GapsResponse } from '../../core/models/ogmb.models';
import { OgmbApiService } from '../../core/services/ogmb-api.service';

@Component({
  selector: 'app-municipality-detail',
  standalone: true,
  imports: [CommonModule, RouterLink],
  template: `
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div class="flex items-center gap-2 text-xs text-slate-500">
        <a routerLink="/" class="hover:text-emerald-700">Início</a>
        <span>›</span>
        <span>Municípios</span>
        <span>›</span>
        <span class="text-slate-800 font-medium">
          {{ dashboard()?.municipio?.nome ?? 'Carregando...' }}
        </span>
      </div>

      @if (dashboard(); as d) {
        <!-- Cabeçalho do Município (Mockup 02) -->
        <section class="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h1 class="text-2xl sm:text-3xl font-bold text-slate-900">
                {{ d.municipio.nome }} ({{ d.municipio.uf }})
              </h1>
              <p class="text-sm text-slate-600 mt-1">
                Código IBGE {{ d.municipio.codigo_ibge }} · Região
                {{ d.municipio.regiao_integracao }} · Porte
                <span class="capitalize font-medium">{{ d.municipio.porte_estrato }}</span>
              </p>
              <div class="mt-3 flex flex-wrap gap-2 text-xs">
                <span class="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 font-medium">
                  IDH-M: {{ d.municipio.idhm ?? '—' }}
                </span>
                <span class="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 font-medium">
                  População: {{ d.municipio.populacao | number }}
                </span>
                <span class="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 font-medium">
                  Microrregião: {{ d.municipio.microrregiao }}
                </span>
              </div>
            </div>

            <!-- Grandezas segregadas (Honestidade Epistemológica) -->
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center">
              <div class="px-3 py-2 rounded-lg bg-emerald-50 border border-emerald-200">
                <div class="text-lg font-bold text-emerald-800">
                  {{ d.grandezas.oficiais_coletados }}
                </div>
                <div class="text-[11px] font-medium text-emerald-700">Oficiais</div>
              </div>
              <div class="px-3 py-2 rounded-lg bg-cyan-50 border border-cyan-200">
                <div class="text-lg font-bold text-cyan-800">
                  {{ d.grandezas.rag_recuperados }}
                </div>
                <div class="text-[11px] font-medium text-cyan-700">RAG</div>
              </div>
              <div class="px-3 py-2 rounded-lg bg-amber-50 border border-amber-200">
                <div class="text-lg font-bold text-amber-800">
                  {{ d.grandezas.estimados_cientificamente }}
                </div>
                <div class="text-[11px] font-medium text-amber-700">Estimados</div>
              </div>
              <div class="px-3 py-2 rounded-lg bg-slate-100 border border-slate-200">
                <div class="text-lg font-bold text-slate-700">
                  {{ d.grandezas.abstencoes_declaradas }}
                </div>
                <div class="text-[11px] font-medium text-slate-600">Sem Dado</div>
              </div>
            </div>
          </div>

          <!-- Abas dos 4 Eixos -->
          <div class="mt-6 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
            <button
              type="button"
              (click)="activeAxis.set('all')"
              class="px-3 py-1.5 rounded-lg text-xs font-medium transition-colors"
              [ngClass]="
                activeAxis() === 'all'
                  ? 'bg-slate-900 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              "
            >
              Todos os Eixos
            </button>
            @for (eixo of d.eixos; track eixo.slug) {
              <button
                type="button"
                (click)="activeAxis.set(eixo.slug)"
                class="px-3 py-1.5 rounded-lg text-xs font-medium transition-colors"
                [ngClass]="
                  activeAxis() === eixo.slug
                    ? 'bg-emerald-700 text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                "
              >
                {{ eixo.nome }}
              </button>
            }
          </div>

          <!-- Barra visual dos 18 ODS -->
          <div class="mt-4 flex flex-wrap gap-1.5">
            @for (eixo of d.eixos; track eixo.slug) {
              @for (ods of eixo.ods; track ods.ods_numero) {
                <div
                  class="w-14 h-14 rounded-lg text-white flex flex-col items-center justify-center p-1 text-center shadow-sm"
                  [style.backgroundColor]="ods.cor_hex"
                  [title]="'ODS ' + ods.ods_numero + ' — ' + ods.titulo"
                >
                  <span class="text-[9px] font-semibold opacity-90">ODS</span>
                  <span class="text-base font-bold leading-none">{{ ods.ods_numero }}</span>
                  @if (ods.is_nacional) {
                    <span class="text-[8px] mt-0.5 uppercase tracking-wide">BR</span>
                  }
                </div>
              }
            }
          </div>
        </section>

        <!-- Cards de Indicadores -->
        <section class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          @for (eixo of d.eixos; track eixo.slug) {
            @if (activeAxis() === 'all' || activeAxis() === eixo.slug) {
              @for (ods of eixo.ods; track ods.ods_numero) {
                @for (ind of ods.indicadores; track ind.codigo) {
                  <article
                    class="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col justify-between"
                  >
                    <div>
                      <div class="flex items-center justify-between gap-2">
                        <span
                          class="text-[11px] font-semibold px-2 py-0.5 rounded text-white"
                          [style.backgroundColor]="ods.cor_hex"
                        >
                          ODS {{ ods.ods_numero }}
                        </span>
                        <span class="text-[11px] text-slate-400 font-mono">
                          {{ ind.codigo }}
                        </span>
                      </div>
                      <h3 class="mt-2 text-sm font-semibold text-slate-900">{{ ind.nome }}</h3>
                      <div class="mt-3 text-2xl font-bold text-slate-900">
                        @if (ind.valor !== null) {
                          {{ ind.valor | number: '1.1-2' }}
                          <span class="text-xs font-normal text-slate-500 ml-1">
                            {{ ind.unidade }}
                          </span>
                        } @else {
                          <span class="text-slate-400 text-lg">Sem dado</span>
                        }
                      </div>
                      @if (ind.intervalo_conforme) {
                        <div class="mt-1 text-xs text-amber-800 font-medium">
                          Intervalo Conforme (90%):
                          [{{ ind.intervalo_conforme[0] | number: '1.1-2' }} –
                          {{ ind.intervalo_conforme[1] | number: '1.1-2' }}]
                        </div>
                      }
                      @if (ind.prob_calibrada !== null) {
                        <div class="mt-1 text-xs text-cyan-800 font-medium">
                          Prob. Calibrada: {{ (ind.prob_calibrada * 100) | number: '1.0-1' }}%
                        </div>
                      }
                    </div>

                    <div class="mt-4 pt-3 border-t border-slate-100 space-y-1.5">
                      <span
                        class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold"
                        [ngClass]="originBadgeClass(ind.origem)"
                      >
                        {{ originLabel(ind.origem) }}
                      </span>
                      <div class="text-[11px] text-slate-500 truncate" [title]="ind.fonte">
                        Fonte: {{ ind.fonte }}
                      </div>
                    </div>
                  </article>
                }
              }
            }
          }
        </section>
      }

      <!-- Matriz de Calor de Lacunas (Fatia 2) -->
      @if (gaps(); as g) {
        <section class="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
            <div>
              <h2 class="text-base font-semibold text-slate-900">
                Matriz de Calor de Lacunas (Série Histórica)
              </h2>
              <p class="text-xs text-slate-500">
                Rastreamento temporal da disponibilidade oficial e da estratégia de preenchimento
                epistemológico.
              </p>
            </div>
            <div class="flex flex-wrap gap-3 text-[11px] text-slate-600">
              <span class="inline-flex items-center gap-1">
                <span class="w-3 h-3 rounded bg-emerald-700"></span> Oficial
              </span>
              <span class="inline-flex items-center gap-1">
                <span class="w-3 h-3 rounded bg-cyan-700"></span> RAG
              </span>
              <span class="inline-flex items-center gap-1">
                <span class="w-3 h-3 rounded bg-amber-600"></span> Estimado
              </span>
              <span class="inline-flex items-center gap-1">
                <span class="w-3 h-3 rounded bg-slate-300"></span> Sem Dado
              </span>
            </div>
          </div>

          <div class="overflow-x-auto">
            <table class="w-full text-xs border-separate border-spacing-1">
              <thead>
                <tr>
                  <th class="text-left py-2 px-2 text-slate-500 font-medium min-w-[220px]">
                    Indicador
                  </th>
                  @for (ano of g.anos; track ano) {
                    <th class="text-center py-2 px-2 text-slate-600 font-semibold">
                      {{ ano }}
                    </th>
                  }
                </tr>
              </thead>
              <tbody>
                @for (row of g.matriz; track row.codigo_indicador) {
                  <tr>
                    <td class="py-1.5 px-2 text-slate-800 font-medium">
                      <span class="font-mono text-[10px] text-slate-400 mr-1.5">
                        {{ row.codigo_indicador }}
                      </span>
                      {{ row.nome }}
                    </td>
                    @for (cell of row.celulas; track cell.ano) {
                      <td class="p-0.5">
                        <div
                          class="h-8 rounded flex items-center justify-center font-semibold text-[11px]"
                          [ngClass]="heatmapCellClass(cell.origem)"
                          [title]="
                            row.nome +
                            ' (' +
                            cell.ano +
                            '): ' +
                            originLabel(cell.origem) +
                            ' — ' +
                            cell.disponibilidade_oficial
                          "
                        >
                          {{ cell.valor !== null ? (cell.valor | number: '1.0-1') : '—' }}
                        </div>
                      </td>
                    }
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </section>
      }
    </div>
  `,
})
export class MunicipalityDetailComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(OgmbApiService);

  readonly dashboard = signal<DashboardResponse | null>(null);
  readonly gaps = signal<GapsResponse | null>(null);
  readonly activeAxis = signal<string>('all');

  ngOnInit(): void {
    this.route.paramMap.subscribe((params) => {
      const ibge = params.get('ibge') ?? '1501402';
      this.api.getMunicipalityDashboard(ibge).subscribe({
        next: (data) => this.dashboard.set(data),
      });
      this.api.getMunicipalityGaps(ibge).subscribe({
        next: (data) => this.gaps.set(data),
      });
    });
  }

  originLabel(origin: EpistemicOrigin): string {
    switch (origin) {
      case 'OFICIAL':
        return 'Oficial';
      case 'RAG_RECUPERADO':
        return 'Recuperado (RAG)';
      case 'ESTIMADO':
        return 'Estimado (A1)';
      default:
        return 'Sem Dado';
    }
  }

  originBadgeClass(origin: EpistemicOrigin): string {
    switch (origin) {
      case 'OFICIAL':
        return 'bg-emerald-50 text-emerald-800 border border-emerald-200';
      case 'RAG_RECUPERADO':
        return 'bg-cyan-50 text-cyan-800 border border-cyan-200';
      case 'ESTIMADO':
        return 'bg-amber-50 text-amber-800 border border-amber-200';
      default:
        return 'bg-slate-100 text-slate-600 border border-slate-200';
    }
  }

  heatmapCellClass(origin: EpistemicOrigin): string {
    switch (origin) {
      case 'OFICIAL':
        return 'bg-emerald-700 text-white';
      case 'RAG_RECUPERADO':
        return 'bg-cyan-700 text-white';
      case 'ESTIMADO':
        return 'bg-amber-500 text-white';
      default:
        return 'bg-slate-200 text-slate-500';
    }
  }
}
