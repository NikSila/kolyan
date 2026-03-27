import { Routes, Route } from "react-router-dom";
import { LanguageProvider } from "./hooks/useLanguage";
import Layout from "./components/Layout";
import Home from "./pages/Home";
import Characters from "./pages/Characters";
import Scripts from "./pages/Scripts";
import Music from "./pages/Music";
import Videos from "./pages/Videos";
import Clips from "./pages/Clips";
import Balance from "./pages/Balance";

export default function App() {
  return (
    <LanguageProvider>
      <Layout>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/characters" element={<Characters />} />
          <Route path="/scripts" element={<Scripts />} />
          <Route path="/music" element={<Music />} />
          <Route path="/videos" element={<Videos />} />
          <Route path="/clips" element={<Clips />} />
          <Route path="/balance" element={<Balance />} />
        </Routes>
      </Layout>
    </LanguageProvider>
  );
}
