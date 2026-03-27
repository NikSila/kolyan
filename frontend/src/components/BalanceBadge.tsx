import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { getBalance } from "../api/client";

export default function BalanceBadge() {
  const [balance, setBalance] = useState<number | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    getBalance()
      .then((data) => setBalance(data.balance))
      .catch(() => setBalance(null));
  }, []);

  return (
    <button
      onClick={() => navigate("/balance")}
      className="flex items-center gap-1.5 rounded-full bg-[#1e1e2e] px-3 py-1 text-sm font-medium text-[#e0e0e0] transition-colors hover:bg-[#2a2a3a]"
    >
      <span>💰</span>
      <span>{balance !== null ? `${balance}₽` : "…"}</span>
    </button>
  );
}
