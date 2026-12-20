import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { OdsHierarchyResponse } from '../../core/models/ogmb.models';
import { OgmbApiService } from '../../core/services/ogmb-api.service';

@Component({
  selector: 'app-ods-catalog',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div>
        <h1 class="text-2xl font-bold text-slate-900">Catálogo dos 18 ODS e 4 Eixos Temáticos</h1>
        <p class="text-sm text-slate-600 mt-1">
          Estrutura completa da Agenda 2030 adaptada ao Brasil (incluindo o ODS 18 Nacional de
          Igualdade Étnico-Racial) e os 8 indicadores piloto do OGMB.
        </p>
      </div>

      @if (hierarchy(); as h) {
        <div class="space-y-6">
          @for (eixo of h.eixos; track eixo.slug) {
            <section class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
              <div
                class="px-6 py-4 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
              >
                <div>
                  <h2 class="text-base font-bold text-slate-900 flex items-center gap-2">
                    <span
                      class="w-3 h-3 rounded-full"
                      [style.backgroundColor]="eixo.cor_hex"
                    ></span>
                    Eixo {{ eixo.nome }}
                  </h2>
                  <p class="text-xs text-slate-600 mt-0.5">{{ eixo.descricao }}</p>
                </div>
                <span class="text-xs text-slate-500 font-medium">
                  {{ eixo.ods.length }} ODS vinculados
                </span>
              </div>

              <div class="p-6 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                @for (ods of eixo.ods; track ods.numero) {
                  <div class="rounded-lg border border-slate-200 p-4 flex flex-col justify-between">
                    <div>
                      <div class="flex items-center gap-2.5">
                        <div
                          class="w-10 h-10 rounded-lg text-white font-bold text-sm flex items-center justify-center shrink-0"
                          [style.backgroundColor]="ods.cor_hex"
                        >
                          {{ ods.numero }}
                        </div>
                        <div>
                          <div class="text-xs font-bold text-slate-900">
                            ODS {{ ods.numero }}
                            @if (ods.is_nacional) {
                              <span
                                class="ml-1 text-[10px] bg-rose-100 text-rose-800 px-1.5 py-0.5 rounded font-semibold"
                              >
                                Brasil
                              </span>
                            }
                          </div>
                          <div class="text-xs text-slate-600 leading-tight">{{ ods.titulo }}</div>
                        </div>
                      </div>

                      @if (ods.indicadores.length > 0) {
                        <ul class="mt-3 space-y-1.5 border-t border-slate-100 pt-2.5">
                          @for (ind of ods.indicadores; track ind.codigo_indicador) {
                            <li class="text-xs text-slate-700">
                              <span class="font-mono text-[10px] text-emerald-700 font-semibold">
                                {{ ind.codigo_indicador }}
                              </span>
                              — {{ ind.nome }}
                              <span class="text-[11px] text-slate-400">
                                ({{ ind.fonte_oficial_primaria }})
                              </span>
                            </li>
                          }
                        </ul>
                      }
                    </div>
                  </div>
                }
              </div>

              <div class="px-6 py-3 bg-slate-50 border-t border-slate-100 text-[11px] text-slate-500">
                <strong>Fundamento legal:</strong> {{ eixo.fundamento_legal }}
                <span class="mx-2">·</span>
                <strong>Impacto fiscal:</strong> {{ eixo.impacto_fiscal }}
              </div>
            </section>
          }
        </div>
      }
    </div>
  `,
})
export class OdsCatalogComponent implements OnInit {
  private readonly api = inject(OgmbApiService);
  readonly hierarchy = signal<OdsHierarchyResponse | null>(null);

  ngOnInit(): void {
    this.api.getOdsHierarchy().subscribe({
      next: (data) => this.hierarchy.set(data),
    });
  }
}
