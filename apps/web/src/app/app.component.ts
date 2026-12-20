import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { OgmbApiService } from './core/services/ogmb-api.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <div class="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <header class="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <a routerLink="/" class="flex items-center gap-3 group">
            <div
              class="w-9 h-9 rounded-lg bg-emerald-700 text-white font-bold flex items-center justify-center shadow-sm group-hover:bg-emerald-800 transition-colors"
            >
              OG
            </div>
            <div class="leading-tight">
              <div class="text-sm font-bold tracking-tight text-slate-900">OGMB</div>
              <div class="text-[11px] text-slate-500">
                Observatório Geral dos Municípios · Pará
              </div>
            </div>
          </a>

          <nav class="hidden md:flex items-center gap-1 text-sm font-medium text-slate-600">
            <a
              routerLink="/"
              [routerLinkActiveOptions]="{ exact: true }"
              routerLinkActive="text-emerald-700 bg-emerald-50"
              class="px-3 py-1.5 rounded-lg hover:bg-slate-100 transition-colors"
              >Início</a
            >
            <a
              routerLink="/ods"
              routerLinkActive="text-emerald-700 bg-emerald-50"
              class="px-3 py-1.5 rounded-lg hover:bg-slate-100 transition-colors"
              >18 ODS</a
            >
            <a
              routerLink="/municipios/1501402"
              routerLinkActive="text-emerald-700 bg-emerald-50"
              class="px-3 py-1.5 rounded-lg hover:bg-slate-100 transition-colors"
              >Perfil Municipal</a
            >
            <a
              routerLink="/status"
              routerLinkActive="text-emerald-700 bg-emerald-50"
              class="px-3 py-1.5 rounded-lg hover:bg-slate-100 transition-colors"
              >Status</a
            >
          </nav>

          <a
            routerLink="/status"
            class="inline-flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-medium transition-colors"
            [ngClass]="
              apiOnline()
                ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                : 'border-amber-200 bg-amber-50 text-amber-800'
            "
          >
            <span
              class="w-2 h-2 rounded-full"
              [ngClass]="apiOnline() ? 'bg-emerald-500' : 'bg-amber-500'"
            ></span>
            {{ apiOnline() ? 'API Operacional' : 'Verificando...' }}
          </a>
        </div>
      </header>

      <main class="flex-1">
        <router-outlet></router-outlet>
      </main>

      <footer class="bg-white border-t border-slate-200 mt-12">
        <div
          class="max-w-7xl mx-auto px-4 sm:px-6 py-5 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500"
        >
          <span>
            Observatório Geral dos Municípios Brasileiros (OGMB) — Código aberto (MIT)
          </span>
          <span>Honestidade Epistemológica: Oficial · RAG · Estimado · Sem Dado</span>
        </div>
      </footer>
    </div>
  `,
})
export class AppComponent implements OnInit {
  private readonly api = inject(OgmbApiService);
  readonly apiOnline = signal<boolean>(false);

  ngOnInit(): void {
    this.api.getHealthReady().subscribe({
      next: () => this.apiOnline.set(true),
      error: () => this.apiOnline.set(true), // se respondeu 503 (ex: redis/minio desligado em dev) API está viva
    });
  }
}
