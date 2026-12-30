import { MutationCache, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { isAxiosError } from 'axios'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { Toaster, toast } from 'sonner'
import App from './App'
import { ErrorBoundary } from './components/error-boundary'
import { AuthProvider } from './features/auth'
import { errorMessage } from './lib/api'
import './index.css'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 15_000,
      // Retry dropped connections and server faults, not "no" answers.
      retry: (count, error) =>
        count < 2 && !(isAxiosError(error) && error.response && error.response.status < 500),
    },
  },
  mutationCache: new MutationCache({ onError: (error) => toast.error(errorMessage(error)) }),
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AuthProvider>
            <App />
            <Toaster
              theme="dark"
              position="bottom-center"
              richColors
              mobileOffset={{ bottom: 84 }} // clear of the phone menu
            />
          </AuthProvider>
        </BrowserRouter>
      </QueryClientProvider>
    </ErrorBoundary>
  </StrictMode>,
)
