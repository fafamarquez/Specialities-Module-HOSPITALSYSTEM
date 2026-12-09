import { Observable } from 'rxjs';
import { ToastService } from './toast.service';

/**
 * Abre en otra pestaña un PDF del backend. Los PDF requieren el token, así que se descargan con
 * HttpClient; la pestaña se abre antes de la petición para que el navegador no la bloquee.
 */
export function abrirPdf(descarga: Observable<Blob>, toast: ToastService) {
  const ventana = window.open('', '_blank');
  descarga.subscribe({
    next: (blob) => {
      const url = URL.createObjectURL(blob);
      if (ventana) ventana.location.href = url;
      else window.location.assign(url);
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
    },
    error: (e: unknown) => {
      ventana?.close();
      toast.error(e, 'No se pudo generar el PDF');
    },
  });
}
