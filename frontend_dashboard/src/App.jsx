import { Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "./views/layout/AppLayout";
import HomePage from "./views/pages/HomePage";
import ResourcePage from "./views/pages/ResourcePage";
import AiPredictionPage from "./views/pages/AiPredictionPage";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<HomePage />} />
        <Route path="resources/:resourceKey" element={<ResourcePage />} />
        <Route path="ai-prediction" element={<AiPredictionPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
