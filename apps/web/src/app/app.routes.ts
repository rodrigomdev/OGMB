import { Routes } from '@angular/router';
import { HomeComponent } from './features/home/home.component';
import { MunicipalityDetailComponent } from './features/municipality-detail/municipality-detail.component';
import { OdsCatalogComponent } from './features/ods-catalog/ods-catalog.component';
import { StatusComponent } from './features/status/status.component';

export const routes: Routes = [
  { path: '', component: HomeComponent },
  { path: 'municipios/:ibge', component: MunicipalityDetailComponent },
  { path: 'ods', component: OdsCatalogComponent },
  { path: 'status', component: StatusComponent },
  { path: '**', redirectTo: '' },
];
