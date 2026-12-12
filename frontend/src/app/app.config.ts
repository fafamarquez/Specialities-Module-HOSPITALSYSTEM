import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter, withInMemoryScrolling } from '@angular/router';
import { provideLucideConfig, provideLucideIcons } from '@lucide/angular';
import { routes } from './app.routes';
import { authInterceptor } from './core/sesion/auth.interceptor';
import { APP_ICONS } from './shared/icons';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    // Rutas sin '#': el enlace de reprogramación que envía el backend es {URL_FRONT}/reprogramar/{token}.
    provideRouter(routes, withInMemoryScrolling({ scrollPositionRestoration: 'top' })),
    provideHttpClient(withInterceptors([authInterceptor])),
    provideLucideIcons(...APP_ICONS),
    provideLucideConfig({ size: 18, strokeWidth: 2 }),
  ],
};
