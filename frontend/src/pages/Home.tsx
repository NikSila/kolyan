import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTelegram } from "../hooks/useTelegram";
import { getMe, getClips, getVideos, getMusic } from "../api/client";
import type { AssetData } from "../api/client";
import AssetCard from "../components/AssetCard";

const quickActions = [
  { icon: "🎬", title: "Создать сценарий", path: "/scripts" },
  { icon: "👤", title: "Создать персонажа", path: "/characters" },
  { icon: "🎵", title: "Генерить музыку", path: "/music" },
  { icon: "🎥", title: "Генерить видео", path: "/videos" },
] as const;

export default function Home() {
  const navigate = useNavigate();
  const [firstName, setFirstName] = useState("братан");
  const [recentAssets, setRecentAssets] = useState<AssetData[]>([]);
  const [loading, setLoading] = useState(true);

  const { user } = useTelegram();

  useEffect(() => {
    if (user?.first_name) setFirstName(user.first_name);

    getMe()
      .then((u) => {
        if (u.first_name) setFirstName(u.first_name);
      })
      .catch(() => {});

    Promise.all([getClips(), getVideos(), getMusic()])
      .then(([clips, videos, music]) => {
        const all = [...clips, ...videos, ...music]
          .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
        setRecentAssets(all.slice(0, 3));
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [user]);

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold text-white">
        Здарова, {firstName}! 🤙
      </h2>

      <div className="grid grid-cols-2 gap-3">
        {quickActions.map((action) => (
          <button
            key={action.path}
            onClick={() => navigate(action.path)}
            className="flex flex-col items-center gap-2 rounded-xl bg-[#16161f] p-4 transition-colors active:bg-[#1e1e2e]"
          >
            <span className="text-2xl">{action.icon}</span>
            <span className="text-xs font-medium text-[#e0e0e0]">
              {action.title}
            </span>
          </button>
        ))}
      </div>

      <section>
        <h3 className="mb-3 text-sm font-semibold text-[#8a8a9a]">
          НЕДАВНЕЕ
        </h3>
        {loading ? (
          <p className="text-center text-sm text-[#8a8a9a]">Загрузка…</p>
        ) : recentAssets.length === 0 ? (
          <p className="text-center text-sm text-[#8a8a9a]">
            Пока ничего нет — создай первый клип!
          </p>
        ) : (
          <div className="space-y-2">
            {recentAssets.map((a) => (
              <AssetCard
                key={a.id}
                title={a.title}
                type={a.type as "music" | "video" | "clip"}
                fileUrl={a.file_url}
                createdAt={a.created_at}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
