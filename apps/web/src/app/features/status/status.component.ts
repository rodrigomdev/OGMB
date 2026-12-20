import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { HealthReadyResponse } from '../../core/models/ogmb.models';
import { OgmbApiService } from '../../core/services/ogmb-api.service';

@Component({
  selector: 'app-status',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="max-w-3xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <div>
        <h1 class="text-2xl font-bold text-slate-900">Status Operacional do Sistema</h1>
        <p class="text-sm text-slate-600 mt-1">
          Verificação em tempo real dos serviços de backend, banco relacional, cache e storage.
        </p>
      </div>

      <div class="bg-white rounded-xl border border-slate-200 shadow-sm divide-y divide-slate-100">
        @for (item of items(); track item.label) {
          <div class="px-6 py-4 flex items-center justify-between">
            <div>
              <div class="text-sm font-semibold text-slate-900">{{ item.label }}</div>
              <div class="text-xs text-slate-500">{{ item.description }}</div>
            </div>
            <span
              class="px-3 py-1 rounded-full text-xs font-semibold"
              [ngClass]="
                item.ok
                  ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                  : 'bg-amber-50 text-amber-800 border border-amber-200'
              "
            >
              {{ item.ok ? 'Operacional' : 'Indisponível (opcional em dev)' }}
            </span>
          </div>
        }
      </div>

      <button
        type="button"
        (click)="refresh()"
        class="px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-medium transition-colors"
      >
        Atualizar Diagnóstico
      </button>
    </div>
  `,
})
export class StatusComponent implements OnInit {
  private readonly api = inject(OgmbApiService);
  readonly health = signal<HealthReadyResponse>({
    database: false,
    redis: false,
    minio: false,
    overall: false,
  });

  ngOnInit(): void {
    this.refresh();
  }

  refresh(): void {
    this.api.getHealthReady().subscribe({
      next: (res) => this.health.set(res),
      error: (err) => {
        if (err?.error && typeof err.error === 'object' && 'database' in err.error) {
          this.health.set(err.error as HealthReadyResponse);
        }
      },
    });
  }

  items() {
    const h = this.health();
    return [
      {
        label: 'Banco de Dados (PostgreSQL / PostGIS / SQLite dev)',
        description: 'Catálogo territorial, 18 ODS e observações.',
        ok: h.database,
      },
      {
        label: 'Redis (Cache e Filas Celery)',
        description: 'Agendamento de conectores oficiais e cache L2.',
        ok: h.redis,
      },
      {
        label: 'MinIO (Object Storage S3)',
        description: 'Armazenamento imutável de documentos municipais com SHA-256.',
        ok: h.minio,
      },
    ];
  }
}
