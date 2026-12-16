import React from 'react';
import { AlertTriangle, ArrowLeft, RefreshCw } from 'lucide-react';

interface ErrorBoundaryProps {
  children: React.ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  errorMessage: string;
}

export class ErrorBoundary extends React.Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = {
      hasError: false,
      errorMessage: '',
    };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      errorMessage: error?.message || 'Terjadi kesalahan rendering pada komponen antarmuka.',
    };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo): void {
    console.error('[ErrorBoundary] Uncaught UI Error:', error, errorInfo);
  }

  handleReload = () => {
    window.location.reload();
  };

  handleGoBack = () => {
    if (window.history.length > 1) {
      window.history.back();
    } else {
      window.location.assign('/dashboard/resume');
    }
  };

  render() {
    if (this.state.hasError) {
      const hasToken = Boolean(localStorage.getItem('access_token'));
      if (!hasToken) {
        window.location.replace('/login');
        return null;
      }

      return (
        <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
          <div className="w-full max-w-lg bg-white rounded-2xl border border-slate-200 shadow-lg overflow-hidden">
            <div className="h-1.5 w-full flex">
              <div className="w-1/3 bg-brand-blue" />
              <div className="w-1/3 bg-brand-yellow" />
              <div className="w-1/3 bg-brand-red" />
            </div>

            <div className="p-8 text-center">
              <div className="w-16 h-16 rounded-2xl bg-amber-50 text-amber-600 flex items-center justify-center mx-auto mb-5">
                <AlertTriangle className="w-8 h-8" />
              </div>

              <span className="inline-flex items-center px-3 py-1 rounded-full text-[11px] font-extrabold tracking-widest uppercase border bg-amber-50 text-amber-800 border-amber-200">
                500 APPLICATION ERROR
              </span>

              <h1 className="text-xl sm:text-2xl font-extrabold text-slate-900 tracking-tight mt-3">
                Terjadi Gangguan Tampilan Aplikasi
              </h1>

              <p className="text-xs sm:text-sm text-slate-500 leading-relaxed mt-2.5">
                Komponen mengalami kesalahan tak terduga saat memproses data. Silakan muat ulang halaman atau kembali ke halaman sebelumnya.
              </p>

              {this.state.errorMessage && (
                <div className="mt-4 p-3 rounded-lg bg-slate-50 border border-slate-200 text-[11px] font-mono text-slate-600 text-left overflow-x-auto">
                  {this.state.errorMessage}
                </div>
              )}

              <div className="mt-7 flex flex-col sm:flex-row items-center justify-center gap-3">
                <button
                  type="button"
                  onClick={this.handleReload}
                  className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-brand-blue hover:bg-[#005291] text-white text-xs font-bold uppercase tracking-wider shadow-xs transition cursor-pointer"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  <span>Muat Ulang Halaman</span>
                </button>

                <button
                  type="button"
                  onClick={this.handleGoBack}
                  className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-xs font-bold uppercase tracking-wider transition cursor-pointer"
                >
                  <ArrowLeft className="w-3.5 h-3.5" />
                  <span>Kembali ke Halaman Sebelumnya</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
