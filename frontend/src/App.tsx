import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from 'react-query';
import PremiumLayout from '@/components/layout/PremiumLayout';
import HomePage from '@/pages/HomePage';
import ResultsPage from '@/pages/ResultsPage';
import HistoryPage from '@/pages/HistoryPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 1000 * 60 * 5,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <PremiumLayout>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/results/:extractionId" element={<ResultsPage />} />
            <Route path="/history" element={<HistoryPage />} />
          </Routes>
        </PremiumLayout>
      </Router>
    </QueryClientProvider>
  );
}
